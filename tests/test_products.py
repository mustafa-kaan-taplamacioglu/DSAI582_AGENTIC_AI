"""products.eligible: options follow the envelope and the rules file, medicines go on a card,
and a decline gives nothing."""

from decimal import Decimal
from pathlib import Path

from medivade.catalog import build_pathway, load_catalog, quote
from medivade.credit import assess, load_scorecard
from medivade.domain import CarePathway, Pathway, ProductType
from medivade.domain.credit import FinancialProfile
from medivade.products import eligible
from medivade.rules import load_rules

REPO = Path(__file__).resolve().parents[1]
RULES = load_rules(REPO / "data" / "rules" / "financing.toml")
SCORECARD = load_scorecard(REPO / "data" / "credit" / "scorecard.toml")
CATALOG = load_catalog(REPO / "data" / "catalog")
STRONG = FinancialProfile(
    monthly_net_income_kurus=6_000_000,
    monthly_debt_payments_kurus=600_000,
    bureau_score=1750,
    delinquencies_24m=0,
    credit_history_months=60,
    revolving_utilisation_pct=30,
)


def _pathway(template_id: str) -> Pathway:
    care = build_pathway(CATALOG.by_id[template_id], set(), {})
    assert isinstance(care, CarePathway)
    return quote(care, CATALOG.prices).pathway


def test_a_health_service_gets_all_four_products_on_envelope_terms() -> None:
    envelope = assess(True, STRONG, SCORECARD, RULES)
    pathway = _pathway("dental.implant_single")
    options = {o.product: o for o in eligible(envelope, RULES, pathway)}
    assert set(options) == set(ProductType)
    for product, option in options.items():
        assert option.limit_kurus == envelope.limits_kurus[product]
        assert option.monthly_rate_bp == envelope.rates_bp[product]
        assert option.phase_ids == ("consult", "surgery", "prosthetic")
    assert options[ProductType.IN_HOUSE].terms_months == (3, 6, 9, 12)
    assert options[ProductType.CARD].terms_months == (2, 3, 6, 9)
    loan = options[ProductType.LINKED_LOAN]
    assert loan.taxes_on_interest == (Decimal("0.15"), Decimal("0.10"))
    assert loan.term_bands == RULES.linked_loan.term_bands.value
    assert options[ProductType.CARD].taxes_on_interest == ()


def test_a_medicine_is_paid_by_card_only() -> None:
    envelope = assess(True, STRONG, SCORECARD, RULES)
    options = eligible(envelope, RULES, _pathway("medicines.glp1_weight"))
    assert [o.product for o in options] == [ProductType.CARD]
    assert len(options[0].phase_ids) == 6


def test_a_decline_gives_no_options() -> None:
    envelope = assess(False, STRONG, SCORECARD, RULES)
    assert not envelope.eligible
    assert eligible(envelope, RULES, _pathway("dental.implant_single")) == ()


def test_card_terms_stop_at_the_health_cap_and_in_house_at_its_cap() -> None:
    # The general card cap is 12 months, health services and products 9 (BDDK 8198).
    card = RULES.card.model_copy(
        update={"terms_months": RULES.card.terms_months.model_copy(update={"value": (2, 9, 12)})}
    )
    in_house = RULES.in_house.model_copy(
        update={"terms_months": RULES.in_house.terms_months.model_copy(update={"value": (6, 18)})}
    )
    rules = RULES.model_copy(update={"card": card, "in_house": in_house})
    envelope = assess(True, STRONG, SCORECARD, rules)
    options = {o.product: o for o in eligible(envelope, rules, _pathway("dental.implant_single"))}
    assert options[ProductType.CARD].terms_months == (2, 9)
    assert options[ProductType.IN_HOUSE].terms_months == (6,)
