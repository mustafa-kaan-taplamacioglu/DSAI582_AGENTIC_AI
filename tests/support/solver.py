"""The reference implant case shared by the solver tests."""

import tomllib
from pathlib import Path

from pydantic import BaseModel

from medivade.domain import FinancingOption, Pathway

REFERENCE = Path(__file__).resolve().parents[1] / "fixtures" / "solver" / "implant_reference.toml"


class ReferenceCase(BaseModel):
    max_monthly_kurus: int
    down_budget_kurus: int
    pathway: Pathway
    options: tuple[FinancingOption, ...]


def reference_case() -> ReferenceCase:
    with REFERENCE.open("rb") as handle:
        return ReferenceCase.model_validate(tomllib.load(handle))
