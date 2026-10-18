"""The patient simulator behind `patient.ask` (spec v2 §2.4): structured and rule-based.

Decided by Kaan on 2026-10-18 over an LLM patient: it costs nothing, gives the same reply to
the same input, and every arm meets the same patient. A question names its slot and the reply
comes from the hidden truth through a Turkish template. An offer is judged against the hidden
preferences: accepted when it honours each one, or, where the oracle had to soften one, when
it lands no worse than the oracle's plan does. Otherwise the patient counters with the most
important preference the offer breaks. An offer for another treatment is rejected.

A negotiating patient keeps some payment preferences back (`Truth.reactive`): asked about one,
it will not say; it names it only in a counter, when an offer breaks it.
"""

from typing import Literal

from medivade.domain import ProductType
from medivade.finance import format_tl
from medivade.groundtruth.task import Expected, Truth
from medivade.patient import Answer, Offer, Slot, Verdict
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


def _span(days: int) -> str:
    return f"{days // 30} ay" if days % 30 == 0 else f"{days} gün"


PRIORITY_TR: dict[PreferenceName, str] = {
    "monthly_budget_kurus": "aylık taksidin bütçemi aşmaması",
    "down_budget_kurus": "peşinatın bütçemi aşmaması",
    "finish_by_day": "tedavinin zamanında bitmesi",
}
AVOIDING_TR: dict[ProductType, str] = {
    ProductType.IN_HOUSE: "kliniğe senet imzalamamak",
    ProductType.LINKED_LOAN: "banka kredisi çekmemek",
    ProductType.CARD: "kredi kartımı kullanmamak",
    ProductType.ZERO_PCT: "sıfır faizli klinik taksitini kullanmamak",
}


def _priorities(truth: Truth) -> str:
    """The ranking in the patient's words, most important first; a preference kept back
    (reactive) is not named here either."""
    avoid = truth.preferences.avoid_product
    named = [
        AVOIDING_TR[avoid] if name == "avoid_product" and avoid is not None else PRIORITY_TR[name]
        for name in truth.ranking
        if (name != "avoid_product" or avoid is not None) and name not in truth.reactive
    ]
    if not named:
        return "Özel bir önceliğim yok."
    text = f"Benim için en önemlisi {named[0]}"
    if len(named) > 2:
        text += "".join(f", sonra {n}" for n in named[1:-1]) + f", en son {named[-1]}"
    elif len(named) == 2:
        text += f", sonra {named[1]}"
    return text + "."


NOT_YET_TR = "Bunu şimdiden söyleyemem; planı görünce söylerim."


def ask(slot: Slot, truth: Truth) -> Answer:
    if slot in truth.reactive:
        return Answer(slot=slot, text_tr=NOT_YET_TR)
    return _answer(slot, truth)


def _answer(slot: Slot, truth: Truth) -> Answer:
    """What the patient says about a slot, reactive or not."""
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
    elif slot == "priority":
        text = _priorities(truth)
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
    reason = _answer(broken[0], truth).text_tr
    return Verdict(
        decision="counter", broken=tuple(broken), text_tr=f"Bu plan bana uymuyor. {reason}"
    )
