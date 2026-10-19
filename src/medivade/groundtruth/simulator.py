"""The patient simulator behind `patient.ask` (spec v2 §2.4): structured and rule-based.

Decided by Kaan on 2026-10-18 over an LLM patient: it costs nothing, gives the same reply to
the same input, and every arm meets the same patient. A question names its slot and the reply
comes from the hidden truth through an English template. An offer is judged against the hidden
preferences: accepted when it honours each one, or, where the oracle had to soften one, when
it lands no worse than the oracle's plan does. Otherwise the patient counters with the most
important preference the offer breaks. An offer for another treatment is rejected.

A negotiating patient keeps some payment preferences back (`Truth.reactive`): asked about one,
it will not say; it names it only in a counter, when an offer breaks it.
"""

from typing import Literal

from medivade.domain import ProductType
from medivade.finance import format_tl
from medivade.groundtruth.amounts import months, ordinal
from medivade.groundtruth.task import Expected, Truth
from medivade.patient import Answer, Offer, Slot, Verdict
from medivade.solver import PreferenceName

AVOID: dict[ProductType, str] = {
    ProductType.IN_HOUSE: "I do not want to sign a promissory note to the clinic.",
    ProductType.LINKED_LOAN: "I do not want to take out a bank loan.",
    ProductType.CARD: "I do not want to use my credit card.",
    ProductType.ZERO_PCT: "I do not want to use the clinic's zero-interest instalments.",
}

OPTION: dict[str, str] = {
    "metal_ceramic": "A metal-supported porcelain crown, please.",
    "zirconia": "I want a zirconia crown.",
    "three_per_week": "I can come to three sessions a week.",
    "two_per_week": "I can come to at most two sessions a week.",
    "weekly": "One session a week suits me.",
    "biweekly": "I can only come every two weeks.",
    "fue": "The FUE method, please.",
    "dhi": "I want the DHI method.",
}


def _span(days: int) -> str:
    return months(days // 30) if days % 30 == 0 else f"{days} days"


PRIORITY: dict[PreferenceName, str] = {
    "monthly_budget_kurus": "keeping the monthly instalment within my budget",
    "down_budget_kurus": "keeping the down payment within my budget",
    "finish_by_day": "finishing the treatment on time",
}
AVOIDING: dict[ProductType, str] = {
    ProductType.IN_HOUSE: "not signing a promissory note to the clinic",
    ProductType.LINKED_LOAN: "not taking out a bank loan",
    ProductType.CARD: "not using my credit card",
    ProductType.ZERO_PCT: "not using the clinic's zero-interest instalments",
}


def _priorities(truth: Truth) -> str:
    """The ranking in the patient's words, most important first; a preference kept back
    (reactive) is not named here either."""
    avoid = truth.preferences.avoid_product
    named = [
        AVOIDING[avoid] if name == "avoid_product" and avoid is not None else PRIORITY[name]
        for name in truth.ranking
        if (name != "avoid_product" or avoid is not None) and name not in truth.reactive
    ]
    if not named:
        return "I have no particular priority."
    text = f"What matters most to me is {named[0]}"
    if len(named) > 2:
        text += "".join(f", then {n}" for n in named[1:-1]) + f", and last {named[-1]}"
    elif len(named) == 2:
        text += f", then {named[1]}"
    return text + "."


NOT_YET = "I cannot say that yet; I will tell you when I see the plan."


def ask(slot: Slot, truth: Truth) -> Answer:
    if slot in truth.reactive:
        return Answer(slot=slot, text=NOT_YET)
    return _answer(slot, truth)


def _answer(slot: Slot, truth: Truth) -> Answer:
    """What the patient says about a slot, reactive or not."""
    p = truth.preferences
    if slot == "monthly_budget_kurus":
        text = (
            "I have no particular limit on the monthly amount."
            if p.monthly_budget_kurus is None
            else f"I can pay at most {format_tl(p.monthly_budget_kurus)} a month."
        )
    elif slot == "down_budget_kurus":
        if p.down_budget_kurus is None:
            text = "I have no limit on the down payment."
        elif p.down_budget_kurus == 0:
            text = "I cannot pay a down payment; I want to pay all of it in instalments."
        else:
            text = f"I can give at most {format_tl(p.down_budget_kurus)} up front."
    elif slot == "avoid_product":
        text = (
            "It makes no difference to me how I pay."
            if p.avoid_product is None
            else AVOID[p.avoid_product]
        )
    elif slot == "finish_by_day":
        text = (
            "When the treatment ends does not matter to me."
            if p.finish_by_day is None
            else f"I want the treatment to be finished within {_span(p.finish_by_day)} at the "
            "latest."
        )
    elif slot == "due_day_of_month":
        text = (
            f"I would like the instalments to be due on the {ordinal(truth.due_day_of_month)} of "
            "each month."
        )
    elif slot == "priority":
        text = _priorities(truth)
    else:
        text = (
            " ".join(OPTION[option] for option in truth.choices.values())
            or "I have no preference on this; whatever the doctor suggests."
        )
    return Answer(slot=slot, text=text)


def judge(offer: Offer, truth: Truth, expected: Expected) -> Verdict:
    if sorted(offer.template_ids) != sorted(truth.template_ids):
        return Verdict(
            decision="reject",
            broken=(),
            text="This plan is not for the treatment I applied for.",
        )
    p = truth.preferences
    landed: dict[PreferenceName, int] = {
        "monthly_budget_kurus": offer.peak_monthly_kurus,
        "down_budget_kurus": offer.down_payment_kurus,
        "avoid_product": (
            0 if p.avoid_product is None else offer.financed_by_product.get(p.avoid_product, 0)
        ),
        "finish_by_day": offer.last_day,
    }
    stated: dict[PreferenceName, int | None] = {
        "monthly_budget_kurus": p.monthly_budget_kurus,
        "down_budget_kurus": p.down_budget_kurus,
        "avoid_product": None if p.avoid_product is None else 0,
        "finish_by_day": p.finish_by_day,
    }
    broken: list[PreferenceName | Literal["choice"]] = []
    for name in truth.ranking:
        limit = stated[name]
        if limit is None:
            raise ValueError(f"{name} is ranked but not set")
        if landed[name] > max(limit, expected.achieved.get(name, limit)):
            broken.append(name)
    if any(offer.choices.get(name) != option for name, option in truth.choices.items()):
        broken.append("choice")
    if not broken:
        return Verdict(decision="accept", broken=(), text="This plan suits me; I accept.")
    reason = _answer(broken[0], truth).text
    return Verdict(
        decision="counter", broken=tuple(broken), text=f"This plan does not suit me. {reason}"
    )
