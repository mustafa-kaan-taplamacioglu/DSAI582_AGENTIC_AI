"""AS-7: the app's live pages. Sample cases run P on a dev case with the simulated patient or a
person; New case lets a person write a case and talk to P; both refuse what they must not run.
A scripted LLM stands in for the model, so no test calls the API."""

import json
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from support.agents import DEV, WORLD, RoleScript, Turn, _clinical, _explain, _intake, _solve, _task

from medivade.agents.graph import FIXED
from medivade.agents.orchestrator import ORCHESTRATOR
from medivade.agents.system import ASK, CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.groundtruth import Task, load_tasks
from medivade.human import HumanPatient
from medivade.llm import BudgetGuard, load_engines
from medivade.llm.errors import BudgetExceeded
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse, Message
from medivade.session import LLM
from medivade.trace import GraphStep, Start, ToolStep, read_trace
from medivade.ui import live

APP = Path(__file__).resolve().parents[2] / "src" / "medivade" / "ui" / "app.py"
TASK = _task("plain")
LABEL = f"{TASK.case.task_id} · {TASK.split} · {TASK.kind}"
EXAMPLE = next(t for t in DEV if t.case.task_id == "dev-002")
"""The New case page's example, a conflict: the plan that drops the down budget is offered."""


def _script(task: Task = TASK, planner: list[Turn] | None = None) -> RoleScript:
    graph: JsonObject = json.loads(FIXED.model_dump_json())
    return RoleScript(
        {
            ORCHESTRATOR: [[("emit_graph", graph)]],
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: planner or _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )


def _asking_script() -> RoleScript:
    """Intake leaves the monthly budget out, so the ask step questions the patient. The question
    and the explanation carry a dollar sign, which the chat must show as text, not maths."""
    graph: JsonObject = json.loads(FIXED.model_dump_json())
    intake = _intake(TASK)
    told = dict(intake[1][0][1])
    first = told | {"monthly_budget_tl": None, "missing": ["monthly_budget_kurus"]}
    return RoleScript(
        {
            ORCHESTRATOR: [[("emit_graph", graph)]],
            INTAKE: [intake[0], [("report_intake", first)]],
            ASK: [
                [("patient_ask", {"about": "monthly_budget_kurus", "question": "How much $?"})],
                [("report_intake", told | {"missing": []})],
            ],
            CLINICAL: _clinical(TASK),
            PLANNER: _solve(TASK, "plan-3"),
            EXPLAINER: _explain("Your plan is ready in TL, not in $."),
        }
    )


def _page(root: Path, page: str) -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=60)
    app.session_state["runs_folder"] = str(root)
    app.run()
    return app.switch_page(page).run()


def _start(root: Path, patient: str) -> AppTest:
    app = _page(root, "screens/samples.py")
    app.selectbox(key="live_case").set_value(LABEL)
    app.radio(key="live_patient").set_value(patient)
    return app.button(key="live_start").click().run()


def _texts(app: AppTest) -> list[str]:
    return (
        [m.value for m in app.markdown]
        + [c.value for c in app.caption]
        + [e.value for e in app.error]
    )


def _until(app: AppTest, seen: str) -> AppTest:
    for _ in range(100):
        if any(seen in t for t in _texts(app)):
            return app
        time.sleep(0.1)
        app.run()
    raise AssertionError(f"never saw {seen!r}; last: {_texts(app)}")


def _click(app: AppTest, label: str) -> AppTest:
    return next(b for b in app.button if b.label == label).click().run()


def test_a_sample_case_with_the_simulated_patient_is_run_and_scored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _script()
    monkeypatch.setattr(live, "make_llm", lambda engine: script)
    app = _until(_start(tmp_path, "Simulated patient"), "Trace written to")
    assert not app.exception
    assert any(t.startswith("**Offer:") for t in _texts(app))
    app.toggle[0].set_value(True).run()
    assert app.subheader[0].value == f"{TASK.case.task_id} · row P"
    assert {m.label: m.value for m in app.metric}["Result"] == "success"
    traces = list(tmp_path.glob("live-*/traces/*.jsonl"))
    assert [t.name for t in traces] == [f"{TASK.case.task_id}-r0.jsonl"]


def test_a_person_answers_a_question_then_accepts_the_offer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _asking_script()
    monkeypatch.setattr(live, "make_llm", lambda engine: script)
    app = _until(_start(tmp_path, "I answer as the patient"), "P asks:")
    assert "**P asks:** How much \\$?" in _texts(app)
    app = _click(app, "Send")
    assert "Write an answer to the question." in [e.value for e in app.error]
    app.text_input(key="sample_talk-words").input("2,000 TL a month, not $.")
    app = _until(_click(app, "Send"), "P offers a plan")
    app.text_input(key="sample_talk-words").input("I accept.")
    app = _until(_click(app, "Accept"), "not scored")
    assert not app.exception
    trace = next(tmp_path.glob("live-*/traces/*.jsonl"))
    replies = [
        e.event.result
        for e in read_trace(trace)
        if isinstance(e, ToolStep) and e.event.name == "patient_ask"
    ]
    assert replies == [
        {"answer": "2,000 TL a month, not $."},
        {"decision": "accept", "reply": "I accept."},
    ]
    assert "**Accept.** I accept." in _texts(app)
    assert "2,000 TL a month, not \\$." in _texts(app)
    assert "Your plan is ready in TL, not in \\$." in _texts(app)


