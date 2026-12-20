"""Live runs (AS-7): one case of P, run now from the app.

A case is either a dev or pilot task, with the simulated patient or a person, or a case a
person writes in the app, which has no hidden truth and so always has a person as the patient.
Test and health-blind tasks are refused, so live runs never touch the frozen evaluation.

The case runs in a background thread that never touches the page: the page reads the run's
state, and a person talks to it through `HumanPatient`'s queues. The trace is written under
`<runs>/live-<date>/traces/`, where the Replay page opens it like any other run.

The real client spends money, so it is built only from an approved `budget.live.toml`, whose
guard refuses past its cap. The API key is read from the environment and never shown.

A person picks the model from the seven of the model study (plan/feedback-clarity.md, B3);
Haiku 5.5, on which the prompts were tuned, is the default. Every model runs P's eval-v2
instructions, as in the study's off condition. The person also picks the task graph: P's,
planned per case by the Orchestrator, or P-plan's fixed pipeline, which a model that often emits
an invalid graph, the local one above all, gets through more often. The local model's client
also repairs two formatting slips in its tool calls (`Lenient`).
"""

import os
import re
import threading
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

from pydantic import JsonValue

from medivade.agents.orchestrator import orchestrate
from medivade.agents.system import MultiAgent
from medivade.case import CaseInput
from medivade.domain.credit import FinancialProfile
from medivade.groundtruth import Task
from medivade.human import HumanPatient
from medivade.llm import BudgetGuard, LLMClient, load_engines, make_transport
from medivade.llm.types import LLMRequest, LLMResponse
from medivade.patient import Patient
from medivade.runner import SimulatedPatient, run_case
from medivade.session import LLM
from medivade.trace import Event, write_trace
from medivade.world import World

LIVE_SPLITS = ("dev", "pilot")
BUDGET = Path("budget.live.toml")
ENGINE = "haiku-5-5"
LOCAL = "qwen3-5-4b-local"
ENGINES = {
    "haiku-5-5": "Claude Haiku 5.5 (Anthropic)",
    "gpt-6-luna": "GPT-6 Luna (OpenAI)",
    "deepseek-v4-1-flash-1017": "DeepSeek-V4.1-Flash-1017 (OpenRouter)",
    "mimo-v2-6-flash": "MiMo-V2.6-Flash (OpenRouter)",
    "qwen3-8-flash": "Qwen3.8-Flash (OpenRouter)",
    "glm-5-3-flash": "GLM-5.3-Flash (OpenRouter)",
    "qwen3-5-4b-local": "qwen3.5:4b (local, Ollama)",
}
"""The models a live run may use: the model study's seven, by engine ID, with their labels."""
ROWS = {
    "P": "Planned per case by the Orchestrator (P)",
    "P-plan": "The fixed pipeline (P-plan)",
}
"""The task graphs a live run may use: P's, or the fixed pipeline of the ablation P-plan."""
CUSTOM = "custom-"
"""The ID prefix of a case written in the app."""

_RESERVING = threading.Lock()


class NotLive(ValueError):
    """A case live mode must not run."""


def real_llm(name: str = ENGINE) -> LLM:
    """The paid client of one of `ENGINES`, within the live budget. Fails loudly without the
    budget or the key, and for a model outside the study's seven."""
    if name not in ENGINES:
        raise NotLive(f"{name} is not one of the models a live run may use")
    if not BUDGET.is_file():
        raise NotLive(f"no approved live budget: {BUDGET} does not exist")
    engine = load_engines(Path("engines.toml"))[name]
    client = LLMClient(engine, make_transport(engine, os.environ), BudgetGuard.from_file(BUDGET))
    return Lenient(client) if name == LOCAL else client


