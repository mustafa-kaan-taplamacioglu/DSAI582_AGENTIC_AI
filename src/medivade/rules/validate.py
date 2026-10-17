"""Load and check the financing rules file (DAT-3, SA-4).

Schema checks come from the Pydantic model: every value must carry a complete citation.
On top of that:
- parameters that come from law must cite law (`LEGAL_PARAMETERS`);
- the term sets must respect the legal caps;
- tiers must be ordered by PD.
Strict mode, used at `freeze-v1`, also demands that every legal citation was checked against
its primary text.
"""

import tomllib
from pathlib import Path

from pydantic import BaseModel

from medivade.rules.model import Citation, FinancingRules

LEGAL_PARAMETERS = frozenset(
    {
        "in_house.withdrawal_days",
        "in_house.withdrawal_lost_when_service_starts",
        "in_house.written_contract_required",
        "in_house.acceleration_min_consecutive_missed",
        "in_house.acceleration_min_share_of_price",
        "in_house.acceleration_single_missed_min_share",
        "in_house.acceleration_notice_days",
        "in_house.notes_registered_one_per_instalment",
        "linked_loan.term_bands",
        "linked_loan.kkdf_rate",
        "linked_loan.bsmv_rate",
        "card.general_max_term_months",
        "card.health_max_term_months",
        "zero_pct.may_be_advertised",
        "ymo.months_per_year",
        "ymo.min_decimals",
        "ymo.fees_and_taxes_included",
        "advertising.forbidden_words_tr",
    }
)


def load_rules(path: Path) -> FinancingRules:
    with path.open("rb") as handle:
        return FinancingRules.model_validate(tomllib.load(handle))


def citations(model: BaseModel, prefix: str = "") -> dict[str, Citation]:
    """Every cited parameter, by dotted path."""
    found: dict[str, Citation] = {}
    for name in type(model).model_fields:
        value: object = getattr(model, name)
        path = f"{prefix}{name}"
        if isinstance(value, BaseModel):
            cite: object = getattr(value, "cite", None)
            if isinstance(cite, Citation):
                found[path] = cite
            else:
                found.update(citations(value, f"{path}."))
    return found


def problems(rules: FinancingRules, *, strict: bool) -> list[str]:
    found = citations(rules)
    issues = [
        f"{p}: comes from law but has a design citation"
        for p in sorted(LEGAL_PARAMETERS)
        if found[p].kind != "legal"
    ]
    if strict:
        issues.extend(
            f"{p}: legal citation not checked against the primary text"
            for p, cite in sorted(found.items())
            if cite.kind == "legal" and not cite.primary_checked
        )
    in_house = rules.in_house
    if max(in_house.terms_months.value) > in_house.max_term_months.value:
        issues.append("in_house.terms_months: a term exceeds in_house.max_term_months")
    card = rules.card
    if max(card.terms_months.value) > card.health_max_term_months.value:
        issues.append("card.terms_months: a term exceeds card.health_max_term_months")
    if card.health_max_term_months.value > card.general_max_term_months.value:
        issues.append("card.health_max_term_months exceeds card.general_max_term_months")
    longest_band = max(b.max_term_months for b in rules.linked_loan.term_bands.value)
    if max(rules.linked_loan.terms_months.value) > longest_band:
        issues.append("linked_loan.terms_months: a term exceeds every amount band")
    pds = [tier.max_pd for tier in rules.envelope.tiers.value]
    if pds != sorted(pds) or len(set(pds)) != len(pds):
        issues.append("envelope.tiers: max_pd must strictly increase")
    for path, terms in (
        ("in_house", in_house.terms_months.value),
        ("linked_loan", rules.linked_loan.terms_months.value),
        ("card", card.terms_months.value),
        ("zero_pct", rules.zero_pct.terms_months.value),
    ):
        if list(terms) != sorted(set(terms)) or terms[0] < 1:
            issues.append(f"{path}.terms_months: terms must be distinct, ascending and >= 1")
    return issues
