"""The fixed data every run reads: the financing rules, the credit scorecard and the catalog."""

from pathlib import Path

from medivade.catalog import Catalog, load_catalog
from medivade.credit import Scorecard, load_scorecard
from medivade.domain.base import Frozen
from medivade.rules import FinancingRules, load_rules


class World(Frozen):
    rules: FinancingRules
    scorecard: Scorecard
    catalog: Catalog


def load_world(data: Path) -> World:
    return World(
        rules=load_rules(data / "rules" / "financing.toml"),
        scorecard=load_scorecard(data / "credit" / "scorecard.toml"),
        catalog=load_catalog(data / "catalog"),
    )
