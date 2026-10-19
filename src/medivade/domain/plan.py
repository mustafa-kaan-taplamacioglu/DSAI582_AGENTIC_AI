"""A payment plan: phase dates and financing segments with their instalments.

Every segment names the tool call that produced its numbers (`provenance`, AS-3). Money is
`int` kurus; `month` is the calendar month counted from contract day 0, and `due_day` is the day
offset. A segment's instalments fall in consecutive months, from whichever month it starts in;
a segment with a term of 0 is paid in full up front and has no instalments.
"""

from collections import defaultdict
from itertools import pairwise

from pydantic import Field, model_validator

from medivade.domain.base import Frozen
from medivade.domain.financing import ProductType

DAYS_PER_MONTH = 30
"""Months are 30 days; day 0 is the 1st of month 0, so day d of month m is 30m + d - 1."""


class Instalment(Frozen):
    month: int = Field(ge=1)
    due_day: int = Field(ge=0)
    amount_kurus: int = Field(ge=0)


class PlanSegment(Frozen):
    product: ProductType
    phase_ids: tuple[str, ...] = Field(min_length=1)
    principal_kurus: int = Field(ge=0)
    down_payment_kurus: int = Field(ge=0)
    term_months: int = Field(ge=0)
    monthly_rate_bp: int = Field(ge=0)
    instalments: tuple[Instalment, ...]
    provenance: str = Field(min_length=1)

    @model_validator(mode="after")
    def _one_instalment_per_month(self) -> "PlanSegment":
        if self.term_months == 0:
            if self.principal_kurus or self.instalments:
                raise ValueError(f"{self.product}: a term of 0 means paid up front, no instalments")
            return self
        if self.principal_kurus == 0:
            raise ValueError(f"{self.product}: no principal means paid up front, with a term of 0")
        months = [i.month for i in self.instalments]
        start = months[0] if months else 1
        if months != list(range(start, start + self.term_months)):
            raise ValueError(
                f"{self.product}: {self.term_months} instalments must fall in consecutive months, "
                f"got {months}"
            )
        days = [i.due_day for i in self.instalments]
        if any(later <= earlier for earlier, later in pairwise(days)):
            raise ValueError(f"{self.product}: due days must strictly increase, got {days}")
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
