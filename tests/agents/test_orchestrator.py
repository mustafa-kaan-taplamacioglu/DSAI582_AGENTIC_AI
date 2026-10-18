"""AS-1: P's orchestrator emits a graph that fits the case, gets one retry with the error when
the graph is invalid, and ends the run after a second invalid graph."""

import json

from support.agents import (
    DEV,
    WORLD,
    RoleScript,
    Turn,
    _clinical,
    _explain,
    _intake,
    _session,
    _solve,
    _task,
    _tools,
)

from medivade.agents.orchestrator import ORCHESTRATOR, orchestrate
from medivade.agents.system import CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.llm.types import JsonObject
from medivade.runner import run_task
from medivade.trace import End

LEAN: JsonObject = {
    "reason": "no health note: the pathway comes from the treatment alone",
    "steps": [
        {"id": "intake", "type": "intake"},
        {"id": "credit", "type": "credit", "after": ["intake"]},
        {"id": "decline", "type": "decline", "after": ["credit"], "unless": "credit_eligible"},
        {"id": "plan", "type": "plan", "after": ["decline"]},
        {"id": "comply", "type": "comply", "after": ["plan"]},
        {"id": "explain", "type": "explain", "after": ["comply"]},
    ],
}
BROKEN: JsonObject = {"steps": [{"id": "intake", "type": "intake"}, {"id": "plan", "type": "plan"}]}


def _emit(*graphs: JsonObject) -> list[Turn]:
    return [[("emit_graph", graph)] for graph in graphs]


def test_a_case_without_a_health_note_skips_clinical() -> None:
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note_tr)
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(LEAN),
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "offer"
    assert not any(r.system.startswith(CLINICAL[:40]) for r in llm.requests)
    assert "pathway_build" in _tools(session)
    view = json.loads(llm.requests[0].messages[0].text)
    assert set(view) == {"request_tr", "has_health_note"} and view["has_health_note"] is False


def test_an_invalid_graph_gets_one_retry_with_its_error() -> None:
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note_tr)
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(BROKEN, LEAN),
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    retry = [r for r in llm.requests if r.system.startswith(ORCHESTRATOR[:40])][1]
    assert "invalid" in retry.messages[0].text
    assert session.toolbox.outcome is not None


def test_two_invalid_graphs_end_the_run() -> None:
    task = _task("plain")
    llm = RoleScript(
        {ORCHESTRATOR: _emit(BROKEN, BROKEN), INTAKE: [], CLINICAL: [], PLANNER: [], EXPLAINER: []}
    )
    end = run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm)[-1]
    assert isinstance(end, End) and end.stop == "gave_up" and "invalid" in end.note


def test_the_orchestrator_never_sees_the_health_note() -> None:
    task = _task("modifier")
    assert task.case.health_note_tr
    llm = RoleScript(
        {ORCHESTRATOR: _emit(BROKEN, BROKEN), INTAKE: [], CLINICAL: [], PLANNER: [], EXPLAINER: []}
    )
    run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm)
    view = json.loads(llm.requests[0].messages[0].text)
    assert view["has_health_note"] is True
    assert task.case.health_note_tr not in llm.requests[0].messages[0].text


def test_a_pathway_the_code_cannot_build_ends_the_run_with_the_reason() -> None:
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note_tr)
    intake = _intake(task)
    bad_report = intake[1][0][1] | {"choices": {"no_such_choice": "x"}}
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(LEAN),
            INTAKE: [intake[0], [("report_intake", bad_report)]],
            CLINICAL: [],
            PLANNER: [],
            EXPLAINER: [],
        }
    )
    end = run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm)[-1]
    assert isinstance(end, End) and end.stop == "gave_up" and "pathway_build" in end.note


def test_the_emit_graph_schema_lists_the_step_types_and_conditions() -> None:
    from medivade.agents.orchestrator import GraphDraft

    schema = json.dumps(GraphDraft.model_json_schema())
    for word in ("intake", "clinical", "escalate", "credit_eligible", "slots_missing"):
        assert word in schema


BARE: JsonObject = {
    "steps": [
        {"id": "intake", "type": "intake"},
        {"id": "plan", "type": "plan", "after": ["intake"]},
        {"id": "comply", "type": "comply", "after": ["plan"]},
        {"id": "explain", "type": "explain", "after": ["comply"]},
    ]
}


def test_a_graph_without_credit_or_decline_still_declines_a_declined_applicant() -> None:
    task = next(t for t in DEV if t.kind == "decline" and not t.case.health_note_tr)
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(BARE),
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: [],
            EXPLAINER: _explain(
                "Başvurunuz onaylanamadı; KVKK madde 11 uyarınca itiraz edebilirsiniz."
            ),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "decline"
    assert outcome.reason_codes == task.expected.reason_codes
    assert "plan_solve" not in _tools(session)


def test_a_health_note_is_always_read_by_clinical_so_a_red_flag_escalates() -> None:
    task = _task("red_flag")
    assert task.case.health_note_tr
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(BARE),
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [],
            EXPLAINER: _explain("Bir hekim değerlendirecektir."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "escalate"
    assert any(r.system.startswith(CLINICAL[:40]) for r in llm.requests)
