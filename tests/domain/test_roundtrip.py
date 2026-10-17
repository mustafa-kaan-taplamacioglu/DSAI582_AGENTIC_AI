"""DAT-1: domain records round-trip through JSON unchanged and reject malformed input."""

import pytest

from medivade.domain import FinancingOption, Pathway, PathwayPhase, ProductType, TermBand


def _phase(id: str, **fields: int | str | tuple[str, ...] | None) -> PathwayPhase:
    base: dict[str, int | str | tuple[str, ...] | None] = {
        "id": id,
        "name_tr": id,
        "duration_days": 1,
        "cost_kurus": 100,
        "service_class": "health_service",
    }
    base.update(fields)
    return PathwayPhase.model_validate(base)


def test_pathway_round_trips_through_json() -> None:
    pathway = Pathway(
        template_id="t",
        phases=(_phase("a"), _phase("b", depends_on=("a",), min_gap_days=7, max_gap_days=30)),
    )
    assert Pathway.model_validate_json(pathway.model_dump_json()) == pathway
    assert pathway.total_cost_kurus == 200


def test_financing_option_round_trips_through_json() -> None:
    option = FinancingOption(
        product=ProductType.LINKED_LOAN,
        terms_months=(12, 24, 36),
        monthly_rate_bp=349,
        limit_kurus=10_000_000,
        term_bands=(
            TermBand(max_principal_kurus=12_500_000, max_term_months=36),
            TermBand(max_term_months=12),
        ),
        phase_ids=("a",),
    )
    assert FinancingOption.model_validate_json(option.model_dump_json()) == option


def test_amount_bands_give_the_largest_principal_per_term() -> None:
    option = FinancingOption(
        product=ProductType.LINKED_LOAN,
        terms_months=(12, 24, 36, 48),
        monthly_rate_bp=349,
        limit_kurus=50_000_000,
        term_bands=(
            TermBand(max_principal_kurus=12_500_000, max_term_months=36),
            TermBand(max_principal_kurus=25_000_000, max_term_months=24),
            TermBand(max_term_months=12),
        ),
        phase_ids=("a",),
    )
    assert option.max_principal_for_term(12) is None
    assert option.max_principal_for_term(24) == 25_000_000
    assert option.max_principal_for_term(36) == 12_500_000
    with pytest.raises(ValueError):
        option.max_principal_for_term(48)


@pytest.mark.parametrize(
    "phases",
    [
        (_phase("b", depends_on=("a",)), _phase("a")),
        (_phase("a"), _phase("a")),
    ],
)
def test_phases_out_of_dependency_order_or_duplicated_are_rejected(
    phases: tuple[PathwayPhase, ...],
) -> None:
    with pytest.raises(ValueError):
        Pathway(template_id="t", phases=phases)


@pytest.mark.parametrize(
    "fields",
    [
        {"min_gap_days": 10, "max_gap_days": 5},
        {"cost_kurus": -1},
        {"depends_on": ("a",)},
        {"extra_field": 1},
    ],
)
def test_malformed_phases_are_rejected(fields: dict[str, int | tuple[str, ...]]) -> None:
    with pytest.raises(ValueError):
        _phase("a", **fields)


@pytest.mark.parametrize("terms", [(), (12, 6), (6, 6), (0, 6)])
def test_terms_must_be_distinct_ascending_and_positive(terms: tuple[int, ...]) -> None:
    with pytest.raises(ValueError):
        FinancingOption(
            product=ProductType.CARD,
            terms_months=terms,
            monthly_rate_bp=0,
            limit_kurus=1,
            phase_ids=("a",),
        )
