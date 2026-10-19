"""A person in the patient's place (AS-7, plan v2 "Human-in-the-loop").

`HumanPatient` keeps the `Patient` protocol, so P runs unchanged. Each question or offer goes
onto a queue the app reads, and the case waits until the app posts the person's reply. If no
reply comes in time, the case ends as given up instead of waiting for ever.

The person's words reach the agents as they are. For an offer, the person also chooses accept,
counter or reject; what the offer breaks is left empty, since only the simulator computes it
and no tool returns it.
"""

import queue
from typing import Literal

from medivade.domain.base import Frozen
from medivade.patient import Answer, Offer, Slot, Verdict
from medivade.session import ArmGaveUp

type Decision = Literal["accept", "counter", "reject"]


class Pending(Frozen):
    """What waits for the person: a question about one slot, or an offer."""

    question_tr: str = ""
    slot: Slot | None = None
    offer: Offer | None = None


class Reply(Frozen):
    text_tr: str
    decision: Decision | None = None
    """For an offer only."""


class PatientTimedOut(ArmGaveUp):
    """No reply came in time."""


class HumanPatient:
    def __init__(self, timeout_s: float = 600.0) -> None:
        self.timeout_s = timeout_s
        self.gave_up = False
        """Set when P stops waiting, so the app stops taking replies at once."""
        self.pending: queue.Queue[Pending] = queue.Queue()
        self.replies: queue.Queue[Reply] = queue.Queue()

    def ask(self, slot: Slot, question_tr: str) -> Answer:
        self.pending.put(Pending(question_tr=question_tr, slot=slot))
        return Answer(slot=slot, text_tr=self._wait().text_tr)

    def judge(self, offer: Offer) -> Verdict:
        self.pending.put(Pending(offer=offer))
        reply = self._wait()
        if reply.decision is None:
            raise ValueError("a reply to an offer needs accept, counter or reject")
        return Verdict(decision=reply.decision, broken=(), text_tr=reply.text_tr)

    def _wait(self) -> Reply:
        try:
            return self.replies.get(timeout=self.timeout_s)
        except queue.Empty:
            self.gave_up = True
            raise PatientTimedOut(f"no reply from the patient in {self.timeout_s:.0f} s") from None
