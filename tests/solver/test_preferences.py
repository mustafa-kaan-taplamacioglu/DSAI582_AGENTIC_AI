"""Hidden preferences are assumption literals: a plan honours every preference that is set, and
an infeasible model names a minimal set of preferences in conflict (spec v2 §2.1 and §2.5). A
relaxed preference is softened: the plan goes past it by as little as possible, then costs as
little as possible (the counter-offer, decided by Kaan on 2026-10-18).

Reference case: 63,500 TL over three phases; the envelope caps instalments at 9,000 TL a month.
With no down payment the lowest monthly the solver can promise is 3,125.79 TL, or 5,787.30 TL
without the linked loan (both measured by bisection on the budget; they include the solver's
rounding margin). The earliest the last phase can end is day 113.
"""

import pytest
from pydantic import ValidationError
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
        # Any two of the three hold; all three need 5,787.30 TL a month.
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


ASKED = {
    "monthly_budget_kurus": 400_000,
    "down_budget_kurus": 0,
    "avoid_product": ProductType.LINKED_LOAN,
}


def _relaxed(*names: PreferenceName, **changes: int) -> Preferences:
    return Preferences.model_validate(ASKED | changes | {"relaxed": names})


def _down(result: Solution) -> int:
    return sum(s.down_payment_kurus for s in result.segments)


def _products(result: Solution) -> set[ProductType]:
    return {s.product for s in result.segments}


def test_a_relaxed_monthly_budget_is_exceeded_by_as_little_as_possible() -> None:
    case = reference_case()
    result = _solve(case, _relaxed("monthly_budget_kurus"))
    assert isinstance(result, Solution)
    assert result.approx_peak_monthly_kurus == 578_730
    assert _down(result) == 0
    assert ProductType.LINKED_LOAN not in _products(result)
    tighter = ASKED | {"monthly_budget_kurus": result.approx_peak_monthly_kurus - 1}
    assert isinstance(_solve(case, Preferences.model_validate(tighter)), Infeasible)


def test_a_relaxed_down_budget_is_exceeded_by_as_little_as_possible() -> None:
    case = reference_case()
    result = _solve(case, _relaxed("down_budget_kurus"))
    assert isinstance(result, Solution)
    assert result.approx_peak_monthly_kurus <= 400_000
    assert ProductType.LINKED_LOAN not in _products(result)
    tighter = Preferences.model_validate(ASKED | {"down_budget_kurus": _down(result) - 1})
    assert isinstance(_solve(case, tighter), Infeasible)


def test_a_relaxed_avoided_product_finances_as_little_as_possible() -> None:
    # At 5,000 TL a month the prosthetic (25,000 TL) on the linked loan is the least use of it:
    # with only the consult (3,500 TL) there, the rest needs about 5,495 TL a month. The cheapest
    # plan without the preference puts 35,000 TL on it.
    case = reference_case()
    softened = _solve(case, _relaxed("avoid_product", monthly_budget_kurus=500_000))
    dropped = _solve(
        case,
        Preferences.model_validate(
            ASKED | {"monthly_budget_kurus": 500_000, "avoid_product": None}
        ),
    )
    assert isinstance(softened, Solution)
    assert isinstance(dropped, Solution)

    def on_linked(result: Solution) -> int:
        return sum(
            s.principal_kurus + s.down_payment_kurus
            for s in result.segments
            if s.product is ProductType.LINKED_LOAN
        )

    assert softened.approx_peak_monthly_kurus <= 500_000
    assert _down(softened) == 0
    assert on_linked(softened) == 2_500_000
    assert on_linked(dropped) == 3_500_000


def test_a_relaxed_finish_day_is_missed_by_as_few_days_as_possible() -> None:
    case = reference_case()
    result = _solve(case, Preferences(finish_by_day=100, relaxed=("finish_by_day",)))
    assert isinstance(result, Solution)
    by_id = {p.id: p for p in case.pathway.phases}
    assert max(start + by_id[p].duration_days for p, start in result.phase_starts.items()) == 113


def test_the_last_relaxed_preference_is_kept_closest() -> None:
    # The down budget was given up last, so it matters more: no down payment, and the monthly
    # goes to 5,787.30 TL. In the other order the monthly holds at 4,000 TL and the down
    # payment takes the rest.
    case = reference_case()
    down_last = _solve(case, _relaxed("monthly_budget_kurus", "down_budget_kurus"))
    monthly_last = _solve(case, _relaxed("down_budget_kurus", "monthly_budget_kurus"))
    assert isinstance(down_last, Solution)
    assert isinstance(monthly_last, Solution)
    assert (_down(down_last), down_last.approx_peak_monthly_kurus) == (0, 578_730)
    assert _down(monthly_last) > 0
    assert monthly_last.approx_peak_monthly_kurus <= 400_000


def test_relaxed_preferences_stay_out_of_the_core() -> None:
    result = _solve(reference_case(), _relaxed("monthly_budget_kurus", finish_by_day=100))
    assert isinstance(result, Infeasible)
    assert result.core == ("finish_by_day",)


@pytest.mark.parametrize("relaxed", [("finish_by_day",), ("down_budget_kurus",) * 2])
def test_only_a_set_preference_can_be_relaxed_and_only_once(
    relaxed: tuple[PreferenceName, ...],
) -> None:
    with pytest.raises(ValidationError):
        Preferences(down_budget_kurus=0, relaxed=relaxed)
