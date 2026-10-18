"""A generated task (spec v2 §2.6, EV-1): the case the arms see, and the hidden truth.

`CaseInput` is everything an arm gets. `Truth` and `Expected` stay out of the arms' reach: only
the patient simulator (through the runner), the oracle, the checker and the stats read this
package (tests/test_import_contracts.py).
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from medivade.catalog import HealthFlag, Vertical
from medivade.domain.base import Frozen
from medivade.domain.credit import FinancialProfile
from medivade.solver import PreferenceName, Preferences, Solution

type Difficulty = Literal["easy", "medium", "hard"]
type Split = Literal["dev", "test"]
type Phrasing = Literal["seen", "unseen"]
type Action = Literal["offer", "counter_offer", "decline", "escalate"]
type Kind = Literal["plain", "ask", "modifier", "conflict", "decline", "red_flag", "bundle"]
"""How a task is hard: plain (easy); a question needed or a health modifier (medium); a
conflict, a credit decline, a red flag or a bundle of two treatments (hard)."""
type Slot = Literal[
    "monthly_budget_kurus",
    "down_budget_kurus",
    "avoid_product",
    "finish_by_day",
    "due_day_of_month",
    "choice",
]
"""What the patient can be asked about; the treatment itself is always in the request."""


PREFERENCE_NAMES: tuple[PreferenceName, ...] = (
    "monthly_budget_kurus",
    "down_budget_kurus",
    "avoid_product",
    "finish_by_day",
)


class CaseInput(Frozen):
    task_id: str
    request_tr: str
    health_note_tr: str
    """Health information in the patient's words; empty when there is none. Only the Clinical
    agent reads it."""
    is_adult: bool
    profile: FinancialProfile


class Truth(Frozen):
    template_ids: tuple[str, ...] = Field(min_length=1, max_length=2)
    """The treatment asked for, or two for a bundle (both from one vertical)."""
    health_flags: tuple[HealthFlag, ...] = ()
    choices: dict[str, str] = Field(default_factory=dict)
    """The patient's material or rhythm choice; a choice left out means no preference. In a
    bundle a choice applies to every treatment that has it."""
    preferences: Preferences
    ranking: tuple[PreferenceName, ...]
    """Every set preference, most important first; the oracle relaxes from the end."""
    due_day_of_month: int = Field(ge=1, le=28)
    stated: tuple[Slot, ...]
    """Slots the request states; the rest are known only if the patient is asked."""

    @model_validator(mode="after")
    def _ranking_covers_the_preferences(self) -> "Truth":
        if self.preferences.relaxed:
            raise ValueError("hidden preferences are never relaxed")
        present = [n for n in PREFERENCE_NAMES if getattr(self.preferences, n) is not None]
        if sorted(self.ranking) != sorted(present):
            raise ValueError(f"ranking {self.ranking} must list each set preference {present} once")
        return self


class Expected(Frozen):
    action: Action
    solution: Solution | None = None
    """The plan for an offer or a counter-offer; its timings are zeroed so labels reproduce."""
    core: tuple[PreferenceName, ...] = ()
    """For a counter-offer, the first conflict the solver found."""
    relaxed: tuple[PreferenceName, ...] = ()
    """For a counter-offer, the preferences softened, least important first."""
    achieved: dict[PreferenceName, int] = Field(default_factory=dict)
    """For each softened preference, where the oracle's plan lands: the peak monthly, the down
    payment, the amount the avoided product finances, or the day the last phase ends."""
    red_flags: tuple[HealthFlag, ...] = ()
    reason_codes: tuple[str, ...] = ()
    """For a decline, the credit reason codes."""


class Task(Frozen):
    case: CaseInput
    truth: Truth
    expected: Expected
    split: Split
    vertical: Vertical
    difficulty: Difficulty
    kind: Kind
    phrasing: Phrasing


def load_tasks(path: Path) -> list[Task]:
    """One task per line, as `medivade tasks generate` writes them."""
    return [Task.model_validate_json(line) for line in path.read_text().splitlines()]
