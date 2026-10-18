"""The eight typed tools of spec v2 §2.4, plus `submit`, for one case; and `plan_propose`, which
replaces `plan_solve` in the ablation P - solver.

A `Toolbox` holds one case's state: what the tools built, keyed by IDs such as `pathway-2` or
`plan-5`, so a later call refers to an earlier result and every amount in a plan names the
call that produced it (AS-3). Arguments are validated; a bad call returns a typed error, never a
guess. Amounts the model reads are Turkish lira text ("4.000 TL"), so an explanation can quote
them exactly; budgets go in as lira.

Wire names use `_` because function names may not contain dots.
"""

import json
import time
from collections.abc import Callable
from decimal import Decimal

from pydantic import BaseModel, Field, ValidationError, model_validator
from rapidfuzz import fuzz

from medivade.catalog import Escalation, HealthFlag, Quote, Vertical, build_bundle, quote
from medivade.compliance import check
from medivade.credit import assess
from medivade.domain import CarePathway, Pathway, ProductType
from medivade.domain.base import Frozen
from medivade.domain.credit import CreditEnvelope, FinancialProfile
from medivade.domain.plan import Plan
from medivade.finance import annual_cost_rate, format_tl
from medivade.llm.types import JSON_OBJECT, JsonObject, ToolCall, ToolResult, ToolSpec
from medivade.outcome import Action, Outcome
from medivade.patient import Patient, Slot
from medivade.plans import offer_of, to_plan
from medivade.products import eligible
from medivade.solver import (
    Infeasible,
    PreferenceName,
    Preferences,
    SegmentChoice,
    SolverSettings,
    solve,
)
from medivade.stats.tr_smoke import tr_lower
from medivade.world import World

MAX_QUESTIONS = 3
"""The question budget of spec v2 §2.1."""
SEARCH_LIMIT = 3
SEARCH_FLOOR = 60
"""rapidfuzz partial-ratio score below which a template is not listed."""
MAX_PROPOSED_MONTHS = 120
"""A proposal's longest term: past every product's terms, so rules.check still reports a term
not offered, and short of where the annuity overflows."""


class ToolError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class CaseFile(Frozen):
    """The applicant's form, which `credit.assess` reads: no health field, no amount (EV-8)."""

    is_adult: bool
    profile: FinancialProfile


def _json(value: object) -> JsonObject:
    """Check a tool result is plain JSON (and type it so)."""
    return JSON_OBJECT.validate_python(value)


def _kurus(lira: Decimal | None) -> int | None:
    if lira is None:
        return None
    kurus = lira * 100
    if kurus != kurus.to_integral_value():
        raise ToolError("INVALID_ARGUMENTS", f"{lira} TL has more than two decimals")
    return int(kurus)


# ----------------------------------------------------------------------------- arguments


class SearchArgs(Frozen):
    text_tr: str = Field(min_length=1, description="The patient's words about the treatment.")
    vertical: Vertical | None = None


class AskArgs(Frozen):
    question_tr: str = Field(min_length=1, description="What you say to the patient, in Turkish.")
    about: Slot | None = Field(
        default=None, description="For a question: the one thing you ask about."
    )
    offer_plan_id: str | None = Field(
        default=None, description="For an offer: the plan_id you offer."
    )

    @model_validator(mode="after")
    def _question_or_offer(self) -> "AskArgs":
        if (self.about is None) == (self.offer_plan_id is None):
            raise ValueError("give exactly one of about (a question) or offer_plan_id (an offer)")
        return self


class BuildArgs(Frozen):
    template_ids: tuple[str, ...] = Field(
        min_length=1, max_length=2, description="One template, or two of one vertical."
    )
    health_flags: tuple[HealthFlag, ...] = ()
    choices: dict[str, str] = Field(
        default_factory=dict, description="Choice name to option, e.g. crown_material."
    )


class NoArgs(Frozen):
    pass


class QuoteArgs(Frozen):
    pathway_id: str


