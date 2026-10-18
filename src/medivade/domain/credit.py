"""Credit inputs and the credit envelope (spec v2 §2.4, credit.assess).

`FinancialProfile` holds financial facts only. There is no health field and no requested
amount, so credit cannot depend on either (EV-8).
"""

from decimal import Decimal

from pydantic import Field

from medivade.domain.base import Frozen
from medivade.domain.financing import ProductType


class FinancialProfile(Frozen):
    monthly_net_income_kurus: int = Field(gt=0)
    monthly_debt_payments_kurus: int = Field(ge=0)
    """Instalments the person already pays on other debts."""
    bureau_score: int = Field(ge=1, le=1900)
    """Findeks-style bureau score, 1 to 1900."""
    delinquencies_24m: int = Field(ge=0)
    credit_history_months: int = Field(ge=0)
    revolving_utilisation_pct: int = Field(ge=0, le=100)


class ReasonCode(Frozen):
    code: str
    text_tr: str
    shortfall_points: int
    """Points below the attribute's best bin; larger means a stronger reason."""


class CreditEnvelope(Frozen):
    eligible: bool
    points: int
    pd: Decimal
    tier: str | None
    """None when declined."""
    monthly_cap_kurus: int
    limits_kurus: dict[ProductType, int]
    rates_bp: dict[ProductType, int]
    reasons: tuple[ReasonCode, ...]
    """The three largest shortfalls; on a decline, the reasons shown to the patient."""