def test_a_new_case_is_written_and_talked_through_with_p(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _script(EXAMPLE, _solve(EXAMPLE, "plan-3", down_budget_tl=None))
    monkeypatch.setattr(live, "make_llm", lambda engine: script)
    app = _click(_page(tmp_path, "screens/new_case.py"), "Fill in an example")
    assert app.text_area(key="new_request").value == EXAMPLE.case.request
    app = _until(_click(app, "Send to P"), "P offers a plan")
    assert EXAMPLE.case.request in _texts(app)
    app = _until(_click(app, "Accept"), "Trace written to")
    assert not app.exception
    assert len(list(tmp_path.glob("live-*/traces/custom-*-r0.jsonl"))) == 1
    assert "not scored" in " ".join(_texts(app))


def test_a_sample_case_runs_on_the_model_the_person_picks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B3 (plan/feedback-clarity.md): the picked model builds the client and is the one the
    trace records; the page names it at the end."""
    script: LLM = _script()
    picked: list[str] = []

    def make(engine: str) -> LLM:
        picked.append(engine)
        return script

    monkeypatch.setattr(live, "make_llm", make)
    app = _page(tmp_path, "screens/samples.py")
    assert app.selectbox(key="live_engine").value == "haiku-5-5"
    app.selectbox(key="live_case").set_value(LABEL)
    app.selectbox(key="live_engine").set_value("glm-5-3-flash")
    app = _until(app.button(key="live_start").click().run(), "Trace written to")
    assert not app.exception
    assert picked == ["glm-5-3-flash"]
    start = read_trace(next(tmp_path.glob("live-*/traces/*.jsonl")))[0]
    assert isinstance(start, Start)
    assert start.engine == "glm-5-3-flash"
    assert any(c.startswith("Model: GLM-5.3-Flash (OpenRouter).") for c in _texts(app))


def test_a_sample_case_runs_the_fixed_pipeline_when_the_person_picks_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fixed pipeline runs P-plan's graph, with no call to the Orchestrator, and the trace
    and the page say so; P's per-case graph stays the default."""
    script = _script()
    monkeypatch.setattr(live, "make_llm", lambda engine: script)
    app = _page(tmp_path, "screens/samples.py")
    assert app.radio(key="live_row").value == "P"
    app.selectbox(key="live_case").set_value(LABEL)
    app.radio(key="live_row").set_value("P-plan")
    app = _until(app.button(key="live_start").click().run(), "Trace written to")
    assert not app.exception
    events = read_trace(next(tmp_path.glob("live-*/traces/*.jsonl")))
    assert isinstance(events[0], Start)
    assert events[0].row == "P-plan"
    assert [e.id for e in events if isinstance(e, GraphStep)] == [s.id for s in FIXED.steps]
    assert any("Task graph: The fixed pipeline (P-plan)." in c for c in _texts(app))
    with pytest.raises(live.NotLive, match="not a row"):
        live.LiveRun.of_task(TASK, WORLD, script, None, tmp_path, row="S")


def test_the_local_models_client_repairs_two_slips_and_no_other_model_is_wrapped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The local model's commonest invalid arguments in the study: None or null as a word, and
    a name in a second pair of quotes. Other text is left alone, and only the local model's
    client repairs anything."""
    arguments: JsonObject = {
        "avoid_product": "None",
        "finish_by_day": "null",
        "product": '"card"',
        "relaxed": ['"down_budget_kurus"'],
        "question": "Kept as it is.",
    }
    script = RoleScript({"Repair": [[("plan_solve", arguments)]]})
    request = LLMRequest(
        system="Repair this", messages=(Message(role="user", text="go"),), max_output_tokens=10
    )
    call = live.Lenient(script).complete(request).message.tool_calls[0]
    assert call.arguments == {
        "avoid_product": None,
        "finish_by_day": None,
        "product": "card",
        "relaxed": ["down_budget_kurus"],
        "question": "Kept as it is.",
    }
    assert isinstance(live.real_llm(live.LOCAL), live.Lenient)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-test-value")
    assert not isinstance(live.real_llm("haiku-5-5"), live.Lenient)


def test_every_live_model_has_a_ceiling_in_the_live_budget_and_no_other_model_runs() -> None:
    """The guard refuses a provider with no ceiling, so each model on the list needs one; a
    model off the list is refused before any client is built."""
    engines = load_engines(Path("engines.toml"))
    ceilings = BudgetGuard.from_file(live.BUDGET).config.providers
    assert len(live.ENGINES) == 7
    assert {engines[name].provider for name in live.ENGINES} <= set(ceilings)
    with pytest.raises(live.NotLive, match="not one of the models"):
        live.real_llm("gemma-4-31b")


class _Spent:
    """A model whose live budget is spent: the guard refuses the first call."""

    def complete(self, request: LLMRequest) -> LLMResponse:
        raise BudgetExceeded("total would reach $2.0007651 > $2.00 (live)")


def test_a_failed_run_shows_its_error_with_the_dollar_signs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live, "make_llm", lambda engine: _Spent())
    app = _until(_start(tmp_path, "Simulated patient"), "The live run failed")
    assert app.error[0].value == (
        r"The live run failed: BudgetExceeded: total would reach \$2.0007651 > \$2.00 (live)"
    )


def test_a_reply_after_p_stopped_waiting_is_not_taken_and_the_page_says_why(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _asking_script()
    monkeypatch.setattr(live, "make_llm", lambda engine: script)
    monkeypatch.setattr(HumanPatient.__init__, "__defaults__", (1.0,))
    app = _until(_start(tmp_path, "I answer as the patient"), "P asks:")
    for _ in range(100):
        if list(tmp_path.glob("live-*/traces/*.jsonl")):
            break
        time.sleep(0.1)
    app.text_input(key="sample_talk-words").input("2,000 TL a month.")
    app = _click(app, "Send")
    assert not any("2,000 TL a month." in t for t in _texts(app))
    assert any("no reply from the patient in 1 s" in e.value for e in app.error)


def test_without_an_approved_budget_a_live_run_does_not_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live, "BUDGET", tmp_path / "budget.live.toml")
    app = _start(tmp_path, "Simulated patient")
    assert app.error[0].value.startswith("Cannot start a live run: no approved live budget")
    assert not list(tmp_path.glob("live-*"))


def test_live_runs_take_dev_and_pilot_tasks_and_written_cases_only(tmp_path: Path) -> None:
    app = _page(tmp_path, "screens/samples.py")
    splits = {label.split(" · ")[1] for label in app.selectbox(key="live_case").options}
    assert splits == {"dev", "pilot"}
    test_task = load_tasks(Path("data/tasks/test.jsonl"))[0]
    with pytest.raises(live.NotLive, match="test task"):
        live.LiveRun.of_task(test_task, WORLD, _script(), None, tmp_path)
    with pytest.raises(live.NotLive, match="not a written case"):
        live.LiveRun.of_case(test_task.case, WORLD, _script(), HumanPatient(), tmp_path)
    with pytest.raises(live.NotLive, match="test task"):
        live.LiveRun(test_task.case, WORLD, _script(), HumanPatient(), tmp_path, test_task)
    with pytest.raises(live.NotLive, match="not a written case"):
        live.LiveRun(test_task.case, WORLD, _script(), HumanPatient(), tmp_path)
    with pytest.raises(live.NotLive, match="not the case of"):
        live.LiveRun(test_task.case, WORLD, _script(), HumanPatient(), tmp_path, TASK)
    assert not list(tmp_path.glob("live-*"))


def test_two_live_runs_of_one_task_keep_two_traces(tmp_path: Path) -> None:
    first = live.LiveRun.of_task(TASK, WORLD, _script(), None, tmp_path)
    second = live.LiveRun.of_task(TASK, WORLD, _script(), None, tmp_path)
    for run in (first, second):
        while not run.done:
            time.sleep(0.05)
    out = first.trace.parent
    assert sorted(p.name for p in out.iterdir()) == [
        f"{TASK.case.task_id}-r0.jsonl",
        f"{TASK.case.task_id}-r1.jsonl",
    ]


def test_live_runs_are_forgiving_and_the_evaluations_rows_are_not() -> None:
    from medivade.cli import make_arm

    assert [(a.row, a.forgiving) for a in map(live.live_arm, live.ROWS)] == [
        ("P", True),
        ("P-plan", True),
    ]
    task = DEV[0]
    for row in ("P", "P-plan", "P-feedback", "P-solver"):
        arm = make_arm(row, task)
        assert isinstance(arm, MultiAgent) and arm.forgiving is False


def test_the_fixed_pipeline_is_the_local_models_default_and_p_the_others(tmp_path: Path) -> None:
    app = _page(tmp_path, "screens/samples.py")
    assert app.radio(key="live_row").value == "P"
    app.selectbox(key="live_engine").set_value(live.LOCAL)
    app = app.run()
    assert not app.exception
    assert app.radio(key="live_row_local").value == "P-plan"
    app.selectbox(key="live_engine").set_value("gpt-6-luna")
    app = app.run()
    assert app.radio(key="live_row").value == "P"
