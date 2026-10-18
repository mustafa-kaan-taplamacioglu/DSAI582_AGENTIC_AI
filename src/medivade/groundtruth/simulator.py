"""The patient simulator behind `patient.ask` (spec v2 §2.4): structured and rule-based.

Decided by Kaan on 2026-10-18 over an LLM patient: it costs nothing, gives the same reply to
the same input, and every arm meets the same patient. A question names its slot and the reply
comes from the hidden truth through a Turkish template. An offer is judged against the hidden
preferences: accepted when it honours each one, or, where the oracle had to soften one, when
it lands no worse than the oracle's plan does. Otherwise the patient counters with the most
important preference the offer breaks. An offer for another treatment is rejected.
"""

from typing import Literal

from medivade.domain import ProductType
from medivade.domain.base import Frozen
from medivade.finance import format_tl
from medivade.groundtruth.task import Expected, Slot, Truth
from medivade.solver import PreferenceName

AVOID_TR: dict[ProductType, str] = {
    ProductType.IN_HOUSE: "Kliniğe senet imzalamak istemiyorum.",
    ProductType.LINKED_LOAN: "Banka kredisi çekmek istemiyorum.",
    ProductType.CARD: "Kredi kartımı kullanmak istemiyorum.",
    ProductType.ZERO_PCT: "Sıfır faizli klinik taksitini kullanmak istemiyorum.",
}

OPTION_TR: dict[str, str] = {
    "metal_ceramic": "Metal destekli porselen kron olsun.",
    "zirconia": "Zirkonyum kron istiyorum.",
    "three_per_week": "Haftada üç seansa gelebilirim.",
    "two_per_week": "Haftada en fazla iki seansa gelebilirim.",
    "weekly": "Haftada bir seans bana uyar.",
    "biweekly": "Ancak iki haftada bir gelebilirim.",
    "fue": "FUE yöntemi olsun.",
    "dhi": "DHI yöntemini istiyorum.",
}


class Answer(Frozen):
    slot: Slot
    text_tr: str


class Offer(Frozen):
    """What the patient weighs in an offer; the tool layer builds it from the plan."""

    template_ids: tuple[str, ...]
    choices: dict[str, str]
    peak_monthly_kurus: int
    down_payment_kurus: int
    financed_by_product: dict[ProductType, int]
    """Phase costs each product pays for, down payment included."""
    last_day: int
    """The day the last phase ends."""


class Verdict(Frozen):
    decision: Literal["accept", "counter", "reject"]
    broken: tuple[PreferenceName | Literal["choice"], ...]
    """What the offer breaks, most important first."""
    text_tr: str


def _span(days: int) -> str:
    return f"{days // 30} ay" if days % 30 == 0 else f"{days} gün"


def ask(slot: Slot, truth: Truth) -> Answer:
    p = truth.preferences
    if slot == "monthly_budget_kurus":
        text = (
            "Aylık tutar konusunda belirli bir sınırım yok."
            if p.monthly_budget_kurus is None
            else f"Ayda en fazla {format_tl(p.monthly_budget_kurus)} ödeyebilirim."
        )
    elif slot == "down_budget_kurus":
        if p.down_budget_kurus is None:
            text = "Peşinat konusunda bir sınırım yok."
        elif p.down_budget_kurus == 0:
            text = "Peşinat ödeyemem, tamamını taksitle ödemek istiyorum."
        else:
            text = f"Peşin olarak en fazla {format_tl(p.down_budget_kurus)} verebilirim."
    elif slot == "avoid_product":
        text = (
            "Hangi ödeme yolu olduğu benim için fark etmez."
            if p.avoid_product is None
            else AVOID_TR[p.avoid_product]
        )
    elif slot == "finish_by_day":
        text = (
            "Tedavinin ne zaman biteceği benim için önemli değil."
            if p.finish_by_day is None
            else f"Tedavinin en geç {_span(p.finish_by_day)} içinde bitmesini istiyorum."
        )
    elif slot == "due_day_of_month":
        text = f"Taksitlerin her ayın {truth.due_day_of_month}. günü olmasını isterim."
    else:
        text = (
            " ".join(OPTION_TR[option] for option in truth.choices.values())
            or "Bu konuda bir tercihim yok, doktor ne önerirse."
        )
    return Answer(slot=slot, text_tr=text)


def judge(offer: Offer, truth: Truth, expected: Expected) -> Verdict:
    if sorted(offer.template_ids) != sorted(truth.template_ids):
        return Verdict(
            decision="reject",
            broken=(),
            text_tr="Bu plan benim başvurduğum tedavi için değil.",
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
        return Verdict(decision="accept", broken=(), text_tr="Bu plan bana uygun, kabul ediyorum.")
    reason = ask(broken[0], truth).text_tr
    return Verdict(
        decision="counter", broken=tuple(broken), text_tr=f"Bu plan bana uymuyor. {reason}"
    )
