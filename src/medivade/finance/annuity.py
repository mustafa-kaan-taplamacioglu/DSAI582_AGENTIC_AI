"""Annuity instalments and amortisation schedules (AGT-5).

Money is `int` kurus. Rates are `Decimal` fractions per month (0.01 is 1% a month). Every
amount is rounded half up to the kurus, and the last instalment absorbs the rounding so that
the principal is repaid exactly.

Taxes on interest (KKDF, BSMV) follow Regulation 29363, Annex 1: the level instalment uses the
gross rate, rate x (1 + sum of tax rates); each month the interest is rounded first, and each
tax is then computed on that rounded interest and rounded on its own.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class AmortisationRow:
    month: int
    payment: int
    interest: int
    taxes: int
    """KKDF, BSMV and any other tax on the month's interest, summed."""
    principal: int
    balance_after: int


def _to_kurus(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _check_terms(
    principal: int, monthly_rate: Decimal, months: int, taxes_on_interest: tuple[Decimal, ...]
) -> None:
    if principal < 0:
        raise ValueError(f"principal must be >= 0 kurus, got {principal}")
    if monthly_rate < 0:
        raise ValueError(f"monthly rate must be >= 0, got {monthly_rate}")
    if months < 1:
        raise ValueError(f"term must be at least 1 month, got {months}")
    if any(tax < 0 for tax in taxes_on_interest):
        raise ValueError(f"tax rates must be >= 0, got {taxes_on_interest}")


def gross_rate(monthly_rate: Decimal, taxes_on_interest: tuple[Decimal, ...] = ()) -> Decimal:
    """The monthly rate the consumer pays once taxes on interest are added."""
    return monthly_rate * (1 + sum(taxes_on_interest, Decimal(0)))


def annuity_payment(
    principal: int,
    monthly_rate: Decimal,
    months: int,
    taxes_on_interest: tuple[Decimal, ...] = (),
) -> int:
    """Level monthly instalment that repays `principal` over `months`."""
    _check_terms(principal, monthly_rate, months, taxes_on_interest)
    rate = gross_rate(monthly_rate, taxes_on_interest)
    if rate == 0:
        return _to_kurus(Decimal(principal) / months)
    growth = (1 + rate) ** months
    return _to_kurus(Decimal(principal) * rate * growth / (growth - 1))


def amortisation_schedule(
    principal: int,
    monthly_rate: Decimal,
    months: int,
    taxes_on_interest: tuple[Decimal, ...] = (),
) -> list[AmortisationRow]:
    """Month-by-month split of each instalment into interest, taxes and principal."""
    payment = annuity_payment(principal, monthly_rate, months, taxes_on_interest)
    rows: list[AmortisationRow] = []
    balance = principal
    for month in range(1, months + 1):
        interest = _to_kurus(Decimal(balance) * monthly_rate)
        taxes = sum(_to_kurus(Decimal(interest) * tax) for tax in taxes_on_interest)
        repaid = balance if month == months else min(payment - interest - taxes, balance)
        rows.append(
            AmortisationRow(
                month=month,
                payment=interest + taxes + repaid,
                interest=interest,
                taxes=taxes,
                principal=repaid,
                balance_after=balance - repaid,
            )
        )
        balance -= repaid
    return rows
