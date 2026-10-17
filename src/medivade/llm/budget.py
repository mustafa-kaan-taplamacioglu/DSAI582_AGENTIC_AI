"""Spend ceilings enforced outside the model (GRD-3).

A budget file names the approved ceilings: a total and one per provider. Every paid call is
checked against them before it is sent, using a worst-case cost, and its actual cost is
appended to the budget's ledger afterwards. A provider with no ceiling is refused.
"""

import json
import tomllib
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from pydantic import Field

from medivade.domain.base import Frozen
from medivade.llm.errors import BudgetExceeded


class BudgetConfig(Frozen):
    name: str
    approved_by: str
    approved_on: date
    total_usd: Decimal = Field(ge=0)
    providers: dict[str, Decimal]
    ledger: str
    """Ledger path, relative to the budget file's directory."""


class SpendRecord(Frozen):
    at: datetime
    budget: str
    engine: str
    provider: str
    cost_usd: Decimal


def load_budget(path: Path) -> BudgetConfig:
    with path.open("rb") as handle:
        return BudgetConfig.model_validate(tomllib.load(handle))


class BudgetGuard:
    def __init__(self, config: BudgetConfig, ledger_path: Path) -> None:
        self.config = config
        self.ledger_path = ledger_path

    @classmethod
    def from_file(cls, path: Path) -> "BudgetGuard":
        config = load_budget(path)
        return cls(config, path.parent / config.ledger)

    def records(self) -> list[SpendRecord]:
        if not self.ledger_path.exists():
            return []
        lines = self.ledger_path.read_text().splitlines()
        return [SpendRecord.model_validate_json(line) for line in lines if line]

    def spent_usd(self, provider: str | None = None) -> Decimal:
        return sum(
            (r.cost_usd for r in self.records() if provider is None or r.provider == provider),
            Decimal(0),
        )

    def check(self, provider: str, worst_case_usd: Decimal) -> None:
        """Raise BudgetExceeded if a call costing `worst_case_usd` could pass a ceiling."""
        ceiling = self.config.providers.get(provider)
        if ceiling is None:
            raise BudgetExceeded(f"budget {self.config.name} has no ceiling for {provider}")
        provider_after = self.spent_usd(provider) + worst_case_usd
        total_after = self.spent_usd() + worst_case_usd
        if provider_after > ceiling:
            raise BudgetExceeded(
                f"{provider} would reach ${provider_after} > ${ceiling} ({self.config.name})"
            )
        if total_after > self.config.total_usd:
            raise BudgetExceeded(
                f"total would reach ${total_after} > ${self.config.total_usd} ({self.config.name})"
            )

    def record(self, engine: str, provider: str, cost_usd: Decimal) -> None:
        record = SpendRecord(
            at=datetime.now(UTC),
            budget=self.config.name,
            engine=engine,
            provider=provider,
            cost_usd=cost_usd,
        )
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self.ledger_path.open("a") as handle:
            handle.write(json.dumps(record.model_dump(mode="json")) + "\n")
