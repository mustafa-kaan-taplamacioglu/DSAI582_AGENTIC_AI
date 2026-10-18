"""Row P and its ablation P - plan: the multi-agent planner of spec v2 §2.2-2.5.

Six agents share the working memory, each with its own tools and its own view:
- Intake (LLM) reads the request and asks the patient what is missing;
- Clinical (LLM) reads the health note, the only agent that does, and builds the pathway;
- Credit (code) assesses the applicant's form;
- Planner (LLM) prices the pathway and solves the plan, choosing what to soften;
- Compliance (code) checks each plan against the rules;
- Explainer (LLM) writes the Turkish explanation, checked number by number against the tools.

A dispatcher runs the task graph, Clinical and Credit in parallel. The feedback loop is in
code: a plan with violations goes back to the Planner, a compliant plan is offered to the
patient, and a counter goes back to the Planner too, each round logged. It stops when the
patient accepts a compliant plan, after four rounds, at the call cap, or when the same
violations come back twice. What memory holds comes from the tools' own state, not from what
an agent says it did.

Two ablations of spec v2 §2.7 run the same system with one part taken out:
- P - feedback (`feedback=False`): a single pass, one plan round and one check whatever the
  graph repeats. The Planner gets one answer from plan_solve, core included, and no violation,
  core or rejection starts a revision;
- P - solver (`solver=False`): the Planner chooses the plan itself and makes it with
  plan_propose, seeing the phases and the financing rules; rules_check verifies it, and the
  feedback loop runs as in P.
"""

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from pydantic import BaseModel, Field, JsonValue, ValidationError

from medivade.agents.graph import FIXED, Condition, Step, TaskGraph
from medivade.agents.memory import FieldName, Memory, Revision
from medivade.case import CaseInput
from medivade.catalog import Escalation
from medivade.domain import ProductType
from medivade.domain.base import Frozen
from medivade.faithfulness import unsupported
from medivade.llm.types import (
    JSON_OBJECT,
    JsonObject,
    LLMRequest,
    Message,
    ToolCall,
    ToolResult,
    ToolSpec,
)
from medivade.patient import Slot
from medivade.session import ArmGaveUp, Session
from medivade.solver import PreferenceName
from medivade.tables import rules_table
from medivade.tools.toolbox import STANDARD, SolveArgs
from medivade.trace import GraphStep

MAX_ROUNDS = 4
MAX_AGENT_TURNS = 8
MAX_OUTPUT_TOKENS = 1_536
NUDGE = "Use your tools; finish by calling your report tool."
PLAN_TOOLS = ("plan_solve", "plan_propose")


class AgentGaveUp(ArmGaveUp):
    """An agent used its turns without a valid report, or reported something it never built."""


class IntakeReport(Frozen):
    template_ids: tuple[str, ...] = Field(min_length=1, max_length=2)
    choices: dict[str, str] = Field(default_factory=dict)
    monthly_budget_tl: Decimal | None = None
    down_budget_tl: Decimal | None = None
    avoid_product: ProductType | None = None
    finish_by_day: int | None = Field(default=None, ge=0)
    due_day_of_month: int | None = Field(default=None, ge=1, le=28)
    missing: tuple[Slot, ...] = Field(
        default=(), description="What a plan needs that the patient has not said."
    )


class ClinicalReport(Frozen):
    pathway_id: str


class PlanReport(Frozen):
    plan_id: str | None = Field(default=None, description="None when no plan could be found.")
    relaxed: tuple[PreferenceName, ...] = ()
    conflict: tuple[PreferenceName, ...] = Field(
        default=(), description="The core plan_solve reported, if any."
    )


class ExplainReport(Frozen):
    explanation_tr: str = Field(min_length=1)


def _spec(name: str, description: str, model: type[BaseModel]) -> ToolSpec:
    return ToolSpec(
        name=name,
        description=description,
        parameters=JSON_OBJECT.validate_python(model.model_json_schema()),
    )


