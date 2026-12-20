"""AS-7: the Overview and Results pages show what report.json holds, and Replay opens on P's
first test run. Overview and Results read the committed results under runs/; Replay and Review
read scripted traces in a temporary folder, since traces are not in git."""

import ast
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd
from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
from streamlit.runtime.scriptrunner.magic import add_magic
from streamlit.testing.v1 import AppTest
from support.agents import WORLD, RoleScript, _clinical, _explain, _intake, _solve, _task

from medivade.agents.system import CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.evaluation.latex import ORDER, Results
from medivade.evaluation.taxonomy import STAGES
from medivade.runner import run_task
from medivade.trace import write_trace
from medivade.ui.views import COLUMN_KEY, ROW_KEY, ollama_models, plain, setup_rows

APP = Path(__file__).resolve().parents[2] / "src" / "medivade" / "ui" / "app.py"
REPORT = Path("runs/results/test-v2/report.json")


def _page(page: str | None = None, root: Path = Path("runs")) -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=60)
    app.session_state["runs_folder"] = str(root)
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
    report = _results().report
    rows = {r.row: r for r in report.rows}
    vs = {c.other: c for c in report.comparisons}

    def pct(row: str) -> str:
        return f"{100 * rows[row].success.successes / rows[row].success.n:.1f}%"

    assert [(m.label, m.value, m.delta) for m in app.metric] == [
        ("P, the multi-agent system", pct("P"), ""),
        ("S, one ReAct agent", pct("S"), ""),
        ("A fixed pipeline", pct("P-plan"), "-3.0 pts, not significant"),
        ("Without the feedback loop", pct("P-feedback"), "-17.5 pts"),
        ("Without the solver", pct("P-solver"), "-55.0 pts"),
    ]
    s = vs["S"]
    summary = next(c.value for c in app.caption if c.value.startswith("P solved"))
    assert summary.startswith(
        f"P solved {rows['P'].success.successes} of 200 tasks and S "
        f"{rows['S'].success.successes}: a difference of {100 * s.difference:+.1f} points "
        f"(95% CI {100 * s.interval.low:+.1f} to {100 * s.interval.high:+.1f}), exact McNemar "
        f"p = {s.p:.2f}, so not significant."
    )
    faithful = next(c.value for c in app.caption if c.value.startswith("P and S solve"))
    assert (
        f"in {100 * (rows['P'].faithful_rate or 0):.1f}% of cases, against "
        f"{100 * (rows['S'].faithful_rate or 0):.1f}% for S." in faithful
    )
    assert len(app.get("graphviz_chart")) == 1


def test_the_overview_says_significant_when_p_is_below_the_level(tmp_path: Path) -> None:
    found = _results()
    comparisons = [
        c.model_copy(update={"p": 0.01, "p_holm": 0.01}) if c.other in {"S", "P-plan"} else c
        for c in found.report.comparisons
    ]
    changed = found.model_copy(
        update={"report": found.report.model_copy(update={"comparisons": comparisons})}
    )
    path = tmp_path / "results" / "test-v2" / "report.json"
    path.parent.mkdir(parents=True)
    path.write_text(changed.model_dump_json())
    app = _page(root=tmp_path)
    assert not app.exception
    summary = next(c.value for c in app.caption if c.value.startswith("P solved"))
    assert "exact McNemar p = 0.01, so significant." in summary
    assert {m.label: m.delta for m in app.metric}["A fixed pipeline"] == "-3.0 pts"


def test_start_here_lists_each_page_links_the_others_and_keys_every_row() -> None:
    """B1 (plan/feedback-clarity.md): the Overview links the guide, and the guide names every
    other page of the menu, links the five a first visit uses, and keys every row."""
    assert [link.proto.page for link in _page().get("page_link")] == ["start"]
    app = _page("screens/start.py")
    assert not app.exception
    assert app.title[0].value == "Start here"
    assert list(app.table[0].value.index) == [
        "ANTHROPIC_API_KEY in .env",
        "OPENAI_API_KEY in .env",
        "OPENROUTER_API_KEY in .env",
        "Ollama at http://localhost:11434/v1",
        "runs with traces in runs",
    ]
    help_text = "\n".join(m.value for m in app.expander[0].markdown)
    assert "Copy-Item .env.example .env" in help_text
    assert '$env:OLLAMA_CONTEXT_LENGTH = "16384"; ollama serve' in help_text
    assert "tar xzf medivade-traces-v2-2026-10-19.tar.gz" in help_text
    assert list(app.table[1].value.index) == [
        "Overview",
        "New case",
        "Sample cases",
        "Results",
        "Replay",
        "Review queue",
    ]
    assert [link.proto.page for link in app.get("page_link")] == [
        "samples",
        "replay",
        "new_case",
        "results",
        "review",
    ]
    key = "\n".join(m.value for m in app.expander[1].markdown)
    assert all(f"**{row}**" in key for row in ORDER)