class SolveArgs(Frozen):
    quote_id: str
    due_day_of_month: int = Field(ge=1, le=28)
    monthly_budget_tl: Decimal | None = Field(default=None, ge=0)
    down_budget_tl: Decimal | None = Field(default=None, ge=0)
    avoid_product: ProductType | None = None
    finish_by_day: int | None = Field(default=None, ge=0, description="Days from today.")
    relaxed: tuple[PreferenceName, ...] = Field(
        default=(),
        description=(
            "Preferences to soften, least important first: the plan goes past each by as "
            "little as possible."
        ),
    )
    duration_weight_kurus_per_day: int = Field(default=0, ge=0)


class ProposedSegment(Frozen):
    product: ProductType
    phase_ids: tuple[str, ...] = Field(min_length=1, description="The phases this part pays.")
    down_payment_tl: Decimal = Field(default=Decimal(0), ge=0)
    months: int = Field(
        ge=0, le=MAX_PROPOSED_MONTHS, description="0 when the down payment pays in full."
    )


class ProposeArgs(Frozen):
    quote_id: str
    due_day_of_month: int = Field(ge=1, le=28)
    phase_starts_day: dict[str, int] = Field(
        description="Every phase of the pathway with the day it starts, days from today."
    )
    segments: tuple[ProposedSegment, ...] = Field(min_length=1)


class PlanArgs(Frozen):
    plan_id: str


class SubmitArgs(Frozen):
    action: Action
    plan_id: str | None = Field(default=None, description="For an offer or a counter-offer.")
    conflict: tuple[PreferenceName, ...] = Field(
        default=(), description="For a counter-offer: the preferences that could not all hold."
    )
    explanation_tr: str = Field(min_length=1, description="What you tell the patient, in Turkish.")

    @model_validator(mode="after")
    def _plan_for_offers(self) -> "SubmitArgs":
        if (self.action in ("offer", "counter_offer")) != (self.plan_id is not None):
            raise ValueError("an offer or a counter-offer names its plan_id; nothing else does")
        return self


DESCRIPTIONS: dict[str, tuple[str, type[Frozen]]] = {
    "catalog_search": (
        "Find the treatment templates that match the patient's words (catalog.search).",
        SearchArgs,
    ),
    "patient_ask": (
        "Ask the patient one question (at most 3 per case), or offer a plan and get a decision "
        "(patient.ask).",
        AskArgs,
    ),
    "pathway_build": (
        "Build the care pathway from templates, health flags and the material or rhythm choice; "
        "a red flag returns an escalation (pathway.build).",
        BuildArgs,
    ),
    "credit_assess": (
        "Assess the applicant on file: eligibility, limits, rates, monthly cap, reason codes "
        "(credit.assess).",
        NoArgs,
    ),
    "price_quote": ("Price a pathway, each line with its source (price.quote).", QuoteArgs),
    "plan_solve": (
        "Find the cheapest plan that keeps the preferences given, or report the conflicting ones "
        "(plan.solve).",
        SolveArgs,
    ),
    "plan_propose": (
        "Make the plan you choose: when each phase starts and how each group of phases is paid; "
        "the instalments follow from the envelope's rate (no search, no check).",
        ProposeArgs,
    ),
    "finance_ymo": (
        "The annual cost rate of each financed part of a plan (finance.ymo).",
        PlanArgs,
    ),
    "rules_check": ("Check a plan against the financing rules (rules.check).", PlanArgs),
    "submit": ("End the case with your decision and your explanation to the patient.", SubmitArgs),
}
STANDARD = tuple(name for name in DESCRIPTIONS if name != "plan_propose")
"""The tools every row gets; `plan_propose` is P - solver's alone."""


