"""Anthropic Messages API adapter (Haiku 5.5)."""

import anthropic.types as at
from pydantic import JsonValue

from medivade.llm.engines import EngineConfig
from medivade.llm.errors import ModelOutputError
from medivade.llm.types import (
    JSON_OBJECT,
    JsonObject,
    LLMRequest,
    Message,
    ParsedResponse,
    StopReason,
    ToolCall,
    Usage,
)

_STOP: dict[str, StopReason] = {
    "end_turn": "end",
    "stop_sequence": "end",
    "tool_use": "tool_use",
    "max_tokens": "max_tokens",
    "model_context_window_exceeded": "max_tokens",
    "refusal": "refusal",
}


def _content(message: Message) -> list[JsonValue]:
    if message.role == "tool":
        return [
            {
                "type": "tool_result",
                "tool_use_id": r.call_id,
                "content": r.content,
                "is_error": r.is_error,
            }
            for r in message.tool_results
        ]
    blocks: list[JsonValue] = []
    if message.text:
        blocks.append({"type": "text", "text": message.text})
    blocks.extend(
        {"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments}
        for c in message.tool_calls
    )
    return blocks


def _messages(request: LLMRequest) -> list[JsonValue]:
    """Anthropic roles alternate, so tool results and user text sent together are merged."""
    turns: list[tuple[str, list[JsonValue]]] = []
    for message in request.messages:
        role = "assistant" if message.role == "assistant" else "user"
        if turns and turns[-1][0] == role:
            turns[-1][1].extend(_content(message))
        else:
            turns.append((role, _content(message)))
    return [{"role": role, "content": content} for role, content in turns]


def build_request(engine: EngineConfig, request: LLMRequest) -> JsonObject:
    payload: JsonObject = {
        "model": engine.model_id,
        "max_tokens": request.max_output_tokens,
        "system": request.system,
        "messages": _messages(request),
        "thinking": {"type": "disabled"},
    }
    if request.tools:
        payload["tools"] = [
            {"name": t.name, "description": t.description, "input_schema": t.parameters}
            for t in request.tools
        ]
    if engine.temperature is not None:
        payload["temperature"] = engine.temperature
    if engine.top_p is not None:
        payload["top_p"] = engine.top_p
    return payload


def parse_response(engine: EngineConfig, raw: JsonObject) -> ParsedResponse:
    response = at.Message.model_validate(raw)
    texts: list[str] = []
    calls: list[ToolCall] = []
    for block in response.content:
        if isinstance(block, at.TextBlock):
            texts.append(block.text)
        elif isinstance(block, at.ToolUseBlock):
            calls.append(
                ToolCall(
                    id=block.id, name=block.name, arguments=JSON_OBJECT.validate_python(block.input)
                )
            )
        elif isinstance(block, at.ThinkingBlock | at.RedactedThinkingBlock):
            raise ModelOutputError(f"{engine.name} returned thinking while thinking is disabled")
        else:
            raise ModelOutputError(f"{engine.name} returned an unsupported block: {block.type}")
    usage = response.usage
    details = usage.output_tokens_details
    raw_stop = response.stop_reason or "none"
    return ParsedResponse(
        message=Message(role="assistant", text="".join(texts), tool_calls=tuple(calls)),
        stop_reason=_STOP.get(raw_stop, "other"),
        raw_stop_reason=raw_stop,
        usage=Usage(
            input_tokens=usage.input_tokens,
            cache_read_tokens=usage.cache_read_input_tokens or 0,
            cache_write_tokens=usage.cache_creation_input_tokens or 0,
            output_tokens=usage.output_tokens,
            thinking_tokens=details.thinking_tokens if details is not None else 0,
        ),
        model_id=response.model,
        served_by=None,
        reported_cost_usd=None,
    )
