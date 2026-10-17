"""AGT-5: annuity instalments and amortisation schedules in whole kuruş."""

from decimal import Decimal

import pytest

from medivade.finance import amortisation_schedule, annuity_payment


def test_is_bankasi_instalment_is_888_49() -> None:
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
    assert all(row.payment == row.interest + row.principal for row in rows)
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
