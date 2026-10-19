"""AS-7: the replay viewer shows a run's case, with its graph, steps, feedback loop and
decision (Streamlit AppTest, on a scripted run written to a temporary runs folder)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest
from support.agents import DEV, WORLD, RoleScript, _clinical, _explain, _intake, _solve, _task
from support.outcomes import report_of

from medivade.agents.orchestrator import ORCHESTRATOR, orchestrate
from medivade.agents.system import CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.baselines.notools import SYSTEM as NOTOOLS
from medivade.baselines.notools import NoTools
from medivade.evaluation.scoring import Score, score
from medivade.llm.types import JsonObject
from medivade.replay import replay
from medivade.runner import run_task
from medivade.trace import GraphStep, read_trace, write_trace

APP = Path(__file__).resolve().parents[2] / "src" / "medivade" / "ui" / "app.py"


def _runs(tmp_path: Path) -> tuple[Path, Score, int]:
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
    events = run_task(MultiAgent(), task, WORLD, llm)
    run_dir = tmp_path / "dev-scripted"
    write_trace(run_dir / "traces" / f"{task.case.task_id}-r0.jsonl", events)
    scored = score(events, task, WORLD)
    (run_dir / "scores.jsonl").write_text(scored.model_dump_json() + "\n")
    return tmp_path, scored, len(replay(events).turns)


def _app(root: Path, page: str = "screens/replay.py") -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=60)
    app.session_state["runs_folder"] = str(root)
    app.run()
    return app.switch_page(page).run()


def test_the_viewer_shows_a_cases_graph_steps_loop_and_decision(tmp_path: Path) -> None:
    root, scored, turns = _runs(tmp_path)
    app = _app(root)
    assert not app.exception
    assert app.title[0].value == "Replay"
    assert app.subheader[0].value == f"{scored.task_id} · row P-plan"
    assert [tab.label for tab in app.tabs] == ["Plan graph", "Steps", "Feedback loop", "Decision"]
    assert len(app.get("graphviz_chart")) == 1
    assert any(
        c.value.endswith("Green: the step ran; grey: skipped or not reached.") for c in app.caption
    )
    assert len(app.main.expander) == turns
    loop = [m.value for m in app.markdown if m.value.startswith(":")]
    assert loop[2].startswith(":orange[**Patient counters**] `plan-3`")
    assert loop[-1].startswith(":green[**Patient accepts**] `plan-4`")
    assert [m.label for m in app.metric][:3] == ["Decision", "Expected", "Result"]
    shown = {m.label: m.value for m in app.metric}
    assert shown["Decision"] == scored.action and shown["Expected"] == scored.expected_action
    assert shown["Result"] == ("success" if scored.success else "failed")
    assert len(app.dataframe) == 2


def test_the_viewer_says_so_when_there_is_no_run(tmp_path: Path) -> None:
    app = _app(tmp_path)
    assert not app.exception
    assert app.info[0].value == f"No run with traces under {tmp_path}."


def test_a_run_whose_orchestrator_gave_no_valid_graph_says_so(tmp_path: Path) -> None:
    task = _task("plain")
    refused: JsonObject = {"steps": [{"id": "a", "type": "intake"}]}
    llm = RoleScript({ORCHESTRATOR: [[("emit_graph", refused)], [("emit_graph", refused)]]})
    events = run_task(MultiAgent(row="P", graph=orchestrate), task, WORLD, llm)
    write_trace(tmp_path / "dev-p" / "traces" / f"{task.case.task_id}-r0.jsonl", events)
    app = _app(tmp_path)
    assert not app.exception
    assert app.error[0].value.startswith("The run ended without a decision: gave_up.")
    assert app.error[1].value == "The orchestrator gave no valid task graph, so the run stopped."
    assert [w.value for w in app.warning] == [
        "A graph the schema refused: Value error, a graph ends with its one explain step"
    ] * 2


def test_a_plan_made_without_tools_is_not_called_no_plan(tmp_path: Path) -> None:
    task = next(t for t in DEV if t.kind == "plain" and t.expected.solution is not None)
    report = report_of(task, WORLD) | {"explanation": "Plan ![x](http://example.com/a.png)"}
    llm = RoleScript({NOTOOLS: [[("submit_case", report)]]})
    events = run_task(NoTools(), task, WORLD, llm)
    write_trace(tmp_path / "dev-notools" / "traces" / f"{task.case.task_id}-r0.jsonl", events)
    app = _app(tmp_path)
    assert not app.exception
    assert [i.value for i in app.info] == [
        "Row NoTools has no task graph: one agent, or fixed code, runs the case.",
        "Row NoTools made its plan without a plan tool, so the trace holds no feedback loop. "
        "The plan is under Decision.",
        "Plan !\\[x](http://example.com/a.png)",
    ]


def test_a_trace_without_step_records_says_its_colours_are_inferred(tmp_path: Path) -> None:
    root, scored, _ = _runs(tmp_path)
    path = root / "dev-scripted" / "traces" / f"{scored.task_id}-r0.jsonl"
    write_trace(path, [e for e in read_trace(path) if not isinstance(e, GraphStep)])
    app = _app(root)
    assert not app.exception
    assert any("an inference, which can be wrong" in c.value for c in app.caption)


def _escalated(root: Path) -> None:
    from medivade.outcome import Outcome
    from medivade.trace import End, Event, Start

    flags = next(t for t in DEV if t.kind == "red_flag").expected.red_flags
    for task_id, outcome in (
        (
            "dev-002",
            Outcome(action="escalate", red_flags=flags, explanation="A physician will look."),
        ),
        ("dev-003", Outcome(action="escalate", explanation="An advisor will call.")),
    ):
        events: list[Event] = [
            Start(row="P", task_id=task_id, run=0, engine=None),
            End(stop="submitted", outcome=outcome, questions=0),
        ]
        write_trace(root / "dev-p-1" / "traces" / f"{task_id}-r0.jsonl", events)


def test_the_review_queue_records_an_override_only_with_a_note(tmp_path: Path) -> None:
    _escalated(tmp_path)
    app = _app(tmp_path, "screens/review.py")
    assert not app.exception
    assert app.title[0].value == "Review queue"
    assert app.selectbox(key="review_case").options == [
        "dev-002-r0 · red flag: a physician should see it",
        "dev-003-r0 · no plan was found",
    ]
    override = next(b for b in app.button if b.label == "Override it")
    override.click().run()
    assert app.error[0].value == "An override needs a note that says why."
    log = tmp_path / "review" / "decisions.jsonl"
    assert not log.exists()
    app.text_area(key="note-dev-p-1-dev-002-r0").input("The red flag was misread.")
    next(b for b in app.button if b.label == "Override it").click().run()
    assert not app.exception
    from medivade.review import decisions

    assert [(d.case, d.verdict) for d in decisions(log)] == [("dev-002-r0", "overridden")]
    assert app.selectbox(key="review_case").options == ["dev-003-r0 · no plan was found"]
