"""Annuity instalments and amortisation schedules (AGT-5).

Money is `int` kuruş. Rates are `Decimal` fractions per month (0.01 is 1% a month). Every
instalment is rounded half up to the kuruş, and the last instalment absorbs the rounding so
that the principal is repaid exactly.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class AmortisationRow:
    month: int
    payment: int
    interest: int
    principal: int
    balance_after: int


def _to_kurus(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _check_terms(principal: int, monthly_rate: Decimal, months: int) -> None:
    if principal < 0:
        raise ValueError(f"principal must be >= 0 kuruş, got {principal}")
    if monthly_rate < 0:
        raise ValueError(f"monthly rate must be >= 0, got {monthly_rate}")
    if months < 1:
        raise ValueError(f"term must be at least 1 month, got {months}")


def annuity_payment(principal: int, monthly_rate: Decimal, months: int) -> int:
    """Level monthly instalment that repays `principal` over `months` at `monthly_rate`."""
    _check_terms(principal, monthly_rate, months)
    if monthly_rate == 0:
        return _to_kurus(Decimal(principal) / months)
    growth = (1 + monthly_rate) ** months
    return _to_kurus(Decimal(principal) * monthly_rate * growth / (growth - 1))


def amortisation_schedule(
    principal: int, monthly_rate: Decimal, months: int
) -> list[AmortisationRow]:
    """Month-by-month split of each instalment into interest and principal."""
    payment = annuity_payment(principal, monthly_rate, months)
    rows: list[AmortisationRow] = []
    balance = principal
    for month in range(1, months + 1):
        interest = _to_kurus(Decimal(balance) * monthly_rate)
        repaid = balance if month == months else min(payment - interest, balance)
        rows.append(
            AmortisationRow(
                month=month,
                payment=interest + repaid,
                interest=interest,
                principal=repaid,
                balance_after=balance - repaid,
            )
        )
        balance -= repaid
    return rows
