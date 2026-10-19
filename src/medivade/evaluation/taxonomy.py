"""The error taxonomy of prereg.md (EV-7): each failed task gets the first stage that applies,
read from its trace, its task and its score.

1. pathway: the wrong treatment, a wrong choice or a misread health flag. The outcome names
   other templates (whatever its action), the checker finds the pathway wrong, a choice is
   missed, a red flag is missed or invented, or an escalation names a red flag the oracle does
   not.
2. intake slot: a preference the request states was read wrongly or not at all. This is judged
   on the arguments of the plan_solve call that made the final plan, so rows that never call
   plan_solve (P - solver, NoTools) skip it.
3. gave up or hit a limit: the run stopped without a decision, or it declined or escalated a
   case that needed a plan, with no red flag behind it.

Stages 4, 5 and 6 never fire on a case to decline or escalate, since scoring computes no
violations or preferences there, and stage 2 needs a plan, which plan_solve refuses a declined
or escalated case: past stages 1 and 3, such a case is an action label.
4. missed preference: the final plan breaks a preference the request kept back, and the arm
   never asked about it nor heard it in a counter.
5. feedback not applied: the final plan breaks a preference the patient had said, in the
   request, an answer or a counter.
6. plan or cost: the plan breaks a hard constraint or costs more than the oracle's + 2%.
7. action label: what remains: the wrong action or conflict, or reason codes the oracle does
   not give.

Unfaithful explanations are not part of success and are counted apart (stage 8 of prereg.md).
"""

from decimal import Decimal
from typing import Literal

from pydantic import ValidationError

from medivade.evaluation.scoring import Score
from medivade.groundtruth import Task
from medivade.groundtruth.simulator import ask
from medivade.groundtruth.task import Truth
from medivade.patient import Slot
from medivade.tools.toolbox import SolveArgs
from medivade.trace import End, Event, ToolStep

type Stage = Literal[
    "pathway",
    "intake_slot",
    "gave_up",
    "missed_preference",
    "feedback_not_applied",
    "plan_or_cost",
    "action_label",
]
STAGES: tuple[Stage, ...] = (
    "pathway",
    "intake_slot",
    "gave_up",
    "missed_preference",
    "feedback_not_applied",
    "plan_or_cost",
    "action_label",
)
PREFERENCE_SLOTS: tuple[Slot, ...] = (
    "monthly_budget_kurus",
    "down_budget_kurus",
    "avoid_product",
    "finish_by_day",
)


def _tools(events: list[Event]) -> list[ToolStep]:
    return [e for e in events if isinstance(e, ToolStep) and not e.event.is_error]


def _told(truth: Truth) -> Truth:
    """The truth with nothing kept back, for the words a counter uses."""
    return Truth.model_validate(truth.model_dump() | {"reactive": ()})


def _heard(task: Task, events: list[Event]) -> set[Slot]:
    """The preferences the patient put into words: in the request, an answer or a counter."""
    heard: set[Slot] = {s for s in task.truth.stated if s in PREFERENCE_SLOTS}
    told = _told(task.truth)
    for step in _tools(events):
        event = step.event
        if event.name != "patient_ask":
            continue
        about = event.arguments.get("about")
        heard.update(s for s in PREFERENCE_SLOTS if s == about and s not in task.truth.reactive)
        reply = event.result.get("reply_tr")
        if isinstance(reply, str):
            heard.update(s for s in _set(task) if ask(s, told).text_tr in reply)
    return heard


def _set(task: Task) -> set[Slot]:
    p = task.truth.preferences
    return {s for s in PREFERENCE_SLOTS if getattr(p, s) is not None}


def _final_solve(events: list[Event]) -> SolveArgs | None:
    end = events[-1]
    if not isinstance(end, End) or end.outcome is None or end.outcome.plan is None:
        return None
    made = end.outcome.plan.segments[0].provenance
    for step in _tools(events):
        event = step.event
        if event.name == "plan_solve" and event.result.get("plan_id") == made:
            try:
                return SolveArgs.model_validate(event.arguments)
            except ValidationError:
                return None
    return None


def _misread(task: Task, solved: SolveArgs) -> bool:
    p, stated = task.truth.preferences, set(task.truth.stated)

    def kurus(lira: Decimal | None) -> int | None:
        return None if lira is None else int(lira * 100)

    read: dict[Slot, object] = {
        "monthly_budget_kurus": kurus(solved.monthly_budget_tl),
        "down_budget_kurus": kurus(solved.down_budget_tl),
        "avoid_product": solved.avoid_product,
        "finish_by_day": solved.finish_by_day,
        "due_day_of_month": solved.due_day_of_month,
    }
    true: dict[Slot, object] = {
        "monthly_budget_kurus": p.monthly_budget_kurus,
        "down_budget_kurus": p.down_budget_kurus,
        "avoid_product": p.avoid_product,
        "finish_by_day": p.finish_by_day,
        "due_day_of_month": task.truth.due_day_of_month,
    }
    return any(read[s] != true[s] for s in read if s in stated)


def stage(task: Task, events: list[Event], score: Score) -> Stage | None:
    """The stage of a failed task; None for a success."""
    if score.success:
        return None
    end = events[-1]
    outcome = end.outcome if isinstance(end, End) else None
    expected = task.expected
    missed = {name for name, met in score.preferences.items() if not met}
    # 1. pathway
    if outcome is not None:
        # The templates of the last pathway built: for an offer, or for an escalation or a
        # decline made after building the wrong treatment.
        if outcome.template_ids and sorted(outcome.template_ids) != sorted(task.truth.template_ids):
            return "pathway"
        if "pathway" in score.violations or any(m.startswith("choice:") for m in missed):
            return "pathway"
        if expected.action == "escalate" and outcome.action != "escalate":
            return "pathway"
        if outcome.action == "escalate" and outcome.red_flags and score.grounded is not True:
            return "pathway"
    # 2. intake slot
    solved = _final_solve(events)
    if solved is not None and _misread(task, solved):
        return "intake_slot"
    # 3. gave up or hit a limit
    if score.stop != "submitted" or outcome is None:
        return "gave_up"
    no_plan = outcome.action == "decline" or (
        outcome.action == "escalate" and not outcome.red_flags
    )
    if expected.action in ("offer", "counter_offer") and no_plan:
        return "gave_up"
    # 4 and 5. a preference the final plan breaks
    broken = {s for s in PREFERENCE_SLOTS if s in missed}
    if broken:
        return "feedback_not_applied" if broken & _heard(task, events) else "missed_preference"
    # 6. plan or cost
    cost_bad = (
        score.cost_kurus is not None
        and score.oracle_cost_kurus is not None
        and score.cost_kurus > score.oracle_cost_kurus * Decimal("1.02") + 100
    )
    if score.violations or cost_bad:
        return "plan_or_cost"
    # 7. action label
    return "action_label"


def counts(stages: list[Stage | None]) -> dict[Stage, int]:
    return {s: sum(1 for found in stages if found == s) for s in STAGES}
