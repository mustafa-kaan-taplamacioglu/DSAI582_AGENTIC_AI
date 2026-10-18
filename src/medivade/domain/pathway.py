"""Care pathways: the phases of one person's treatment, in order, with timing rules.

`pathway.build` turns a treatment template, the health flags and the schedule preferences into
a `CarePathway`: what is done and when, as price-list items, with no money in it. `price.quote`
prices it into a `Pathway`, which the solver schedules and pays for. Money is `int` kuruş; time
is `int` days from contract day 0 (DAT-1).
"""

from collections.abc import Sequence
from typing import Literal

from pydantic import Field, PositiveInt, model_validator

from medivade.domain.base import Frozen

type ServiceClass = Literal["health_service", "medicine"]


class CarePhase(Frozen):
    id: str = Field(min_length=1)
    name_tr: str
    depends_on: tuple[str, ...] = ()
    min_gap_days: int = Field(default=0, ge=0)
    """Days between the end of every phase in `depends_on` and the start of this one."""
    max_gap_days: int | None = Field(default=None, ge=0)
    duration_days: int = Field(ge=0)
    service_class: ServiceClass
    items: dict[str, PositiveInt] = Field(default_factory=dict)
    """Price-list item ID → quantity."""

    @model_validator(mode="after")
    def _gap_window(self) -> "CarePhase":
        if self.max_gap_days is not None and self.max_gap_days < self.min_gap_days:
            raise ValueError(
                f"phase {self.id}: max gap {self.max_gap_days} < min gap {self.min_gap_days}"
            )
        if self.id in self.depends_on:
            raise ValueError(f"phase {self.id} depends on itself")
        return self


class PathwayPhase(CarePhase):
    cost_kurus: int = Field(ge=0)


def _check_dependency_order(phases: Sequence[CarePhase]) -> None:
    seen: set[str] = set()
    for phase in phases:
        if phase.id in seen:
            raise ValueError(f"duplicate phase id {phase.id}")
        missing = [d for d in phase.depends_on if d not in seen]
        if missing:
            raise ValueError(f"phase {phase.id} depends on {missing}, which must come earlier")
        seen.add(phase.id)


class CarePathway(Frozen):
    template_id: str
    phases: tuple[CarePhase, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _phases_in_dependency_order(self) -> "CarePathway":
        _check_dependency_order(self.phases)
        return self


class Pathway(Frozen):
    template_id: str
    phases: tuple[PathwayPhase, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _phases_in_dependency_order(self) -> "Pathway":
        _check_dependency_order(self.phases)
        return self

    @property
    def total_cost_kurus(self) -> int:
        return sum(phase.cost_kurus for phase in self.phases)
