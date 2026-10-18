"""EV-2: on small random cases with no down payment, CP-SAT finds the same optimum as plain
enumeration of every phase-to-option assignment and every term, also under a monthly budget
and an avoided product.

Both sides use the same instalment arithmetic (rounded-up factors and rounding margins, checked
against the amortisation schedule in tests/solver/test_rounding.py), so this checks the search:
the model's constraints and objective, not the arithmetic.
"""

import itertools
import random
from decimal import Decimal

from medivade.domain import FinancingOption, Pathway, PathwayPhase, ProductType, TermBand
from medivade.solver import (
    SCALE,
    Infeasible,
    Preferences,
    Solution,
    SolverSettings,
    annuity_factor_scaled,
    rounding_margin_kurus,
    solve,
)

TAXES = (Decimal("0.15"), Decimal("0.10"))


def _random_case(rng: random.Random) -> tuple[Pathway, tuple[FinancingOption, ...], int]:
    phase_ids = [f"p{i}" for i in range(rng.randint(1, 3))]
    phases = tuple(
        PathwayPhase(
            id=pid,
            name_tr=pid,
            depends_on=(phase_ids[i - 1],) if i else (),
            duration_days=1,
            cost_kurus=rng.randrange(100_000, 6_000_000, 1_000),
            service_class="health_service",
        )
        for i, pid in enumerate(phase_ids)
    )
    options = []
    for product in rng.sample(list(ProductType), rng.randint(1, 3)):
        rate = rng.choice((0, 199, 249, 349))
        options.append(
            FinancingOption(
                product=product,
                terms_months=tuple(sorted(rng.sample((2, 3, 6, 9, 12, 18, 24, 36), 3))),
                monthly_rate_bp=rate,
                limit_kurus=rng.randrange(500_000, 15_000_000, 1_000),
                term_bands=(
                    (
                        TermBand(
                            max_principal_kurus=rng.randrange(1_000_000, 3_000_000, 1_000),
                            max_term_months=36,
                        ),
                        TermBand(max_term_months=12),
                    )
                    if rng.random() < 0.5
                    else ()
                ),
                phase_ids=tuple(p for p in phase_ids if rng.random() < 0.8) or (phase_ids[0],),
                taxes_on_interest=TAXES if rate and rng.random() < 0.5 else (),
            )
        )
    return (
        Pathway(template_id="random", phases=phases),
        tuple(options),
        rng.randrange(50_000, 2_000_000, 1_000),
    )


def _cap(option: FinancingOption, term: int) -> int | None:
    """The largest principal at this term, or None when no band allows the term."""
    try:
        band = option.max_principal_for_term(term)
    except ValueError:
        return None
    return option.limit_kurus if band is None else min(band, option.limit_kurus)


def _cheapest(
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    monthly_cap: int,
    avoid: ProductType | None = None,
) -> int | None:
    """Least interest (scaled like the solver's objective) over every assignment and term."""
    payers = [
        [j for j, o in enumerate(options) if p.id in o.phase_ids and o.product is not avoid]
        for p in pathway.phases
    ]
    best: int | None = None
    for assignment in itertools.product(*payers):
        financed = {j: 0 for j in set(assignment)}
        for phase, j in zip(pathway.phases, assignment, strict=True):
            financed[j] += phase.cost_kurus
        used = sorted(financed)
        for terms in itertools.product(*(options[j].terms_months for j in used)):
            monthly = interest = 0
            for j, term in zip(used, terms, strict=True):
                option, principal = options[j], financed[j]
                cap = _cap(option, term)
                if cap is None or principal > cap:
                    break
                factor = annuity_factor_scaled(
                    option.monthly_rate_bp, term, option.taxes_on_interest
                )
                margin = rounding_margin_kurus(
                    option.monthly_rate_bp, term, option.taxes_on_interest
                )
                monthly += factor * principal + margin * SCALE
                interest += (factor * term - SCALE) * principal
            else:
                if monthly <= monthly_cap * SCALE and (best is None or interest < best):
                    best = interest
    return best


def test_the_solver_matches_enumeration_on_small_cases() -> None:
    rng = random.Random(20261018)
    draws = random.Random(7)
    outcomes = {"feasible": 0, "infeasible": 0}
    for _ in range(200):
        pathway, options, monthly_cap = _random_case(rng)
        budget = draws.choice([None, draws.randrange(50_000, 2_000_000, 1_000)])
        avoid = draws.choice([None, None, *(o.product for o in options)])
        result = solve(
            pathway,
            options,
            max_monthly_kurus=monthly_cap,
            preferences=Preferences(
                down_budget_kurus=0, monthly_budget_kurus=budget, avoid_product=avoid
            ),
            settings=SolverSettings(),
        )
        cap = monthly_cap if budget is None else min(monthly_cap, budget)
        best = _cheapest(pathway, options, cap, avoid)
        if best is None:
            assert isinstance(result, Infeasible)
            outcomes["infeasible"] += 1
        else:
            assert isinstance(result, Solution)
            assert result.status == "optimal"
            assert result.objective == best
            outcomes["feasible"] += 1
    assert min(outcomes.values()) >= 40, outcomes
