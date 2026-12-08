"""A scripted model for the Improver's tests, and a fake evaluation that reads a score marker."""

import re
from decimal import Decimal
from pathlib import Path

from medivade.llm.types import JsonObject, LLMRequest, LLMResponse, Message, ToolCall, Usage

type Turn = list[tuple[str, JsonObject]] | str | Exception


def response(text: str, calls: tuple[ToolCall, ...]) -> LLMResponse:
    return LLMResponse(
        engine="e",
        provider="p",
        model_id="m",
        served_by=None,
        message=Message(role="assistant", text=text, tool_calls=calls),
        stop_reason="tool_use" if calls else "end",
        raw_stop_reason="",
        usage=Usage(input_tokens=10, output_tokens=5),
        cost_usd=Decimal("0.001"),
        reported_cost_usd=None,
        estimated_input_tokens=10,
        latency_s=0.0,
        attempts=1,
        request={},
        raw_response={},
    )


class Scripted:
    """Answers each request from a list: tool calls, plain text, or an error to raise."""

    def __init__(self, turns: list[Turn]) -> None:
        self.turns = turns
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        turn = self.turns.pop(0) if self.turns else "thinking"
        if isinstance(turn, Exception):
            raise turn
        if isinstance(turn, str):
            return response(turn, ())
        n = len(self.requests)
        calls = tuple(
            ToolCall(id=f"c{n}-{i}", name=name, arguments=args)
            for i, (name, args) in enumerate(turn)
        )
        return response("", calls)


def score_of(folder: Path) -> int:
    """The held-out count a prompt folder scores in the fake evaluation: its SCORE= marker."""
    found = re.search(r"SCORE=(\d+)", (folder / "planner.md").read_text())
    return int(found.group(1)) if found else 40
