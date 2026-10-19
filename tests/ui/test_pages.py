"""AS-7: the Overview and Results pages show what report.json holds, and Replay opens on P's
first test run. These read the committed results under runs/."""

import ast
from pathlib import Path

from streamlit.runtime.scriptrunner.magic import add_magic
from streamlit.testing.v1 import AppTest

from medivade.evaluation.latex import Results

APP = Path(__file__).resolve().parents[2] / "src" / "medivade" / "ui" / "app.py"
REPORT = Path("runs/results/test-v1/report.json")


def _page(page: str | None = None) -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=60)
    app.session_state["runs_folder"] = "runs"
    app.run()
    return app.switch_page(page).run() if page else app


def _results() -> Results:
    return Results.model_validate_json(REPORT.read_text())


def test_no_page_folder_streamlit_would_read_as_its_own_navigation() -> None:
    """Streamlit runs a `pages/` folder beside the entry script as its old page system until
    st.navigation has run once, so a first visit to /results showed file names and no sidebar."""
    assert not (APP.parent / "pages").exists()
    assert {p.name for p in (APP.parent / "screens").glob("*.py")} >= {"overview.py", "review.py"}


def _drawn(path: Path) -> list[int]:
    """The lines whose bare expression Streamlit's magic would draw on the page."""
    tree: ast.Module = add_magic(path.read_text(), str(path))
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute) and node.attr == "transparent_write"
    ]


def test_no_page_script_draws_a_stray_string() -> None:
    assert _drawn(APP) == []
    for path in sorted((APP.parent / "screens").glob("*.py")):
        assert _drawn(path) == [], path.name


def test_the_app_opens_on_the_overview_with_the_headline_results() -> None:
    app = _page()
    assert not app.exception
    assert app.title[0].value == "Medivade"
    rows = {r.row: r for r in _results().report.rows}
    shown = {m.label: m.value for m in app.metric}
    p, s = rows["P"].success, rows["S"].success
    assert shown["P, the multi-agent system"] == f"{100 * p.successes / p.n:.1f}%"
    assert shown["S, one ReAct agent"] == f"{100 * s.successes / s.n:.1f}%"
    assert len(app.get("graphviz_chart")) == 1


def test_the_results_page_shows_every_row_as_report_json_has_it() -> None:
    app = _page("screens/results.py")
    assert not app.exception
    report = _results().report
    table = app.dataframe[0].value
    solved = dict(zip(table["row"], table["solved"], strict=True))
    assert solved == {r.row: f"{r.success.successes}/{r.success.n}" for r in report.rows}
    vs = {c.other: c for c in report.comparisons}
    shown = dict(zip(table["row"], table["McNemar p"], strict=True))
    assert shown["S"] == f"{vs['S'].p:.3f}" and shown["P"] == "-"


def test_replay_and_review_open_on_ps_first_test_run() -> None:
    replay = _page("screens/replay.py")
    assert not replay.exception
    assert replay.selectbox(key="replay_run").value == "test-p-r0"
    review = _page("screens/review.py")
    assert not review.exception
    assert review.selectbox(key="review_run").value == "test-p-r0"
