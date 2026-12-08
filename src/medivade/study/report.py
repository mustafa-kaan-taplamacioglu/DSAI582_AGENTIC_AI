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

from medivade.cli import BLIND_ROWS, SLUGS
from medivade.domain.base import Frozen
from medivade.trace import complete_start


class Coverage(Frozen):
    split: str
    tasks: int
    of: int
    missing: dict[str, int]
    """For each run folder, how many of the covered tasks it lacks. Runs 1-2 of P and S count
    them as failed; NoTools' run 1 holds only the health-blind originals by design."""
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
    blind_ids: set[str] = set()
    if prefix == "test":
        for case in _ids(data / "tasks" / "healthblind.jsonl"):
            original = case.removesuffix("-hb")
            needed = [(root / f"hb-{SLUGS[row]}-r0", case) for row in BLIND_ROWS] + [
                (root / f"test-{SLUGS[row]}-r{k}", original) for row in BLIND_ROWS for k in (0, 1)
            ]
            if original in common and all(
                not folder.is_dir() or task in finished(folder) for folder, task in needed
            ):
                blind_ids.add(case)
        for folder in sorted(root.glob("hb-*-r0")):
            _link(folder, work / "runs" / folder.name, finished(folder), blind_ids)
    for name, found in runs.items():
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
        missing={name: len(common - set(found)) for name, found in runs.items()},
        blind_cases=len(blind_ids),
    )


def _link(source: Path, target: Path, found: dict[str, Path], keep: set[str]) -> None:
    (target / "traces").mkdir(parents=True)
    for task, path in found.items():
        if task in keep:
            os.symlink(path.resolve(), target / "traces" / path.name)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
