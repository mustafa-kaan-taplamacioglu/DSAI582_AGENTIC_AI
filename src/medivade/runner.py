"""Runs one arm on one task and returns its trace (EV-4).

The runner is the only place that joins an arm with the hidden truth: it hands the arm the case
and a toolbox whose patient is the rule-based simulator for that task, and keeps the truth
itself out of the arm's reach (DAT-5). Running out of calls ends the run as `call_cap`, an
arm that gives up as `gave_up`, with the reason; any other failure, such as an exhausted
budget, stops the batch loudly.
"""

from typing import Protocol

from medivade.baselines.rules import Slots
from medivade.case import CaseInput
from medivade.groundtruth import Task
from medivade.groundtruth.simulator import ask, judge
from medivade.llm.errors import ModelOutputError, RequestTooLarge
from medivade.patient import Answer, Offer, Patient, Slot, Verdict
from medivade.session import LLM, ArmGaveUp, CallCapReached, Session
from medivade.tools.toolbox import CaseFile, Toolbox
from medivade.trace import End, Event, Start, Stop
from medivade.world import World


class Arm(Protocol):
    row: str
    tools: tuple[str, ...]
    """The tools the arm's toolbox runs (spec v2 §2.7: what the row may use)."""

    def run(self, case: CaseInput, session: Session) -> None: ...


class SimulatedPatient:
    """The rule-based patient of one task (spec v2 §2.4)."""

    def __init__(self, task: Task) -> None:
        self._task = task

    def ask(self, slot: Slot, question: str) -> Answer:
        return ask(slot, self._task.truth)

    def judge(self, offer: Offer) -> Verdict:
        return judge(offer, self._task.truth, self._task.expected)


def _error_note(error: Exception) -> str:
    """The error and what caused it (a parser's message quotes part of the reply), cut to a
    length a trace line can carry."""
    cause = f" ({error.__cause__})" if error.__cause__ is not None else ""
    return (str(error) + cause)[:1000]


def run_task(
    arm: Arm,
    task: Task,
    world: World,
    llm: LLM | None,
    *,
    run: int = 0,
    engine: str | None = None,
    patient: Patient | None = None,
    instructions: str | None = None,
) -> list[Event]:
    """One task of one arm, traced. The patient is the task's simulator unless a person takes
    its place (`medivade.human`)."""
    return run_case(
        arm,
        task.case,
        world,
        llm,
        patient or SimulatedPatient(task),
        run=run,
        engine=engine,
        instructions=instructions,
    )


def run_case(
    arm: Arm,
    case: CaseInput,
    world: World,
    llm: LLM | None,
    patient: Patient,
    *,
    run: int = 0,
    engine: str | None = None,
    instructions: str | None = None,
) -> list[Event]:
    """One case of one arm, traced: a task's case, or one a person writes in the app, which has
    no hidden truth and so needs a person as the patient."""
    toolbox = Toolbox(
        world,
        CaseFile(is_adult=case.is_adult, profile=case.profile),
        patient,
        tools=arm.tools,
    )
    session = Session(toolbox, llm)
    stop: Stop
    note = ""
    try:
        arm.run(case, session)
        stop = "submitted" if toolbox.outcome is not None else "no_submit"
    except CallCapReached as reached:
        stop, note = "call_cap", str(reached)
    except ArmGaveUp as gave_up:
        stop, note = "gave_up", str(gave_up)
    except ModelOutputError as error:
        stop, note = "model_error", _error_note(error)
    except RequestTooLarge as error:
        stop, note = "too_large", str(error)
    start = Start(
        row=arm.row, task_id=case.task_id, run=run, engine=engine, instructions=instructions
    )
    end = End(stop=stop, outcome=toolbox.outcome, questions=toolbox.questions, note=note)
    return [start, *session.events, end]


def _lira(kurus: int | None) -> str | None:
    if kurus is None:
        return None
    whole, rest = divmod(kurus, 100)
    return f"{whole}.{rest:02d}" if rest else str(whole)


def gold_slots(task: Task) -> Slots:
    """The true slots, for R-gold: R's policy with nothing left to read or ask."""
    p = task.truth.preferences
    return Slots(
        template_ids=task.truth.template_ids,
        health_flags=task.truth.health_flags,
        choices=task.truth.choices,
        monthly_budget_tl=_lira(p.monthly_budget_kurus),
        down_budget_tl=_lira(p.down_budget_kurus),
        avoid_product=p.avoid_product,
        finish_by_day=p.finish_by_day,
        due_day_of_month=task.truth.due_day_of_month,
    )
