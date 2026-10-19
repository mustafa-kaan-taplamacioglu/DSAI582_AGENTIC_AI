"""Annual cost rate, as in Regulation 29363, Annex 1 (AGT-5).

The annual cost rate is the rate i at which the amount the consumer actually receives equals the
present value of everything the consumer pays. With equal months (Annex 1 allows a year of 12
equal months), that is i = (1 + r)^12 - 1, where r solves

    net_disbursed = sum_k payment_k * (1 + r)^(-month_k).

What counts as a cost (fees, and whether KKDF/BSMV are included) is decided by the caller;
this module only solves the equation.
"""

from collections.abc import Sequence
from decimal import Decimal, localcontext
from itertools import pairwise

_ITERATIONS = 200
_LOWEST_MONTHLY_RATE = Decimal("-0.99")
_HIGHEST_MONTHLY_RATE = Decimal(10)


def _check_flows(net_disbursed: int, payments: Sequence[tuple[int, int]]) -> None:
    if net_disbursed <= 0:
        raise ValueError(f"net amount disbursed must be > 0 kurus, got {net_disbursed}")
    if not payments:
        raise ValueError("at least one payment is required")
    months = [month for month, _ in payments]
    if months[0] < 1 or any(later <= earlier for earlier, later in pairwise(months)):
        raise ValueError(f"payment months must be >= 1 and strictly increasing, got {months}")
    if any(amount < 0 for _, amount in payments):
        raise ValueError("payment amounts must be >= 0 kurus")


def annual_cost_rate(net_disbursed: int, payments: Sequence[tuple[int, int]]) -> Decimal:
    """The annual cost rate as a fraction (0.1375 is 13.75%); `payments` are (month, kurus)
    pairs."""
    _check_flows(net_disbursed, payments)
    with localcontext() as context:
        context.prec = 40
        target = Decimal(net_disbursed)

        def present_value(rate: Decimal) -> Decimal:
            return sum(
                (Decimal(amount) / (1 + rate) ** month for month, amount in payments),
                Decimal(0),
            )

        low, high = _LOWEST_MONTHLY_RATE, _HIGHEST_MONTHLY_RATE
        for _ in range(_ITERATIONS):
            middle = (low + high) / 2
            if present_value(middle) > target:
                low = middle
            else:
                high = middle
        monthly = (low + high) / 2
        return (1 + monthly) ** 12 - 1
