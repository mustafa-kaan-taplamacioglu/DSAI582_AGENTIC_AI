"""The JSONL trace of one run (AS-6): a start line, every LLM call with its raw response, every
tool call with its result, each step of P's task graph as the dispatcher took it, and an end
line with the outcome. A trace replays offline."""

import os
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, TypeAdapter, ValidationError

from medivade.agents.graph import StepType
from medivade.domain.base import Frozen
from medivade.llm.types import LLMResponse
from medivade.outcome import Outcome
from medivade.tools.toolbox import ToolEvent

type Stop = Literal["submitted", "no_submit", "call_cap", "gave_up", "model_error", "too_large"]
"""`model_error`: the model's reply did not parse; `too_large`: a request passed the engine's
ceiling (spec RN-1). Both end the task as a failure; neither stops the batch."""


class Start(Frozen):
    kind: Literal["start"] = "start"
    row: str
    task_id: str
    run: int
    engine: str | None
    instructions: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """The sha256 of the prompt set the run used (spec IN-4). Left out when None, so eval-v2's
    start lines, written before the field existed, read and write back unchanged."""


class LLMStep(Frozen):
    kind: Literal["llm"] = "llm"
    response: LLMResponse


class ToolStep(Frozen):
    kind: Literal["tool"] = "tool"
    event: ToolEvent


class GraphStep(Frozen):
    """A step of the task graph as the dispatcher reached it: run, or skipped because its
    condition did not hold or the case was already decided. A run step is written before it
    runs, so the lines after it are its work."""

    kind: Literal["step"] = "step"
    id: str
    type: StepType
    ran: bool


class End(Frozen):
    kind: Literal["end"] = "end"
    stop: Stop
    outcome: Outcome | None
    questions: int
    note: str = ""
    """Why the run gave up, when it did."""


type Event = Annotated[Start | LLMStep | ToolStep | GraphStep | End, Field(discriminator="kind")]
EVENT: TypeAdapter[Event] = TypeAdapter(Event)


def write_trace(path: Path, events: list[Event]) -> None:
    """Write the whole trace to a side file, then rename it into place: a run stopped mid-write
    leaves the old trace or none, never half of one (amendment A13)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    partial.write_text("".join(EVENT.dump_json(e).decode() + "\n" for e in events))
    os.replace(partial, path)


def read_trace(path: Path) -> list[Event]:
    return [EVENT.validate_json(line) for line in path.read_text().splitlines()]


def complete_start(path: Path) -> Start | None:
    """The start line of a trace that exists, parses and ends with its end line; else None."""
    if not path.is_file():
        return None
    try:
        events = read_trace(path)
    except (ValidationError, ValueError):
        return None
    if events and isinstance(events[0], Start) and isinstance(events[-1], End):
        return events[0]
    return None
