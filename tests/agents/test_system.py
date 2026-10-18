"""P - plan, the fixed pipeline of P, with a scripted LLM per agent (no API call).

AS-1: graphs are schema-checked. AS-2: each agent sees only its fields (the health note reaches
Clinical alone), calls only its tools, and Clinical and Credit run in parallel. AS-4: a counter
and a violation each start a revision, logged; the loop stops after four rounds or when the
same violations come back. AS-5: an explanation with a number no tool gave is rewritten.
"""

import json
import time
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from medivade.agents.graph import Step, TaskGraph
from medivade.agents.memory import READS, AccessDenied, Memory
from medivade.agents.system import CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.groundtruth import Task, load_tasks
from medivade.llm.adapters import ADAPTERS
from medivade.llm.engines import load_engines
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse, Message, ToolCall, Usage
from medivade.runner import SimulatedPatient, run_task
from medivade.session import Session
from medivade.tools.toolbox import CaseFile, PlanArgs, Toolbox
from medivade.trace import End, ToolStep
from medivade.world import load_world

REPO = Path(__file__).resolve().parents[2]
WORLD = load_world(REPO / "data")
ENGINE = load_engines(REPO / "engines.toml")["haiku-5-5"]
DEV = load_tasks(REPO / "data" / "tasks" / "dev.jsonl")

type Turn = list[tuple[str, JsonObject]]


class RoleScript:
    """Answers each agent from its own queue, picked by the agent's system prompt."""

    def __init__(self, turns: dict[str, list[Turn]], delay: dict[str, float] | None = None) -> None:
        self._turns = {role: list(queue) for role, queue in turns.items()}
        self._delay = delay or {}
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        role = next(r for r in self._turns if request.system.startswith(r[:40]))
        time.sleep(self._delay.get(role, 0.0))
        turn = self._turns[role].pop(0)
        calls = tuple(
            ToolCall(id=f"{role[:8]}-{len(self.requests)}-{i}", name=name, arguments=args)
            for i, (name, args) in enumerate(turn)
        )
        return LLMResponse(
            engine=ENGINE.name,
            provider=ENGINE.provider,
            model_id=ENGINE.model_id,
            served_by=None,
            message=Message(role="assistant", tool_calls=calls),
            stop_reason="tool_use",
            raw_stop_reason="scripted",
            usage=Usage(input_tokens=10, output_tokens=5),
            cost_usd=Decimal("0"),
            reported_cost_usd=None,
            estimated_input_tokens=10,
            latency_s=0.0,
            attempts=1,
            request=ADAPTERS[ENGINE.adapter].build_request(ENGINE, request),
            raw_response={},
        )


def _task(kind: str) -> Task:
    return next(t for t in DEV if t.kind == kind)


def _intake(task: Task) -> list[Turn]:
    p = task.truth.preferences
    report: JsonObject = {
        "template_ids": list(task.truth.template_ids),
        "choices": dict(task.truth.choices),
        "monthly_budget_tl": None
        if p.monthly_budget_kurus is None
        else p.monthly_budget_kurus / 100,
        "down_budget_tl": None if p.down_budget_kurus is None else p.down_budget_kurus / 100,
        "avoid_product": p.avoid_product,
        "finish_by_day": p.finish_by_day,
        "due_day_of_month": task.truth.due_day_of_month,
    }
    return [
        [("catalog_search", {"text_tr": "x"})],
        [("report_intake", json.loads(json.dumps(report)))],
    ]


def _clinical(task: Task) -> list[Turn]:
    build: JsonObject = {
        "template_ids": list(task.truth.template_ids),
        "health_flags": list(task.truth.health_flags),
        "choices": dict(task.truth.choices),
    }
    return [[("pathway_build", build)], [("report_clinical", {"pathway_id": "pathway-1"})]]


def _solve(task: Task, plan_id: str, quote: bool = True, **extra: object) -> list[Turn]:
    p = task.truth.preferences
    args = json.loads(
        json.dumps(
            {
                "quote_id": "quote-2",
                "due_day_of_month": task.truth.due_day_of_month,
                "monthly_budget_tl": None
                if p.monthly_budget_kurus is None
                else p.monthly_budget_kurus / 100,
                "down_budget_tl": None
                if p.down_budget_kurus is None
                else p.down_budget_kurus / 100,
                "avoid_product": p.avoid_product,
                "finish_by_day": p.finish_by_day,
            }
            | extra
        )
    )
    first: Turn = [("price_quote", {"pathway_id": "pathway-1"})] if quote else []
    return [[*first, ("plan_solve", args)], [("report_plan", {"plan_id": plan_id})]]


def _explain(*texts: str) -> list[Turn]:
    return [[("report_explanation", {"explanation_tr": text})] for text in texts]


