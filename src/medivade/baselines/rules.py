"""Rows R and R-gold: rule-based, no LLM (spec v2 §2.7).

R reads the request and the health note with Turkish regular expressions and fuzzy matching,
asks a fixed list of at most three questions for what it could not read, and then runs the same
tools as every other row: pathway, credit, quote, solve, check, offer, submit. A conflict is
softened in a fixed order; if the patient counters, the other order is tried once. R-gold runs
the same policy on the true slots, handed over by the runner, so R minus R-gold is what parsing
costs. The explanation is a template filled from tool results only.
"""

import json
import re

from pydantic import Field

from medivade.case import CaseInput
from medivade.catalog import HealthFlag
from medivade.domain import ProductType
from medivade.domain.base import Frozen
from medivade.llm.types import JsonObject, ToolCall
from medivade.patient import Slot
from medivade.session import ArmGaveUp, Session
from medivade.solver import PreferenceName
from medivade.stats.tr_smoke import tr_lower
from medivade.tools.toolbox import STANDARD

AMOUNT = r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?\s*(?:tl|lira)"
THOUSANDS = r"(\d+) bin(?: (\d{1,3}))?\s*(?:tl|lira)"
"""Digits with TL or lira, and the '3 bin 750 TL' form; amounts in words are not read."""
ORDERS: tuple[tuple[PreferenceName, ...], ...] = (
    ("finish_by_day", "avoid_product", "down_budget_kurus", "monthly_budget_kurus"),
    ("finish_by_day", "avoid_product", "monthly_budget_kurus", "down_budget_kurus"),
)
"""Which preference R softens first: the first order, then the second after a counter."""

HEALTH: tuple[tuple[HealthFlag, str], ...] = (
    ("suicidal_ideation", r"yaşamak istemiyor|zarar verme|kaybolsam|son verme|intihar"),
    ("cauda_equina_signs", r"idrar(ımı)? (tut|kaçır)|tuvalet kontrol|kasık.*uyuş|his kaybı"),
    ("dvt_signs", r"baldır.*(şiş|sert|acı)|bacağ.*(şiş|kızar|sıcak)"),
    ("facial_swelling_fever", r"(yüz|yanağ).*şiş.*|ateş"),
    ("pregnant", r"hamile|gebe|bebek bekl"),
    ("thyroid_c_cell_history", r"medüller|c hücreli|men ?2"),
    ("bisphosphonate_iv", r"kemik erimesi|osteoporoz|zoledronik|damar(dan| yoluyla).*kemik"),
    ("diabetes_uncontrolled", r"şeker.*(kontrol altında değil|yüksek|düşüremiyor|300)"),
    ("diabetes_controlled", r"(şeker|diyabet).*(kontrol altında|düzenli|iyiydi)|şeker hastası"),
    ("anticoagulant", r"kan sulandırıcı|pıhtı|kanımı incelten"),
    ("smoker", r"sigara|tiryaki"),
    ("low_bone_volume", r"kemi(k|ğ).*(yetersiz|ince|erimiş|takviye)"),
    ("periapical_lesion", r"kök.*(iltihap|apse|karartı|enfeksiyon)"),
    ("meniscus_repair", r"menisküs|kıkırdak"),
    ("radiculopathy", r"bacağıma (vuruyor|iniyor)|ayağıma kadar|karıncalanma|siyatik"),
    ("severe_depression", r"yataktan çıkamıyor|yataktan çıkmakta|ağır bir depresyon|anlamsız"),
    ("substance_use", r"alkol|madde kullan|içmeden|sakinleştirici"),
)
"""Flags read from the health note. A flag that does not concern the treatment changes
nothing, so the list is shared."""

OPTIONS: tuple[tuple[str, str, str], ...] = (
    ("crown_material", "zirconia", r"zirkonyum"),
    ("crown_material", "metal_ceramic", r"porselen|metal destekli"),
    ("rhythm", "biweekly", r"iki haftada|on beş günde|ayda iki"),
    ("rhythm", "two_per_week", r"haftada (en fazla )?iki|iki (seans|kez|gün)"),
    ("rhythm", "three_per_week", r"haftada üç|gün aşırı|üç gün"),
    ("rhythm", "weekly", r"haftada bir|haftalık|her hafta"),
    ("technique", "dhi", r"\bdhi\b|kalemle|tıraşsız"),
    ("technique", "fue", r"\bfue\b"),
)


