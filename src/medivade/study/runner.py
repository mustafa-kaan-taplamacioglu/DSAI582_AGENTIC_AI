"""Running a stage's jobs (spec RN-3). Each run is a `medivade run --resume` process; at most
three run at once and at most one of them is S, one at a time for the local model. A run that
fails stops the stage and the runs not yet started are recorded as such; an unreachable
provider (exit 5) gets one more try after a pause. Every job's outcome is a line of
`steps.jsonl` with the count of complete traces it left and the commit that ran it."""

import json
import shutil
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager, nullcontext
from datetime import UTC, datetime
from pathlib import Path

from medivade.study.protocol import LOCAL, Job, command
from medivade.trace import complete_start

type Launch = Callable[[list[str]], int]
RETRIED = 5
"""`medivade run`'s exit when the provider stays unreachable after the client's retries."""
MISSING_SOURCE = 6
"""A copy whose source folder holds no traces."""


def complete_traces(out: Path) -> int:
    folder = out / "traces"
    if not folder.is_dir():
        return 0
    return sum(complete_start(p) is not None for p in folder.glob("*.jsonl"))


def copy_traces(job: Job) -> int:
    """Copy `job.copy_from`'s traces (only `job.tasks`' when given) into `job.out` (spec RN-6)."""
    if job.copy_from is None:
        raise ValueError(f"{job.out} is not a copy")
    source = job.copy_from / "traces"
    if not source.is_dir() or not any(source.glob("*.jsonl")):
        return MISSING_SOURCE
    target = job.out / "traces"
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob("*.jsonl")):
        if job.tasks and path.name.rsplit("-r", 1)[0] not in job.tasks:
            continue
        shutil.copy2(path, target / path.name)
    return 0


class StageRunner:
    def __init__(
        self,
        engine: str,
        condition: str,
        stage: str,
        *,
        launch: Launch,
        log: Path,
        head: str,
        python: str,
        check: Callable[[], str | None] = lambda: None,
        retry_delay: float = 60.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.engine, self.condition, self.stage = engine, condition, stage
        self._launch = launch
        self._log = log
        self._head = head
        self._python = python
        self._check = check
        self._retry_delay = retry_delay
        self._sleep = sleep
        self._write = threading.Lock()
        self._stopped: list[int] = []

    def _record(self, job: Job, code: int | None, note: str = "") -> None:
        line = {
            "at": datetime.now(UTC).isoformat(),
            "engine": self.engine,
            "condition": self.condition,
            "stage": self.stage,
            "row": job.row,
            "split": job.split,
            "run": job.run,
            "out": str(job.out),
            "copy_from": str(job.copy_from) if job.copy_from else None,
            "exit": code,
            "complete": complete_traces(job.out),
            "head": self._head,
            "note": note,
        }
        with self._write:
            self._log.parent.mkdir(parents=True, exist_ok=True)
            with self._log.open("a") as out:
                out.write(json.dumps(line) + "\n")

    def _one(self, job: Job, rows: threading.Semaphore, s_lock: threading.Lock) -> None:
        if job.copy_from is not None:
            self._record(job, copy_traces(job), "copied")
            return
        lock: AbstractContextManager[object] = s_lock if job.row == "S" else nullcontext()
        with lock, rows:
            if self._stopped:
                self._record(job, None, f"not started: the stage stopped (exit {self._stopped[0]})")
                return
            refusal = self._check()
            if refusal is not None:
                self._stopped.append(2)
                self._record(job, 2, f"not started: {refusal} (amendment A5)")
                return
            cmd = command(job, self.engine, self._python)
            code = self._launch(cmd)
            if code == RETRIED and not self._stopped:
                self._sleep(self._retry_delay)
                refusal = self._check()
                code = 2 if refusal is not None else self._launch(cmd)
            if code != 0:
                self._stopped.append(code)
            self._record(job, code)

    def run(self, jobs: list[Job]) -> int:
        """0 when every job ended well, else the exit that stopped the stage."""
        rows = threading.Semaphore(1 if self.engine == LOCAL else 3)
        s_lock = threading.Lock()
        with ThreadPoolExecutor(max_workers=max(len(jobs), 1)) as pool:
            for future in [pool.submit(self._one, job, rows, s_lock) for job in jobs]:
                future.result()
        return self._stopped[0] if self._stopped else 0
