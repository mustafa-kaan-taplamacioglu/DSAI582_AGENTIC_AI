"""ENG-4: the `medivade` command. Grows to all 12 subcommands; W1 has `proxy`."""

import subprocess

import pytest

from medivade.cli import build_parser


def test_installed_command_lists_its_subcommands() -> None:
    result = subprocess.run(["medivade", "--help"], capture_output=True, text=True, check=True)
    assert "proxy" in result.stdout


def test_proxy_requires_a_budget_and_a_trace_file() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["proxy"])
    args = build_parser().parse_args(["proxy", "--budget", "b.toml", "--trace", "t.jsonl"])
    assert (args.port, args.engines) == (8787, "engines.toml")
