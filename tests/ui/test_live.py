"""AS-7: live mode runs P on a dev case from the app, with the simulated patient or a person
answering in its place, and refuses what it must not run. A scripted LLM stands in for the
model, so no test calls the API."""

import json
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from support.agents import WORLD, RoleScript, _clinical, _explain, _intake, _solve, _task

from medivade.agents.graph import FIXED
from medivade.agents.orchestrator import ORCHESTRATOR
from medivade.agents.system import ASK, CLINICAL, EXPLAINER, INTAKE, PLANNER
from medivade.groundtruth import load_tasks
from medivade.llm.types import JsonObject
from medivade.session import LLM
from medivade.trace import ToolStep, read_trace
from medivade.ui import live

APP = Path(__file__).resolve().parents[2] / "src" / "medivade" / "ui" / "app.py"
TASK = _task("plain")
LABEL = f"{TASK.case.task_id} · {TASK.split} · {TASK.kind}"


def _script() -> RoleScript:
    graph: JsonObject = json.loads(FIXED.model_dump_json())
    return RoleScript(
        {
            ORCHESTRATOR: [[("emit_graph", graph)]],
            INTAKE: _intake(TASK),
            CLINICAL: _clinical(TASK),
            PLANNER: _solve(TASK, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )


def _start(root: Path, patient: str) -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=60)
    app.session_state["runs_folder"] = str(root)
    app.session_state["mode"] = "Live"
    app.run()
    app.selectbox(key="live_case").set_value(LABEL)
    app.radio(key="live_patient").set_value(patient)
    return app.button(key="live_start").click().run()


def _until(app: AppTest, seen: str) -> AppTest:
    for _ in range(100):
        texts = [m.value for m in app.markdown] + [c.value for c in app.caption]
        texts += [e.value for e in app.error]
        if any(seen in t for t in texts):
            return app
        time.sleep(0.1)
        app.run()
    raise AssertionError(f"never saw {seen!r}")


def test_a_live_run_with_the_simulated_patient_shows_its_trace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _script()
    monkeypatch.setattr(live, "make_llm", lambda: script)
    app = _until(_start(tmp_path, "Simulated patient"), "Trace written to")
    assert not app.exception
    assert [t.value for t in app.title] == ["Live run", f"{TASK.case.task_id} · row P"]
    traces = list((tmp_path).glob("live-*/traces/*.jsonl"))
    assert [t.name for t in traces] == [f"{TASK.case.task_id}-r0.jsonl"]


def test_a_person_in_the_patients_place_accepts_the_offer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _script()
    monkeypatch.setattr(live, "make_llm", lambda: script)
    app = _until(_start(tmp_path, "I answer as the patient"), "P offers a plan")
    app.radio(key="live_decision").set_value("Accept")
    app.text_input(key="live_words").input("Uygun, kabul ediyorum.")
    app.button[0].click().run()
    app = _until(app, "Trace written to")
    assert not app.exception
    trace = next(tmp_path.glob("live-*/traces/*.jsonl")).read_text()
    assert "Uygun, kabul ediyorum." in trace


def test_without_an_approved_budget_a_live_run_does_not_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live, "BUDGET", tmp_path / "budget.live.toml")
    app = _start(tmp_path, "Simulated patient")
    assert app.error[0].value.startswith("Cannot start a live run: no approved live budget")
    assert not list(tmp_path.glob("live-*"))


def test_live_mode_offers_dev_and_pilot_cases_and_refuses_a_test_task(tmp_path: Path) -> None:
    app = AppTest.from_file(str(APP), default_timeout=60)
    app.session_state["runs_folder"] = str(tmp_path)
    app.session_state["mode"] = "Live"
    app.run()
    splits = {label.split(" · ")[1] for label in app.selectbox(key="live_case").options}
    assert splits == {"dev", "pilot"}
    test_task = load_tasks(Path("data/tasks/test.jsonl"))[0]
    with pytest.raises(live.NotLive, match="test task"):
        live.LiveRun(test_task, WORLD, _script(), None, tmp_path)


def _asking_script() -> RoleScript:
    """Intake leaves the monthly budget out, so the ask step questions the patient."""
    graph: JsonObject = json.loads(FIXED.model_dump_json())
    intake = _intake(TASK)
    told = dict(intake[1][0][1])
    first = told | {"monthly_budget_tl": None, "missing": ["monthly_budget_kurus"]}
    return RoleScript(
        {
            ORCHESTRATOR: [[("emit_graph", graph)]],
            INTAKE: [intake[0], [("report_intake", first)]],
            ASK: [
                [("patient_ask", {"about": "monthly_budget_kurus", "question_tr": "Aylık?"})],
                [("report_intake", told | {"missing": []})],
            ],
            CLINICAL: _clinical(TASK),
            PLANNER: _solve(TASK, "plan-3"),
            EXPLAINER: _explain("Planınız hazırdır."),
        }
    )


def test_a_person_answers_a_question_then_must_choose_on_the_offer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _asking_script()
    monkeypatch.setattr(live, "make_llm", lambda: script)
    app = _until(_start(tmp_path, "I answer as the patient"), "P asks:")
    assert all(r.key != "live_decision" for r in app.radio)
    app.text_input(key="live_words").input("Ayda 2.000 TL.")
    app.button[0].click().run()
    app = _until(app, "P offers a plan")
    assert app.text_input(key="live_words").value == ""
    app.button[0].click().run()
    assert app.error[0].value == "Choose accept, counter or reject."
    app.radio(key="live_decision").set_value("Accept")
    app.text_input(key="live_words").input("Kabul.")
    app.button[0].click().run()
    app = _until(app, "not scored")
    trace = next(tmp_path.glob("live-*/traces/*.jsonl"))
    replies = [
        e.event.result
        for e in read_trace(trace)
        if isinstance(e, ToolStep) and e.event.name == "patient_ask"
    ]
    assert replies == [
        {"answer_tr": "Ayda 2.000 TL."},
        {"decision": "accept", "reply_tr": "Kabul."},
    ]


def test_two_live_runs_of_one_task_keep_two_traces(tmp_path: Path) -> None:
    first = live.LiveRun(TASK, WORLD, _script(), None, tmp_path)
    second = live.LiveRun(TASK, WORLD, _script(), None, tmp_path)
    for run in (first, second):
        while not run.done:
            time.sleep(0.05)
    out = first.trace.parent
    assert sorted(p.name for p in out.iterdir()) == [
        f"{TASK.case.task_id}-r0.jsonl",
        f"{TASK.case.task_id}-r1.jsonl",
    ]
