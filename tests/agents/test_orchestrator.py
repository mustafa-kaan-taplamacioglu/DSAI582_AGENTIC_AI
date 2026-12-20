"""AS-1: P's orchestrator emits a graph that fits the case, gets one retry with the error when
the graph is invalid, and ends the run after a second invalid graph."""

import json
import threading

import pytest
from pydantic import ValidationError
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
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note)
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(LEAN),
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "offer"
    assert not any(r.system.startswith(CLINICAL[:40]) for r in llm.requests)
    assert "pathway_build" in _tools(session)
    view = json.loads(llm.requests[0].messages[0].text)
    assert set(view) == {"request", "has_health_note"} and view["has_health_note"] is False


def test_an_invalid_graph_gets_one_retry_with_its_error() -> None:
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note)
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(BROKEN, LEAN),
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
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
    assert task.case.health_note
    llm = RoleScript(
        {ORCHESTRATOR: _emit(BROKEN, BROKEN), INTAKE: [], CLINICAL: [], PLANNER: [], EXPLAINER: []}
    )
    run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm)
    view = json.loads(llm.requests[0].messages[0].text)
    assert view["has_health_note"] is True
    assert task.case.health_note not in llm.requests[0].messages[0].text


def test_an_intake_report_the_catalog_contradicts_gets_one_correction() -> None:
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note)
    intake = _intake(task)
    bad_report = intake[1][0][1] | {"choices": {"no_such_choice": "x"}}
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(LEAN),
            INTAKE: [intake[0], [("report_intake", bad_report)], intake[1]],
            CLINICAL: [],
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    retry = [r for r in llm.requests if r.system.startswith(INTAKE[:40])][2]
    assert "no_such_choice" in retry.messages[0].text
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "offer"


def test_two_reports_the_catalog_contradicts_end_the_run() -> None:
    task = next(t for t in DEV if t.kind == "plain" and not t.case.health_note)
    intake = _intake(task)
    bad: Turn = [("report_intake", intake[1][0][1] | {"choices": {"no_such_choice": "x"}})]
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(LEAN),
            INTAKE: [intake[0], bad, bad],
            CLINICAL: [],
            PLANNER: [],
            EXPLAINER: [],
        }
    )
    end = run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm)[-1]
    assert isinstance(end, End) and end.stop == "gave_up" and "catalog" in end.note


def test_a_forgiving_run_drops_choices_no_treatment_has_and_keeps_every_other_check() -> None:
    task = next(t for t in DEV if t.case.task_id == "dev-003")
    intake = _intake(task)
    report = intake[1][0][1]
    assert isinstance(report["choices"], dict) and report["choices"]
    unknown: Turn = [("report_intake", report | {"choices": report["choices"] | {"priority": "x"}})]
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(LEAN),
            INTAKE: [intake[0], unknown, unknown],
            CLINICAL: [],
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate, forgiving=True).run(task.case, session)
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "offer"
    wrong: Turn = [("report_intake", report | {"choices": {"rhythm": "daily"}})]
    llm = RoleScript(
        {ORCHESTRATOR: _emit(LEAN), INTAKE: [intake[0], wrong, wrong], CLINICAL: [], PLANNER: []}
    )
    arm = MultiAgent(row="P", graph=orchestrate, forgiving=True)
    end = run_task(arm, task, WORLD, llm)[-1]
    assert isinstance(end, End) and end.stop == "gave_up" and "catalog" in end.note


def test_a_comply_step_needs_a_plan_step_before_it() -> None:
    from medivade.agents.graph import Step, TaskGraph

    with pytest.raises(ValidationError):
        TaskGraph(
            steps=(
                Step(id="intake", type="intake"),
                Step(id="comply", type="comply", after=("intake",)),
                Step(id="explain", type="explain", after=("comply",)),
            )
        )


def test_the_feedback_loop_ends_when_a_guard_ends_the_case() -> None:
    """Security review of the guards commit: with a guard ending the case inside the loop, the
    loop must stop, not spin. The graph here skips validation on purpose."""
    from medivade.agents.graph import Step, TaskGraph

    task = next(t for t in DEV if t.kind == "decline" and not t.case.health_note)
    unchecked = TaskGraph.model_construct(
        steps=(
            Step(id="intake", type="intake"),
            Step(id="comply", type="comply", after=("intake",)),
            Step(id="explain", type="explain", after=("comply",)),
        ),
        reason="",
    )
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: [],
            EXPLAINER: _explain(
                "Your application was not approved; you may object under KVKK Article 11."
            ),
        }
    )
    session = _session(task, llm)
    worker = threading.Thread(
        target=MultiAgent(row="P", graph=lambda run: unchecked).run,
        args=(task.case, session),
        daemon=True,
    )
    worker.start()
    worker.join(timeout=10)
    assert not worker.is_alive(), "the feedback loop did not stop"
    assert session.toolbox.outcome is not None and session.toolbox.outcome.action == "decline"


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
    task = next(t for t in DEV if t.kind == "decline" and not t.case.health_note)
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(BARE),
            INTAKE: _intake(task),
            CLINICAL: [],
            PLANNER: [],
            EXPLAINER: _explain(
                "Your application was not approved; you may object under KVKK Article 11."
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
    assert task.case.health_note
    llm = RoleScript(
        {
            ORCHESTRATOR: _emit(BARE),
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [],
            EXPLAINER: _explain("A physician will review it."),
        }
    )
    session = _session(task, llm)
    MultiAgent(row="P", graph=orchestrate).run(task.case, session)
    outcome = session.toolbox.outcome
    assert outcome is not None and outcome.action == "escalate"
    assert any(r.system.startswith(CLINICAL[:40]) for r in llm.requests)
