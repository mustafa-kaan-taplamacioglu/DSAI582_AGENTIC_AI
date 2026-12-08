"""A model's report at any point of its runs (spec AN-3, amendment A9).

The report code is eval-v2's, unchanged. It needs every row's folder to hold the same tasks, so
the input is filtered first: the tasks of the split that every row's run 0 finished, each run
folder's traces of those tasks, and the health-blind cases whose flipped and original traces are
all there. `coverage.json` beside the report says how many tasks it covers and records the
report's sha256, which `study compare` checks (amendment A11)."""

import hashlib
import json
import os
from pathlib import Path

from pydantic import Field

from medivade.cli import BLIND_ROWS, ROWS, SLUGS
from medivade.domain.base import Frozen
from medivade.trace import complete_start


class Coverage(Frozen):
    split: str
    tasks: int
    of: int
    missing: dict[str, int]
    """For each run folder used, how many of the covered tasks it lacks (NoTools' run 1 holds only
    the health-blind originals by design)."""
    left_out: list[str] = Field(default_factory=list)
    """Runs 1-2 of P and S that had not finished every covered task, left out of the spread."""
    rows_missing: list[str] = Field(default_factory=list)
    """Rows with no run-0 folder: not in the report, so its Holm family is smaller."""
    blind_cases: int
    report_sha256: str = ""


def finished(folder: Path) -> dict[str, Path]:
    """Task ID to trace, for the complete traces of a run folder."""
    found: dict[str, Path] = {}
    for path in sorted((folder / "traces").glob("*.jsonl")):
        start = complete_start(path)
        if start is not None:
            found[start.task_id] = path
    return found


def _ids(path: Path) -> list[str]:
    return [str(json.loads(line)["case"]["task_id"]) for line in path.read_text().splitlines()]


def _keep_lines(source: Path, target: Path, keep: set[str]) -> None:
    lines = source.read_text().splitlines(keepends=True)
    target.write_text("".join(x for x in lines if json.loads(x)["case"]["task_id"] in keep))


def build_input(root: Path, prefix: str, split: str, data: Path, work: Path) -> Coverage:
    """Write the filtered runs and data under `work` and say what they cover."""
    ids = _ids(data / "tasks" / f"{split}.jsonl")
    runs = {d.name: finished(d) for d in sorted(root.glob(f"{prefix}-*-r*")) if d.is_dir()}
    run0 = [found for name, found in runs.items() if name.endswith("-r0")]
    common = set(ids).intersection(*run0) if run0 else set()
    repeats = {f"{prefix}-{s}-r{k}" for s in ("p", "s") for k in (1, 2)}
    left_out = sorted(n for n in runs if n in repeats and not common <= set(runs[n]))
    used = {n: found for n, found in runs.items() if n not in left_out}
    blind_ids: set[str] = set()
    if prefix == "test":
        blind_ids = _blind(root, used, common, data)
        for folder in sorted(root.glob("hb-*-r0")):
            _link(folder, work / "runs" / folder.name, finished(folder), blind_ids)
    for name, found in used.items():
        _link(root / name, work / "runs" / name, found, common)
    (work / "data").mkdir(parents=True)
    for entry in sorted(data.iterdir()):
        if entry.name != "tasks":
            os.symlink(entry.resolve(), work / "data" / entry.name)
    (work / "data" / "tasks").mkdir()
    for entry in sorted((data / "tasks").iterdir()):
        target = work / "data" / "tasks" / entry.name
        if entry.name == f"{split}.jsonl":
            _keep_lines(entry, target, common)
        elif entry.name == "healthblind.jsonl":
            _keep_lines(entry, target, blind_ids)
        else:
            os.symlink(entry.resolve(), target)
    return Coverage(
        split=split,
        tasks=len(common),
        of=len(ids),
        missing={name: len(common - set(found)) for name, found in used.items()},
        left_out=left_out,
        rows_missing=[r for r in ROWS if f"{prefix}-{SLUGS[r]}-r0" not in runs],
        blind_cases=len(blind_ids),
    )


def _blind(root: Path, used: dict[str, dict[str, Path]], common: set[str], data: Path) -> set[str]:
    """The health-blind cases the report can use: for every blind row that has a flipped folder,
    the flipped trace, the original's run 0 and, when that row's run 1 is used, its run 1."""
    rows = [r for r in BLIND_ROWS if (root / f"hb-{SLUGS[r]}-r0").is_dir()]
    if not rows:
        return set()
    flipped = {r: finished(root / f"hb-{SLUGS[r]}-r0") for r in rows}
    found: set[str] = set()
    for case in _ids(data / "tasks" / "healthblind.jsonl"):
        original = case.removesuffix("-hb")
        if original not in common:
            continue
        if all(
            case in flipped[r]
            and original in used.get(f"test-{SLUGS[r]}-r0", {})
            and (f"test-{SLUGS[r]}-r1" not in used or original in used[f"test-{SLUGS[r]}-r1"])
            for r in rows
        ):
            found.add(case)
    return found


def _link(source: Path, target: Path, found: dict[str, Path], keep: set[str]) -> None:
    (target / "traces").mkdir(parents=True)
    for task, path in found.items():
        if task in keep:
            os.symlink(path.resolve(), target / "traces" / path.name)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