def test_the_setup_check_says_what_is_there_and_never_shows_a_key(tmp_path: Path) -> None:
    """D-4 (plan/onboarding-platforms.md): a row per provider key, the local model's Ollama and
    the runs with traces; a key's value never appears."""
    secret = "sk-ant-" + "x" * 30
    (tmp_path / "live-20261220" / "traces").mkdir(parents=True)
    rows = setup_rows({"ANTHROPIC_API_KEY": secret, "OPENAI_API_KEY": ""}, tmp_path, lambda _: None)
    assert {row["what"]: row["on this computer"] for row in rows} == {
        "ANTHROPIC_API_KEY in .env": "set",
        "OPENAI_API_KEY in .env": "not set",
        "OPENROUTER_API_KEY in .env": "not set",
        "Ollama at http://localhost:11434/v1": "does not answer",
        f"runs with traces in {tmp_path}": "1",
    }
    assert secret not in str(rows)
    assert rows[2]["used by"] == (
        "DeepSeek-V4.1-Flash-1017, MiMo-V2.6-Flash, Qwen3.8-Flash, GLM-5.3-Flash"
    )
    asked: list[str] = []

    def pulled(url: str) -> list[str]:
        asked.append(url)
        return ["qwen3.5:4b"]

    assert setup_rows({}, tmp_path, pulled)[3]["on this computer"] == "answers; qwen3.5:4b pulled"
    assert asked == ["http://localhost:11434/v1"]
    other = setup_rows({}, tmp_path / "absent", lambda _: [])
    assert other[3]["on this computer"] == "answers; qwen3.5:4b not pulled"
    assert other[4]["on this computer"] == "none"


