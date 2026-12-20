"""P - plan, the fixed pipeline of P, with a scripted LLM per agent (no API call).

AS-1: graphs are schema-checked. AS-2: each agent sees only its fields (the health note reaches
Clinical alone), calls only its tools, and Clinical and Credit run in parallel. AS-4: a counter
and a violation each start a revision, logged; the loop stops after four rounds or when the
same violations come back. AS-5: an explanation with a number no tool gave is rewritten.
"""

import json
import time

import pytest
from pydantic import ValidationError
from support.agents import (
    WORLD,
    RoleScript,
    Turn,
    Violating,
    _clinical,
    _explain,
    _intake,
    _session,
    _solve,
    _task,
    _tools,
)
from support.outcomes import proposal_of

from medivade.agents.graph import Condition, Step, TaskGraph
from medivade.agents.memory import READS, AccessDenied, Memory
from medivade.agents.system import (
    CLINICAL,
    EXPLAINER,
    INTAKE,
    LAST,
    PLANNER,
    PLANNER_PROPOSE,
    PLANNER_SINGLE,
    MultiAgent,
)
from medivade.evaluation.scoring import score
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse
from medivade.runner import SimulatedPatient, run_task
from medivade.session import Session
from medivade.tools.toolbox import CaseFile, Toolbox
from medivade.trace import End, ToolStep

# ----------------------------------------------------------------------------- AS-1, AS-2


def test_only_clinical_reads_the_health_note_and_credit_reads_nothing() -> None:
    assert [agent for agent, fields in READS.items() if "health_note" in fields] == [
        "clinical",
        "dispatcher",
    ]
    assert READS["credit"] == frozenset()
    memory = Memory()
    memory.write("dispatcher", "health_note", "I smoke.")
    assert "health_note" not in memory.view("planner")
    with pytest.raises(AccessDenied):
        memory.get("planner", "health_note")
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
    assert task.case.health_note
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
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
        holds_note = task.case.health_note in request.messages[0].text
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
            EXPLAINER: _explain("Your plan is ready."),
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
            EXPLAINER: _explain("Your plan is ready."),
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
            EXPLAINER: _explain("Your plan is ready."),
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


