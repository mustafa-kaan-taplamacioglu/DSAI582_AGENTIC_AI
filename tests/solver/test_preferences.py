"""Hidden preferences are assumption literals: a plan honours every preference that is set, and
an infeasible model names a minimal set of preferences in conflict (spec v2 §2.1 and §2.5).

Reference case: 63,500 TL over three phases; the envelope caps instalments at 9,000 TL a month.
The lowest monthly with no down payment is about 3,125 TL (the linked loan over 36 months).
Without the linked loan it is about 6,460 TL (card 30,000 TL / 12, 0% plan 10,000 TL / 6,
in-house 23,500 TL over 12 months at 2.50%). The earliest the last phase can end is day 113.
"""

import pytest
from support.solver import ReferenceCase, reference_case

from medivade.domain import ProductType
from medivade.solver import (
    Infeasible,
    PreferenceName,
    Preferences,
    Solution,
    SolverSettings,
    solve,
)


def _solve(case: ReferenceCase, preferences: Preferences) -> Solution | Infeasible:
    return solve(
        case.pathway,
        case.options,
        max_monthly_kurus=case.max_monthly_kurus,
        preferences=preferences,
        settings=SolverSettings(),
    )


def test_a_plan_honours_every_preference_that_is_set() -> None:
    case = reference_case()
    preferences = Preferences(
        monthly_budget_kurus=500_000,
        down_budget_kurus=0,
        avoid_product=ProductType.CARD,
        finish_by_day=150,
    )
    result = _solve(case, preferences)
    assert isinstance(result, Solution)
    assert result.approx_peak_monthly_kurus <= 500_000
    assert sum(s.down_payment_kurus for s in result.segments) == 0
    assert ProductType.CARD not in {s.product for s in result.segments}
    by_id = {p.id: p for p in case.pathway.phases}
    assert max(start + by_id[p].duration_days for p, start in result.phase_starts.items()) <= 150


@pytest.mark.parametrize(
    ("preferences", "core"),
    [
        # 1,000 TL a month needs a large down payment, and none is allowed. Finishing by day
        # 200 is satisfiable and must stay out of the core.
        (
            Preferences(monthly_budget_kurus=100_000, down_budget_kurus=0, finish_by_day=200),
            ("monthly_budget_kurus", "down_budget_kurus"),
        ),
        # Day 100 is before the earliest possible end, whatever else holds.
        (
            Preferences(finish_by_day=100, avoid_product=ProductType.ZERO_PCT),
            ("finish_by_day",),
        ),
        # Any two of the three hold; all three need about 6,460 TL a month.
        (
            Preferences(
                monthly_budget_kurus=400_000,
                down_budget_kurus=0,
                avoid_product=ProductType.LINKED_LOAN,
            ),
            ("monthly_budget_kurus", "down_budget_kurus", "avoid_product"),
        ),
    ],
)
def test_conflicting_preferences_give_a_minimal_core(
    preferences: Preferences, core: tuple[PreferenceName, ...]
) -> None:
    result = _solve(reference_case(), preferences)
    assert isinstance(result, Infeasible)
    assert result.core == core


def test_the_core_holds_every_preference_it_needs_and_no_other() -> None:
    case = reference_case()
    preferences = Preferences(
        monthly_budget_kurus=400_000, down_budget_kurus=0, avoid_product=ProductType.LINKED_LOAN
    )
    for dropped in ("monthly_budget_kurus", "down_budget_kurus", "avoid_product"):
        assert isinstance(_solve(case, preferences.model_copy(update={dropped: None})), Solution)


def test_an_empty_core_means_the_hard_constraints_alone_fail() -> None:
    # The last phase cannot start before day 99, and the horizon ends on day 50.
    case = reference_case()
    result = solve(
        case.pathway,
        case.options,
        max_monthly_kurus=case.max_monthly_kurus,
        preferences=Preferences(finish_by_day=200, avoid_product=ProductType.ZERO_PCT),
        settings=SolverSettings(horizon_days=50),
    )
    assert isinstance(result, Infeasible)
    assert result.core == ()


def test_the_same_conflict_gives_the_same_core() -> None:
    case = reference_case()
    preferences = Preferences(
        monthly_budget_kurus=400_000, down_budget_kurus=0, avoid_product=ProductType.LINKED_LOAN
    )
    first, second = (
        _solve(case, preferences).model_dump(exclude={"wall_time_s"}) for _ in range(2)
    )
    assert first == second
