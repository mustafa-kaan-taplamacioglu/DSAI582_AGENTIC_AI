"""Row NoTools: one LLM and no tools (spec v2 §2.7).

The model gets the request, the health note, the whole catalog (templates, effects and prices),
the financing rules' values and the applicant's credit envelope in its prompt. It works the case
out step by step and computes every amount, date and instalment itself, then reports its
decision once. It cannot ask the patient anything, so where the request is silent it chooses.

The envelope comes from `credit.assess`, which is code in every row; the model sees its result,
nothing else from a tool. Its report becomes the Outcome as it stands: the harness only turns
lira into kuruş and months into due-day offsets, and rebuilds the pathway object from the
templates, choices and health flags the model named, so the checker compares like with like.
The model never sees anything back except a schema error in its own report.
"""

from decimal import Decimal

from pydantic import Field, ValidationError, model_validator

from medivade.agents.system import run_agent
from medivade.case import CaseInput
from medivade.catalog import Escalation, HealthFlag, build_bundle, quote
from medivade.domain import Pathway, ProductType
from medivade.domain.base import Frozen
from medivade.domain.plan import Instalment, Plan, PlanSegment
from medivade.llm.types import ToolCall
from medivade.outcome import Action, Outcome
from medivade.plans import due_day
from medivade.session import Session
from medivade.solver import PreferenceName
from medivade.tables import catalog_table, rules_table
from medivade.world import World

MAX_OUTPUT_TOKENS = 4_096
PROVENANCE = "notools"
"""No tool call produced the plan's numbers: the model did."""

SYSTEM = """\
You are the payment-planning assistant of a Turkish health clinic, and you have no tools: no
search, no calculator, no solver, no rule checker, and no way to ask the patient. Below are the
clinic's catalog, the financing rules and, in the user message, the patient's request, health
note and credit envelope. Work the case out yourself, step by step in your reply, then call
submit_case once with your decision.

1. Find the treatment template(s) the request asks for. Two treatments of one vertical are a
   bundle: each phase id becomes "<the template id after its dot>.<phase id>" (for example
   "implant_single.consult"), and the two pathways run side by side.
2. Read the health note. A red flag of the template means escalate, naming the red flags. A
   modifier's effects change the pathway, and so does the chosen option of each choice (its
   default when the patient names none): add_items adds the items to the phase; add_days
   lengthens the phase; extend_gap adds its days to the phase's min and max gap; add_phase
   inserts the new phase before `before`, which then comes after the new phase with a gap from
   min_gap_after to max_gap_after.
3. If the envelope is not eligible, decline.
4. Otherwise make the plan. A phase costs the sum of its items' prices (kuruş) times their
   quantities. Day 0 is today. A phase ends duration_days after it starts and starts between
   min_gap_days and max_gap_days after each phase it depends on has ended. Split the phases
   into parts, each paid by one product: a down payment, then instalments over the months, at
   the envelope's monthly rate for that product. Only a card pays for medicines.
5. Instalments fall on the patient's due day each month. Month 0 is this month; a card or a
   loan starts in month 1; the clinic's own instalments (in_house) start in the first month
   whose due day is on or after the day their first phase starts, and never before month 1.
   The instalment is the annuity P*g*(1+g)^n/((1+g)^n-1), rounded half up to the kuruş, where
   g is the monthly rate, times (1 + KKDF + BSMV) for a linked loan; at 0% it is P/n rounded.
   Each month the interest is the balance times the rate, rounded; on a linked loan KKDF and
   BSMV are each charged on that rounded interest and rounded; the last instalment pays what
   is left of the balance, with its interest and taxes.
6. Keep every rule and the envelope: each product's limit and terms, the term bands, and the
   monthly cap on all instalments due in one month. Meet the patient's wishes: a monthly
   budget, a down payment budget, a product to avoid, a finish date (days from today, 30 days
   a month), the due day. Among plans that do, take the one with the least total interest.
7. If no plan meets every wish, give up the one that matters least as little as you can,
   submit a counter_offer, and name the wishes that conflict.
8. The explanation is plain Turkish: the decision; for a plan, its total, down payment, each
   part's product, months and instalment, and the due day; for a decline, the reasons and that
   the patient may object under KVKK Art. 11; for an escalation, that a physician will review
   the case. No advertising words.

Catalog (JSON; prices in kuruş):
"""


class OwnSegment(Frozen):
    product: ProductType
    phase_ids: tuple[str, ...] = Field(min_length=1)
    principal_tl: Decimal = Field(ge=0, description="What this part finances.")
    down_payment_tl: Decimal = Field(default=Decimal(0), ge=0)
    months: int = Field(ge=0, description="0 when the down payment pays the part in full.")
    monthly_rate_percent: Decimal = Field(ge=0)
    first_month: int = Field(default=1, ge=1, description="The month of the first instalment.")
    instalments_tl: tuple[Decimal, ...] = Field(
        default=(), description="Every instalment of this part, in order."
    )


