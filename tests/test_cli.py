"""ENG-4: the `medivade` command. Grows to all 12 subcommands; W1 has `proxy`."""

import subprocess
from pathlib import Path

import pytest

from medivade.cli import build_parser, refuse_test_run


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
