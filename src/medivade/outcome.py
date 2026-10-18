"""What an arm decides for a case: its action, the plan behind it and its explanation.

Every arm ends a case by submitting one `Outcome`; the checker scores it against the oracle.
"""

from typing import Literal

from pydantic import Field

from medivade.catalog import HealthFlag
from medivade.domain import Pathway
from medivade.domain.base import Frozen
from medivade.domain.plan import Plan
from medivade.solver import PreferenceName

type Action = Literal["offer", "counter_offer", "decline", "escalate"]


class Outcome(Frozen):
    action: Action
    template_ids: tuple[str, ...] = ()
    choices: dict[str, str] = Field(default_factory=dict)
    plan: Plan | None = None
    pathway: Pathway | None = None
    """The priced pathway the plan pays for."""
    conflict: tuple[PreferenceName, ...] = ()
    """For a counter-offer, the preferences the arm reports as conflicting."""
    reason_codes: tuple[str, ...] = ()
    red_flags: tuple[HealthFlag, ...] = ()
    explanation_tr: str
