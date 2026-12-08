"""The Improver (spec IM-1, IM-7; amendment A7): the model of the system it improves, through the
same client, budget and ledger, with two tools, `write_file` and `finish`.

A round ends when the Improver calls `finish`, after 12 calls, when a request would pass the
engine's ceiling (no edit; A7), or when the model's reply does not parse (no edit). The cap, a
rejected request and an unreachable provider are not caught: they stop the loop."""

from decimal import Decimal
from typing import Literal, Protocol

from medivade.domain.base import Frozen
from medivade.improve.files import Workspace
from medivade.llm.errors import ModelOutputError, RequestTooLarge
from medivade.llm.types import LLMRequest, LLMResponse, Message, ToolResult, ToolSpec

MAX_CALLS = 12
MAX_OUTPUT_TOKENS = 4_000
"""The headroom every engine keeps below its context window (`engines.py`), so a full reply fits."""
NUDGE = "Use write_file to edit one file, then call finish; or call finish without writing."
LOG_ROUNDS = 3
"""How many earlier rounds the Improver's message shows (amendment A7)."""


class Model(Protocol):
    def complete(self, request: LLMRequest) -> LLMResponse: ...


class Round(Frozen):
    written: str | None
    summary: str
    stop: Literal["finished", "call_cap", "too_large", "model_error"]
    calls: int
    refusals: list[str]
    cost_usd: Decimal
    input_tokens: int
    output_tokens: int


def tools(allowed: tuple[str, ...]) -> tuple[ToolSpec, ToolSpec]:
    write = ToolSpec(
        name="write_file",
        description="Replace one instruction file with its whole new text. One file a round.",
        parameters={
            "type": "object",
            "properties": {
                "name": {"type": "string", "enum": list(allowed)},
                "text": {"type": "string", "description": "The whole new text of the file."},
            },
            "required": ["name", "text"],
        },
    )
    finish = ToolSpec(
        name="finish",
        description="End the round: one sentence on what you changed and why, or why not.",
        parameters={
            "type": "object",
            "properties": {"summary": {"type": "string"}},
            "required": ["summary"],
        },
    )
    return write, finish


def round_message(files: dict[str, str], digest: str, log: list[str]) -> str:
    """The Improver's first message: its files, the digest of failures, the last rounds."""
    shown = "\n\n".join(f"### File {name}\n```\n{text}\n```" for name, text in files.items())
    earlier = "\n".join(log[-LOG_ROUNDS:]) or "(none yet)"
    return (
        f"# The files you may edit\n\n{shown}\n\n"
        f"# Failed training cases\n\n{digest or '(none)'}\n\n"
        f"# Earlier rounds\n\n{earlier}\n"
    )


def rewrite_message(own: str, log: list[str]) -> str:
    """The recursive step's message (spec IM-7): rewrite your own instructions from the log."""
    return (
        "# Rewrite your own instructions\n\n"
        "Below are your instructions and the log of every round so far: which edits were kept and "
        "which were reverted. Rewrite improver.md so that your next edits are more likely to be "
        "kept. Keep its first line. Use write_file with the name improver.md, then call finish.\n\n"
        f"### File improver.md\n```\n{own}\n```\n\n# All rounds so far\n\n" + "\n".join(log) + "\n"
    )


def run_round(model: Model, system: str, user: str, workspace: Workspace) -> Round:
    messages: list[Message] = [Message(role="user", text=user)]
    specs = tools(workspace.allowed)
    calls, cost, tokens_in, tokens_out = 0, Decimal(0), 0, 0

    def done(
        stop: Literal["finished", "call_cap", "too_large", "model_error"], summary: str
    ) -> Round:
        return Round(
            written=workspace.written,
            summary=summary,
            stop=stop,
            calls=calls,
            refusals=list(workspace.refusals),
            cost_usd=cost,
            input_tokens=tokens_in,
            output_tokens=tokens_out,
        )

    while calls < MAX_CALLS:
        request = LLMRequest(
            system=system,
            messages=tuple(messages),
            tools=specs,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
        try:
            response = model.complete(request)
        except RequestTooLarge as error:
            workspace.written = None
            return done("too_large", str(error))
        except ModelOutputError as error:
            workspace.written = None
            return done("model_error", str(error))
        calls += 1
        cost += response.cost_usd
        tokens_in += response.usage.input_tokens
        tokens_out += response.usage.output_tokens
        messages.append(response.message)
        if not response.message.tool_calls:
            messages.append(Message(role="user", text=NUDGE))
            continue
        results: list[ToolResult] = []
        summary: str | None = None
        for call in response.message.tool_calls:
            if call.name == "write_file":
                name, text = call.arguments.get("name"), call.arguments.get("text")
                content = (
                    workspace.write(name, text)
                    if isinstance(name, str) and isinstance(text, str)
                    else "refused: write_file needs a name and a text"
                )
            elif call.name == "finish":
                found = call.arguments.get("summary")
                summary = found if isinstance(found, str) else ""
                content = "the round is over"
            else:
                content = f"refused: there is no tool {call.name}"
            results.append(ToolResult(call_id=call.id, content=content))
        messages.append(Message(role="tool", tool_results=tuple(results)))
        if summary is not None:
            return done("finished", summary)
    return done("call_cap", "")
