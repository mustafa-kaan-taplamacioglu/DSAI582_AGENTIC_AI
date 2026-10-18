"""A payment plan: phase dates and financing segments with their instalments.

Every segment names the tool call that produced its numbers (`provenance`, AS-3). Money is
`int` kuruş; `month` counts months from contract day 0, and `due_day` is the day offset.
"""

from collections import defaultdict

from pydantic import Field, model_validator

from medivade.domain.base import Frozen
from medivade.domain.financing import ProductType


class Instalment(Frozen):
    month: int = Field(ge=1)
    due_day: int = Field(ge=0)
    amount_kurus: int = Field(ge=0)


class PlanSegment(Frozen):
    product: ProductType
    phase_ids: tuple[str, ...] = Field(min_length=1)
    principal_kurus: int = Field(ge=0)
    down_payment_kurus: int = Field(ge=0)
    term_months: int = Field(ge=1)
    monthly_rate_bp: int = Field(ge=0)
    instalments: tuple[Instalment, ...]
    provenance: str = Field(min_length=1)

    @model_validator(mode="after")
    def _one_instalment_per_month(self) -> "PlanSegment":
        if len(self.instalments) != self.term_months:
            count = len(self.instalments)
            raise ValueError(
                f"{self.product}: {count} instalments for a {self.term_months}-month term"
            )
        return self


class Plan(Frozen):
    template_id: str
    phase_starts: dict[str, int]
    segments: tuple[PlanSegment, ...] = Field(min_length=1)

    def monthly_totals(self) -> dict[int, int]:
        totals: defaultdict[int, int] = defaultdict(int)
        for segment in self.segments:
            for instalment in segment.instalments:
                totals[instalment.month] += instalment.amount_kurus
        return dict(totals)

    @property
    def peak_monthly_kurus(self) -> int:
        return max(self.monthly_totals().values(), default=0)
