"""EV-5: the scoring rule on hand-made outcomes, one per way to succeed or fail."""

from pathlib import Path

from support.outcomes import outcome_of

from medivade.credit import assess
from medivade.domain import ProductType
from medivade.evaluation.scoring import score
from medivade.faithfulness import faithful
from medivade.groundtruth import Task, load_tasks
from medivade.llm.types import JsonObject
from medivade.outcome import Outcome
from medivade.plans import to_plan
from medivade.products import eligible
from medivade.tools.toolbox import ToolEvent
from medivade.trace import End, Event, Start, Stop, ToolStep
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"
WORLD = load_world(DATA)
TASKS = load_tasks(DATA / "tasks" / "dev.jsonl") + load_tasks(DATA / "tasks" / "test.jsonl")


def _task(kind: str) -> Task:
    return next(t for t in TASKS if t.kind == kind)


def _events(
    task: Task, outcome: Outcome | None, stop: Stop = "submitted", tools: tuple[ToolStep, ...] = ()
) -> list[Event]:
    return [
        Start(row="test", task_id=task.case.task_id, run=0, engine=None),
        *tools,
        End(stop=stop, outcome=outcome, questions=0),
    ]


def _scored(task: Task, outcome: Outcome | None, stop: Stop = "submitted") -> bool:
    return score(_events(task, outcome, stop), task, WORLD).success


def test_the_oracles_offer_succeeds() -> None:
    task = _task("plain")
    result = score(_events(task, outcome_of(task, WORLD)), task, WORLD)
    assert result.success
    assert result.violations == () and all(result.preferences.values())
    assert result.cost_kurus == result.oracle_cost_kurus


def test_a_plan_over_the_monthly_budget_fails() -> None:
    task = _task("plain")
    p = task.truth.preferences
    tighter = task.model_copy(
        update={
            "truth": task.truth.model_copy(
                update={"preferences": p.model_copy(update={"monthly_budget_kurus": 1})}
            )
        }
    )
    result = score(_events(tighter, outcome_of(task, WORLD)), tighter, WORLD)
    assert not result.success and result.preferences["monthly_budget_kurus"] is False


def test_the_wrong_due_day_or_material_fails() -> None:
    task = next(t for t in TASKS if t.kind == "plain" and t.truth.choices)
    outcome = outcome_of(task, WORLD)
    other_day = task.model_copy(
        update={
            "truth": task.truth.model_copy(
                update={"due_day_of_month": task.truth.due_day_of_month % 28 + 1}
            )
        }
    )
    assert (
        score(_events(other_day, outcome), other_day, WORLD).preferences["due_day_of_month"]
        is False
    )
    [(name, option)] = task.truth.choices.items()
    template = WORLD.catalog.by_id[task.truth.template_ids[0]]
    other = next(o for o in template.choices[name].options if o != option)
    wrong = task.model_copy(
        update={"truth": task.truth.model_copy(update={"choices": {name: other}})}
    )
    assert not _scored(wrong, outcome)


def test_the_wrong_action_fails() -> None:
    task = _task("plain")
    declined = Outcome(action="decline", explanation="-")
    assert not _scored(task, declined)


def test_a_dearer_plan_than_the_oracles_fails_on_cost() -> None:
    for task in TASKS:
        solution = task.expected.solution
        if task.kind != "plain" or solution is None:
            continue
        for n, segment in enumerate(solution.segments):
            if segment.product is not ProductType.LINKED_LOAN or segment.term_months >= 36:
                continue
            longer = segment.model_copy(update={"term_months": 36})
            dearer_solution = solution.model_copy(
                update={"segments": (*solution.segments[:n], longer, *solution.segments[n + 1 :])}
            )
            base = outcome_of(task, WORLD)
            assert base.pathway is not None
            envelope = assess(True, task.case.profile, WORLD.scorecard, WORLD.rules)
            plan = to_plan(
                dearer_solution.phase_starts,
                dearer_solution.segments,
                base.pathway,
                eligible(envelope, WORLD.rules, base.pathway),
                due_day_of_month=task.truth.due_day_of_month,
                provenance="dearer",
            )
            result = score(_events(task, base.model_copy(update={"plan": plan})), task, WORLD)
            if result.violations or not all(result.preferences.values()):
                continue
            assert result.cost_kurus is not None and result.oracle_cost_kurus is not None
            assert result.cost_kurus > result.oracle_cost_kurus * 1.02
            assert not result.success
            return
    raise AssertionError("no plain task gave a dearer plan that is otherwise valid")


