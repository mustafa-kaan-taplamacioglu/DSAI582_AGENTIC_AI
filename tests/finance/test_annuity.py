"""AGT-5: annuity instalments and amortisation schedules in whole kurus."""

from decimal import Decimal

import pytest

from medivade.finance import amortisation_schedule, annuity_payment


def test_isbank_instalment_is_888_49() -> None:
    assert annuity_payment(principal=1_000_000, monthly_rate=Decimal("0.01"), months=12) == 88_849


def test_zero_rate_splits_the_principal_evenly() -> None:
    assert annuity_payment(principal=120_000, monthly_rate=Decimal(0), months=12) == 10_000


@pytest.mark.parametrize(
    ("principal", "rate", "months"),
    [(1_000_000, "0.01", 12), (123_457, "0.0359", 9), (100_001, "0", 7), (5, "0.02", 3)],
)
def test_schedule_repays_the_principal_exactly(principal: int, rate: str, months: int) -> None:
    rows = amortisation_schedule(principal=principal, monthly_rate=Decimal(rate), months=months)
    assert [row.month for row in rows] == list(range(1, months + 1))
    assert sum(row.principal for row in rows) == principal
    assert rows[-1].balance_after == 0
    assert all(row.payment == row.interest + row.taxes + row.principal for row in rows)
    level = annuity_payment(principal=principal, monthly_rate=Decimal(rate), months=months)
    assert all(row.payment == level for row in rows[:-1])
    assert abs(rows[-1].payment - level) <= months


@pytest.mark.parametrize(
    ("principal", "rate", "months"),
    [(-1, "0.01", 12), (1_000, "-0.01", 12), (1_000, "0.01", 0)],
)
def test_invalid_terms_are_rejected(principal: int, rate: str, months: int) -> None:
    with pytest.raises(ValueError):
        annuity_payment(principal=principal, monthly_rate=Decimal(rate), months=months)
    with pytest.raises(ValueError):
        amortisation_schedule(principal=principal, monthly_rate=Decimal(rate), months=months)


# Regulation 29363 (Official Gazette 22.05.2015), Annex 1 example: 10,000 TL, 12 months, 1% a
# month, KKDF 15%, BSMV 5% (gross 1.20%), 50 TL fee paid up front. Rows: (instalment, interest,
# KKDF + BSMV, principal, balance after), in kurus, as printed in the payment plan table.
ANNEX1_TABLE = [
    (89_975, 10_000, 1_500 + 500, 77_975, 922_025),
    (89_975, 9_220, 1_383 + 461, 78_911, 843_114),
    (89_975, 8_431, 1_265 + 422, 79_857, 763_257),
    (89_975, 7_633, 1_145 + 382, 80_815, 682_442),
    (89_975, 6_824, 1_024 + 341, 81_786, 600_656),
    (89_975, 6_007, 901 + 300, 82_767, 517_889),
    (89_975, 5_179, 777 + 259, 83_760, 434_129),
    (89_975, 4_341, 651 + 217, 84_766, 349_363),
    (89_975, 3_494, 524 + 175, 85_782, 263_581),
    (89_975, 2_636, 395 + 132, 86_812, 176_769),
    (89_975, 1_768, 265 + 88, 87_854, 88_915),
    (89_981, 889, 133 + 44, 88_915, 0),
]
TAXES = (Decimal("0.15"), Decimal("0.05"))


def test_regulation_ek1_payment_plan_is_reproduced_to_the_kurus() -> None:
    rows = amortisation_schedule(1_000_000, Decimal("0.01"), 12, TAXES)
    got = [(r.payment, r.interest, r.taxes, r.principal, r.balance_after) for r in rows]
    assert got == ANNEX1_TABLE
    assert sum(r.payment for r in rows) == 1_079_706


def test_taxes_on_interest_raise_the_level_instalment() -> None:
    assert annuity_payment(1_000_000, Decimal("0.012"), 12) == 89_975
    assert annuity_payment(1_000_000, Decimal("0.01"), 12, TAXES) == 89_975
    with pytest.raises(ValueError):
        annuity_payment(1_000_000, Decimal("0.01"), 12, (Decimal("-0.15"),))
