"""OpenAI Responses API adapter (GPT-6 Luna). Stateless: `store` is false."""

import json

import openai.types.responses as rt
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


def _items(message: Message) -> list[JsonValue]:
    if message.role == "user":
        return [{"role": "user", "content": message.text}]
    if message.role == "tool":
        return [
            {"type": "function_call_output", "call_id": r.call_id, "output": r.content}
            for r in message.tool_results
        ]
    items: list[JsonValue] = []
    if message.provider_state is not None:
        reasoning = message.provider_state.get("reasoning_items")
        if isinstance(reasoning, list):
            items.extend(reasoning)
    if message.text:
        items.append({"role": "assistant", "content": message.text})
    items.extend(
        {
            "type": "function_call",
            "call_id": c.id,
            "name": c.name,
            "arguments": json.dumps(c.arguments, ensure_ascii=False),
        }
        for c in message.tool_calls
    )
    return items


def build_request(engine: EngineConfig, request: LLMRequest) -> JsonObject:
    payload: JsonObject = {
        "model": engine.model_id,
        "instructions": request.system,
        "input": [item for message in request.messages for item in _items(message)],
        "max_output_tokens": request.max_output_tokens,
        "reasoning": {"effort": "none" if engine.thinking == "off" else "low"},
        "store": False,
    }
    if request.tools:
        payload["tools"] = [
            {
                "type": "function",
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
                "strict": False,
            }
            for t in request.tools
        ]
    if engine.temperature is not None:
        payload["temperature"] = engine.temperature
    if engine.top_p is not None:
        payload["top_p"] = engine.top_p
    return payload


def _arguments(engine: EngineConfig, call: rt.ResponseFunctionToolCall) -> JsonObject:
    try:
        return JSON_OBJECT.validate_json(call.arguments)
    except ValueError as error:
        raise ModelOutputError(
            f"{engine.name} sent arguments for {call.name} that are not a JSON object"
        ) from error


def parse_response(engine: EngineConfig, raw: JsonObject) -> ParsedResponse:
    response = rt.Response.model_validate(raw)
    texts: list[str] = []
    calls: list[ToolCall] = []
    reasoning: list[JsonValue] = []
    refused = False
    for item in response.output:
        if isinstance(item, rt.ResponseOutputMessage):
            for part in item.content:
                if isinstance(part, rt.ResponseOutputText):
                    texts.append(part.text)
                else:
                    refused = True
                    texts.append(part.refusal)
        elif isinstance(item, rt.ResponseFunctionToolCall):
            calls.append(
                ToolCall(id=item.call_id, name=item.name, arguments=_arguments(engine, item))
            )
        elif isinstance(item, rt.ResponseReasoningItem):
            reasoning.append(
                JSON_OBJECT.validate_python(item.model_dump(mode="json", exclude_none=True))
            )
        else:
            raise ModelOutputError(
                f"{engine.name} returned an unsupported output item: {item.type}"
            )
    incomplete = response.incomplete_details.reason if response.incomplete_details else None
    stop: StopReason
    if refused:
        stop = "refusal"
    elif incomplete == "max_output_tokens":
        stop = "max_tokens"
    elif incomplete is not None:
        stop = "other"
    elif calls:
        stop = "tool_use"
    else:
        stop = "end"
    usage = response.usage
    if usage is None:
        raise ModelOutputError(f"{engine.name} returned no usage")
    cached = usage.input_tokens_details.cached_tokens
    return ParsedResponse(
        message=Message(
            role="assistant",
            text="".join(texts),
            tool_calls=tuple(calls),
            provider_state={"reasoning_items": reasoning} if reasoning else None,
        ),
        stop_reason=stop,
        raw_stop_reason=incomplete or str(response.status),
        usage=Usage(
            input_tokens=usage.input_tokens - cached,
            cache_read_tokens=cached,
            output_tokens=usage.output_tokens,
            thinking_tokens=usage.output_tokens_details.reasoning_tokens,
        ),
        model_id=response.model,
        served_by=None,
        reported_cost_usd=None,
    )
