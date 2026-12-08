"""RN-4: one budget file and one ledger per model of the study, funding only that model's
provider at the cap `prereg-models.md` records (approved by Kaan 2026-12-08)."""

import re
from decimal import Decimal
from pathlib import Path

import pytest

from medivade.llm.budget import BudgetGuard, load_budget
from medivade.llm.engines import load_engines
from medivade.llm.errors import BudgetExceeded

REPO = Path(__file__).resolve().parents[2]
ENGINES = load_engines(REPO / "engines.toml")
ROW = re.compile(r"^\| `([^`]+)` \| `([^`]+)` \| `([^`]+)` \| \$(\d+) \|$")


def prereg_caps() -> dict[str, tuple[str, str, Decimal]]:
    """Engine -> (budget file, ledger, cap), read from the prereg's budget table."""
    found = {}
    for line in (REPO / "prereg-models.md").read_text().splitlines():
        match = ROW.match(line)
        if match:
            engine, budget, ledger, cap = match.groups()
            found[engine] = (budget, ledger, Decimal(cap))
    return found


CAPS = prereg_caps()


def test_the_prereg_names_a_budget_for_each_of_the_seven_models() -> None:
    assert len(CAPS) == 7 and set(CAPS) <= set(ENGINES)


@pytest.mark.parametrize("engine", sorted(CAPS))
def test_each_budget_funds_only_its_models_provider_at_the_approved_cap(engine: str) -> None:
    budget, ledger, cap = CAPS[engine]
    config = load_budget(REPO / budget)
    provider = ENGINES[engine].provider
    assert config.ledger == ledger and config.total_usd == cap
    assert config.providers == {provider: cap}
    assert (config.approved_by, str(config.approved_on)) == ("Kaan", "2026-12-08")


@pytest.mark.parametrize("engine", sorted(CAPS))
def test_a_call_to_another_provider_is_refused(engine: str, tmp_path: Path) -> None:
    config = load_budget(REPO / CAPS[engine][0])
    guard = BudgetGuard(config, tmp_path / "ledger.jsonl")
    other = "anthropic" if ENGINES[engine].provider != "anthropic" else "openrouter"
    with pytest.raises(BudgetExceeded, match="no ceiling"):
        guard.check(other, Decimal("0"))
    guard.check(ENGINES[engine].provider, Decimal("0"))
