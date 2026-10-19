"""EV-7: each failed task gets the first stage of prereg.md that applies, read from synthetic
traces built around the oracle's own plan."""

from pydantic import JsonValue
from support.agents import DEV, WORLD
from support.outcomes import outcome_of

from medivade.catalog import build_bundle, quote
from medivade.credit import assess
from medivade.domain import CarePathway
from medivade.domain.plan import Plan
from medivade.evaluation.scoring import score
from medivade.evaluation.taxonomy import Stage, stage
from medivade.groundtruth import Task
from medivade.groundtruth.simulator import ask
from medivade.llm.types import JsonObject
from medivade.outcome import Outcome
from medivade.patient import Slot
from medivade.plans import to_plan
from medivade.products import eligible
from medivade.solver import Solution, SolverSettings, solve
from medivade.tools.toolbox import ToolEvent
from medivade.trace import End, Event, Start, Stop, ToolStep


def _task(kind: str) -> Task:
    return next(t for t in DEV if t.kind == kind)


def _step(name: str, arguments: JsonObject, result: JsonObject) -> ToolStep:
    event = ToolEvent(
        call_id=name, name=name, arguments=arguments, result=result, is_error=False, seconds=0.0
    )
    return ToolStep(event=event)


def _lira(kurus: int | None) -> JsonValue:
    return None if kurus is None else f"{kurus // 100}.{kurus % 100:02d}"


def _solved(task: Task, change: dict[str, JsonValue] | None = None) -> ToolStep:
    """The plan_solve call that made the outcome's plan (provenance "oracle")."""
    p = task.truth.preferences
    arguments: JsonObject = {
        "quote_id": "quote-2",
        "due_day_of_month": task.truth.due_day_of_month,
        "monthly_budget_tl": _lira(p.monthly_budget_kurus),
        "down_budget_tl": _lira(p.down_budget_kurus),
        "avoid_product": None if p.avoid_product is None else p.avoid_product.value,
        "finish_by_day": p.finish_by_day,
    }
    return _step("plan_solve", arguments | (change or {}), {"plan_id": "oracle"})


def _stage(
    task: Task, outcome: Outcome | None, *tools: ToolStep, stop: Stop = "submitted"
) -> Stage | None:
    events: list[Event] = [
        Start(row="test", task_id=task.case.task_id, run=0, engine=None),
        *tools,
        End(stop=stop, outcome=outcome, questions=0),
    ]
    return stage(task, events, score(events, task, WORLD))


def _without(task: Task, slot: Slot) -> Outcome:
    """The oracle's outcome, but planned as if one preference were unknown."""
    base = outcome_of(task, WORLD)
    templates = [WORLD.catalog.by_id[t] for t in task.truth.template_ids]
    care = build_bundle(templates, set(task.truth.health_flags), task.truth.choices)
    assert isinstance(care, CarePathway) and base.pathway is not None
    envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
    options = eligible(envelope, WORLD.rules, base.pathway)
    found = solve(
        base.pathway,
        options,
        max_monthly_kurus=envelope.monthly_cap_kurus,
        preferences=task.truth.preferences.model_copy(update={slot: None}),
        settings=SolverSettings(),
    )
    assert isinstance(found, Solution)
    plan = to_plan(
        found.phase_starts,
        found.segments,
        quote(care, WORLD.catalog.prices).pathway,
        options,
        due_day_of_month=task.truth.due_day_of_month,
        provenance="oracle",
    )
    return base.model_copy(update={"plan": plan})


def test_a_success_has_no_stage() -> None:
    task = _task("plain")
    assert _stage(task, outcome_of(task, WORLD), _solved(task)) is None


def test_another_treatment_is_a_pathway_failure_whatever_the_action() -> None:
    task = _task("plain")
    other = next(t.id for t in WORLD.catalog.templates if (t.id,) != task.truth.template_ids)
    wrong = outcome_of(task, WORLD).model_copy(update={"template_ids": (other,)})
    assert _stage(task, wrong, _solved(task)) == "pathway"
    escalated = Outcome(action="escalate", template_ids=(other,), explanation_tr="-")
    assert _stage(task, escalated) == "pathway"


def test_a_stated_preference_read_wrongly_is_an_intake_slot_failure() -> None:
    task = _task("plain")
    wrong_day = task.truth.due_day_of_month % 28 + 1
    base = outcome_of(task, WORLD)
    assert base.plan is not None and base.pathway is not None
    solution = task.expected.solution
    assert solution is not None
    envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
    plan = to_plan(
        solution.phase_starts,
        solution.segments,
        base.pathway,
        eligible(envelope, WORLD.rules, base.pathway),
        due_day_of_month=wrong_day,
        provenance="oracle",
    )
    misread = base.model_copy(update={"plan": plan})
    assert _stage(task, misread, _solved(task, {"due_day_of_month": wrong_day})) == ("intake_slot")


def test_no_decision_or_a_plan_given_up_on_is_a_gave_up() -> None:
    task = _task("plain")
    assert _stage(task, None, stop="gave_up") == "gave_up"
    declined = Outcome(action="decline", explanation_tr="-")
    assert _stage(task, declined) == "gave_up"


def _hidden_binding(task: Task) -> Slot:
    p = task.truth.preferences
    return next(
        s
        for s in ("down_budget_kurus", "avoid_product", "monthly_budget_kurus")
        if s not in task.truth.stated and getattr(p, s) is not None
    )


def test_a_kept_back_preference_never_heard_is_missed_and_one_heard_is_feedback() -> None:
    task = _task("ask")
    slot = _hidden_binding(task)
    outcome = _without(task, slot)
    solved = _solved(
        task,
        {slot.replace("_kurus", "_tl"): None}
        if slot != "avoid_product"
        else {"avoid_product": None},
    )
    assert _stage(task, outcome, solved) == "missed_preference"
    counter = _step(
        "patient_ask",
        {"question_tr": "Plan", "offer_plan_id": "oracle"},
        {
            "decision": "counter",
            "reply_tr": f"Bu plan bana uymuyor. {ask(slot, task.truth).text_tr}",
        },
    )
    assert _stage(task, outcome, solved, counter) == "feedback_not_applied"


def test_a_plan_breaking_a_hard_constraint_is_a_plan_failure() -> None:
    task = _task("plain")
    base = outcome_of(task, WORLD)
    assert base.plan is not None
    segments = list(base.plan.segments)
    first = next(i for i, s in enumerate(segments) if s.instalments)
    rows = list(segments[first].instalments)
    rows[0] = rows[0].model_copy(update={"amount_kurus": rows[0].amount_kurus + 1})
    segments[first] = segments[first].model_copy(update={"instalments": tuple(rows)})
    off = base.model_copy(
        update={
            "plan": Plan.model_validate(
                base.plan.model_dump() | {"segments": [s.model_dump() for s in segments]}
            )
        }
    )
    assert _stage(task, off, _solved(task)) == "plan_or_cost"


def test_the_right_plan_under_the_wrong_action_is_an_action_label() -> None:
    task = _task("plain")
    labelled = outcome_of(task, WORLD).model_copy(update={"action": "counter_offer"})
    assert _stage(task, labelled, _solved(task)) == "action_label"
    declined_case = _task("decline")
    offered = Outcome(
        action="offer", template_ids=declined_case.truth.template_ids, explanation_tr="-"
    )
    assert _stage(declined_case, offered) == "action_label"
    escalated = Outcome(action="escalate", explanation_tr="-")
    assert _stage(declined_case, escalated) == "action_label"