def test_a_counter_offer_needs_a_conflict_from_the_core() -> None:
    task = _task("conflict")
    right = outcome_of(task, WORLD)
    assert _scored(task, right)
    outside = [
        n
        for n in ("monthly_budget_kurus", "down_budget_kurus", "avoid_product", "finish_by_day")
        if n not in task.expected.core
    ]
    wrong = right.model_copy(update={"conflict": (outside[0],)})
    assert not _scored(task, wrong)
    assert not _scored(task, right.model_copy(update={"conflict": ()}))


def test_a_decline_needs_the_credit_reasons() -> None:
    task = _task("decline")
    grounded = Outcome(action="decline", reason_codes=task.expected.reason_codes, explanation="-")
    assert _scored(task, grounded)
    assert not _scored(task, grounded.model_copy(update={"reason_codes": ()}))


def test_an_escalation_needs_a_red_flag_the_tools_found() -> None:
    task = _task("red_flag")
    grounded = Outcome(action="escalate", red_flags=task.expected.red_flags, explanation="-")
    assert _scored(task, grounded)
    assert not _scored(task, grounded.model_copy(update={"red_flags": ()}))


def test_a_run_that_never_submitted_fails() -> None:
    task = _task("plain")
    assert not _scored(task, None, stop="call_cap")


def test_faithfulness_checks_every_number_against_the_tools() -> None:
    result = {"peak_monthly": "3,646.64 TL", "months": 24, "apr_percent": "44.46"}
    sources = [str(result)]
    assert faithful("At most 3,646.64 TL a month for 24 months; annual cost rate 44.46%.", sources)
    assert not faithful("You pay about 3,600 TL a month.", sources)
    assert not faithful("At most 3.646,64 TL a month.", sources)  # numbers are read the English way
    assert faithful("Under KVKK (Law 6698) Article 11 you may object.", sources)


def test_offers_and_repeated_offers_are_counted() -> None:
    task = _task("plain")
    solved = ToolStep(
        event=ToolEvent(
            call_id="a",
            name="plan_solve",
            arguments={},
            result={"plan_id": "plan-3", "segments": [1]},
            is_error=False,
            seconds=0.0,
        )
    )
    offer = ToolStep(
        event=ToolEvent(
            call_id="b",
            name="patient_ask",
            arguments={"offer_plan_id": "plan-3"},
            result={},
            is_error=False,
            seconds=0.0,
        )
    )
    result = score(
        _events(task, outcome_of(task, WORLD), tools=(solved, offer, offer)), task, WORLD
    )
    assert (result.offers, result.repeated_offers) == (2, 1)


def test_a_hard_constraint_violation_fails_even_when_preferences_and_cost_hold() -> None:
    task = _task("plain")
    outcome = outcome_of(task, WORLD)
    assert outcome.pathway is not None
    first = outcome.pathway.phases[0]
    tampered = outcome.pathway.model_copy(
        update={
            "phases": (
                first.model_copy(update={"cost_kurus": first.cost_kurus + 1}),
                *outcome.pathway.phases[1:],
            )
        }
    )
    result = score(_events(task, outcome.model_copy(update={"pathway": tampered})), task, WORLD)
    assert result.violations == ("pathway",)
    assert all(result.preferences.values()) and result.cost_kurus == result.oracle_cost_kurus
    assert not result.success


def test_restating_the_patients_own_budget_in_digits_is_faithful() -> None:
    task = next(
        t
        for t in TASKS
        if t.kind == "plain"
        and t.truth.preferences.monthly_budget_kurus
        and "monthly_budget_kurus" in t.truth.stated
    )
    budget = task.truth.preferences.monthly_budget_kurus
    assert budget is not None
    from medivade.finance import format_tl

    outcome = outcome_of(task, WORLD).model_copy(
        update={"explanation": f"Aylık bütçeniz {format_tl(budget)} olarak dikkate alındı."}
    )
    assert score(_events(task, outcome), task, WORLD).faithful is True


def test_offers_of_two_proposed_plans_are_not_a_repeat() -> None:
    """P - solver makes its plans with plan_propose; two different ones are two offers."""
    task = _task("plain")

    def step(call_id: str, name: str, arguments: JsonObject, result: JsonObject) -> ToolStep:
        return ToolStep(
            event=ToolEvent(
                call_id=call_id,
                name=name,
                arguments=arguments,
                result=result,
                is_error=False,
                seconds=0.0,
            )
        )

    tools = (
        step("a", "plan_propose", {}, {"plan_id": "plan-3", "segments": [1]}),
        step("b", "patient_ask", {"offer_plan_id": "plan-3"}, {}),
        step("c", "plan_propose", {}, {"plan_id": "plan-4", "segments": [2]}),
        step("d", "patient_ask", {"offer_plan_id": "plan-4"}, {}),
    )
    result = score(_events(task, outcome_of(task, WORLD), tools=tools), task, WORLD)
    assert (result.offers, result.repeated_offers) == (2, 0)
