"""`price.quote`: a care pathway → the priced pathway the solver takes, with a source per line.

This is the Planner's tool (spec v2 §2.4). It sees no health flags, only the items of each
phase; every amount in it comes from the price list, which names its source.
"""

from medivade.catalog.model import PriceList, PriceSource
from medivade.domain import CarePathway, Pathway
from medivade.domain.base import Frozen


class PriceLine(Frozen):
    phase_id: str
    item_id: str
    name_tr: str
    quantity: int
    unit_kurus: int
    total_kurus: int
    source: PriceSource


class Quote(Frozen):
    pathway: Pathway
    lines: tuple[PriceLine, ...]


def quote(care: CarePathway, prices: PriceList) -> Quote:
    priced = prices.by_id
    unknown = sorted({i for p in care.phases for i in p.items if i not in priced})
    if unknown:
        raise ValueError(f"{care.template_id}: no price for items {unknown}")
    lines = [
        PriceLine(
            phase_id=phase.id,
            item_id=item,
            name_tr=priced[item].name_tr,
            quantity=quantity,
            unit_kurus=priced[item].price_kurus,
            total_kurus=quantity * priced[item].price_kurus,
            source=priced[item].source,
        )
        for phase in care.phases
        for item, quantity in phase.items.items()
    ]
    phases = [
        phase.model_dump()
        | {"cost_kurus": sum(line.total_kurus for line in lines if line.phase_id == phase.id)}
        for phase in care.phases
    ]
    pathway = Pathway.model_validate({"template_id": care.template_id, "phases": phases})
    return Quote(pathway=pathway, lines=tuple(lines))
