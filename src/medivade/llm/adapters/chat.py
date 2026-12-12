"""OpenAI-compatible chat-completions adapter (OpenRouter engines and local Ollama).

OpenRouter requests always carry the pinned provider order, no fallbacks, no providers that
train on prompts, and `require_parameters` so tools are honoured (GRD-5). Reasoning returned by
a model is kept as provider state and sent back on the next assistant turn (MOD-2).
"""

import json
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, JsonValue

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

_ECHOED_FIELDS = ("reasoning_details", "reasoning_content")
_STOP: dict[str, StopReason] = {
    "stop": "end",
    "tool_calls": "tool_use",
    "length": "max_tokens",
    "content_filter": "refusal",
}


def openrouter_routing(engine: EngineConfig) -> JsonObject:
    return {
        "order": list(engine.openrouter_provider_order),
        "allow_fallbacks": False,
        "data_collection": "deny",
        "require_parameters": True,
    }


def _messages(request: LLMRequest, *, ollama: bool) -> list[JsonValue]:
    out: list[JsonValue] = [{"role": "system", "content": request.system}]
    for message in request.messages:
        if message.role == "user":
            out.append({"role": "user", "content": message.text})
        elif message.role == "tool":
            out.extend(
                {"role": "tool", "tool_call_id": r.call_id, "content": r.content}
                for r in message.tool_results
            )
        else:
            # Ollama rejects a null content without tool calls (HTTP 400, prereg deviations 7 and
            # 8), so it alone gets "" there; every other provider is sent what it always was.
            empty = "" if ollama and not message.tool_calls else None
            turn: JsonObject = {"role": "assistant", "content": message.text or empty}
            if message.tool_calls:
                turn["tool_calls"] = [
                    {
                        "id": c.id,
                        "type": "function",
                        "function": {
                            "name": c.name,
                            "arguments": json.dumps(c.arguments, ensure_ascii=False),
                        },
                    }
                    for c in message.tool_calls
                ]
            if message.provider_state is not None:
                turn.update(message.provider_state)
            out.append(turn)
    return out


def build_request(engine: EngineConfig, request: LLMRequest) -> JsonObject:
    payload: JsonObject = {
        "model": engine.model_id,
        "messages": _messages(request, ollama=engine.provider == "ollama"),
        "max_tokens": request.max_output_tokens,
    }
    if request.tools:
        payload["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in request.tools
        ]
    if engine.provider == "openrouter":
        payload["provider"] = openrouter_routing(engine)
        payload["reasoning"] = {"enabled": False} if engine.thinking == "off" else {"effort": "low"}
        payload["usage"] = {"include": True}
    else:
        payload["reasoning_effort"] = "none"
    if engine.temperature is not None:
        payload["temperature"] = engine.temperature
    if engine.top_p is not None:
        payload["top_p"] = engine.top_p
    return payload


class _Function(BaseModel):
    name: str
    arguments: str


class _ToolCall(BaseModel):
    id: str
    type: Literal["function"] = "function"
    function: _Function


class _Message(BaseModel):
    content: str | None = None
    refusal: str | None = None
    tool_calls: list[_ToolCall] | None = None
    reasoning_content: str | None = None
    reasoning_details: list[JsonObject] | None = None


class _Choice(BaseModel):
    finish_reason: str | None = None
    message: _Message


class _PromptDetails(BaseModel):
    cached_tokens: int | None = None
    cache_write_tokens: int | None = None


class _CompletionDetails(BaseModel):
    reasoning_tokens: int | None = None


class _Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    prompt_tokens_details: _PromptDetails | None = None
    completion_tokens_details: _CompletionDetails | None = None
    cost: Decimal | None = None


class _Completion(BaseModel):
    model: str
    provider: str | None = None
    choices: list[_Choice]
    usage: _Usage | None = None


def _arguments(engine: EngineConfig, call: _ToolCall) -> JsonObject:
    try:
        return JSON_OBJECT.validate_json(call.function.arguments or "{}")
    except ValueError as error:
        raise ModelOutputError(
            f"{engine.name} sent arguments for {call.function.name} that are not a JSON object"
        ) from error


def parse_response(engine: EngineConfig, raw: JsonObject) -> ParsedResponse:
    completion = _Completion.model_validate(raw)
    if len(completion.choices) != 1:
        raise ModelOutputError(f"{engine.name} returned {len(completion.choices)} choices")
    if completion.usage is None:
        raise ModelOutputError(f"{engine.name} returned no usage")
    choice = completion.choices[0]
    wire = choice.message
    calls = tuple(
        ToolCall(id=c.id, name=c.function.name, arguments=_arguments(engine, c))
        for c in wire.tool_calls or []
    )
    state: JsonObject = {}
    if wire.reasoning_details:
        details_echo: list[JsonValue] = [*wire.reasoning_details]
        state["reasoning_details"] = details_echo
    if wire.reasoning_content:
        state["reasoning_content"] = wire.reasoning_content
    raw_stop = choice.finish_reason or "none"
    stop: StopReason = "refusal" if wire.refusal else _STOP.get(raw_stop, "other")
    if calls and stop == "end":
        stop = "tool_use"
    usage = completion.usage
    prompt = usage.prompt_tokens_details or _PromptDetails()
    cached = prompt.cached_tokens or 0
    written = prompt.cache_write_tokens or 0
    details = usage.completion_tokens_details or _CompletionDetails()
    return ParsedResponse(
        message=Message(
            role="assistant",
            text=wire.content or wire.refusal or "",
            tool_calls=calls,
            provider_state={k: state[k] for k in _ECHOED_FIELDS if k in state} or None,
        ),
        stop_reason=stop,
        raw_stop_reason=raw_stop,
        usage=Usage(
            input_tokens=usage.prompt_tokens - cached - written,
            cache_read_tokens=cached,
            cache_write_tokens=written,
            output_tokens=usage.completion_tokens,
            thinking_tokens=details.reasoning_tokens or 0,
        ),
        model_id=completion.model,
        served_by=completion.provider,
        reported_cost_usd=usage.cost,
    )