def _repaired(value: JsonValue) -> JsonValue:
    """An argument with two slips undone: the word None or null for an empty value, and a
    string wrapped in a second pair of quotes. In the model study they were the local model's
    commonest invalid tool arguments (plan/feedback-clarity.md, after B3)."""
    if isinstance(value, dict):
        return {key: _repaired(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_repaired(item) for item in value]
    if isinstance(value, str) and value.strip() in ("None", "null"):
        return None
    if isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


class Lenient:
    """The local model's client, with each tool call's arguments repaired before an agent
    reads them. The arguments are still validated as before, and the provider's raw response
    stays in the trace as it came."""

    def __init__(self, inner: LLM) -> None:
        self.inner = inner

    def complete(self, request: LLMRequest) -> LLMResponse:
        response = self.inner.complete(request)
        calls = tuple(
            call.model_copy(
                update={"arguments": {k: _repaired(v) for k, v in call.arguments.items()}}
            )
            for call in response.message.tool_calls
        )
        message = response.message.model_copy(update={"tool_calls": calls})
        return response.model_copy(update={"message": message})


def custom_case(
    request: str, health_note: str, is_adult: bool, profile: FinancialProfile
) -> CaseInput:
    """A case a person writes; its ID carries the time it was made."""
    if not request.strip():
        raise NotLive("a case needs a request")
    return CaseInput(
        task_id=f"{CUSTOM}{datetime.now():%H%M%S}",
        request=request.strip(),
        health_note=health_note.strip(),
        is_adult=is_adult,
        profile=profile,
    )


class LiveRun:
    """One case of P in a background thread: a dev or pilot task, or a case a person wrote.
    Anything else, a test or health-blind task above all, is refused before a call is made."""

    def __init__(
        self,
        case: CaseInput,
        world: World,
        llm: LLM,
        patient: Patient,
        root: Path,
        task: Task | None = None,
        engine: str = ENGINE,
        row: str = "P",
    ) -> None:
        if row not in ROWS:
            raise NotLive(f"{row} is not a row a live run may use")
        if task is not None and task.split not in LIVE_SPLITS:
            raise NotLive(f"{case.task_id} is a {task.split} task; live mode runs dev and pilot")
        if task is not None and case != task.case:
            raise NotLive(f"{case.task_id} is not the case of {task.case.task_id}")
        if task is None and not case.task_id.startswith(CUSTOM):
            raise NotLive(f"{case.task_id} is not a written case; run tasks with of_task")
        self.case = case
        self.task = task
        self.engine = engine
        self.row = row
        self.human = isinstance(patient, HumanPatient)
        self.trace, k = _reserve(root / f"live-{date.today():%Y%m%d}" / "traces", case.task_id)
        self.events: list[Event] | None = None
        self.error: str | None = None
        self._thread = threading.Thread(
            target=self._run, args=(world, llm, patient, k), daemon=True
        )
        self._thread.start()

    @classmethod
    def of_task(
        cls,
        task: Task,
        world: World,
        llm: LLM,
        patient: HumanPatient | None,
        root: Path,
        engine: str = ENGINE,
        row: str = "P",
    ) -> "LiveRun":
        """A dev or pilot task, with its simulator unless a person answers."""
        return cls(
            task.case, world, llm, patient or SimulatedPatient(task), root, task, engine, row
        )

    @classmethod
    def of_case(
        cls,
        case: CaseInput,
        world: World,
        llm: LLM,
        patient: HumanPatient,
        root: Path,
        engine: str = ENGINE,
        row: str = "P",
    ) -> "LiveRun":
        """A case a person wrote, with that person as the patient."""
        return cls(case, world, llm, patient, root, engine=engine, row=row)

    def _run(self, world: World, llm: LLM, patient: Patient, k: int) -> None:
        try:
            arm = live_arm(self.row)
            events = run_case(
                arm,
                self.case,
                world,
                llm,
                patient,
                run=k,
                engine=self.engine,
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


def live_arm(row: str) -> MultiAgent:
    """P or P-plan as a live run runs them: forgiving, unlike the evaluation's (`CaseRun`)."""
    if row == "P":
        return MultiAgent(row="P", graph=orchestrate, forgiving=True)
    return MultiAgent(forgiving=True)


def _reserve(out: Path, case_id: str) -> tuple[Path, int]:
    """The next free repeat number of a case, held by a `.running` file until the trace is
    written, so two runs in flight never share a path."""
    out.mkdir(parents=True, exist_ok=True)
    name = re.compile(rf"{re.escape(case_id)}-r(\d+)\.(?:jsonl|running)")
    with _RESERVING:
        taken = [int(m.group(1)) for p in out.iterdir() if (m := name.fullmatch(p.name))]
        k = max(taken, default=-1) + 1
        (out / f"{case_id}-r{k}.running").touch(exist_ok=False)
    return out / f"{case_id}-r{k}.jsonl", k


make_llm: Callable[[str], LLM] = real_llm
"""Replaced by a scripted LLM in tests, so no test calls the API."""
