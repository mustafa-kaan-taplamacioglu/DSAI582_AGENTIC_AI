"""ENG-4: the `medivade` command. Grows to all 12 subcommands; W1 has `proxy`."""

import subprocess
import tomllib
from pathlib import Path

import pytest

from medivade.agents.orchestrator import orchestrate
from medivade.agents.system import MultiAgent
from medivade.baselines.notools import NoTools
from medivade.baselines.react import ReactAgent
from medivade.cli import (
    LLM_ROWS,
    ROWS,
    VIEWER_OPTIONS,
    build_parser,
    make_arm,
    refuse_test_run,
    viewer_command,
)
from medivade.groundtruth import load_tasks
from medivade.tools.toolbox import STANDARD


def test_installed_command_lists_its_subcommands() -> None:
    result = subprocess.run(["medivade", "--help"], capture_output=True, text=True, check=True)
    assert "proxy" in result.stdout


def test_proxy_requires_a_budget_and_a_trace_file() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["proxy"])
    args = build_parser().parse_args(["proxy", "--budget", "b.toml", "--trace", "t.jsonl"])
    assert (args.port, args.engines) == (8787, "engines.toml")


def test_a_test_run_needs_the_preregistration_and_the_tag(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    assert refuse_test_run(tmp_path) == "prereg.md is missing"
    (tmp_path / "prereg.md").write_text("rows, n, metrics, tests\n")
    git("add", "prereg.md")
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "prereg")
    assert refuse_test_run(tmp_path) == "git tag eval-v1 is missing"
    git("tag", "eval-v1")
    assert refuse_test_run(tmp_path) is None


def test_run_needs_a_row_a_split_a_budget_and_a_run_directory() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["run", "--row", "S", "--split", "dev"])
    args = build_parser().parse_args(
        ["run", "--row", "S", "--split", "dev", "--budget", "b.toml", "--out", "runs/x"]
    )
    assert (args.engine, args.run, args.limit) == ("haiku-5-5", 0, 0)


def test_every_row_of_the_spec_runs_its_own_arm() -> None:
    task = load_tasks(Path("data/tasks/dev.jsonl"))[0]
    arms = {row: make_arm(row, task) for row in ROWS}
    assert {row: arm.row for row, arm in arms.items()} == {row: row for row in ROWS}
    variants = {
        row: (arm.graph is orchestrate, arm.feedback, arm.solver)
        for row, arm in arms.items()
        if isinstance(arm, MultiAgent)
    }
    assert variants == {
        "P": (True, True, True),
        "P-plan": (False, True, True),
        "P-feedback": (True, False, True),
        "P-solver": (True, True, False),
    }
    assert isinstance(arms["NoTools"], NoTools) and isinstance(arms["S"], ReactAgent)
    assert set(LLM_ROWS) == set(ROWS) - {"R", "R-gold"}
    without_solver = tuple("plan_propose" if t == "plan_solve" else t for t in STANDARD)
    assert {row: arm.tools for row, arm in arms.items()} == {
        row: without_solver
        if row == "P-solver"
        else ("credit_assess",)
        if row == "NoTools"
        else STANDARD
        for row in ROWS
    }


def test_an_llm_row_without_a_budget_is_refused() -> None:
    for row in LLM_ROWS:
        result = subprocess.run(
            ["medivade", "run", "--row", row, "--split", "dev", "--out", "unused", "--limit", "1"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 2 and "needs --budget" in result.stderr, row


def test_the_viewer_starts_on_this_machine_with_no_usage_statistics() -> None:
    """`medivade app` passes the settings itself, so they hold from any folder; they equal the
    repo's .streamlit/config.toml, which covers a plain `streamlit run` from the root."""
    command = viewer_command()
    assert command[1:4] == ["-m", "streamlit", "run"] and command[4].endswith("ui/app.py")
    assert set(command[5:]) == {f"--{name}={value}" for name, value in VIEWER_OPTIONS.items()}
    config = tomllib.loads(Path(".streamlit/config.toml").read_text())
    in_file = {
        f"{section}.{name}": str(value).lower() if isinstance(value, bool) else str(value)
        for section, values in config.items()
        for name, value in values.items()
    }
    assert in_file == VIEWER_OPTIONS
    assert build_parser().parse_args(["app"]).handler.__name__ == "_app"
    shown = subprocess.run(
        ["medivade", "app", "--help"], capture_output=True, text=True, check=True
    )
    assert "the Medivade app" in shown.stdout


def test_score_knows_the_pilot_tasks(tmp_path: Path) -> None:
    from medivade.baselines.rules import RuleAgent
    from medivade.cli import main
    from medivade.runner import gold_slots, run_task
    from medivade.trace import write_trace
    from medivade.world import load_world

    task = load_tasks(Path("data/tasks/pilot.jsonl"))[10]
    events = run_task(RuleAgent(gold=gold_slots(task)), task, load_world(Path("data")), None)
    write_trace(tmp_path / "traces" / f"{task.case.task_id}-r0.jsonl", events)
    assert main(["score", str(tmp_path)]) == 0
    assert task.case.task_id in (tmp_path / "scores.jsonl").read_text()


def test_report_writes_the_tables_from_named_run_directories(tmp_path: Path) -> None:
    from medivade.baselines.rules import RuleAgent
    from medivade.cli import main
    from medivade.runner import gold_slots, run_task
    from medivade.trace import write_trace
    from medivade.world import load_world

    world = load_world(Path("data"))
    for slug, gold in (("p", True), ("r", False)):
        for task in load_tasks(Path("data/tasks/dev.jsonl"))[:3]:
            arm = RuleAgent(gold=gold_slots(task)) if gold else RuleAgent()
            write_trace(
                tmp_path / "runs" / f"x-{slug}-r0" / "traces" / f"{task.case.task_id}-r0.jsonl",
                run_task(arm, task, world, None),
            )
    out = tmp_path / "results"
    args = ["report", "--split", "dev", "--prefix", "x", "--runs", str(tmp_path / "runs")]
    assert main([*args, "--out", str(out)]) == 0
    text = (out / "report.md").read_text()
    assert "| P |" in text and "| R |" in text and (out / "report.json").is_file()
    assert (
        main(
            [
                "report",
                "--split",
                "dev",
                "--prefix",
                "none",
                "--runs",
                str(tmp_path),
                "--out",
                str(out),
            ]
        )
        == 2
    )


def test_paper_writes_the_generated_files_from_report_json(tmp_path: Path) -> None:
    from medivade.cli import main

    out = tmp_path / "generated"
    assert main(["paper", "--results", str(tmp_path), "--out", str(out)]) == 2
    assert not out.exists()
    assert main(["paper", "--results", "runs/results/test-v1", "--out", str(out)]) == 0
    written = sorted(p.name for p in out.iterdir())
    assert written == sorted(p.name for p in Path("paper/generated").iterdir())


def test_the_app_starts_from_the_repo_root_whatever_the_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import subprocess

    from medivade import cli

    seen: dict[str, object] = {}

    def call(command: list[str], cwd: Path) -> int:
        seen["cwd"] = cwd
        return 0

    monkeypatch.setattr(subprocess, "call", call)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["app"]) == 0
    assert seen["cwd"] == Path(__file__).resolve().parents[1]
    assert (Path(str(seen["cwd"])) / "data" / "tasks").is_dir()
