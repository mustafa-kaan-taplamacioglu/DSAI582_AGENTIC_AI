"""`finance.apr`: the annual cost rate (YMO) of a level-instalment schedule (spec §2.5).

On the wire the tool is named `finance_apr`: OpenAI-compatible function names allow only
letters, digits, `_` and `-`.
"""

from decimal import Decimal

from pydantic import Field

from medivade.domain.base import Frozen
from medivade.finance import annual_cost_rate

WIRE_NAME = "finance_apr"
DESCRIPTION = (
    "Annual cost rate (YMO, Regulation 29363 Ek-1) of a loan repaid in equal monthly "
    "instalments. Amounts are integer kuruş (100 kuruş = 1 TL)."
)


class AprInput(Frozen):
    net_disbursed_kurus: int = Field(gt=0, description="Amount the consumer receives, after fees.")
    instalment_kurus: int = Field(gt=0, description="Monthly instalment.")
    months: int = Field(ge=1, le=120, description="Number of monthly instalments.")


class AprOutput(Frozen):
    ymo_percent: Decimal = Field(description="Annual cost rate in percent, 2 decimals.")


def finance_apr(request: AprInput) -> AprOutput:
    rate = annual_cost_rate(
        request.net_disbursed_kurus,
        [(month, request.instalment_kurus) for month in range(1, request.months + 1)],
    )
    return AprOutput(ymo_percent=(rate * 100).quantize(Decimal("0.01")))
