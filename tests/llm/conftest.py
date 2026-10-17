"""Fixtures for the LLM-layer tests."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from support.llm import BudgetFactory

from medivade.llm.budget import BudgetConfig, BudgetGuard


@pytest.fixture
def budget(tmp_path: Path) -> BudgetFactory:
    def make(total: str = "5.00", **providers: str) -> BudgetGuard:
        config = BudgetConfig(
            name="test",
            approved_by="Kaan",
            approved_on=date(2026, 10, 18),
            total_usd=Decimal(total),
            providers={k: Decimal(v) for k, v in (providers or {"openrouter": total}).items()},
            ledger="spend.jsonl",
        )
        return BudgetGuard(config, tmp_path / "spend.jsonl")

    return make
