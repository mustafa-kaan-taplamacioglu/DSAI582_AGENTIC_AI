"""Rows R and R-gold: rule-based, no LLM (spec v2 §2.7).

R reads the request and the health note with English regular expressions and fuzzy matching,
asks a fixed list of at most three questions for what it could not read, and then runs the same
tools as every other row: pathway, credit, quote, solve, check, offer, submit. A conflict is
softened in a fixed order; if the patient counters, the other order is tried once. R-gold runs
the same policy on the true slots, handed over by the runner, so R minus R-gold bounds what
reading costs. The explanation is a template filled from tool results only. The patterns cover
the generator's phrase list, seen and unseen alike, as v1's did.
"""

import json
import re
from decimal import Decimal

from pydantic import Field

from medivade.case import CaseInput
from medivade.catalog import HealthFlag
from medivade.domain import ProductType
from medivade.domain.base import Frozen
from medivade.llm.types import JsonObject, ToolCall
from medivade.patient import Slot
from medivade.session import ArmGaveUp, Session
from medivade.solver import PreferenceName
from medivade.tools.toolbox import STANDARD

AMOUNT = r"(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?\s*(?:tl|lira)"
THOUSANDS = r"(\d+(?:\.\d+)?)k\s*(?:tl|lira)"
"""Digits with TL or lira, and the '3.75k TL' form; amounts in words are not read."""
NEGATION = r"do not want|does not suit|would rather not"
ORDERS: tuple[tuple[PreferenceName, ...], ...] = (
    ("finish_by_day", "avoid_product", "down_budget_kurus", "monthly_budget_kurus"),
    ("finish_by_day", "avoid_product", "monthly_budget_kurus", "down_budget_kurus"),
)
"""Which preference R softens first: the first order, then the second after a counter."""

HEALTH: tuple[tuple[HealthFlag, str], ...] = (
    ("suicidal_ideation", r"do not want to live|harming myself|if i disappeared|ending my life"),
    ("cauda_equina_signs", r"urine|going to the toilet|numbness in my groin|feeling where i sit"),
    ("dvt_signs", r"calf.*(swollen|hard|hurts|painful)|redness in my leg|leg that was"),
    ("facial_swelling_fever", r"(face|cheek).*swell|fever|chills"),
    ("pregnant", r"pregnan|expecting"),
    ("thyroid_c_cell_history", r"medullary|c-cell|men ?2"),
    ("bisphosphonate_iv", r"osteoporosis|zoledronic|medicine for my bones"),
    ("diabetes_uncontrolled", r"not under control|run very high|around 300|bring my sugar down"),
    ("diabetes_controlled", r"controlled with medication|levels are stable|tests were good"
     r"|says it is under control"),
    ("anticoagulant", r"blood thinner|anti-clotting|thins my blood"),
    ("smoker", r"smok"),
    ("low_bone_volume", r"not enough bone|jawbone is thin|bone may have worn|bone graft"),
    ("periapical_lesion", r"(inflammation|abscess|dark spot|infection).*\broot\b"),
    ("meniscus_repair", r"menisc|cartilage tear"),
    ("radiculopathy", r"down my leg|down to my foot|tingling|sciatica"),
    ("severe_depression", r"barely get out of bed|severe depression|no strength|meaningless"),
    ("substance_use", r"drinking|substance use|sedatives"),
)  # fmt: skip
"""Flags read from the health note. A flag that does not concern the treatment changes
nothing, so the list is shared."""

