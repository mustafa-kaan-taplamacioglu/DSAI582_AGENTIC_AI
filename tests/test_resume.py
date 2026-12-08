"""RN-2 and A13: `medivade run --resume` skips a task only when its trace is complete and was
written by this same run (row, run, engine, prompt set); a missing or cut trace is run again,
and a complete trace of another run refuses the whole run. Traces are written atomically."""

from pathlib import Path

import pytest

from medivade.cli import main
from medivade.trace import EVENT, Start, complete_start


def run_r(out: Path, *extra: str) -> int:
    return main(["run", "--row", "R", "--split", "dev", "--limit", "3", "--out", str(out), *extra])


def traces(out: Path) -> list[Path]:
    return sorted((out / "traces").glob("*.jsonl"))


def test_resume_reruns_only_missing_and_cut_traces(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "dev-r-r0"
    assert run_r(out) == 0
    first, second, third = traces(out)
    kept = third.read_bytes()
    first.unlink()
    second.write_text("".join(second.read_text().splitlines(keepends=True)[:-1]))
    assert complete_start(second) is None
    capsys.readouterr()
    assert run_r(out, "--resume") == 0
    printed = capsys.readouterr().out
    assert printed.count("skipped") == 1 and f"{third.name.split('-r')[0]} skipped" in printed
    assert all(complete_start(p) is not None for p in (first, second, third))
    assert third.read_bytes() == kept
    assert not list((out / "traces").glob("*.partial"))


def test_without_resume_every_trace_is_written_again(tmp_path: Path) -> None:
    out = tmp_path / "dev-r-r0"
    assert run_r(out) == 0
    path = traces(out)[0]
    path.write_text(path.read_text() + "")
    before = path.stat().st_mtime_ns
    assert run_r(out) == 0
    assert path.stat().st_mtime_ns != before


def test_another_runs_trace_refuses_the_resume(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "dev-r-r0"
    assert run_r(out) == 0
    path = traces(out)[1]
    lines = path.read_text().splitlines(keepends=True)
    start = EVENT.validate_json(lines[0])
    assert isinstance(start, Start)
    foreign = start.model_copy(update={"instructions": "f" * 64})
    path.write_text(EVENT.dump_json(foreign).decode() + "\n" + "".join(lines[1:]))
    others = {p: p.read_bytes() for p in traces(out)}
    assert run_r(out, "--resume") == 2
    assert "another run's trace" in capsys.readouterr().err
    assert {p: p.read_bytes() for p in traces(out)} == others