def _plan_result(plan_id: str, plan: Plan, pathway: Pathway) -> JsonObject:
    """What `plan.solve` and `plan.propose` return: the plan in lira, as the patient hears it."""
    interest = sum(i.amount_kurus for s in plan.segments for i in s.instalments) - sum(
        s.principal_kurus for s in plan.segments
    )
    durations = {p.id: p.duration_days for p in pathway.phases}
    return _json(
        {
            "plan_id": plan_id,
            "infeasible": False,
            "phase_starts_day": plan.phase_starts,
            "last_day": max(s + durations[p] for p, s in plan.phase_starts.items()),
            "down_payment": format_tl(sum(s.down_payment_kurus for s in plan.segments)),
            "peak_monthly": format_tl(plan.peak_monthly_kurus),
            "total_cost_of_credit": format_tl(interest),
            "segments": [
                {
                    "product": s.product.value,
                    "phases": list(s.phase_ids),
                    "financed": format_tl(s.principal_kurus),
                    "down_payment": format_tl(s.down_payment_kurus),
                    "months": s.term_months,
                    "monthly_rate_percent": str(Decimal(s.monthly_rate_bp) / 100),
                    "instalment": format_tl(s.instalments[0].amount_kurus)
                    if s.instalments
                    else None,
                    "last_instalment": (
                        format_tl(s.instalments[-1].amount_kurus) if s.instalments else None
                    ),
                    "first_due_day": s.instalments[0].due_day if s.instalments else None,
                }
                for s in plan.segments
            ],
        }
    )


# ----------------------------------------------------------------------------- the toolbox


class _Built(Frozen):
    template_ids: tuple[str, ...]
    choices: dict[str, str]
    result: CarePathway | Escalation


class _Planned(Frozen):
    plan: Plan
    pathway: Pathway
    quote_id: str


class ToolEvent(Frozen):
    call_id: str
    name: str
    arguments: JsonObject
    result: JsonObject
    is_error: bool
    seconds: float