def _session(task: Task, llm: RoleScript, toolbox: Toolbox | None = None) -> Session:
    box = toolbox or Toolbox(
        WORLD,
        CaseFile(is_adult=task.case.is_adult, profile=task.case.profile),
        SimulatedPatient(task),
    )
    return Session(box, llm)


def _tools(session: Session) -> list[str]:
    return [e.event.name for e in session.events if isinstance(e, ToolStep)]


# ----------------------------------------------------------------------------- AS-1, AS-2


def test_only_clinical_reads_the_health_note_and_credit_reads_nothing() -> None:
    assert [agent for agent, fields in READS.items() if "health_note_tr" in fields] == [
        "clinical",
        "dispatcher",
    ]
    assert READS["credit"] == frozenset()
    memory = Memory()
    memory.write("dispatcher", "health_note_tr", "Sigara içiyorum.")
    assert "health_note_tr" not in memory.view("planner")
    with pytest.raises(AccessDenied):
        memory.get("planner", "health_note_tr")
    with pytest.raises(AccessDenied):
        memory.write("clinical", "plan", {})


@pytest.mark.parametrize(
    "steps",
    [
        [Step(id="a", type="intake"), Step(id="a", type="explain")],
        [Step(id="intake", type="intake", after=("later",)), Step(id="later", type="explain")],
        [Step(id="intake", type="intake"), Step(id="x", type="credit")],
        [Step(id="intake", type="intake"), Step(id="p", type="plan"), Step(id="e", type="explain")],
        [Step(id="credit", type="credit"), Step(id="e", type="explain")],
    ],
)
def test_a_malformed_graph_is_refused(steps: list[Step]) -> None:
    with pytest.raises(ValidationError):
        TaskGraph(steps=tuple(steps))


def test_the_fixed_pipeline_offers_a_plan_and_keeps_health_data_with_clinical() -> None:
    task = _task("modifier")
    assert task.case.health_note_tr
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "offer"
    tools = _tools(session)
    assert tools[0] == "catalog_search"
    assert sorted(tools[1:3]) == ["credit_assess", "pathway_build"]
    assert tools[3:] == [
        "price_quote",
        "plan_solve",
        "rules_check",
        "patient_ask",
        "submit",
    ]
    for request in llm.requests:
        holds_note = task.case.health_note_tr in request.messages[0].text
        assert holds_note == request.system.startswith(CLINICAL[:40]), request.system[:40]


def test_a_tool_outside_an_agents_list_is_refused() -> None:
    task = _task("plain")
    intake: list[Turn] = [
        [("plan_solve", {"quote_id": "q", "due_day_of_month": 1})],
        *_intake(task)[1:],
    ]
    llm = RoleScript(
        {
            INTAKE: intake,
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    refused = llm.requests[1].messages[-1].tool_results[0]
    assert refused.is_error and "NOT_ALLOWED" in refused.content
    assert "plan_solve" not in _tools(session)[:2]


def test_clinical_and_credit_run_in_parallel() -> None:
    task = _task("plain")
    spans: dict[str, list[float]] = {"credit": [], "clinical": []}

    class SlowCredit(Toolbox):
        def credit_assess(self) -> JsonObject:
            spans["credit"].append(time.perf_counter())
            time.sleep(0.3)
            spans["credit"].append(time.perf_counter())
            return super().credit_assess()

    class TimedScript(RoleScript):
        def complete(self, request: LLMRequest) -> LLMResponse:
            clinical = request.system.startswith(CLINICAL[:40])
            if clinical:
                spans["clinical"].append(time.perf_counter())
            response = super().complete(request)
            if clinical:
                spans["clinical"].append(time.perf_counter())
            return response

    box = SlowCredit(
        WORLD,
        CaseFile(is_adult=task.case.is_adult, profile=task.case.profile),
        SimulatedPatient(task),
    )
    llm = TimedScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        },
        delay={CLINICAL: 0.15},
    )
    MultiAgent().run(task.case, _session(task, llm, box))
    credit, clinical = spans["credit"], spans["clinical"]
    assert credit[0] < clinical[-1] and clinical[0] < credit[-1], spans


# ----------------------------------------------------------------------------- AS-4, AS-5


def test_a_counter_starts_a_revision_that_is_logged() -> None:
    task = _task("conflict")
    p = task.truth.preferences
    # Round 1 drops the down budget although the patient cares most about it; round 2 softens
    # the oracle's choice instead.
    first = _solve(task, "plan-3", down_budget_tl=None)
    second = _solve(task, "plan-4", quote=False, relaxed=list(task.expected.relaxed))
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: first + second,
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    agent = MultiAgent()
    agent.run(task.case, session)
    assert p.down_budget_kurus is not None
    offers = [
        e
        for e in session.events
        if isinstance(e, ToolStep) and "offer_plan_id" in e.event.arguments
    ]
    assert [e.event.result.get("decision") for e in offers][-1] == "accept"
    assert len(offers) >= 2
    revisions = [
        json.loads(m.text)
        for r in llm.requests
        if r.system.startswith(PLANNER[:40])
        for m in r.messages[:1]
    ]
    assert "revisions" in revisions[-1]
    assert revisions[-1]["revisions"][0]["trigger"] == "rejected"