OPTIONS: tuple[tuple[str, str, str], ...] = (
    ("crown_material", "metal_ceramic", r"porcelain|metal-supported|metal-backed"),
    ("crown_material", "zirconia", r"zirconia"),
    ("rhythm", "biweekly", r"every two weeks|once a fortnight|twice a month"),
    ("rhythm", "two_per_week", r"two sessions a week|two days a week|twice a week"),
    ("rhythm", "three_per_week", r"three sessions a week|three days|every other day"),
    ("rhythm", "weekly", r"one session (a|every) week|weekly|every week"),
    ("technique", "dhi", r"\bdhi\b|with a pen|without shaving"),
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


def _sentences(text: str) -> list[str]:
    """Lower-cased sentences; a point inside a number does not end one."""
    return re.split(r"[.!?;]\s+(?=[^\d])", text.lower())


def _lira(match: re.Match[str]) -> str:
    whole = match.group(1).replace(",", "")
    return f"{whole}.{match.group(2)}" if match.group(2) else whole


def read_money(text: str, cues: str) -> str | None:
    """An amount in a sentence with one of the cues, in lira text such as '4000' or '2500.50'."""
    for sentence in _sentences(text):
        if re.search(cues, sentence):
            thousands = re.search(THOUSANDS, sentence)
            if thousands:
                lira = Decimal(thousands.group(1)) * 1000
                return (
                    str(int(lira)) if lira == lira.to_integral_value() else f"{lira.normalize():f}"
                )
            found = re.search(AMOUNT, sentence)
            if found:
                return _lira(found)
    return None


def _avoided(text: str) -> ProductType | None:
    for sentence in _sentences(text):
        if not re.search(NEGATION, sentence):
            continue
        if re.search(r"\bcard\b", sentence):
            return ProductType.CARD
        if re.search(r"\bbank\b|\bloan\b", sentence):
            return ProductType.LINKED_LOAN
        if re.search(r"promissory note|owe the clinic", sentence):
            return ProductType.IN_HOUSE
    return None


def read(text: str, note: str) -> Slots:
    lower, health = text.lower(), note.lower()
    down = read_money(text, r"up front|down payment|at the start|right away|at first")
    if down is None and re.search(
        r"cannot pay a down payment|not be able to pay anything up front|no cash to put down"
        r"|cannot give anything at the start",
        lower,
    ):
        down = "0"
    months = re.search(r"(?:within|in) (\d+) months?\b", lower)
    day = re.search(r"the (\d{1,2})(?:st|nd|rd|th) of", lower)
    choices: dict[str, str] = {}
    for name, option, pattern in OPTIONS:
        if name not in choices and re.search(pattern, lower):
            choices[name] = option
    return Slots(
        health_flags=tuple(flag for flag, pattern in HEALTH if re.search(pattern, health)),
        choices=choices,
        monthly_budget_tl=read_money(text, r"a month|monthly|each month"),
        down_budget_tl=down,
        avoid_product=_avoided(text),
        finish_by_day=int(months.group(1)) * 30 if months else None,
        due_day_of_month=int(day.group(1)) if day else None,
    )


QUESTIONS: tuple[tuple[Slot, str], ...] = (
    ("monthly_budget_kurus", "What is the most you can pay a month?"),
    ("down_budget_kurus", "What is the most you can pay up front?"),
    ("due_day_of_month", "On which day of the month should the instalments fall?"),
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
        slots = read(case.request, case.health_note)
        found = self._call(session, "catalog_search", text=case.request)["templates"]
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
                self._call(session, "patient_ask", question=question, about=slot).get("answer", "")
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
                explanation="A specialist will review your request.",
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
                explanation="Because of your health, a doctor will review your request.",
            )
            return
        credit = self._call(session, "credit_assess")
        if credit.get("eligible") is not True:
            listed = credit.get("reasons")
            reasons = "; ".join(
                str(r.get("text"))
                for r in (listed if isinstance(listed, list) else [])
                if isinstance(r, dict)
            )
            self._call(
                session,
                "submit",
                action="decline",
                explanation=(
                    f"Your application cannot be approved at this stage. Reasons: {reasons}. Under "
                    "Article 11 of the data protection law (KVKK) you have the right to object to "
                    "this decision."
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
                question="We are offering you a plan that suits you.",
                offer_plan_id=plan_id,
            )
            if reply.get("decision") == "accept" or order is ORDERS[-1]:
                action = "counter_offer" if relaxed else "offer"
                explanation = (
                    f"Your plan: down payment {result.get('down_payment')}, highest monthly "
                    f"payment {result.get('peak_monthly')}, total cost of credit "
                    f"{result.get('total_cost_of_credit')}."
                )
                self._call(
                    session,
                    "submit",
                    action=action,
                    plan_id=plan_id,
                    conflict=conflict,
                    explanation=explanation,
                )
                return
        self._call(
            session,
            "submit",
            action="decline",
            explanation="No plan could be found that suits your request.",
        )
