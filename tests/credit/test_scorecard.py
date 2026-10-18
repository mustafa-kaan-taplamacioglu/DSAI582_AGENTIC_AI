"""credit.assess: the points scorecard is transparent, decides tiers from the rules file, gives
reason codes, and has no health input (AS-2, AS-3, EV-8)."""

import inspect
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from medivade.credit import assess, load_scorecard
from medivade.credit.scorecard import Attribute
from medivade.domain.credit import FinancialProfile
from medivade.domain.financing import ProductType
from medivade.rules import load_rules

REPO = Path(__file__).resolve().parents[2]
SCORECARD = load_scorecard(REPO / "data" / "credit" / "scorecard.toml")
RULES = load_rules(REPO / "data" / "rules" / "financing.toml")


def profile(**changes: int) -> FinancialProfile:
    fields = {
        "monthly_net_income_kurus": 6_000_000,
        "monthly_debt_payments_kurus": 600_000,
        "bureau_score": 1750,
        "delinquencies_24m": 0,
        "credit_history_months": 60,
        "revolving_utilisation_pct": 30,
    }
    fields.update(changes)
    return FinancialProfile.model_validate(fields)


def test_pd_follows_the_scorecard_scaling() -> None:
    assert SCORECARD.pd(600) == Decimal("0.019608")
    assert SCORECARD.pd(620) == Decimal("0.009901")


def test_a_strong_profile_gets_tier_a_and_its_limits() -> None:
    envelope = assess(True, profile(), SCORECARD, RULES)
    assert envelope.eligible and envelope.tier == "A"
    assert envelope.points == 600 + 35 + 15 + 10 + 15 + 5
    assert envelope.reasons == ()
    # 35% of 60,000 TL income minus 6,000 TL existing instalments.
    assert envelope.monthly_cap_kurus == 2_100_000 - 600_000
    assert envelope.limits_kurus[ProductType.LINKED_LOAN] == 60_000_000
    assert envelope.limits_kurus[ProductType.ZERO_PCT] == 1_000_000
    assert envelope.rates_bp[ProductType.LINKED_LOAN] == 249


def test_a_weak_profile_is_declined_with_its_three_largest_reasons() -> None:
    envelope = assess(
        True,
        profile(bureau_score=1050, delinquencies_24m=2, monthly_debt_payments_kurus=2_700_000),
        SCORECARD,
        RULES,
    )
    assert not envelope.eligible and envelope.tier is None
    # Shortfalls from the best bin: bureau 35 - (-40) = 75, delinquency 10 - (-50) = 60,
    # debt-to-income (45%) 15 - (-20) = 35.
    assert [(r.code, r.shortfall_points) for r in envelope.reasons] == [
        ("BUREAU_SCORE_LOW", 75),
        ("RECENT_DELINQUENCY", 60),
        ("DEBT_TO_INCOME_HIGH", 35),
    ]
    assert all(r.text_tr for r in envelope.reasons)


def test_a_minor_is_declined_whatever_the_profile() -> None:
    envelope = assess(False, profile(), SCORECARD, RULES)
    assert not envelope.eligible
    assert [r.code for r in envelope.reasons] == ["NOT_ADULT"]


def test_no_room_for_a_new_instalment_is_a_decline() -> None:
    envelope = assess(True, profile(monthly_debt_payments_kurus=2_100_000), SCORECARD, RULES)
    assert not envelope.eligible
    assert envelope.reasons[0].code == "NO_MONTHLY_CAPACITY"


@pytest.mark.parametrize(
    ("field", "better", "worse"),
    [
        ("bureau_score", 1600, 1200),
        ("delinquencies_24m", 0, 1),
        ("credit_history_months", 50, 10),
        ("revolving_utilisation_pct", 50, 95),
        ("monthly_debt_payments_kurus", 600_000, 2_400_000),
    ],
)
def test_a_worse_value_never_scores_more_points(field: str, better: int, worse: int) -> None:
    good = assess(True, profile(**{field: better}), SCORECARD, RULES)
    bad = assess(True, profile(**{field: worse}), SCORECARD, RULES)
    assert bad.points < good.points


def test_credit_takes_no_health_input_and_no_amount() -> None:
    assert list(inspect.signature(assess).parameters) == [
        "is_adult",
        "profile",
        "scorecard",
        "rules",
    ]
    with pytest.raises(ValidationError):
        FinancialProfile.model_validate({**profile().model_dump(), "health_flags": ["smoker"]})
    with pytest.raises(ValidationError):
        FinancialProfile.model_validate({**profile().model_dump(), "requested_amount_kurus": 1})


def test_scorecard_bins_out_of_order_are_rejected() -> None:
    with pytest.raises(ValidationError, match="strictly increase"):
        Attribute.model_validate(
            {
                "name": "x",
                "reason_code": "X",
                "reason_tr": "x",
                "bins": [{"upper": 50, "points": 0}, {"upper": 10, "points": 1}, {"points": 2}],
            }
        )
