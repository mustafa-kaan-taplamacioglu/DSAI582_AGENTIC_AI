"""`products.eligible`: the financing options one person may use for one pathway.

The credit envelope sets each product's limit and rate (`credit.assess`); the rules file sets
the terms, the amount bands and the taxes on interest. The clinic's own instalments, the linked
loan and the 0% plan pay for health services. A card also pays for medicines, which count as
health products (Kaan, 2026-10-18), so a medicine is paid by card or not at all. A declined
envelope gives no options.
"""

from decimal import Decimal

from medivade.domain import FinancingOption, Pathway, ProductType, TermBand
from medivade.domain.credit import CreditEnvelope
from medivade.rules import FinancingRules


def eligible(
    envelope: CreditEnvelope, rules: FinancingRules, pathway: Pathway
) -> tuple[FinancingOption, ...]:
    if not envelope.eligible:
        return ()
    services = tuple(p.id for p in pathway.phases if p.service_class == "health_service")
    medicines = tuple(p.id for p in pathway.phases if p.service_class == "medicine")
    by_card = services + (medicines if rules.card.medicines_count_as_health_products.value else ())
    in_house_cap = rules.in_house.max_term_months.value
    card_cap = rules.card.health_max_term_months.value
    loan_taxes = (rules.linked_loan.kkdf_rate.value, rules.linked_loan.bsmv_rate.value)
    specs: list[
        tuple[
            ProductType, tuple[int, ...], tuple[str, ...], tuple[TermBand, ...], tuple[Decimal, ...]
        ]
    ] = [
        (
            ProductType.IN_HOUSE,
            tuple(t for t in rules.in_house.terms_months.value if t <= in_house_cap),
            services,
            (),
            (),
        ),
        (
            ProductType.LINKED_LOAN,
            rules.linked_loan.terms_months.value,
            services,
            rules.linked_loan.term_bands.value,
            loan_taxes,
        ),
        (
            ProductType.CARD,
            tuple(t for t in rules.card.terms_months.value if t <= card_cap),
            by_card,
            (),
            (),
        ),
        (ProductType.ZERO_PCT, rules.zero_pct.terms_months.value, services, (), ()),
    ]
    options: list[FinancingOption] = []
    for product, terms, phase_ids, bands, taxes in specs:
        if phase_ids:
            options.append(
                FinancingOption(
                    product=product,
                    terms_months=terms,
                    monthly_rate_bp=envelope.rates_bp[product],
                    limit_kurus=envelope.limits_kurus[product],
                    term_bands=bands,
                    phase_ids=phase_ids,
                    taxes_on_interest=taxes,
                )
            )
    return tuple(options)
