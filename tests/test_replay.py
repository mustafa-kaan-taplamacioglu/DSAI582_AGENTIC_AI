"""AS-7: a trace read back for the replay viewer, from scripted runs (no API call).

The viewer's model names who acted, recovers the task graph, and tells the feedback loop in
order: a counter, a revision and an acceptance; a conflict core; a refused graph.
"""

from pathlib import Path

from support.agents import (
    WORLD,
    RoleScript,
    Turn,
    Violating,
    _clinical,
    _explain,
    _intake,
    _solve,
    _task,
)

from medivade.agents.graph import FIXED, Step, TaskGraph
from medivade.agents.orchestrator import ORCHESTRATOR, orchestrate
from medivade.agents.system import ASK, CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.baselines.rules import RuleAgent
from medivade.llm.types import JsonObject
from medivade.replay import graph_dot, replay
from medivade.runner import gold_slots, run_task
from medivade.session import Session
from medivade.trace import End, GraphStep, Start, read_trace, write_trace


def test_the_loop_reads_as_plan_check_counter_revision_acceptance() -> None:
    task = _task("conflict")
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
    seen = replay(run_task(MultiAgent(), task, WORLD, llm))
    assert (seen.row, seen.graph, seen.graph_source) == ("P-plan", FIXED, "fixed")
    assert [(s.kind, s.plan_id) for s in seen.signals] == [
        ("plan", "plan-3"),
        ("compliant", "plan-3"),
        ("counter", "plan-3"),
        ("plan", "plan-4"),
        ("compliant", "plan-4"),
        ("accept", "plan-4"),
    ]
    assert [(c.plan_id, c.violations, c.decision) for c in seen.plans] == [
        ("plan-3", (), "counter"),
        ("plan-4", (), "accept"),
    ]
    assert seen.ran == {"intake", "clinical", "credit", "plan", "comply", "explain"}


def test_each_step_names_who_took_it() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    seen = replay(run_task(MultiAgent(), task, WORLD, llm))
    tools = {(t.tool, t.actor, t.by_code) for t in seen.turns if t.kind == "tool"}
    assert ("catalog_search", "Intake", False) in tools
    assert ("pathway_build", "Clinical", False) in tools
    assert ("plan_solve", "Planner", False) in tools
    assert ("credit_assess", "Credit", True) in tools
    assert ("rules_check", "Compliance", True) in tools
    assert ("patient_ask", "Dispatcher", True) in tools
    replies = [t.actor for t in seen.turns if t.kind == "llm"]
    assert set(replies) == {"Intake", "Clinical", "Planner", "Explainer"}
    assert seen.llm_calls == len(replies) == len(llm.requests)
    assert seen.tool_calls == len(seen.turns) - len(replies) == 8


def test_the_orchestrators_graph_is_the_last_valid_one_and_a_refused_one_is_kept() -> None:
    task = _task("plain")
    refused: JsonObject = {"steps": [{"id": "a", "type": "intake"}], "reason": "too short"}
    llm = RoleScript(
        {
            ORCHESTRATOR: [
                [("emit_graph", refused)],
                [("emit_graph", FIXED.model_dump(mode="json"))],
            ],
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    seen = replay(run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm))
    assert (seen.graph, seen.graph_source) == (FIXED, "orchestrator")
    assert seen.rejected_graphs == ("Value error, a graph ends with its one explain step",)
    assert [t.actor for t in seen.turns[:2]] == ["Orchestrator", "Orchestrator"]


def test_a_conflict_core_is_part_of_the_story() -> None:
    task = _task("conflict")
    report: Turn = [("report_plan", {"plan_id": None, "conflict": list(task.expected.core)})]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [_solve(task, "unused")[0], report],
            EXPLAINER: _explain("Bir danışmanımız sizinle iletişime geçecektir."),
        }
    )
    seen = replay(run_task(MultiAgent(feedback=False), task, WORLD, llm))
    assert [s.kind for s in seen.signals] == ["core"]
    assert seen.signals[0].detail == ", ".join(task.expected.core)
    assert seen.plans == ()


def test_a_row_without_a_graph_or_a_model_still_replays() -> None:
    task = _task("plain")
    seen = replay(run_task(RuleAgent(gold=gold_slots(task)), task, WORLD, None))
    assert (seen.graph, seen.graph_source, seen.llm_calls) == (None, "none", 0)
    assert {t.actor for t in seen.turns} == {"R-gold"}
    assert seen.end.outcome is not None and seen.end.outcome.action == "offer"