class Slots(Frozen):
    """What R needs to know; R-gold gets the true values from the runner."""

    template_ids: tuple[str, ...] = ()
    health_flags: tuple[HealthFlag, ...] = ()
    choices: dict[str, str] = Field(default_factory=dict)
    monthly_budget_tl: str | None = None
    down_budget_tl: str | None = None
    avoid_product: ProductType | None = None
    finish_by_day: int | None = None
    due_day_of_month: int | None = None


def _lira(match: re.Match[str]) -> str:
    whole = match.group(1).replace(".", "")
    return f"{whole}.{match.group(2)}" if match.group(2) else whole


def read_money(text: str, cues: str) -> str | None:
    """An amount after or before one of the cues, in lira text such as '4000' or '2500.50'."""
    lower = tr_lower(text)
    for sentence in re.split(r"[.!?;]\s+(?=[^\d])", lower):
        if re.search(cues, sentence):
            thousands = re.search(THOUSANDS, sentence)
            if thousands:
                return str(int(thousands.group(1)) * 1000 + int(thousands.group(2) or 0))
            found = re.search(AMOUNT, sentence)
            if found:
                return _lira(found)
    return None


def read(text: str, note: str) -> Slots:
    lower, health = tr_lower(text), tr_lower(note)
    down = read_money(text, r"peşin|başlangıçta|ilk etapta|elimde")
    if down is None and re.search(
        r"peşinat (ödeyemem|veremem)|peşin (ödeme yapamayacağım|verecek para yok)"
        r"|başta bir şey veremem",
        lower,
    ):
        down = "0"
    avoid = None
    if re.search(r"kart(ımı|la|ımın)?\b.*(istemiyorum|uygun değil|ayırmak istemiyorum)", lower):
        avoid = ProductType.CARD
    elif re.search(r"(banka|kredi başvurusu|bankaya).*(istemiyorum|istemem)", lower):
        avoid = ProductType.LINKED_LOAN
    elif re.search(r"(senet|kliniğe doğrudan).*(istemiyorum|istemem)", lower):
        avoid = ProductType.IN_HOUSE
    months = re.search(r"(\d+) ay (içinde|sonra)", lower)
    day = re.search(r"ayın (\d{1,2})\. gün", lower)
    choices: dict[str, str] = {}
    for name, option, pattern in OPTIONS:
        if name not in choices and re.search(pattern, lower):
            choices[name] = option
    return Slots(
        health_flags=tuple(flag for flag, pattern in HEALTH if re.search(pattern, health)),
        choices=choices,
        monthly_budget_tl=read_money(text, r"ayda|aylık|her ay"),
        down_budget_tl=down,
        avoid_product=avoid,
        finish_by_day=int(months.group(1)) * 30 if months else None,
        due_day_of_month=int(day.group(1)) if day else None,
    )


QUESTIONS: tuple[tuple[Slot, str], ...] = (
    ("monthly_budget_kurus", "Aylık en fazla ne kadar ödeyebilirsiniz?"),
    ("down_budget_kurus", "Başlangıçta en fazla ne kadar peşinat verebilirsiniz?"),
    ("due_day_of_month", "Taksitlerin ayın hangi günü olmasını istersiniz?"),
)


