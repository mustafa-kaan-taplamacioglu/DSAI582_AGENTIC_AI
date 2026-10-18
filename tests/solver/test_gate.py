"""AGT-4 gate: the reference implant case with four products solves in under 1 s, with the
deterministic settings, and the plan it returns satisfies every modelled constraint."""

import time
from decimal import Decimal

import pytest
from support.solver import ReferenceCase
from support.solver import reference_case as _case

from medivade.domain import Pathway
from medivade.finance import annuity_payment
from medivade.solver import (
    Infeasible,
    PreferenceName,
    Preferences,
    Solution,
    SolverSettings,
    solve,
)


def _solve(case: ReferenceCase, **overrides: int) -> Solution | Infeasible:
    down = overrides.get("down_budget_kurus", case.down_budget_kurus)
    return solve(
        case.pathway,
        case.options,
        max_monthly_kurus=overrides.get("max_monthly_kurus", case.max_monthly_kurus),
        preferences=Preferences(down_budget_kurus=down),
        settings=SolverSettings(duration_weight_kurus_per_day=100),
    )


def test_reference_case_solves_to_optimality_in_under_one_second() -> None:
    case = _case()
    started = time.perf_counter()
    result = _solve(case)
    elapsed = time.perf_counter() - started
    assert isinstance(result, Solution)
    assert result.status == "optimal"
    assert len(case.options) == 4
    assert elapsed < 1.0, f"model build + solve took {elapsed:.3f} s"


def test_reference_plan_satisfies_every_modelled_constraint() -> None:
    case = _case()
    result = _solve(case)
    assert isinstance(result, Solution)
    paid = [p for s in result.segments for p in s.phase_ids]
    assert sorted(paid) == sorted(p.id for p in case.pathway.phases)
    options = {o.product: o for o in case.options}
    down = sum(s.down_payment_kurus for s in result.segments)
    assert down <= case.down_budget_kurus
    assert sum(s.principal_kurus for s in result.segments) + down == case.pathway.total_cost_kurus
    exact_monthly = 0
    for segment in result.segments:
        option = options[segment.product]
        assert segment.term_months in option.terms_months
        assert segment.principal_kurus <= option.limit_kurus
        band_cap = option.max_principal_for_term(segment.term_months)
        assert band_cap is None or segment.principal_kurus <= band_cap
        exact_monthly += annuity_payment(
            segment.principal_kurus, Decimal(segment.monthly_rate_bp) / 10_000, segment.term_months
        )
    assert exact_monthly <= result.approx_peak_monthly_kurus <= case.max_monthly_kurus
    starts = result.phase_starts
    by_id = {p.id: p for p in case.pathway.phases}
    for phase in case.pathway.phases:
        for dependency in phase.depends_on:
            gap = starts[phase.id] - (starts[dependency] + by_id[dependency].duration_days)
            assert gap >= phase.min_gap_days
            assert phase.max_gap_days is None or gap <= phase.max_gap_days


def test_same_input_gives_the_same_plan() -> None:
    case = _case()
    assert _solve(case).model_dump(exclude={"wall_time_s", "deterministic_time"}) == _solve(
        case
    ).model_dump(exclude={"wall_time_s", "deterministic_time"})


@pytest.mark.parametrize(
    ("overrides", "core"),
    [
        ({"max_monthly_kurus": 10_000}, ("down_budget_kurus",)),
        ({"max_monthly_kurus": 300_000, "down_budget_kurus": 0}, ("down_budget_kurus",)),
    ],
)
def test_an_impossible_monthly_cap_is_reported_infeasible(
    overrides: dict[str, int], core: tuple[PreferenceName, ...]
) -> None:
    result = _solve(_case(), **overrides)
    assert isinstance(result, Infeasible)
    assert result.core == core


def test_a_phase_no_option_may_pay_is_reported_infeasible() -> None:
    case = _case()
    narrowed = tuple(
        o.model_copy(update={"phase_ids": ("consult", "surgery")}) for o in case.options
    )
    result = solve(
        case.pathway,
        narrowed,
        max_monthly_kurus=case.max_monthly_kurus,
        preferences=Preferences(down_budget_kurus=case.down_budget_kurus),
        settings=SolverSettings(),
    )
    assert isinstance(result, Infeasible)
    assert "prosthetic" in result.reason
    assert result.core == ()


def test_amount_bands_forbid_a_long_term_on_a_large_principal() -> None:
    # 200,000 TL needs 36 months to fit an 11,000 TL monthly cap at 3.49%, but the bands
    # allow 36 months only up to 125,000 TL and 24 months up to 250,000 TL.
    case = _case()
    linked = next(o for o in case.options if o.product == "linked_loan")
    one_phase = Pathway(
        template_id="band-check",
        phases=(case.pathway.phases[0].model_copy(update={"cost_kurus": 20_000_000}),),
    )
    wide = linked.model_copy(update={"limit_kurus": 30_000_000, "phase_ids": ("consult",)})
    no_down, settings = Preferences(down_budget_kurus=0), SolverSettings()
    result = solve(
        one_phase, (wide,), max_monthly_kurus=1_100_000, preferences=no_down, settings=settings
    )
    assert isinstance(result, Infeasible)
    no_bands = wide.model_copy(update={"term_bands": ()})
    unbanded = solve(
        one_phase, (no_bands,), max_monthly_kurus=1_100_000, preferences=no_down, settings=settings
    )
    assert isinstance(unbanded, Solution)
    assert unbanded.segments[0].term_months == 36
