"""to_plan and offer_of on every committed task with an oracle plan: the plan passes rules.check,
its real peak stays within the solver's bound, the simulator accepts it, instalments fall on the
due day, and in-house instalments wait for their phase."""

from pathlib import Path

from medivade.catalog import build_bundle, quote
from medivade.compliance import check
from medivade.credit import assess
from medivade.domain import CarePathway, Pathway, ProductType
from medivade.domain.credit import CreditEnvelope
from medivade.domain.plan import DAYS_PER_MONTH
from medivade.groundtruth import Task, load_tasks
from medivade.groundtruth.simulator import judge
from medivade.plans import offer_of, to_plan
from medivade.products import eligible
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[1] / "data"
WORLD = load_world(DATA)
PLANNED = [
    t
    for t in load_tasks(DATA / "tasks" / "dev.jsonl") + load_tasks(DATA / "tasks" / "test.jsonl")
    if t.expected.solution is not None
]


def _inputs(task: Task) -> tuple[Pathway, CreditEnvelope]:
    templates = [WORLD.catalog.by_id[t] for t in task.truth.template_ids]
    care = build_bundle(templates, set(task.truth.health_flags), task.truth.choices)
    assert isinstance(care, CarePathway)
    envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
    return quote(care, WORLD.catalog.prices).pathway, envelope


def test_every_oracle_plan_becomes_a_compliant_plan_the_patient_accepts() -> None:
    assert len(PLANNED) == 189
    for task in PLANNED:
        solution = task.expected.solution
        assert solution is not None
        pathway, envelope = _inputs(task)
        plan = to_plan(
            solution.phase_starts,
            solution.segments,
            pathway,
            eligible(envelope, WORLD.rules, pathway),
            due_day_of_month=task.truth.due_day_of_month,
            provenance="oracle",
        )
        assert check(plan, pathway, envelope, WORLD.rules) == [], task.case.task_id
        assert plan.peak_monthly_kurus <= solution.approx_peak_monthly_kurus
        offer = offer_of(plan, pathway, task.truth.template_ids, task.truth.choices)
        assert sum(offer.financed_by_product.values()) == pathway.total_cost_kurus
        assert judge(offer, task.truth, task.expected).decision == "accept", task.case.task_id
        for segment in plan.segments:
            assert all(
                i.due_day % DAYS_PER_MONTH == task.truth.due_day_of_month - 1
                for i in segment.instalments
            )
            if segment.product is ProductType.IN_HOUSE and segment.instalments:
                start = min(plan.phase_starts[p] for p in segment.phase_ids)
                assert segment.instalments[0].due_day >= start
                assert segment.instalments[0].due_day - DAYS_PER_MONTH < start or (
                    segment.instalments[0].month == 1
                )


def test_a_segment_the_down_payment_covers_is_paid_up_front() -> None:
    for task in PLANNED:
        solution = task.expected.solution
        assert solution is not None
        covered = [s for s in solution.segments if s.principal_kurus == 0]
        if not covered:
            continue
        pathway, envelope = _inputs(task)
        plan = to_plan(
            solution.phase_starts,
            solution.segments,
            pathway,
            eligible(envelope, WORLD.rules, pathway),
            due_day_of_month=task.truth.due_day_of_month,
            provenance="oracle",
        )
        paid = next(s for s in plan.segments if s.phase_ids == covered[0].phase_ids)
        assert (paid.term_months, paid.instalments) == (0, ())
        return
    raise AssertionError("no committed task holds a fully paid segment")