def run_agent[Report: BaseModel](
    session: Session,
    *,
    system: str,
    user: str,
    tools: tuple[str, ...],
    report: tuple[str, str, type[Report]],
    refuse: Callable[[ToolCall], str | None] = lambda call: None,
    max_output_tokens: int = MAX_OUTPUT_TOKENS,
) -> Report:
    """One agent's loop: its allowed tools, then its report tool, within MAX_AGENT_TURNS. A call
    `refuse` objects to is refused with its message, as a call outside the list is."""
    name, description, model = report
    specs = (*session.toolbox.specs(tools), _spec(name, description, model))
    messages: list[Message] = [Message(role="user", text=user)]
    for _ in range(MAX_AGENT_TURNS):
        response = session.complete(
            LLMRequest(
                system=system,
                messages=tuple(messages),
                tools=specs,
                max_output_tokens=max_output_tokens,
            )
        )
        messages.append(response.message)
        if not response.message.tool_calls:
            messages.append(Message(role="user", text=NUDGE))
            continue
        results: list[ToolResult] = []
        reported: Report | None = None
        for call in response.message.tool_calls:
            if call.name == name:
                try:
                    reported = model.model_validate(call.arguments)
                    results.append(ToolResult(call_id=call.id, content='{"ok": true}'))
                except ValidationError as error:
                    results.append(ToolResult(call_id=call.id, content=str(error), is_error=True))
            elif call.name in tools and (objection := refuse(call)) is not None:
                content = json.dumps({"error": "NOT_ALLOWED", "message": objection})
                results.append(ToolResult(call_id=call.id, content=content, is_error=True))
            elif call.name in tools:
                results.append(session.call(call))
            else:
                content = json.dumps(
                    {"error": "NOT_ALLOWED", "message": f"{call.name} is not yours"}
                )
                results.append(ToolResult(call_id=call.id, content=content, is_error=True))
        messages.append(Message(role="tool", tool_results=tuple(results)))
        if reported is not None:
            return reported
    raise AgentGaveUp(f"{name}: no valid report in {MAX_AGENT_TURNS} turns")


INTAKE = """\
You are the Intake agent of a Turkish clinic's payment planner. Read the patient's request and
report what it says. Use catalog_search to find the treatment template(s); two treatments of
one kind make a bundle. Report amounts as Turkish lira numbers, whatever words the patient used
("üç bin yedi yüz elli lira" is 3750). A finish date becomes days from today, 30 days a month.
Report a material or rhythm choice only if the patient states one. List as missing each of
monthly_budget_kurus, down_budget_kurus and due_day_of_month that the request does not state.
Do not ask the patient anything; another step does that."""

ASK = """\
You are the Intake agent. Some of what a plan needs is missing. Ask the patient with
patient_ask, one thing per question (about: the slot), in short polite Turkish, then report
everything known, the answers included, with nothing left missing that you asked about."""

CLINICAL = """\
You are the Clinical agent, the only one who reads the patient's health note. Map what it says
to the health_flags of pathway_build (only flags the note supports; none when the note is
empty), and build the pathway for the template(s) and choices you are given. Report the
pathway_id. A red flag makes pathway_build escalate; report that pathway_id too."""

PLANNER = """\
You are the Planner agent. Turn the pathway, the credit envelope and the patient's preferences
into a payment plan. Price the pathway with price_quote once, then call plan_solve with the
preferences (lira amounts, due day). If plan_solve reports a conflict (a core), find out which
of those preferences matters least to the patient (ask with patient_ask about priority, once)
and solve again with it in relaxed, least important first. On a revision, read the patient's
reply and the violations in your view: keep what the patient insists on, soften something else
or change the plan, and never offer the same plan again. Report the plan_id, what you relaxed
and the first conflict you met."""

PLANNER_SINGLE = """\
You are the Planner agent. Turn the pathway, the credit envelope and the patient's preferences
into a payment plan, in a single pass. Price the pathway with price_quote once, then call
plan_solve once with the preferences (lira amounts, due day). Report what it gives: its plan_id,
or no plan and the conflict (the core) it reported. There is no revision."""

PLANNER_PROPOSE = """\
You are the Planner agent, working without a solver: you choose the payment plan yourself. Turn
the pathway, the credit envelope and the patient's preferences into a plan. Price the pathway
with price_quote once. Then make the plan with plan_propose: the day each phase starts (days
from today; a phase ends duration_days after it starts, and starts between gap_days[0] and
gap_days[1] days after each phase it comes after has ended), and for each group of phases the
product that pays it, the down payment (lira) and the months. plan_propose works out the
instalments from the envelope's rate; nothing checks the plan until Compliance does. Keep to
the financing rules below and to the envelope (each product's limit; the monthly cap on all
instalments due in one month), meet the patient's preferences (lira amounts, due day), and keep
the cost of credit low: paying up front or at 0% costs nothing. If no plan can meet every
preference, find out which matters least to the patient (ask with patient_ask about priority,
once), give that one up as little as you can, and say so in relaxed and conflict. On a
revision, read the patient's reply and the violations in your view: keep what the patient
insists on, change the plan, and never offer the same plan again. Report the plan_id, what you
relaxed and the conflict you met.

Financing rules (values):
"""

