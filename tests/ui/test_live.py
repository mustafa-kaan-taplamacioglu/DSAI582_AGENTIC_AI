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
from medivade.agents.system import ASK, CLINICAL, EXPLAINER, INTAKE, PLANNER
from medivade.groundtruth import Task, load_tasks
from medivade.human import HumanPatient
from medivade.llm.errors import BudgetExceeded
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse
from medivade.session import LLM
from medivade.trace import ToolStep, read_trace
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
            EXPLAINER: _explain("Planınız hazırdır."),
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
                [("patient_ask", {"about": "monthly_budget_kurus", "question_tr": "Aylık kaç $?"})],
                [("report_intake", told | {"missing": []})],
            ],
            CLINICAL: _clinical(TASK),
            PLANNER: _solve(TASK, "plan-3"),
            EXPLAINER: _explain("Planınız $ cinsinden değil, TL ile hazırdır."),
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
    monkeypatch.setattr(live, "make_llm", lambda: script)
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
    monkeypatch.setattr(live, "make_llm", lambda: script)
    app = _until(_start(tmp_path, "I answer as the patient"), "P asks:")
    assert "**P asks:** Aylık kaç \\$?" in _texts(app)
    app = _click(app, "Send")
    assert "Write an answer to the question." in [e.value for e in app.error]
    app.text_input(key="sample_talk-words").input("Ayda 2.000 TL, $ değil.")
    app = _until(_click(app, "Send"), "P offers a plan")
    app.text_input(key="sample_talk-words").input("Kabul.")
    app = _until(_click(app, "Accept"), "not scored")
    assert not app.exception
    trace = next(tmp_path.glob("live-*/traces/*.jsonl"))
    replies = [
        e.event.result
        for e in read_trace(trace)
        if isinstance(e, ToolStep) and e.event.name == "patient_ask"
    ]
    assert replies == [
        {"answer_tr": "Ayda 2.000 TL, $ değil."},
        {"decision": "accept", "reply_tr": "Kabul."},
    ]
    assert "**Accept.** Kabul." in _texts(app)
    assert "Ayda 2.000 TL, \\$ değil." in _texts(app)
    assert "Planınız \\$ cinsinden değil, TL ile hazırdır." in _texts(app)


def test_a_new_case_is_written_and_talked_through_with_p(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _script(EXAMPLE, _solve(EXAMPLE, "plan-3", down_budget_tl=None))
    monkeypatch.setattr(live, "make_llm", lambda: script)
    app = _click(_page(tmp_path, "screens/new_case.py"), "Fill in an example")
    assert app.text_area(key="new_request").value == EXAMPLE.case.request_tr
    app = _until(_click(app, "Send to P"), "P offers a plan")
    assert EXAMPLE.case.request_tr in _texts(app)
    app = _until(_click(app, "Accept"), "Trace written to")
    assert not app.exception
    assert len(list(tmp_path.glob("live-*/traces/custom-*-r0.jsonl"))) == 1
    assert "not scored" in " ".join(_texts(app))


class _Spent:
    """A model whose live budget is spent: the guard refuses the first call."""

    def complete(self, request: LLMRequest) -> LLMResponse:
        raise BudgetExceeded("total would reach $2.0007651 > $2.00 (live)")


def test_a_failed_run_shows_its_error_with_the_dollar_signs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live, "make_llm", _Spent)
    app = _until(_start(tmp_path, "Simulated patient"), "The live run failed")
    assert app.error[0].value == (
        r"The live run failed: BudgetExceeded: total would reach \$2.0007651 > \$2.00 (live)"
    )


def test_a_reply_after_p_stopped_waiting_is_not_taken_and_the_page_says_why(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script: LLM = _asking_script()
    monkeypatch.setattr(live, "make_llm", lambda: script)
    monkeypatch.setattr(HumanPatient.__init__, "__defaults__", (1.0,))
    app = _until(_start(tmp_path, "I answer as the patient"), "P asks:")
    for _ in range(100):
        if list(tmp_path.glob("live-*/traces/*.jsonl")):
            break
        time.sleep(0.1)
    app.text_input(key="sample_talk-words").input("Ayda 2.000 TL.")
    app = _click(app, "Send")
    assert not any("Ayda 2.000 TL." in t for t in _texts(app))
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
