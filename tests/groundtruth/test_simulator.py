"""The patient simulator: replies come from the hidden truth, and offers are judged against it."""

import pytest

from medivade.domain import ProductType
from medivade.groundtruth import Expected, Truth
from medivade.groundtruth.simulator import ask, judge
from medivade.patient import Offer, Slot
from medivade.solver import Preferences

TRUTH = Truth(
    template_ids=("dental.root_canal_crown",),
    choices={"crown_material": "zirconia"},
    preferences=Preferences(
        monthly_budget_kurus=400_000,
        down_budget_kurus=0,
        avoid_product=ProductType.CARD,
        finish_by_day=180,
    ),
    ranking=("down_budget_kurus", "monthly_budget_kurus", "avoid_product", "finish_by_day"),
    due_day_of_month=15,
    stated=(),
)
OFFER = Offer(
    template_ids=("dental.root_canal_crown",),
    choices={"crown_material": "zirconia"},
    peak_monthly_kurus=380_000,
    down_payment_kurus=0,
    financed_by_product={ProductType.IN_HOUSE: 3_247_500},
    last_day=60,
)
OFFERED = Expected(action="offer")


@pytest.mark.parametrize(
    ("slot", "text"),
    [
        ("monthly_budget_kurus", "I can pay at most 4,000 TL a month."),
        (
            "down_budget_kurus",
            "I cannot pay a down payment; I want to pay all of it in instalments.",
        ),
        ("avoid_product", "I do not want to use my credit card."),
        ("finish_by_day", "I want the treatment to be finished within 6 months at the latest."),
        ("due_day_of_month", "I would like the instalments to be due on the 15th of each month."),
        ("choice", "I want a zirconia crown."),
        (
            "priority",
            "What matters most to me is keeping the down payment within my budget, then keeping "
            "the monthly instalment within my budget, then not using my credit card, and last "
            "finishing the treatment on time.",
        ),
    ],
)
def test_each_slot_is_answered_from_the_truth(slot: Slot, text: str) -> None:
    assert ask(slot, TRUTH).text == text


def test_unset_preferences_are_answered_as_no_preference() -> None:
    open_truth = TRUTH.model_copy(
        update={
            "preferences": Preferences(down_budget_kurus=250_050),
            "ranking": ("down_budget_kurus",),
            "choices": {},
        }
    )
    assert ask("monthly_budget_kurus", open_truth).text == (
        "I have no particular limit on the monthly amount."
    )
    assert ask("down_budget_kurus", open_truth).text == ("I can give at most 2,500.50 TL up front.")
    assert ask("avoid_product", open_truth).text == ("It makes no difference to me how I pay.")
    no_choice = "I have no preference on this; whatever the doctor suggests."
    assert ask("choice", open_truth).text == no_choice


def test_an_offer_within_every_preference_is_accepted() -> None:
    assert judge(OFFER, TRUTH, OFFERED).decision == "accept"


def test_the_counter_names_the_most_important_broken_preference() -> None:
    offer = OFFER.model_copy(
        update={
            "peak_monthly_kurus": 450_000,
            "financed_by_product": {ProductType.CARD: 3_247_500},
        }
    )
    verdict = judge(offer, TRUTH, OFFERED)
    assert verdict.decision == "counter"
    assert verdict.broken == ("monthly_budget_kurus", "avoid_product")
    assert verdict.text == "This plan does not suit me. I can pay at most 4,000 TL a month."


def test_a_different_material_is_countered() -> None:
    offer = OFFER.model_copy(update={"choices": {"crown_material": "metal_ceramic"}})
    verdict = judge(offer, TRUTH, OFFERED)
    assert (verdict.decision, verdict.broken) == ("counter", ("choice",))
    assert verdict.text.endswith("I want a zirconia crown.")


def test_an_offer_for_another_treatment_is_rejected() -> None:
    offer = OFFER.model_copy(update={"template_ids": ("dental.implant_single",)})
    assert judge(offer, TRUTH, OFFERED).decision == "reject"


def test_a_compromise_no_worse_than_the_oracles_is_accepted() -> None:
    compromise = Expected(
        action="counter_offer",
        core=("monthly_budget_kurus", "down_budget_kurus"),
        relaxed=("monthly_budget_kurus",),
        achieved={"monthly_budget_kurus": 578_730},
    )
    at_oracle = OFFER.model_copy(update={"peak_monthly_kurus": 578_730})
    above = OFFER.model_copy(update={"peak_monthly_kurus": 578_731})
    assert judge(at_oracle, TRUTH, compromise).decision == "accept"
    assert judge(above, TRUTH, compromise).broken == ("monthly_budget_kurus",)
    # Softening the monthly budget does not excuse a late finish.
    late = at_oracle.model_copy(update={"last_day": 181})
    assert judge(late, TRUTH, compromise).broken == ("finish_by_day",)


def test_an_offer_covering_one_treatment_of_a_bundle_is_rejected() -> None:
    bundle = TRUTH.model_copy(
        update={"template_ids": ("dental.root_canal_crown", "dental.implant_single")}
    )
    both = OFFER.model_copy(
        update={"template_ids": ("dental.implant_single", "dental.root_canal_crown")}
    )
    assert judge(OFFER, bundle, OFFERED).decision == "reject"
    assert judge(both, bundle, OFFERED).decision == "accept"
