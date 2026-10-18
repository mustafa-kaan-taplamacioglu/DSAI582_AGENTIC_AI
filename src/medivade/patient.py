"""What passes between an arm and the patient through `patient.ask` (spec v2 §2.4).

The arm asks about one slot or makes an offer; the patient answers or gives a verdict. The
patient is the rule-based simulator in evaluation runs, or a person in the Streamlit app; the
runner supplies it, so arm code never sees the hidden truth.
"""

from typing import Literal, Protocol

from medivade.domain import ProductType
from medivade.domain.base import Frozen
from medivade.solver import PreferenceName

type Slot = Literal[
    "monthly_budget_kurus",
    "down_budget_kurus",
    "avoid_product",
    "finish_by_day",
    "due_day_of_month",
    "choice",
    "priority",
]
"""What the patient can be asked about; the treatment itself is always in the request. `priority`
asks which preference matters most; no request states it (Kaan, 2026-10-18)."""


class Answer(Frozen):
    slot: Slot
    text_tr: str


class Offer(Frozen):
    """What the patient weighs in an offer; the tool layer builds it from the plan."""

    template_ids: tuple[str, ...]
    choices: dict[str, str]
    peak_monthly_kurus: int
    down_payment_kurus: int
    financed_by_product: dict[ProductType, int]
    """Phase costs each product pays for, down payment included."""
    last_day: int
    """The day the last phase ends."""


class Verdict(Frozen):
    decision: Literal["accept", "counter", "reject"]
    broken: tuple[PreferenceName | Literal["choice"], ...]
    """What the offer breaks, most important first."""
    text_tr: str


class Patient(Protocol):
    def ask(self, slot: Slot, question_tr: str) -> Answer:
        """The simulator answers from the slot; a person reads the question."""
        ...

    def judge(self, offer: Offer) -> Verdict: ...