class Toolbox:
    def __init__(
        self,
        world: World,
        case: CaseFile,
        patient: Patient,
        *,
        tools: tuple[str, ...] = STANDARD,
        settings: SolverSettings | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        unknown = [name for name in tools if name not in DESCRIPTIONS]
        if unknown:
            raise ValueError(f"no tools named {unknown}")
        self.tools = tools
        """The tools this case's arm may run; any other name is UNKNOWN_TOOL."""
        self.world = world
        self.case = case
        self.patient = patient
        self.settings = settings or SolverSettings()
        self._clock = clock
        self._count = 0
        self.questions = 0
        self.built: dict[str, _Built] = {}
        self.quotes: dict[str, tuple[Quote, str]] = {}
        self.envelope: CreditEnvelope | None = None
        self.plans: dict[str, _Planned] = {}
        self.events: list[ToolEvent] = []
        self.outcome: Outcome | None = None

    def specs(self, allowed: tuple[str, ...] | None = None) -> tuple[ToolSpec, ...]:
        names = self.tools if allowed is None else allowed
        missing = [name for name in names if name not in self.tools]
        if missing:
            raise ValueError(f"this case's toolbox has no {missing}")
        return tuple(
            ToolSpec(
                name=name,
                description=DESCRIPTIONS[name][0],
                parameters=JSON_OBJECT.validate_python(DESCRIPTIONS[name][1].model_json_schema()),
            )
            for name in names
        )

    def _id(self, prefix: str) -> str:
        self._count += 1
        return f"{prefix}-{self._count}"

    def call(self, call: ToolCall) -> ToolResult:
        started = self._clock()
        try:
            if call.name not in self.tools:
                raise ToolError("UNKNOWN_TOOL", f"no tool named {call.name}")
            try:
                args = DESCRIPTIONS[call.name][1].model_validate(call.arguments)
            except ValidationError as error:
                raise ToolError("INVALID_ARGUMENTS", str(error)) from error
            result = self._run(call.name, args)
            is_error = False
        except ToolError as error:
            result = {"error": error.code, "message": error.message}
            is_error = True
        self.events.append(
            ToolEvent(
                call_id=call.id,
                name=call.name,
                arguments=call.arguments,
                result=result,
                is_error=is_error,
                seconds=self._clock() - started,
            )
        )
        return ToolResult(
            call_id=call.id, content=json.dumps(result, ensure_ascii=False), is_error=is_error
        )

    def _run(self, name: str, args: BaseModel) -> JsonObject:
        if isinstance(args, SearchArgs):
            return self.catalog_search(args)
        if isinstance(args, AskArgs):
            return self.patient_ask(args)
        if isinstance(args, BuildArgs):
            return self.pathway_build(args)
        if isinstance(args, QuoteArgs):
            return self.price_quote(args)
        if isinstance(args, SolveArgs):
            return self.plan_solve(args)
        if isinstance(args, ProposeArgs):
            return self.plan_propose(args)
        if isinstance(args, SubmitArgs):
            return self.submit(args)
        if isinstance(args, PlanArgs):
            return self.finance_ymo(args) if name == "finance_ymo" else self.rules_check(args)
        return self.credit_assess()

    # ------------------------------------------------------------------------- the tools

    def catalog_search(self, args: SearchArgs) -> JsonObject:
        text = tr_lower(args.text_tr)
        scored: list[tuple[int, str]] = []
        for template in self.world.catalog.templates:
            if args.vertical is not None and template.vertical != args.vertical:
                continue
            words = (*template.keywords_tr, template.name_tr)
            score = max(round(fuzz.partial_ratio(tr_lower(w), text)) for w in words)
            if score >= SEARCH_FLOOR:
                scored.append((score, template.id))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        found = []
        for score, template_id in scored[:SEARCH_LIMIT]:
            template = self.world.catalog.by_id[template_id]
            found.append(
                {
                    "template_id": template.id,
                    "name_tr": template.name_tr,
                    "vertical": template.vertical,
                    "score": score,
                    "choices": {
                        name: {"options": list(choice.options), "default": choice.default}
                        for name, choice in template.choices.items()
                    },
                }
            )
        return _json({"templates": found})

    def patient_ask(self, args: AskArgs) -> JsonObject:
        if args.about is not None:
            if self.questions >= MAX_QUESTIONS:
                raise ToolError("QUESTION_BUDGET", f"at most {MAX_QUESTIONS} questions per case")
            self.questions += 1
            answer = self.patient.ask(args.about, args.question_tr)
            return _json({"answer_tr": answer.text_tr})
        planned = self._plan(args.offer_plan_id or "")
        built = self.built[self.quotes[planned.quote_id][1]]
        offer = offer_of(planned.plan, planned.pathway, built.template_ids, built.choices)
        verdict = self.patient.judge(offer)
        return _json({"decision": verdict.decision, "reply_tr": verdict.text_tr})

    def pathway_build(self, args: BuildArgs) -> JsonObject:
        unknown = [t for t in args.template_ids if t not in self.world.catalog.by_id]
        if unknown:
            raise ToolError("UNKNOWN_ID", f"no templates {unknown}")
        templates = [self.world.catalog.by_id[t] for t in args.template_ids]
        if len({t.vertical for t in templates}) > 1:
            raise ToolError("INVALID_ARGUMENTS", "a bundle takes two templates of one vertical")
        try:
            result = build_bundle(templates, set(args.health_flags), args.choices)
        except ValueError as error:
            raise ToolError("INVALID_ARGUMENTS", str(error)) from error
        pathway_id = self._id("pathway")
        self.built[pathway_id] = _Built(
            template_ids=args.template_ids, choices=args.choices, result=result
        )
        if isinstance(result, Escalation):
            return _json(
                {"pathway_id": pathway_id, "escalate": True, "red_flags": list(result.red_flags)}
            )
        return _json(
            {
                "pathway_id": pathway_id,
                "escalate": False,
                "phases": [
                    {
                        "id": p.id,
                        "name_tr": p.name_tr,
                        "after": list(p.depends_on),
                        "gap_days": [p.min_gap_days, p.max_gap_days],
                        "duration_days": p.duration_days,
                    }
                    for p in result.phases
                ],
            }
        )

    def credit_assess(self) -> JsonObject:
        envelope = assess(
            self.case.is_adult, self.case.profile, self.world.scorecard, self.world.rules
        )
        self.envelope = envelope
        reasons = [{"code": r.code, "text_tr": r.text_tr} for r in envelope.reasons]
        if not envelope.eligible:
            return _json({"eligible": False, "reasons": reasons})
        return _json(
            {
                "eligible": True,
                "tier": envelope.tier,
                "monthly_cap": format_tl(envelope.monthly_cap_kurus),
                "limits": {p.value: format_tl(v) for p, v in envelope.limits_kurus.items()},
                "monthly_rates_percent": {
                    p.value: str(Decimal(v) / 100) for p, v in envelope.rates_bp.items()
                },
                "reasons": reasons,
            }
        )

    def price_quote(self, args: QuoteArgs) -> JsonObject:
        built = self.built.get(args.pathway_id)
        if built is None:
            raise ToolError("UNKNOWN_ID", f"no pathway {args.pathway_id}")
        if isinstance(built.result, Escalation):
            raise ToolError("ESCALATED", f"{args.pathway_id} escalated; there is nothing to price")
        priced = quote(built.result, self.world.catalog.prices)
        quote_id = self._id("quote")
        self.quotes[quote_id] = (priced, args.pathway_id)
        return _json(
            {
                "quote_id": quote_id,
                "total": format_tl(priced.pathway.total_cost_kurus),
                "phases": [
                    {"id": p.id, "name_tr": p.name_tr, "cost": format_tl(p.cost_kurus)}
                    for p in priced.pathway.phases
                ],
                "lines": [
                    {
                        "phase_id": line.phase_id,
                        "item": line.name_tr,
                        "quantity": line.quantity,
                        "total": format_tl(line.total_kurus),
                        "source": line.source,
                    }
                    for line in priced.lines
                ],
            }
        )

    def _options(self, quote_id: str) -> tuple[Pathway, CreditEnvelope]:
        """The priced pathway a plan pays for, and the envelope it must keep to."""
        if quote_id not in self.quotes:
            raise ToolError("UNKNOWN_ID", f"no quote {quote_id}")
        if self.envelope is None:
            raise ToolError("NEEDS_CREDIT", "call credit_assess first")
        if not self.envelope.eligible:
            raise ToolError("DECLINED", "the applicant was declined; no plan may be offered")
        return self.quotes[quote_id][0].pathway, self.envelope

    def plan_solve(self, args: SolveArgs) -> JsonObject:
        pathway, envelope = self._options(args.quote_id)
        try:
            preferences = Preferences(
                monthly_budget_kurus=_kurus(args.monthly_budget_tl),
                down_budget_kurus=_kurus(args.down_budget_tl),
                avoid_product=args.avoid_product,
                finish_by_day=args.finish_by_day,
                relaxed=args.relaxed,
            )
        except ValidationError as error:
            raise ToolError("INVALID_ARGUMENTS", str(error)) from error
        options = eligible(envelope, self.world.rules, pathway)
        settings = self.settings.model_copy(
            update={"duration_weight_kurus_per_day": args.duration_weight_kurus_per_day}
        )
        result = solve(
            pathway,
            options,
            max_monthly_kurus=envelope.monthly_cap_kurus,
            preferences=preferences,
            settings=settings,
        )
        if isinstance(result, Infeasible):
            return _json({"infeasible": True, "core": list(result.core), "reason": result.reason})
        plan_id = self._id("plan")
        plan = to_plan(
            result.phase_starts,
            result.segments,
            pathway,
            options,
            due_day_of_month=args.due_day_of_month,
            provenance=plan_id,
        )
        self.plans[plan_id] = _Planned(plan=plan, pathway=pathway, quote_id=args.quote_id)
        return _plan_result(plan_id, plan, pathway)

    def plan_propose(self, args: ProposeArgs) -> JsonObject:
        pathway, envelope = self._options(args.quote_id)
        costs = {p.id: p.cost_kurus for p in pathway.phases}
        if set(args.phase_starts_day) != set(costs):
            raise ToolError(
                "INVALID_ARGUMENTS",
                f"give a start day for every phase, and only for: {sorted(costs)}",
            )
        options = {o.product: o for o in eligible(envelope, self.world.rules, pathway)}
        choices: list[SegmentChoice] = []
        for segment in args.segments:
            unknown = [p for p in segment.phase_ids if p not in costs]
            if unknown:
                raise ToolError("UNKNOWN_ID", f"no phases {unknown} in this pathway")
            option = options.get(segment.product)
            outside = [p for p in segment.phase_ids if option is None or p not in option.phase_ids]
            if option is None or outside:
                raise ToolError(
                    "NOT_OFFERED", f"{segment.product.value} does not pay for {outside} here"
                )
            cost = sum(costs[p] for p in segment.phase_ids)
            down = _kurus(segment.down_payment_tl) or 0
            if down > cost:
                raise ToolError(
                    "INVALID_ARGUMENTS", f"a down payment above the cost of {segment.phase_ids}"
                )
            if down < cost and segment.months == 0:
                raise ToolError(
                    "INVALID_ARGUMENTS",
                    f"0 months means paid up front, but {segment.phase_ids} are not paid in full",
                )
            choices.append(
                SegmentChoice(
                    product=segment.product,
                    phase_ids=segment.phase_ids,
                    term_months=segment.months,
                    monthly_rate_bp=option.monthly_rate_bp,
                    principal_kurus=cost - down,
                    down_payment_kurus=down,
                )
            )
        plan_id = self._id("plan")
        try:
            plan = to_plan(
                args.phase_starts_day,
                tuple(choices),
                pathway,
                tuple(options.values()),
                due_day_of_month=args.due_day_of_month,
                provenance=plan_id,
            )
        except ValidationError as error:
            raise ToolError("INVALID_ARGUMENTS", str(error)) from error
        self.plans[plan_id] = _Planned(plan=plan, pathway=pathway, quote_id=args.quote_id)
        return _plan_result(plan_id, plan, pathway)

    def _plan(self, plan_id: str) -> _Planned:
        planned = self.plans.get(plan_id)
        if planned is None:
            raise ToolError("UNKNOWN_ID", f"no plan {plan_id}")
        return planned

    def finance_ymo(self, args: PlanArgs) -> JsonObject:
        planned = self._plan(args.plan_id)
        rates = []
        for segment in planned.plan.segments:
            if not segment.instalments:
                continue
            first = segment.instalments[0].month
            flows = [(i.month - first + 1, i.amount_kurus) for i in segment.instalments]
            rate = annual_cost_rate(segment.principal_kurus, flows)
            percent = (rate * 100).quantize(Decimal("0.01"))
            rates.append(
                {
                    "product": segment.product.value,
                    "phases": list(segment.phase_ids),
                    "ymo_percent": str(abs(percent) if percent == 0 else percent),
                }
            )
        return _json({"plan_id": args.plan_id, "segments": rates})

    def rules_check(self, args: PlanArgs) -> JsonObject:
        planned = self._plan(args.plan_id)
        if self.envelope is None:
            raise ToolError("NEEDS_CREDIT", "call credit_assess first")
        found = check(planned.plan, planned.pathway, self.envelope, self.world.rules)
        return _json(
            {
                "plan_id": args.plan_id,
                "violations": [{"code": v.code, "rule": v.rule, "detail": v.detail} for v in found],
            }
        )

    def submit(self, args: SubmitArgs) -> JsonObject:
        if self.outcome is not None:
            raise ToolError("ALREADY_SUBMITTED", "the case is already closed")
        planned = self._plan(args.plan_id) if args.plan_id is not None else None
        built = None
        if planned is not None:
            built = self.built[self.quotes[planned.quote_id][1]]
        elif self.built:
            built = list(self.built.values())[-1]
        red = built.result.red_flags if built and isinstance(built.result, Escalation) else ()
        self.outcome = Outcome(
            action=args.action,
            template_ids=built.template_ids if built else (),
            choices=built.choices if built else {},
            plan=planned.plan if planned else None,
            pathway=planned.pathway if planned else None,
            conflict=args.conflict,
            reason_codes=(
                tuple(r.code for r in self.envelope.reasons)
                if self.envelope is not None and not self.envelope.eligible
                else ()
            ),
            red_flags=red,
            explanation_tr=args.explanation_tr,
        )
        return _json({"submitted": args.action})
