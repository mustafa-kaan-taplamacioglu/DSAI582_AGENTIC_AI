"""Live mode (AS-7): one case of P, run now from the app, on a dev or pilot task.

The case runs in a background thread that never touches the page: the page reads the run's
state, and a person in the patient's place talks to it through `HumanPatient`'s queues. The
trace is written under `<runs>/live-<date>/traces/`, where the Replay mode opens it like any
other run. Test and health-blind tasks are refused, so live runs never touch the frozen
evaluation.

The real client spends money, so it is built only from an approved `budget.live.toml`, whose
guard refuses past its cap. The API key is read from the environment and never shown.
"""

import os
import re
import threading
from collections.abc import Callable
from datetime import date
from pathlib import Path

from medivade.agents.orchestrator import orchestrate
from medivade.agents.system import MultiAgent
from medivade.groundtruth import Task
from medivade.llm import BudgetGuard, LLMClient, load_engines, make_transport
from medivade.patient import Patient
from medivade.runner import run_task
from medivade.session import LLM
from medivade.trace import Event, write_trace
from medivade.world import World

LIVE_SPLITS = ("dev", "pilot")
BUDGET = Path("budget.live.toml")
ENGINE = "haiku-5-5"


_RESERVING = threading.Lock()


class NotLive(ValueError):
    """A task live mode must not run."""


def real_llm() -> LLM:
    """The paid client, within the live budget. Fails loudly without the budget or the key."""
    if not BUDGET.is_file():
        raise NotLive(f"no approved live budget: {BUDGET} does not exist")
    engine = load_engines(Path("engines.toml"))[ENGINE]
    return LLMClient(engine, make_transport(engine, os.environ), BudgetGuard.from_file(BUDGET))


class LiveRun:
    """One case of P in a background thread."""

    def __init__(
        self, task: Task, world: World, llm: LLM, patient: Patient | None, root: Path
    ) -> None:
        if task.split not in LIVE_SPLITS:
            raise NotLive(
                f"{task.case.task_id} is a {task.split} task; live mode runs dev and pilot"
            )
        self.task = task
        self.human = patient is not None
        self.trace, k = _reserve(root / f"live-{date.today():%Y%m%d}" / "traces", task)
        self.events: list[Event] | None = None
        self.error: str | None = None
        self._thread = threading.Thread(
            target=self._run, args=(world, llm, patient, k), daemon=True
        )
        self._thread.start()

    def _run(self, world: World, llm: LLM, patient: Patient | None, k: int) -> None:
        try:
            events = run_task(
                MultiAgent(row="P", graph=orchestrate),
                self.task,
                world,
                llm,
                run=k,
                engine=ENGINE,
                patient=patient,
            )
            write_trace(self.trace, events)
            self.events = events
        except Exception as error:  # shown on the page, not swallowed
            self.error = f"{type(error).__name__}: {error}"
        finally:
            self.trace.with_suffix(".running").unlink(missing_ok=True)

    @property
    def done(self) -> bool:
        return not self._thread.is_alive()


def _reserve(out: Path, task: Task) -> tuple[Path, int]:
    """The next free repeat number of a task, held by a `.running` file until the trace is
    written, so two runs in flight never share a path."""
    out.mkdir(parents=True, exist_ok=True)
    name = re.compile(rf"{re.escape(task.case.task_id)}-r(\d+)\.(?:jsonl|running)")
    with _RESERVING:
        taken = [int(m.group(1)) for p in out.iterdir() if (m := name.fullmatch(p.name))]
        k = max(taken, default=-1) + 1
        (out / f"{task.case.task_id}-r{k}.running").touch(exist_ok=False)
    return out / f"{task.case.task_id}-r{k}.jsonl", k


make_llm: Callable[[], LLM] = real_llm
"""Replaced by a scripted LLM in tests, so no test calls the API."""