def test_violations_start_a_revision_before_any_offer() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3") + _solve(task, "plan-4", quote=False),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm, Violating(task, {"plan-3"}))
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
            EXPLAINER: _explain("A specialist will review it."),
        }
    )
    session = _session(task, llm, Violating(task, {"plan-3", "plan-4"}))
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
            EXPLAINER: _explain("You pay about 123,456 TL a month.", "Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.explanation == "Your plan is ready."
    repair = [r for r in llm.requests if r.system.startswith(EXPLAINER[:40])][1]
    assert "123,456" in repair.messages[0].text


def test_a_red_flag_escalates_without_planning() -> None:
    task = _task("red_flag")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [],
            EXPLAINER: _explain("A physician will review it."),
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
                "Your application was not approved; you may object under KVKK Article 11."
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
    early_offer: Turn = [
        ("patient_ask", {"question": "Does it suit you?", "offer_plan_id": "plan-3"})
    ]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [planner[0], early_offer, planner[1]],
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    planner_turns = [r for r in llm.requests if r.system.startswith(PLANNER[:40])]
    refused = planner_turns[2].messages[-1].tool_results[0]
    assert refused.is_error and "compliance" in refused.content
    tools = _tools(session)
    assert tools.index("rules_check") < tools.index("patient_ask")


def test_a_plan_that_breaks_nothing_is_an_offer_whatever_the_planner_says() -> None:
    task = _task("plain")
    planner = _solve(task, "plan-3")
    planner[1] = [("report_plan", {"plan_id": "plan-3", "relaxed": ["monthly_budget_kurus"]})]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: planner,
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "offer"


def test_a_plan_that_breaks_a_preference_is_a_counter_offer() -> None:
    task = _task("conflict")
    planner = _solve(task, "plan-3", relaxed=list(task.expected.relaxed))
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: planner,
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    assert session.toolbox.outcome is not None
    assert session.toolbox.outcome.action == "counter_offer"


# ----------------------------------------------------------------------------- P - feedback


def _offers(session: Session) -> list[str]:
    return [
        str(e.event.arguments["offer_plan_id"])
        for e in session.events
        if isinstance(e, ToolStep) and "offer_plan_id" in e.event.arguments
    ]


def test_without_feedback_a_counter_ends_the_case() -> None:
    task = _task("conflict")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3", down_budget_tl=None),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent(feedback=False).run(task.case, session)
    assert _offers(session) == ["plan-3"]
    decisions = [
        e.event.result.get("decision")
        for e in session.events
        if isinstance(e, ToolStep) and "offer_plan_id" in e.event.arguments
    ]
    assert decisions == ["counter"]
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.plan is not None
    assert {s.provenance for s in outcome.plan.segments} == {"plan-3"}
    planner = [r for r in llm.requests if r.system.startswith(PLANNER[:40])]
    assert planner and all(r.system == PLANNER_SINGLE for r in planner)
    assert "priority" not in PLANNER_SINGLE and "plan_solve once" in PLANNER_SINGLE


def test_without_feedback_a_second_plan_is_refused() -> None:
    task = _task("conflict")
    infeasible = _solve(task, "unused")[0]
    retry = _solve(task, "unused", quote=False, relaxed=list(task.expected.relaxed))[0]
    report: Turn = [("report_plan", {"plan_id": None, "conflict": list(task.expected.core)})]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [infeasible, retry, report],
            EXPLAINER: _explain("An advisor will contact you."),
        }
    )
    session = _session(task, llm)
    MultiAgent(feedback=False).run(task.case, session)
    planner = [r for r in llm.requests if r.system.startswith(PLANNER[:40])]
    refused = planner[2].messages[-1].tool_results[0]
    assert refused.is_error and "single pass" in refused.content
    assert _tools(session).count("plan_solve") == 1
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "escalate"


def test_without_feedback_a_call_that_failed_is_not_the_one_plan() -> None:
    """As on dev: the Planner first passes the pathway's ID as the quote's, then corrects it."""
    task = _task("plain")
    solve = _solve(task, "plan-3")
    wrong = solve[0][1][1] | {"quote_id": "pathway-1"}
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [[solve[0][0], ("plan_solve", wrong)], [solve[0][1]], solve[1]],
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent(feedback=False).run(task.case, session)
    assert _tools(session).count("plan_solve") == 2
    assert _offers(session) == ["plan-3"]


def _repeating(condition: Condition) -> TaskGraph:
    """A graph that plans and checks again after feedback, as the orchestrator wrote on dev."""
    return TaskGraph(
        steps=(
            Step(id="intake", type="intake"),
            Step(id="clinical", type="clinical", after=("intake",)),
            Step(id="credit", type="credit", after=("intake",)),
            Step(id="plan", type="plan", after=("clinical", "credit")),
            Step(id="comply", type="comply", after=("plan",)),
            Step(id="replan", type="plan", after=("comply",), when=condition),
            Step(id="recheck", type="comply", after=("replan",)),
            Step(id="explain", type="explain", after=("recheck",)),
        )
    )


def test_without_feedback_a_graph_that_plans_again_does_not_revise_a_violation() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3") + _solve(task, "plan-4", quote=False),
            EXPLAINER: _explain("An advisor will contact you."),
        }
    )
    session = _session(task, llm, Violating(task, {"plan-3"}))
    MultiAgent(graph=lambda run: _repeating("violations"), feedback=False).run(task.case, session)
    assert len([r for r in llm.requests if r.system.startswith(PLANNER[:40])]) == 2
    assert _offers(session) == []
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "escalate"


