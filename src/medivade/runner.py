"""Runs one arm on one task and returns its trace (EV-4).

The runner is the only place that joins an arm with the hidden truth: it hands the arm the case
and a toolbox whose patient is the rule-based simulator for that task, and keeps the truth
itself out of the arm's reach (DAT-5). Running out of calls ends the run as `call_cap`; any
other failure, such as an exhausted budget, stops the batch loudly.
"""

from typing import Protocol

from medivade.case import CaseInput
from medivade.groundtruth import Task
from medivade.groundtruth.simulator import ask, judge
from medivade.patient import Answer, Offer, Slot, Verdict
from medivade.session import LLM, CallCapReached, Session
from medivade.tools.toolbox import CaseFile, Toolbox
from medivade.trace import End, Event, Start, Stop
from medivade.world import World


class Arm(Protocol):
    row: str

    def run(self, case: CaseInput, session: Session) -> None: ...


class SimulatedPatient:
    """The rule-based patient of one task (spec v2 §2.4)."""

    def __init__(self, task: Task) -> None:
        self._task = task

    def ask(self, slot: Slot, question_tr: str) -> Answer:
        return ask(slot, self._task.truth)

    def judge(self, offer: Offer) -> Verdict:
        return judge(offer, self._task.truth, self._task.expected)


def run_task(
    arm: Arm,
    task: Task,
    world: World,
    llm: LLM | None,
    *,
    run: int = 0,
    engine: str | None = None,
) -> list[Event]:
    case = task.case
    toolbox = Toolbox(
        world, CaseFile(is_adult=case.is_adult, profile=case.profile), SimulatedPatient(task)
    )
    session = Session(toolbox, llm)
    stop: Stop
    try:
        arm.run(case, session)
        stop = "submitted" if toolbox.outcome is not None else "no_submit"
    except CallCapReached:
        stop = "call_cap"
    start = Start(row=arm.row, task_id=case.task_id, run=run, engine=engine)
    end = End(stop=stop, outcome=toolbox.outcome, questions=toolbox.questions)
    return [start, *session.events, end]
