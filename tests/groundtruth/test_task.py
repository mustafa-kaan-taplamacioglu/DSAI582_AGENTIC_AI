"""The hidden truth is consistent: the ranking lists every set preference once, and hidden
preferences are never relaxed."""

import pytest
from pydantic import ValidationError

from medivade.groundtruth import Truth
from medivade.solver import PreferenceName, Preferences

PREFERENCES = Preferences(monthly_budget_kurus=500_000, down_budget_kurus=0)


def _truth(preferences: Preferences, ranking: tuple[PreferenceName, ...]) -> Truth:
    return Truth(
        template_ids=("dental.implant_single",),
        preferences=preferences,
        ranking=ranking,
        due_day_of_month=1,
        stated=(),
    )


def test_a_ranking_of_every_set_preference_is_accepted() -> None:
    _truth(PREFERENCES, ("down_budget_kurus", "monthly_budget_kurus"))


@pytest.mark.parametrize(
    "ranking",
    [
        ("monthly_budget_kurus",),
        ("monthly_budget_kurus", "down_budget_kurus", "finish_by_day"),
        ("monthly_budget_kurus", "monthly_budget_kurus"),
    ],
)
def test_a_ranking_that_misses_adds_or_repeats_a_preference_is_refused(
    ranking: tuple[PreferenceName, ...],
) -> None:
    with pytest.raises(ValidationError):
        _truth(PREFERENCES, ranking)


def test_hidden_preferences_are_never_relaxed() -> None:
    relaxed = Preferences(monthly_budget_kurus=500_000, relaxed=("monthly_budget_kurus",))
    with pytest.raises(ValidationError):
        _truth(relaxed, ("monthly_budget_kurus",))


def test_a_reactive_preference_is_an_unstated_payment_preference() -> None:
    truth = _truth(PREFERENCES, ("down_budget_kurus", "monthly_budget_kurus"))
    fields = truth.model_dump()
    Truth.model_validate(fields | {"reactive": ("down_budget_kurus",)})
    for bad in (
        {"reactive": ("down_budget_kurus",), "stated": ("down_budget_kurus",)},
        {"reactive": ("avoid_product",)},
        {"reactive": ("due_day_of_month",)},
    ):
        with pytest.raises(ValidationError):
            Truth.model_validate(fields | bad)
    assert "reactive" not in truth.model_dump_json()
