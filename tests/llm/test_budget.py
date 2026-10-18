"""GRD-3: spend ceilings live outside the model; at a ceiling the run stops loudly, before the
paid call is sent."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from support.llm import BudgetFactory, FakeTransport, engine, tool_round_trip

from medivade.llm.budget import BudgetGuard
from medivade.llm.client import LLMClient
from medivade.llm.errors import BudgetExceeded
from medivade.llm.types import JsonObject

REPLY: JsonObject = {
    "model": "vendor/model",
    "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "ok"}}],
    "usage": {"prompt_tokens": 1000, "completion_tokens": 100},
}


def test_a_call_that_could_pass_the_ceiling_is_never_sent(
    budget: BudgetFactory,
) -> None:
    expensive = engine(price_in_per_mtok="1000", price_out_per_mtok="1000")
    transport = FakeTransport([REPLY])
    client = LLMClient(expensive, transport, budget(total="0.10", openrouter="0.10"))
    with pytest.raises(BudgetExceeded):
        client.complete(tool_round_trip())
    assert transport.sent == []


def test_actual_cost_is_recorded_and_counts_against_the_next_call(
    budget: BudgetFactory,
) -> None:
    guard = budget(total="1.00", openrouter="1.00")
    client = LLMClient(engine(), FakeTransport([REPLY]), guard)
    response = client.complete(tool_round_trip())
    # 1000 input tokens at $1/MTok + 100 output tokens at $2/MTok.
    assert response.cost_usd == Decimal("0.0012")
    assert guard.spent_usd("openrouter") == Decimal("0.0012")
    with pytest.raises(BudgetExceeded):
        guard.check("openrouter", Decimal("0.9990"))


def test_the_provider_ceiling_binds_below_the_total(budget: BudgetFactory) -> None:
    guard = budget(total="5.00", openrouter="0.10")
    with pytest.raises(BudgetExceeded, match="openrouter would reach"):
        guard.check("openrouter", Decimal("0.11"))
    guard.check("openrouter", Decimal("0.10"))


def test_a_provider_without_a_ceiling_is_refused(budget: BudgetFactory) -> None:
    guard = budget(total="5.00", anthropic="5.00")
    with pytest.raises(BudgetExceeded, match="no ceiling for openrouter"):
        guard.check("openrouter", Decimal(0))


def test_the_total_ceiling_binds_across_providers(budget: BudgetFactory) -> None:
    guard = budget(total="1.00", openrouter="1.00", anthropic="1.00")
    guard.record("haiku", "anthropic", Decimal("0.80"))
    with pytest.raises(BudgetExceeded, match="total"):
        guard.check("openrouter", Decimal("0.30"))


def test_a_higher_reported_cost_wins_over_the_price_table(
    budget: BudgetFactory,
) -> None:
    reply: JsonObject = {
        **REPLY,
        "usage": {"prompt_tokens": 1000, "completion_tokens": 100, "cost": 0.5},
    }
    guard = budget(total="1.00", openrouter="1.00")
    response = LLMClient(engine(), FakeTransport([reply]), guard).complete(tool_round_trip())
    assert response.cost_usd == Decimal("0.5")
    assert guard.spent_usd() == Decimal("0.5")


def test_the_spike_budget_file_caps_the_total_at_five_dollars() -> None:
    path = Path(__file__).resolve().parents[2] / "budget.spike.toml"
    guard = BudgetGuard.from_file(path)
    assert guard.config.total_usd == Decimal("5.00")
    assert guard.config.approved_on == date(2026, 10, 17)
    assert guard.ledger_path == path.parent / "runs" / "spend" / "w1-spike.jsonl"
    assert set(guard.config.providers) == {"anthropic", "openai", "openrouter", "ollama"}


def test_the_dev_budget_allows_anthropic_only_up_to_fifteen_dollars() -> None:
    guard = BudgetGuard.from_file(Path(__file__).resolve().parents[2] / "budget.approved.toml")
    assert guard.config.total_usd == Decimal("15.00")
    assert set(guard.config.providers) == {"anthropic"}
    with pytest.raises(BudgetExceeded, match="no ceiling for openrouter"):
        guard.check("openrouter", Decimal(0))