class CaseReport(Frozen):
    action: Action
    template_ids: tuple[str, ...] = Field(default=(), max_length=2)
    choices: dict[str, str] = Field(default_factory=dict)
    health_flags: tuple[HealthFlag, ...] = ()
    red_flags: tuple[HealthFlag, ...] = Field(default=(), description="For an escalation.")
    due_day_of_month: int = Field(default=1, ge=1, le=28)
    phase_starts_day: dict[str, int] = Field(
        default_factory=dict, description="For a plan: every phase's start, days from today."
    )
    segments: tuple[OwnSegment, ...] = Field(default=(), description="For a plan: its parts.")
    conflict: tuple[PreferenceName, ...] = Field(
        default=(), description="For a counter-offer: the wishes that could not all hold."
    )
    explanation_tr: str = Field(min_length=1)

    @model_validator(mode="after")
    def _plan_for_offers(self) -> "CaseReport":
        if (self.action in ("offer", "counter_offer")) != bool(self.segments):
            raise ValueError(
                "an offer or a counter-offer carries its plan's segments; nothing else"
            )
        if self.segments:
            self.plan()
        return self

    def plan(self) -> Plan:
        segments: list[PlanSegment] = []
        try:
            for s in self.segments:
                months = range(s.first_month, s.first_month + len(s.instalments_tl))
                segments.append(
                    PlanSegment(
                        product=s.product,
                        phase_ids=s.phase_ids,
                        principal_kurus=_kurus(s.principal_tl),
                        down_payment_kurus=_kurus(s.down_payment_tl),
                        term_months=s.months,
                        monthly_rate_bp=_basis_points(s.monthly_rate_percent),
                        instalments=tuple(
                            Instalment(
                                month=month,
                                due_day=due_day(month, self.due_day_of_month),
                                amount_kurus=_kurus(amount),
                            )
                            for month, amount in zip(months, s.instalments_tl, strict=True)
                        ),
                        provenance=PROVENANCE,
                    )
                )
            return Plan(
                template_id="+".join(self.template_ids),
                phase_starts=self.phase_starts_day,
                segments=tuple(segments),
            )
        except ValidationError as error:
            raise ValueError(f"the plan is not well formed: {error}") from error


def _kurus(lira: Decimal) -> int:
    kurus = lira * 100
    if kurus != kurus.to_integral_value():
        raise ValueError(f"{lira} TL has more than two decimals")
    return int(kurus)


def _basis_points(percent: Decimal) -> int:
    points = percent * 100
    if points != points.to_integral_value():
        raise ValueError(f"a monthly rate of {percent}% is not a whole basis point")
    return int(points)


def _pathway(report: CaseReport, world: World) -> Pathway | None:
    """The pathway object the model's templates, choices and flags give, for the checker."""
    templates = [world.catalog.by_id.get(t) for t in report.template_ids]
    known = [t for t in templates if t is not None]
    if not known or len(known) != len(templates):
        return None
    try:
        care = build_bundle(known, set(report.health_flags), report.choices)
    except ValueError:
        return None
    return None if isinstance(care, Escalation) else quote(care, world.catalog.prices).pathway


def render_case(case: CaseInput, envelope: str) -> str:
    note = case.health_note_tr or "(none)"
    return (
        f"Patient request (Turkish): {case.request_tr}\nHealth note (Turkish): {note}\n"
        f"Credit envelope: {envelope}"
    )


class NoTools:
    row = "NoTools"
    tools: tuple[str, ...] = ("credit_assess",)
    """The harness runs credit.assess for the envelope; the model reaches no tool."""

    def run(self, case: CaseInput, session: Session) -> None:
        world = session.toolbox.world
        envelope = session.call(ToolCall(id="notools-credit", name="credit_assess", arguments={}))
        report = run_agent(
            session,
            system=(
                f"{SYSTEM}{catalog_table(world)}\n\nFinancing rules (values):\n{rules_table(world)}"
            ),
            user=render_case(case, envelope.content),
            tools=(),
            report=("submit_case", "Submit your decision for this case.", CaseReport),
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
        offers = report.action in ("offer", "counter_offer")
        declined = session.toolbox.envelope
        session.toolbox.outcome = Outcome(
            action=report.action,
            template_ids=report.template_ids,
            choices=report.choices,
            plan=report.plan() if offers else None,
            pathway=_pathway(report, world) if offers else None,
            conflict=report.conflict,
            reason_codes=(
                tuple(r.code for r in declined.reasons)
                if declined is not None and not declined.eligible
                else ()
            ),
            red_flags=report.red_flags if report.action == "escalate" else (),
            explanation_tr=report.explanation_tr,
        )