def test_the_graph_drawing_carries_no_escape_from_what_the_model_named() -> None:
    graph = TaskGraph(
        steps=(
            Step(id='say "hi"\\', type="intake"),
            Step(id="explain", type="explain", after=('say "hi"\\',), when="red_flag"),
        )
    )
    dot = graph_dot(graph, frozenset({'say "hi"\\'}))
    assert '"say \'hi\'/" [label="say \'hi\'/\\n(intake)", fillcolor="#cfe8d5"];' in dot
    assert '"explain" [label="explain\\n(explain)\\nwhen red_flag", fillcolor="#eeeeee"];' in dot
    assert '"say \'hi\'/" -> "explain";' in dot
    inside = [part for n, part in enumerate(dot.split('"')) if n % 2]
    assert not any("\\" in part.replace("\\n", "") for part in inside)


def test_a_call_that_failed_is_not_part_of_the_story() -> None:
    """As on dev: the Planner first passes the pathway's ID as the quote's."""
    task = _task("plain")
    solve = _solve(task, "plan-3")
    wrong = solve[0][1][1] | {"quote_id": "pathway-1"}
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [[solve[0][0], ("plan_solve", wrong)], [solve[0][1]], solve[1]],
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    seen = replay(run_task(MultiAgent(), task, WORLD, llm))
    failed = [t for t in seen.turns if t.is_error]
    assert [t.tool for t in failed] == ["plan_solve"]
    assert [(s.kind, s.plan_id) for s in seen.signals] == [
        ("plan", "plan-3"),
        ("compliant", "plan-3"),
        ("accept", "plan-3"),
    ]


def test_a_violation_and_the_revision_after_it_are_part_of_the_story() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3") + _solve(task, "plan-4", quote=False),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    session = Session(Violating(task, {"plan-3"}), llm)
    MultiAgent().run(task.case, session)
    start = Start(row="P-plan", task_id=task.case.task_id, run=0, engine=None)
    end = End(stop="submitted", outcome=session.toolbox.outcome, questions=0)
    seen = replay([start, *session.events, end])
    assert [(s.kind, s.plan_id) for s in seen.signals] == [
        ("plan", "plan-3"),
        ("violations", "plan-3"),
        ("plan", "plan-4"),
        ("compliant", "plan-4"),
        ("accept", "plan-4"),
    ]
    assert seen.signals[1].detail == "MONTHLY_CAP"
    assert [(c.plan_id, c.violations, c.decision) for c in seen.plans] == [
        ("plan-3", ("MONTHLY_CAP",), None),
        ("plan-4", (), "accept"),
    ]


def test_the_dispatcher_records_every_step_once_in_order() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    events = run_task(MultiAgent(), task, WORLD, llm)
    records = [(e.id, e.ran) for e in events if isinstance(e, GraphStep)]
    assert records == [
        ("intake", True),
        ("ask", False),
        ("clinical", True),
        ("credit", True),
        ("escalate", False),
        ("decline", False),
        ("plan", True),
        ("comply", True),
        ("explain", True),
    ]
    seen = replay(events)
    assert seen.ran_source == "recorded"
    assert seen.ran == {"intake", "clinical", "credit", "plan", "comply", "explain"}


def test_an_ask_step_that_asked_nothing_still_ran(tmp_path: Path) -> None:
    """As on dev (dev-p-5 dev-008): Intake found a slot missing, the ask step ran, and Intake
    reported without a question."""
    task = _task("plain")
    intake = _intake(task)
    reported = intake[1][0][1]
    missing: Turn = [("report_intake", reported | {"missing": ["due_day_of_month"]})]
    llm = RoleScript(
        {
            INTAKE: [intake[0], missing],
            ASK: [[("report_intake", reported)]],
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    events = run_task(MultiAgent(), task, WORLD, llm)
    assert "ask" in replay(events).ran
    path = tmp_path / "trace.jsonl"
    write_trace(path, events)
    assert read_trace(path) == events


def test_an_escalation_with_no_plan_leaves_the_red_flag_step_unrun() -> None:
    task = _task("conflict")
    report: Turn = [("report_plan", {"plan_id": None, "conflict": list(task.expected.core)})]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: [_solve(task, "unused")[0], report],
            EXPLAINER: _explain("Bir danışmanımız sizinle iletişime geçecektir."),
        }
    )
    seen = replay(run_task(MultiAgent(feedback=False), task, WORLD, llm))
    assert seen.end.outcome is not None and seen.end.outcome.action == "escalate"
    assert "escalate" not in seen.ran and "plan" in seen.ran


def test_a_trace_without_step_records_is_marked_as_inferred() -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )
    events = run_task(MultiAgent(), task, WORLD, llm)
    older = replay([e for e in events if not isinstance(e, GraphStep)])
    assert older.ran_source == "inferred"
    assert older.ran == {"intake", "clinical", "credit", "plan", "comply", "explain"}