def test_without_feedback_a_graph_that_plans_again_does_not_answer_a_counter() -> None:
    task = _task("conflict")
    first = _solve(task, "plan-3", down_budget_tl=None)
    second = _solve(task, "plan-4", quote=False, relaxed=list(task.expected.relaxed))
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: first + second,
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent(graph=lambda run: _repeating("rejected"), feedback=False).run(task.case, session)
    assert len([r for r in llm.requests if r.system.startswith(PLANNER[:40])]) == 2
    assert _offers(session) == ["plan-3"]
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.plan is not None
    assert {s.provenance for s in outcome.plan.segments} == {"plan-3"}


def test_without_feedback_violations_end_the_case() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("An advisor will contact you."),
        }
    )
    session = _session(task, llm, Violating(task, {"plan-3"}))
    MultiAgent(feedback=False).run(task.case, session)
    assert _offers(session) == []
    assert _tools(session).count("plan_solve") == 1
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "escalate"


# ----------------------------------------------------------------------------- P - solver


def test_without_the_solver_the_planner_proposes_and_compliance_verifies() -> None:
    task = _task("plain")
    good = proposal_of(task, "quote-2")
    bad = proposal_of(task, "quote-2")
    segments = bad["segments"]
    assert isinstance(segments, list) and isinstance(segments[0], dict)
    segments[0] |= {"down_payment_tl": "0", "months": 7}
    planner: list[Turn] = [
        [("price_quote", {"pathway_id": "pathway-1"}), ("plan_propose", bad)],
        [("report_plan", {"plan_id": "plan-3"})],
        [("plan_propose", good)],
        [("report_plan", {"plan_id": "plan-4"})],
    ]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER_PROPOSE: planner,
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    events = run_task(MultiAgent(row="P-solver", solver=False), task, WORLD, llm)
    turns = [r for r in llm.requests if r.system.startswith(PLANNER_PROPOSE[:40])]
    tools = {t.name for t in turns[0].tools}
    assert "plan_propose" in tools and "plan_solve" not in tools
    assert "term_bands" in turns[0].system
    first_view = json.loads(turns[0].messages[0].text)
    starts = good["phase_starts_day"]
    assert isinstance(starts, dict)
    assert [p["id"] for p in first_view["phases"]] == list(starts)
    revision = json.loads(turns[2].messages[0].text)["revisions"][0]
    assert revision["trigger"] == "violations" and "TERM_NOT_OFFERED" in revision["detail"]
    explainer = next(r for r in llm.requests if r.system.startswith(EXPLAINER[:40]))
    assert json.loads(explainer.messages[0].text)["plan"]["plan_id"] == "plan-4"
    result = score(events, task, WORLD)
    assert result.action == "offer" and result.success, result


def test_a_preference_learned_after_intake_still_makes_a_counter_offer() -> None:
    """As on the pilot (pilot-003): the plan softens a preference Intake never recorded but the
    Planner solved with, so the case is a counter-offer, not an offer."""
    task = _task("conflict")
    assert task.expected.relaxed == ("monthly_budget_kurus",)
    intake = _intake(task)
    unaware: Turn = [("report_intake", intake[1][0][1] | {"monthly_budget_tl": None})]
    llm = RoleScript(
        {
            INTAKE: [intake[0], unaware],
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3", relaxed=list(task.expected.relaxed)),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent().run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "counter_offer"


def test_a_forgiving_run_gives_an_agent_out_of_turns_one_last_call_for_its_report() -> None:
    task = _task("plain")
    first, report = _solve(task, "plan-3")
    stalled: list[Turn] = [first, *([[]] * 7)]

    def script() -> RoleScript:
        return RoleScript(
            {
                INTAKE: _intake(task),
                CLINICAL: _clinical(task),
                PLANNER: [*stalled, report],
                EXPLAINER: _explain("Your plan is ready."),
            }
        )

    strict = run_task(MultiAgent(), task, WORLD, script())[-1]
    assert isinstance(strict, End) and strict.stop == "gave_up" and "report_plan" in strict.note
    llm = script()
    session = _session(task, llm)
    MultiAgent(forgiving=True).run(task.case, session)
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "offer"
    last = [r for r in llm.requests if r.system.startswith(PLANNER[:40])][-1]
    assert last.messages[-1].text == LAST.format(name="report_plan")