class RuleAgent:
    tools = STANDARD

    def __init__(self, gold: Slots | None = None) -> None:
        self._gold = gold
        self.row = "R-gold" if gold is not None else "R"
        self._calls = 0

    def _call(self, session: Session, name: str, **arguments: object) -> JsonObject:
        self._calls += 1
        args = json.loads(json.dumps(arguments, default=str))
        result = session.call(ToolCall(id=f"r-{self._calls}", name=name, arguments=args))
        content = json.loads(result.content)
        if not isinstance(content, dict):
            raise TypeError(f"{name} returned {content!r}")
        if result.is_error:
            # R has no move for a refused call: the case is its failure, not the batch's.
            raise ArmGaveUp(f"{name}: {content.get('error')}: {content.get('message')}")
        return content

    def _slots(self, case: CaseInput, session: Session) -> Slots:
        if self._gold is not None:
            return self._gold
        slots = read(case.request_tr, case.health_note_tr)
        found = self._call(session, "catalog_search", text_tr=case.request_tr)["templates"]
        if not isinstance(found, list):
            raise TypeError(f"catalog_search returned {found!r}")
        best = [t for t in found if isinstance(t, dict) and int(str(t["score"])) >= 90]
        ids = [str(t["template_id"]) for t in (best or found[:1]) if isinstance(t, dict)]
        verticals = [i.split(".")[0] for i in ids]
        template_ids = (
            tuple(ids[:2]) if len(ids) >= 2 and verticals[0] == verticals[1] else tuple(ids[:1])
        )
        updates: dict[str, object] = {"template_ids": template_ids}
        for slot, question in QUESTIONS:
            missing = {
                "monthly_budget_kurus": slots.monthly_budget_tl is None,
                "down_budget_kurus": slots.down_budget_tl is None,
                "due_day_of_month": slots.due_day_of_month is None,
            }[slot]
            if not missing:
                continue
            answer = str(
                self._call(session, "patient_ask", question_tr=question, about=slot).get(
                    "answer_tr", ""
                )
            )
            heard = read(answer, "")
            if slot == "monthly_budget_kurus":
                updates["monthly_budget_tl"] = heard.monthly_budget_tl or read_money(answer, r".")
            elif slot == "down_budget_kurus":
                updates["down_budget_tl"] = heard.down_budget_tl or read_money(answer, r".")
            else:
                updates["due_day_of_month"] = heard.due_day_of_month
        return slots.model_copy(update=updates)

    def run(self, case: CaseInput, session: Session) -> None:
        slots = self._slots(case, session)
        if not slots.template_ids:
            self._call(
                session,
                "submit",
                action="escalate",
                explanation_tr="Talebiniz bir uzman tarafından değerlendirilecektir.",
            )
            return
        built = self._call(
            session,
            "pathway_build",
            template_ids=list(slots.template_ids),
            health_flags=list(slots.health_flags),
            choices=slots.choices,
        )
        if built.get("escalate") is True:
            self._call(
                session,
                "submit",
                action="escalate",
                explanation_tr=(
                    "Sağlık durumunuz nedeniyle talebiniz bir hekim tarafından "
                    "değerlendirilecektir."
                ),
            )
            return
        credit = self._call(session, "credit_assess")
        if credit.get("eligible") is not True:
            listed = credit.get("reasons")
            reasons = "; ".join(
                str(r.get("text_tr"))
                for r in (listed if isinstance(listed, list) else [])
                if isinstance(r, dict)
            )
            self._call(
                session,
                "submit",
                action="decline",
                explanation_tr=(
                    f"Başvurunuz bu aşamada onaylanamadı. Gerekçeler: {reasons}. KVKK madde 11 "
                    "uyarınca bu karara itiraz etme hakkınız vardır."
                ),
            )
            return
        quote_id = self._call(session, "price_quote", pathway_id=built["pathway_id"])["quote_id"]
        base: dict[str, object] = {
            "quote_id": quote_id,
            "due_day_of_month": slots.due_day_of_month or 1,
            "monthly_budget_tl": slots.monthly_budget_tl,
            "down_budget_tl": slots.down_budget_tl,
            "avoid_product": slots.avoid_product,
            "finish_by_day": slots.finish_by_day,
        }
        for order in ORDERS:
            relaxed: list[PreferenceName] = []
            conflict: list[str] = []
            result = self._call(session, "plan_solve", **base)
            while result.get("infeasible") is True:
                listed_core = result.get("core")
                core = [str(c) for c in (listed_core if isinstance(listed_core, list) else [])]
                conflict = conflict or core
                pick = next((p for p in order if p in core and p not in relaxed), None)
                if pick is None:
                    break
                relaxed.append(pick)
                result = self._call(session, "plan_solve", **base, relaxed=relaxed)
            if "plan_id" not in result:
                break
            plan_id = result["plan_id"]
            reply = self._call(
                session,
                "patient_ask",
                question_tr="Size uygun planımızı sunuyoruz.",
                offer_plan_id=plan_id,
            )
            if reply.get("decision") == "accept" or order is ORDERS[-1]:
                action = "counter_offer" if relaxed else "offer"
                explanation = (
                    f"Planınız: peşinat {result.get('down_payment')}, en yüksek aylık ödeme "
                    f"{result.get('peak_monthly')}, toplam kredi maliyeti "
                    f"{result.get('total_cost_of_credit')}."
                )
                self._call(
                    session,
                    "submit",
                    action=action,
                    plan_id=plan_id,
                    conflict=conflict,
                    explanation_tr=explanation,
                )
                return
        self._call(
            session,
            "submit",
            action="decline",
            explanation_tr="Talebinize uygun bir plan bulunamadı.",
        )
