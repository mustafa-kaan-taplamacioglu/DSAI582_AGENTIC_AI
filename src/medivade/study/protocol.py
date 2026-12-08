"""Which runs a model's condition and stage hold, and where (prereg-models.md, "Rows and runs").

The stages follow eval-v2's order inside a condition: dev, test run 0, runs 1-2 of P and S, the
health-blind check. In the on condition P's rows read `instructions-on/p`, S reads
`instructions-on/s`, and NoTools, R and R-gold are copies of the off condition's folders (of
eval-v2's for Haiku), since nothing of theirs improves (spec RN-6).
"""

import json
from pathlib import Path
from typing import Literal

from medivade.cli import BLIND_ROWS, P_ROWS, ROWS, SLUGS
from medivade.domain.base import Frozen

type Condition = Literal["off", "on"]
type Stage = Literal["dev", "run0", "repeats", "blind"]
STAGES: tuple[Stage, ...] = ("dev", "run0", "repeats", "blind")
HAIKU = "haiku-5-5"
"""Haiku's off condition is eval-v2 itself (prereg-models.md); it is never rerun."""
LOCAL = "qwen3-5-4b-local"
"""The local model runs one row at a time (prereg-models.md, A12)."""
COPIED_ON = ("NoTools", "R", "R-gold")
LLM_ROWS = tuple(r for r in ROWS if r not in ("R", "R-gold"))
MODELS = Path("runs") / "models"


class StudyError(ValueError):
    """A request the protocol does not allow."""


class Job(Frozen):
    """One row's run: `medivade run` into `out`, or a copy of `copy_from`'s traces into it."""

    row: str
    split: str
    run: int
    out: Path
    tasks: tuple[str, ...] = ()
    instructions: Path | None = None
    copy_from: Path | None = None


def model_root(engine: str) -> Path:
    return MODELS / engine


def instructions_on(engine: str, row: str) -> Path:
    return model_root(engine) / "instructions-on" / ("s" if row == "S" else "p")


def blind_originals(data: Path) -> tuple[str, ...]:
    """The test tasks the health-blind cases flip: their IDs without the `-hb` suffix."""
    lines = (data / "tasks" / "healthblind.jsonl").read_text().splitlines()
    return tuple(str(json.loads(line)["case"]["task_id"]).removesuffix("-hb") for line in lines)


def _eval_v2_source(prefix: str, row: str, run: int) -> Path:
    if prefix == "dev":
        return Path("runs") / f"dev-en-{SLUGS[row]}-1"
    return Path("runs") / f"{prefix}-{SLUGS[row]}-r{run}"


def _cells(
    stage: Stage, originals: tuple[str, ...]
) -> list[tuple[str, str, str, int, tuple[str, ...]]]:
    """(row, split, prefix, run, tasks) of each run of a stage, in eval-v2's order."""
    if stage == "dev":
        return [(row, "dev", "dev", 0, ()) for row in ROWS]
    if stage == "run0":
        return [(row, "test", "test", 0, ()) for row in ROWS]
    if stage == "repeats":
        return [(row, "test", "test", k, ()) for k in (1, 2) for row in ("P", "S")]
    blind = [(row, "healthblind", "hb", 0, ()) for row in BLIND_ROWS]
    return [*blind, ("NoTools", "test", "test", 1, originals)]


def jobs(engine: str, condition: Condition, stage: Stage, originals: tuple[str, ...]) -> list[Job]:
    if condition == "off" and engine == HAIKU:
        raise StudyError("Haiku's off condition is eval-v2; it is not rerun")
    root = model_root(engine) / condition
    found: list[Job] = []
    for row, split, prefix, run, tasks in _cells(stage, originals):
        out = root / f"{prefix}-{SLUGS[row]}-r{run}"
        if condition == "on" and row in COPIED_ON:
            source = (
                _eval_v2_source(prefix, row, run)
                if engine == HAIKU
                else model_root(engine) / "off" / out.name
            )
            found.append(Job(row=row, split=split, run=run, out=out, tasks=tasks, copy_from=source))
        elif condition == "on":
            found.append(
                Job(
                    row=row,
                    split=split,
                    run=run,
                    out=out,
                    tasks=tasks,
                    instructions=instructions_on(engine, row),
                )
            )
        else:
            found.append(Job(row=row, split=split, run=run, out=out, tasks=tasks))
    return found


def command(job: Job, engine: str, python: str) -> list[str]:
    """The `medivade run` command line of a job that is not a copy."""
    if job.copy_from is not None:
        raise StudyError(f"{job.out} is a copy, not a run")
    found = [python, "-m", "medivade.cli", "run", "--resume", "--row", job.row]
    found += ["--split", job.split, "--run", str(job.run), "--engine", engine]
    found += ["--out", str(job.out)]
    if job.row in LLM_ROWS:
        found += ["--budget", f"budget.models-{engine}.toml"]
    if job.instructions is not None:
        found += ["--instructions", str(job.instructions)]
    for task in job.tasks:
        found += ["--task", task]
    return found


def reads_improved(row: str) -> bool:
    return row in P_ROWS or row == "S"
