"""The JSONL trace of one run (AS-6): a start line, every LLM call with its raw response, every
tool call with its result, and an end line with the outcome. A trace replays offline."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from medivade.domain.base import Frozen
from medivade.llm.types import LLMResponse
from medivade.outcome import Outcome
from medivade.tools.toolbox import ToolEvent

type Stop = Literal["submitted", "no_submit", "call_cap", "gave_up"]


class Start(Frozen):
    kind: Literal["start"] = "start"
    row: str
    task_id: str
    run: int
    engine: str | None


class LLMStep(Frozen):
    kind: Literal["llm"] = "llm"
    response: LLMResponse


class ToolStep(Frozen):
    kind: Literal["tool"] = "tool"
    event: ToolEvent


class End(Frozen):
    kind: Literal["end"] = "end"
    stop: Stop
    outcome: Outcome | None
    questions: int
    note: str = ""
    """Why the run gave up, when it did."""


type Event = Annotated[Start | LLMStep | ToolStep | End, Field(discriminator="kind")]
EVENT: TypeAdapter[Event] = TypeAdapter(Event)


def write_trace(path: Path, events: list[Event]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(EVENT.dump_json(e).decode() + "\n" for e in events))


def read_trace(path: Path) -> list[Event]:
    return [EVENT.validate_json(line) for line in path.read_text().splitlines()]