def test_the_loop_stops_after_four_rounds() -> None:
    task = _task("conflict")
    rounds = [
        t
        for i in range(4)
        for t in _solve(task, f"plan-{3 + i}", quote=(i == 0), down_budget_tl=None)
    ]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: rounds,
            EXPLAINER: _explain("Plan."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    offers = [
        e
        for e in session.events
        if isinstance(e, ToolStep) and "offer_plan_id" in e.event.arguments
    ]
    assert len(offers) == 4
    assert session.toolbox.outcome is not None


class Violating(Toolbox):
    """rules.check reports a violation on every plan whose ID is in `bad`."""

    def __init__(self, task: Task, bad: set[str]) -> None:
        super().__init__(
            WORLD,
            CaseFile(is_adult=task.case.is_adult, profile=task.case.profile),
            SimulatedPatient(task),
        )
        self.bad = bad

    def rules_check(self, args: PlanArgs) -> JsonObject:
        if args.plan_id in self.bad:
            return {
                "plan_id": args.plan_id,
                "violations": [{"code": "MONTHLY_CAP", "rule": "r", "detail": "d"}],
            }
        return super().rules_check(args)


def _violating(task: Task, bad: set[str]) -> Violating:
    return Violating(task, bad)


def test_violations_start_a_revision_before_any_offer() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3") + _solve(task, "plan-4", quote=False),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm, _violating(task, {"plan-3"}))
    MultiAgent().run(task.case, session)
    offered = [
        e.event.arguments["offer_plan_id"]
        for e in session.events
        if isinstance(e, ToolStep) and "offer_plan_id" in e.event.arguments
    ]
    assert offered == ["plan-4"]


def test_the_same_violations_twice_stop_the_loop() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3") + _solve(task, "plan-4", quote=False),
            EXPLAINER: _explain("Bir uzman değerlendirecektir."),
        }
    )
    session = _session(task, llm, _violating(task, {"plan-3", "plan-4"}))
    MultiAgent().run(task.case, session)
    assert _tools(session).count("plan_solve") == 2
    assert not any(
        isinstance(e, ToolStep) and "offer_plan_id" in e.event.arguments for e in session.events
    )
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "escalate"


def test_an_explanation_with_an_invented_number_is_rewritten() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Aylık yaklaşık 123.456 TL ödersiniz.", "Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.explanation_tr == "Planınız hazırdır."
    repair = [r for r in llm.requests if r.system.startswith(EXPLAINER[:40])][1]
    assert "123.456" in repair.messages[0].text


def test_a_red_flag_escalates_without_planning() -> None:
    task = _task("red_flag")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [],
            EXPLAINER: _explain("Bir hekim değerlendirecektir."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "escalate"
    assert outcome.red_flags == task.expected.red_flags
    assert "plan_solve" not in _tools(session)


def test_a_decline_ends_before_planning() -> None:
    task = _task("decline")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [],
            EXPLAINER: _explain(
                "Başvurunuz onaylanamadı; KVKK madde 11 uyarınca itiraz edebilirsiniz."
            ),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "decline"
    assert outcome.reason_codes == task.expected.reason_codes


def test_an_agent_reporting_a_pathway_it_never_built_gives_up_in_the_trace() -> None:
    task = _task("plain")
    clinical: list[Turn] = [
        _clinical(task)[0],
        [("report_clinical", {"pathway_id": "pathway-99"})],
    ]
    llm = RoleScript({INTAKE: _intake(task), CLINICAL: clinical, PLANNER: [], EXPLAINER: []})
    end = run_task(MultiAgent(), task, WORLD, llm)[-1]
    assert isinstance(end, End) and end.stop == "gave_up" and "pathway-99" in end.note


def test_the_planner_cannot_offer_before_compliance() -> None:
    task = _task("plain")
    planner = _solve(task, "plan-3")
    early_offer: Turn = [("patient_ask", {"question_tr": "Uygun mu?", "offer_plan_id": "plan-3"})]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [planner[0], early_offer, planner[1]],
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    planner_turns = [r for r in llm.requests if r.system.startswith(PLANNER[:40])]
    refused = planner_turns[2].messages[-1].tool_results[0]
    assert refused.is_error and "compliance" in refused.content
    tools = _tools(session)
    assert tools.index("rules_check") < tools.index("patient_ask")