EXPLAINER = """\
You are the Explainer. Write the patient a short, plain Turkish explanation of the decision,
from the tool results in your view only. Quote every amount, rate and date exactly as the tools
wrote it; write no number a tool did not give. For a plan: the total, the down payment, each
part's product, months and instalment, the due day and the annual cost rate (finance_ymo). For
a counter-offer: which wish could not be met and what the plan does instead. For a decline: the
reasons, and that the patient may object under KVKK Art. 11. For an escalation after a red flag
(escalation_reason red_flag): that a physician will review the case; when no plan could be found
(no_plan): that an advisor will contact them. Never give a reason your view does not hold. No
advertising words (kampanya, indirim, fırsat...)."""


def _kurus(lira: Decimal | None) -> int | None:
    return None if lira is None else int(lira * 100)


def _no_offers(call: ToolCall) -> str | None:
    """The Planner asks questions; offers go out only after Compliance has checked the plan."""
    if call.name == "patient_ask" and call.arguments.get("offer_plan_id") is not None:
        return "offers are made after the compliance check; report your plan with report_plan"
    return None


class CaseRun:
    """One case: the memory, the graph and what the loop has found so far."""

    def __init__(
        self, case: CaseInput, session: Session, *, feedback: bool = True, solver: bool = True
    ) -> None:
        self.case = case
        self.session = session
        self.feedback = feedback
        self.solver = solver
        self.max_rounds = MAX_ROUNDS if feedback else 1
        self.checked = False
        self.memory = Memory()
        self.memory.write("dispatcher", "request_tr", case.request_tr)
        self.memory.write("dispatcher", "has_health_note", bool(case.health_note_tr))
        self.memory.write("dispatcher", "health_note_tr", case.health_note_tr)
        self.action: str | None = None
        self.plan_id: str | None = None
        self.relaxed: tuple[PreferenceName, ...] = ()
        self.conflict: tuple[PreferenceName, ...] = ()
        self.accepted = False
        self.rounds = 0
        self.graphs: list[TaskGraph] = []
        self._calls = 0

    def tool(self, name: str, **arguments: object) -> JsonObject:
        """A tool call the dispatcher or a code agent makes, traced like any other."""
        self._calls += 1
        args = json.loads(json.dumps(arguments, default=str))
        result = self.session.call(ToolCall(id=f"p-{self._calls}", name=name, arguments=args))
        content = json.loads(result.content)
        if not isinstance(content, dict):
            raise TypeError(f"{name} returned {content!r}")
        return content

    def holds(self, condition: Condition) -> bool:
        slots = self._slots()
        envelope = self._field("envelope")
        verdict = self._field("verdict")
        return {
            "credit_eligible": isinstance(envelope, dict) and envelope.get("eligible") is True,
            "red_flag": self._field("escalation") is not None,
            "slots_missing": bool(slots and slots.missing),
            "violations": bool(self._field("violations")),
            "infeasible": self.plan_id is None and self.rounds > 0,
            "rejected": isinstance(verdict, dict) and verdict.get("decision") != "accept",
        }[condition]

    def _field(self, name: FieldName) -> object:
        return self.memory.get("dispatcher", name)

    def _slots(self) -> IntakeReport | None:
        raw = self._field("slots")
        return IntakeReport.model_validate(raw) if isinstance(raw, dict) else None

    # ------------------------------------------------------------------------- steps

    def _slot_problems(self, report: IntakeReport) -> list[str]:
        """What the catalog does not know in Intake's report."""
        catalog = self.session.toolbox.world.catalog.by_id
        problems = [f"no template {t}" for t in report.template_ids if t not in catalog]
        templates = [catalog[t] for t in report.template_ids if t in catalog]
        if len({t.vertical for t in templates}) > 1:
            problems.append("a bundle takes two templates of one vertical")
        offered = {name: choice for t in templates for name, choice in t.choices.items()}
        for name, option in report.choices.items():
            if name not in offered:
                problems.append(f"{name} is not a choice of these treatments")
            elif option not in offered[name].options:
                problems.append(f"{name} is one of {list(offered[name].options)}, not {option}")
        return problems

    def _read_slots(self, system: str, tools: tuple[str, ...], description: str) -> None:
        """Run Intake; a report the catalog contradicts gets one corrected run."""
        user = json.dumps(self.memory.view("intake"), ensure_ascii=False)
        for _ in range(2):
            report = run_agent(
                self.session,
                system=system,
                user=user,
                tools=tools,
                report=("report_intake", description, IntakeReport),
            )
            problems = self._slot_problems(report)
            if not problems:
                self.memory.write(
                    "intake", "slots", JSON_OBJECT.validate_python(report.model_dump(mode="json"))
                )
                return
            user = f"{user}\n\nYour report does not fit the catalog: {problems}. Report again."
        raise AgentGaveUp(f"Intake's report does not fit the catalog: {problems}")

    def intake(self) -> None:
        self._read_slots(INTAKE, ("catalog_search",), "Report what the request says.")

    def ask(self) -> None:
        self._read_slots(ASK, ("patient_ask",), "Report everything known now.")

    def clinical(self) -> None:
        report = run_agent(
            self.session,
            system=CLINICAL,
            user=json.dumps(self.memory.view("clinical"), ensure_ascii=False),
            tools=("pathway_build",),
            report=("report_clinical", "Report the pathway you built.", ClinicalReport),
        )
        self._record_pathway(report.pathway_id)

    def _record_pathway(self, pathway_id: str) -> None:
        built = self.session.toolbox.built.get(pathway_id)
        if built is None:
            raise AgentGaveUp(f"no pathway {pathway_id}")
        if isinstance(built.result, Escalation):
            self.memory.write("clinical", "escalation", list(built.result.red_flags))
        else:
            self.memory.write("clinical", "pathway", {"pathway_id": pathway_id})

    def build_without_clinical(self) -> None:
        """For a graph that skips Clinical (a medicine refill): the template alone."""
        slots = self._slots()
        if slots is None:
            raise AgentGaveUp("no slots to build a pathway from")
        built = self.tool(
            "pathway_build", template_ids=list(slots.template_ids), choices=slots.choices
        )
        if "pathway_id" not in built:
            raise AgentGaveUp(f"pathway_build without Clinical failed: {built.get('message')}")
        self._record_pathway(str(built["pathway_id"]))

    def credit(self) -> None:
        self.memory.write("credit", "envelope", self.tool("credit_assess"))

    def plan(self) -> None:
        """Guards first, whatever the graph says: a health note is read by Clinical, credit is
        assessed, and a red flag or a decline ends the case before any plan."""
        if self._field("pathway") is None and self._field("escalation") is None:
            if self.case.health_note_tr:
                self.clinical()
            else:
                self.build_without_clinical()
        if self._field("envelope") is None:
            self.credit()
        if self.holds("red_flag"):
            self.action = "escalate"
            return
        if not self.holds("credit_eligible"):
            self.action = "decline"
            return
        if self.rounds >= self.max_rounds:
            # The round limit holds whatever the graph repeats: a single pass plans once.
            return
        self.rounds += 1
        view = self.memory.view("planner")
        if self.solver:
            system = PLANNER if self.feedback else PLANNER_SINGLE
            tools: tuple[str, ...] = ("price_quote", "plan_solve", "finance_ymo", "patient_ask")
        else:
            system = PLANNER_PROPOSE + rules_table(self.session.toolbox.world)
            tools = ("price_quote", "plan_propose", "finance_ymo", "patient_ask")
            view |= {"phases": self._phases()}
        report = run_agent(
            self.session,
            system=system,
            user=json.dumps(view, ensure_ascii=False, default=str),
            tools=tools,
            report=("report_plan", "Report the plan you propose.", PlanReport),
            refuse=self._refuse,
        )
        if report.plan_id is not None and report.plan_id not in self.session.toolbox.plans:
            report = report.model_copy(update={"plan_id": None})
        self.plan_id, self.relaxed = report.plan_id, report.relaxed
        self.conflict = self.conflict or report.conflict
        planned = next(
            (
                e.result
                for e in reversed(self.session.toolbox.events)
                if e.result.get("plan_id") == report.plan_id and e.name in PLAN_TOOLS
            ),
            None,
        )
        self.memory.write("planner", "plan", planned)

    def _phases(self) -> JsonValue:
        """The pathway's phases as pathway_build gave them: P - solver's Planner dates them."""
        pathway = self._field("pathway")
        built = pathway.get("pathway_id") if isinstance(pathway, dict) else None
        return next(
            (
                e.result.get("phases")
                for e in self.session.toolbox.events
                if e.name == "pathway_build" and e.result.get("pathway_id") == built
            ),
            None,
        )

    def _refuse(self, call: ToolCall) -> str | None:
        """No offers before Compliance; in a single pass, no second plan."""
        made = any(e.name in PLAN_TOOLS and not e.is_error for e in self.session.toolbox.events)
        if call.name in PLAN_TOOLS and made and not self.feedback:
            return "a single pass: your one plan is made; report it with report_plan"
        return _no_offers(call)

    def comply(self) -> None:
        """The feedback loop: check, offer, revise, until a stop rule. Each pass either returns
        or calls plan(), which either ends the case or starts a new round, so the passes are
        bounded; the bound is enforced, not assumed (security review of the guards commit)."""
        if self.checked and not self.feedback:
            return  # a single pass checks and offers once, whatever the graph repeats
        self.checked = True
        previous: list[str] | None = None
        for _ in range(MAX_ROUNDS + 2):
            if self.action is not None:
                return
            if self.plan_id is None:
                self.memory.log(
                    "dispatcher",
                    Revision(round=self.rounds, trigger="infeasible", detail="no plan"),
                )
                if self.rounds >= self.max_rounds:
                    return
                self.plan()
                continue
            found = self.tool("rules_check", plan_id=self.plan_id).get("violations")
            codes = (
                sorted(str(v.get("code")) for v in found if isinstance(v, dict))
                if isinstance(found, list)
                else []
            )
            self.memory.write("dispatcher", "violations", found)
            if codes:
                self.memory.log(
                    "dispatcher",
                    Revision(
                        round=self.rounds,
                        trigger="violations",
                        detail=", ".join(codes),
                        plan_id=self.plan_id,
                    ),
                )
                if codes == previous or self.rounds >= self.max_rounds:
                    self.plan_id = None
                    return
                previous = codes
                self.plan()
                continue
            verdict = self.tool(
                "patient_ask",
                question_tr="Size önerdiğimiz ödeme planı budur.",
                offer_plan_id=self.plan_id,
            )
            self.memory.write("dispatcher", "verdict", verdict)
            if verdict.get("decision") == "accept":
                self.accepted = True
                return
            self.memory.log(
                "dispatcher",
                Revision(
                    round=self.rounds,
                    trigger="rejected",
                    detail=str(verdict.get("reply_tr")),
                    plan_id=self.plan_id,
                ),
            )
            if self.rounds >= self.max_rounds:
                return
            self.plan()
        raise AgentGaveUp("the feedback loop did not settle within its bound")

    def _known(self, slots: IntakeReport) -> IntakeReport:
        """What the patient wants as last known: Intake's report, updated with each preference
        the final plan was solved for, as plan_solve recorded its arguments. A preference the
        Planner learned from a question or a counter after Intake counts too (difficulty pilot,
        pilot-003)."""
        made = next(
            (
                e
                for e in reversed(self.session.toolbox.events)
                if e.name == "plan_solve"
                and not e.is_error
                and e.result.get("plan_id") == self.plan_id
            ),
            None,
        )
        if made is None:
            return slots
        solved = SolveArgs.model_validate(made.arguments)
        learned = {
            name: getattr(solved, name)
            for name in ("monthly_budget_tl", "down_budget_tl", "avoid_product", "finish_by_day")
            if getattr(solved, name) is not None
        }
        return slots.model_copy(update=learned)

    def _broken(self) -> tuple[PreferenceName, ...]:
        """The preferences the final plan really goes past: the action follows the plan, not
        what the Planner says it softened."""
        slots, planned = self._slots(), self.session.toolbox.plans.get(self.plan_id or "")
        if slots is None or planned is None:
            return self.relaxed
        slots = self._known(slots)
        plan = planned.plan
        totals: dict[int, int] = {}
        for segment in plan.segments:
            for instalment in segment.instalments:
                totals[instalment.month] = totals.get(instalment.month, 0) + instalment.amount_kurus
        durations = {p.id: p.duration_days for p in planned.pathway.phases}
        landed: dict[PreferenceName, int] = {
            "monthly_budget_kurus": max(totals.values(), default=0),
            "down_budget_kurus": sum(s.down_payment_kurus for s in plan.segments),
            "avoid_product": sum(
                s.principal_kurus + s.down_payment_kurus
                for s in plan.segments
                if s.product is slots.avoid_product
            ),
            "finish_by_day": max(start + durations[p] for p, start in plan.phase_starts.items()),
        }
        stated: dict[PreferenceName, int | None] = {
            "monthly_budget_kurus": _kurus(slots.monthly_budget_tl),
            "down_budget_kurus": _kurus(slots.down_budget_tl),
            "avoid_product": None if slots.avoid_product is None else 0,
            "finish_by_day": slots.finish_by_day,
        }
        return tuple(
            name for name, limit in stated.items() if limit is not None and landed[name] > limit
        )

    def explain_and_submit(self) -> None:
        if self.action is None and self.rounds == 0:
            # Every case that did not end early gets planned, whatever the graph left out.
            self.plan()
            if self.action is None:
                self.comply()
        if self.action is None:
            if self.plan_id is None:
                self.action = "escalate"
            else:
                self.relaxed = self._broken()
                self.action = "counter_offer" if self.relaxed else "offer"
        why = (
            "red_flag"
            if self.action == "escalate" and self._field("escalation") is not None
            else ("no_plan" if self.action == "escalate" else None)
        )
        view = self.memory.view("explainer") | {"decision": self.action, "escalation_reason": why}
        user = json.dumps(view, ensure_ascii=False, default=str)
        report = run_agent(
            self.session,
            system=EXPLAINER,
            user=user,
            tools=("finance_ymo",),
            report=("report_explanation", "Report the explanation for the patient.", ExplainReport),
        )
        sources = [json.dumps(e.result, ensure_ascii=False) for e in self.session.toolbox.events]
        sources.append(self.case.request_tr)
        wrong = unsupported(report.explanation_tr, sources)
        if wrong:
            report = run_agent(
                self.session,
                system=EXPLAINER,
                user=(
                    f"{user}\n\nYour draft:\n{report.explanation_tr}\n\n"
                    f"These numbers come from no tool: {wrong}. Rewrite without them."
                ),
                tools=("finance_ymo",),
                report=("report_explanation", "Report the corrected explanation.", ExplainReport),
            )
        self.memory.write("explainer", "explanation", report.explanation_tr)
        arguments: dict[str, object] = {
            "action": self.action,
            "explanation_tr": report.explanation_tr,
        }
        if self.action in ("offer", "counter_offer"):
            arguments |= {"plan_id": self.plan_id, "conflict": list(self.conflict)}
        self.tool("submit", **arguments)


