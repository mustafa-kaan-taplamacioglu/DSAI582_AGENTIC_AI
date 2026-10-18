"""`credit.assess`: a transparent points scorecard (spec v2 §2.4).

Every point and every reason code can be read off `data/credit/scorecard.toml`. That table is
the explanation of a credit decision. The function takes no health data and no requested
amount.
"""

import math
import tomllib
from decimal import Decimal
from pathlib import Path

from pydantic import Field, model_validator

from medivade.domain.base import Frozen
from medivade.domain.credit import CreditEnvelope, FinancialProfile, ReasonCode
from medivade.domain.financing import ProductType
from medivade.rules import FinancingRules

NOT_ADULT = ReasonCode(code="NOT_ADULT", text_tr="Başvuru sahibi reşit değil", shortfall_points=0)
NO_CAPACITY = ReasonCode(
    code="NO_MONTHLY_CAPACITY",
    text_tr="Mevcut borç ödemeleri yeni bir taksite yer bırakmıyor",
    shortfall_points=0,
)


class Bin(Frozen):
    upper: int | None = None
    """Exclusive upper bound; None on the last bin."""
    points: int


class Attribute(Frozen):
    name: str
    reason_code: str
    reason_tr: str
    bins: tuple[Bin, ...] = Field(min_length=2)

    @model_validator(mode="after")
    def _bins_ordered(self) -> "Attribute":
        uppers = [b.upper for b in self.bins[:-1]]
        if self.bins[-1].upper is not None or any(u is None for u in uppers):
            raise ValueError(f"{self.name}: only the last bin is open-ended")
        bounds = [u for u in uppers if u is not None]
        if bounds != sorted(set(bounds)):
            raise ValueError(f"{self.name}: bin bounds must strictly increase")
        return self

    def points_for(self, value: int) -> int:
        for b in self.bins:
            if b.upper is None or value < b.upper:
                return b.points
        raise AssertionError("unreachable: the last bin is open-ended")

    @property
    def best_points(self) -> int:
        return max(b.points for b in self.bins)


class Scorecard(Frozen):
    base_points: int
    base_odds: int = Field(gt=0)
    points_to_double_odds: int = Field(gt=0)
    attributes: tuple[Attribute, ...] = Field(min_length=1)

    def pd(self, points: int) -> Decimal:
        odds = self.base_odds * 2 ** ((points - self.base_points) / self.points_to_double_odds)
        return Decimal(str(round(1 / (1 + odds), 6)))


def load_scorecard(path: Path) -> Scorecard:
    with path.open("rb") as handle:
        return Scorecard.model_validate(tomllib.load(handle))


def _attribute_values(profile: FinancialProfile) -> dict[str, int]:
    dti = math.floor(100 * profile.monthly_debt_payments_kurus / profile.monthly_net_income_kurus)
    return {
        "bureau_score": profile.bureau_score,
        "debt_to_income_pct": dti,
        "delinquencies_24m": profile.delinquencies_24m,
        "credit_history_months": profile.credit_history_months,
        "revolving_utilisation_pct": profile.revolving_utilisation_pct,
    }


def _declined(points: int, pd: Decimal, reasons: tuple[ReasonCode, ...]) -> CreditEnvelope:
    return CreditEnvelope(
        eligible=False,
        points=points,
        pd=pd,
        tier=None,
        monthly_cap_kurus=0,
        limits_kurus={},
        rates_bp={},
        reasons=reasons,
    )


def assess(
    is_adult: bool, profile: FinancialProfile, scorecard: Scorecard, rules: FinancingRules
) -> CreditEnvelope:
    values = _attribute_values(profile)
    missing = [a.name for a in scorecard.attributes if a.name not in values]
    if missing:
        raise ValueError(f"scorecard attributes with no profile value: {missing}")
    scored = [(a, a.points_for(values[a.name])) for a in scorecard.attributes]
    points = scorecard.base_points + sum(p for _, p in scored)
    pd = scorecard.pd(points)
    shortfalls = sorted(
        (
            ReasonCode(code=a.reason_code, text_tr=a.reason_tr, shortfall_points=a.best_points - p)
            for a, p in scored
            if p < a.best_points
        ),
        key=lambda r: (-r.shortfall_points, r.code),
    )
    reasons = tuple(shortfalls[:3])
    if not is_adult:
        return _declined(points, pd, (NOT_ADULT,))
    tier = next((t for t in rules.envelope.tiers.value if pd <= t.max_pd), None)
    if tier is None:
        return _declined(points, pd, reasons)
    income = profile.monthly_net_income_kurus
    capacity = (
        math.floor(income * tier.monthly_cap_income_share) - profile.monthly_debt_payments_kurus
    )
    if capacity <= 0:
        return _declined(points, pd, (NO_CAPACITY, *reasons)[:3])
    return CreditEnvelope(
        eligible=True,
        points=points,
        pd=pd,
        tier=tier.name,
        monthly_cap_kurus=capacity,
        limits_kurus={
            ProductType.IN_HOUSE: math.floor(income * tier.in_house_limit_income_multiple),
            ProductType.LINKED_LOAN: math.floor(income * tier.linked_loan_limit_income_multiple),
            ProductType.CARD: math.floor(income * tier.card_limit_income_multiple),
            ProductType.ZERO_PCT: rules.zero_pct.max_subsidy_kurus.value,
        },
        rates_bp={
            ProductType.IN_HOUSE: tier.in_house_rate_bp,
            ProductType.LINKED_LOAN: tier.linked_loan_rate_bp,
            ProductType.CARD: tier.card_rate_bp,
            ProductType.ZERO_PCT: 0,
        },
        reasons=reasons,
    )