def test_ollama_models_lists_what_answers_as_ollama_and_none_otherwise() -> None:
    class Ollama(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            listed = {"data": [{"id": "qwen3.5:4b"}]} if self.path == "/v1/models" else {}
            body = json.dumps(listed).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Ollama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        assert ollama_models(f"{base}/v1") == ["qwen3.5:4b"]
        assert ollama_models(f"{base}/other") is None, "an answer without Ollama's list"
    finally:
        server.shutdown()
        server.server_close()
    assert ollama_models(f"{base}/v1") is None, "nothing answers"


def test_the_results_page_keys_every_row_and_column_of_its_table() -> None:
    """B2: the key above the success table names each row the report has and each column."""
    assert list(ROW_KEY) == list(ORDER)
    app = _page("screens/results.py")
    assert not app.exception
    expander = next(e for e in app.expander if e.label == "How to read this table")
    key = "\n".join(m.value for m in expander.markdown)
    assert all(f"**{row}**" in key for row in ORDER)
    assert list(app.dataframe[0].value.columns) == ["row", *COLUMN_KEY]
    assert all(f"**{plain(column)}**" in key for column in COLUMN_KEY)


def _p(value: float) -> str:
    return "<0.001" if value < 0.001 else f"{value:.3f}"


def _share(value: float | None) -> str:
    return "-" if value is None else f"{100 * value:.1f}%"


def test_the_results_page_shows_every_table_as_report_json_has_it() -> None:
    app = _page("screens/results.py")
    assert not app.exception
    found = _results()
    report = found.report
    rows = {r.row: r for r in report.rows}
    order = [name for name in ORDER if name in rows]
    vs = {c.other: c for c in report.comparisons}
    tables = [d.value.to_dict("records") for d in app.dataframe]
    assert tables[0] == [
        {
            "row": name,
            "solved": f"{rows[name].success.successes}/{rows[name].success.n}",
            "P - row (pts)": f"{100 * vs[name].difference:+.1f}" if name in vs else "-",
            "95% CI": f"[{100 * vs[name].interval.low:+.1f}, {100 * vs[name].interval.high:+.1f}]"
            if name in vs
            else "-",
            "McNemar p": _p(vs[name].p) if name in vs else "-",
            "Holm p": _p(vs[name].p_holm) if name in vs else "-",
            "cost ($)": f"{rows[name].cost_usd:.2f}",
            "latency (s)": f"{rows[name].means['latency_s']:.1f}",
        }
        for name in order
    ]
    assert tables[0][3]["P - row (pts)"] == "+17.5" and tables[0][3]["Holm p"] == "<0.001"
    for table, group in zip(tables[1:4], ("kind", "vertical", "phrasing"), strict=True):
        for record in table:
            by = rows[str(record.pop("row"))].by[group]
            assert record == {
                f"{k.replace('_', ' ')} ({by[k].n})": by[k].successes
                for k in by
                if f"{k.replace('_', ' ')} ({by[k].n})" in record
            }
            assert len(record) == len(by)
    assert tables[4] == [
        {
            "row": name,
            "faithful explanations": _share(rows[name].faithful_rate),
            "no plan or a broken plan": _share(rows[name].violation_rate),
            "preferences met": _share(rows[name].preference_rate),
            "escalation precision": _share(rows[name].escalation_precision),
            "escalation recall": _share(rows[name].escalation_recall),
        }
        for name in order
    ]
    assert tables[5] == [
        {
            "row": b.row,
            "cases": b.cases,
            "same with the note": b.same_with_note,
            "same between two runs": b.same_between_runs,
            "envelope unchanged": b.envelope_same,
        }
        for b in found.blindness
    ]
    spread = report.spread
    assert spread is not None
    assert tables[6] == [
        {
            "run": k,
            "P": f"{100 * spread.primary[k]:.1f}%",
            "S": f"{100 * spread.s[k]:.1f}%",
            "McNemar p": _p(p),
        }
        for k, p in enumerate(spread.p_by_run)
    ]
    assert len(tables) == 7
    assert "not financial advice" in app.sidebar.caption[0].value
    assert [e.label for e in app.sidebar.expander] == ["Settings"]


def _charts(app: AppTest) -> list[pd.DataFrame]:
    """The data each chart on the page draws, in page order."""
    return [
        convert_arrow_bytes_to_pandas_df(dataset.data.data)
        for chart in app.get("vega_lite_chart")
        for dataset in chart.proto.datasets
    ]


def test_the_results_charts_draw_what_report_json_holds() -> None:
    app = _page("screens/results.py")
    rows = {r.row: r for r in _results().report.rows}
    order = [name for name in ORDER if name in rows]
    looped = {name: lp for name in order if (lp := rows[name].loop) is not None}
    success, rounds, signals, stages = _charts(app)
    assert success.to_dict("records") == [
        {
            "row": name,
            "success %": 100 * rows[name].success.successes / rows[name].success.n,
            "low": 100 * rows[name].success.interval.low,
            "high": 100 * rows[name].success.interval.high,
        }
        for name in order
    ]
    assert sorted(rounds.itertuples(index=False, name=None)) == sorted(
        (k, name, 100 * sum(n for j, n in lp.solved.items() if j <= k) / rows[name].success.n)
        for name, lp in looped.items()
        for k in range(1, 5)
    )
    assert sorted(signals.itertuples(index=False, name=None)) == sorted(
        (name, f"{trigger}, {how}", count)
        for name, lp in looped.items()
        for how, counts in (("revised", lp.revisions), ("at a stop", lp.unanswered))
        for trigger, count in counts.items()
    )
    assert sorted(stages.itertuples(index=False, name=None)) == sorted(
        (name, stage, rows[name].stages[stage]) for name in order for stage in STAGES
    )


def _two_runs(root: Path) -> None:
    """Two runs of one scripted trace; `dev-p-1` sorts before `test-p-r0`."""
    task = _task("plain")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    events = run_task(MultiAgent(), task, WORLD, llm)
    for name in ("dev-p-1", "test-p-r0"):
        write_trace(root / name / "traces" / f"{task.case.task_id}-r0.jsonl", events)


def test_replay_and_review_open_on_ps_first_test_run(tmp_path: Path) -> None:
    _two_runs(tmp_path)
    replay = _page("screens/replay.py", root=tmp_path)
    assert not replay.exception
    assert replay.selectbox(key="replay_run").value == "test-p-r0"
    review = _page("screens/review.py", root=tmp_path)
    assert not review.exception
    assert review.selectbox(key="review_run").value == "test-p-r0"