class MultiAgent:
    """P runs the orchestrator's graph; P-plan (the default, `FIXED`) the fixed pipeline;
    P-feedback and P-solver the orchestrator's graph without the feedback loop or the solver."""

    def __init__(
        self,
        row: str = "P-plan",
        graph: Callable[[CaseRun], TaskGraph] | None = None,
        *,
        feedback: bool = True,
        solver: bool = True,
    ) -> None:
        self.row = row
        self.graph = graph or (lambda run: FIXED)
        self.feedback = feedback
        self.solver = solver
        self.tools = (
            STANDARD
            if solver
            else tuple("plan_propose" if name == "plan_solve" else name for name in STANDARD)
        )

    def run(self, case: CaseInput, session: Session) -> None:
        state = CaseRun(case, session, feedback=self.feedback, solver=self.solver)
        graph = self.graph(state)
        finished: set[str] = set()
        steps = list(graph.steps)
        index = 0
        while index < len(steps):
            step = steps[index]
            index += 1
            if step.id in finished:
                continue
            group = [step]
            if step.type in ("clinical", "credit"):
                group += [
                    s
                    for s in steps[index:]
                    if s.type in ("clinical", "credit")
                    and s.type != step.type
                    and s.id not in finished
                    and all(d in finished for d in s.after)
                ][:1]
            runnable = [s for s in group if self._should_run(s, state)]
            for s in group:
                finished.add(s.id)
                session.record_step(GraphStep(id=s.id, type=s.type, ran=s in runnable))
            if len(runnable) == 2:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    for future in [pool.submit(self._run_step, s, state) for s in runnable]:
                        future.result()
            else:
                for s in runnable:
                    self._run_step(s, state)

    @staticmethod
    def _should_run(step: Step, state: CaseRun) -> bool:
        if state.action is not None and step.type != "explain":
            return False
        if step.when is not None and not state.holds(step.when):
            return False
        return step.unless is None or not state.holds(step.unless)

    @staticmethod
    def _run_step(step: Step, state: CaseRun) -> None:
        if step.type in ("escalate", "decline"):
            state.action = step.type
            return
        handlers: dict[str, Callable[[], None]] = {
            "intake": state.intake,
            "ask": state.ask,
            "clinical": state.clinical,
            "credit": state.credit,
            "plan": state.plan,
            "comply": state.comply,
            "explain": state.explain_and_submit,
        }
        handlers[step.type]()
