"""The oracle's plan for a task, as the Outcome an arm would submit or as the proposal P - solver's
Planner would make."""

from medivade.catalog import build_bundle, quote
from medivade.credit import assess
from medivade.domain import CarePathway
from medivade.groundtruth import Task
from medivade.llm.types import JsonObject
from medivade.outcome import Outcome
from medivade.plans import to_plan
from medivade.products import eligible
from medivade.world import World


def outcome_of(task: Task, world: World) -> Outcome:
    solution = task.expected.solution
    assert solution is not None
    templates = [world.catalog.by_id[t] for t in task.truth.template_ids]
    care = build_bundle(templates, set(task.truth.health_flags), task.truth.choices)
    assert isinstance(care, CarePathway)
    pathway = quote(care, world.catalog.prices).pathway
    envelope = assess(task.case.is_adult, task.case.profile, world.scorecard, world.rules)
    plan = to_plan(
        solution.phase_starts,
        solution.segments,
        pathway,
        eligible(envelope, world.rules, pathway),
        due_day_of_month=task.truth.due_day_of_month,
        provenance="oracle",
    )
    return Outcome(
        action=task.expected.action,
        template_ids=task.truth.template_ids,
        choices=task.truth.choices,
        plan=plan,
        pathway=pathway,
        conflict=task.expected.core,
        explanation_tr="-",
    )


def lira(kurus: int) -> str:
    return f"{kurus // 100}.{kurus % 100:02d}"


def proposal_of(task: Task, quote_id: str) -> JsonObject:
    """The oracle's own choices as plan_propose arguments."""
    solution = task.expected.solution
    assert solution is not None
    return {
        "quote_id": quote_id,
        "due_day_of_month": task.truth.due_day_of_month,
        "phase_starts_day": dict(solution.phase_starts),
        "segments": [
            {
                "product": s.product.value,
                "phase_ids": list(s.phase_ids),
                "down_payment_tl": lira(s.down_payment_kurus),
                "months": s.term_months,
            }
            for s in solution.segments
        ],
    }
