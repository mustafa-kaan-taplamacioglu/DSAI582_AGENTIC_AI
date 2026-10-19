"""MOD-1: each adapter turns one engine-neutral request into its wire format and back.

The raw responses here are hand-written in each provider's documented shape; W1 step 4 adds
responses recorded from the real endpoints.
"""

from decimal import Decimal

from support.llm import GLM, HAIKU, LOCAL, LUNA, engine, tool_round_trip

from medivade.llm.adapters import anthropic, chat, responses
from medivade.llm.types import JsonObject, ToolCall


def test_anthropic_request_alternates_roles_and_links_tool_results() -> None:
    payload = anthropic.build_request(HAIKU, tool_round_trip())
    assert payload["model"] == "claude-haiku-5-5"
    assert payload["system"] == "You are a payment plan assistant."
    assert payload["messages"] == [
        {"role": "user", "content": [{"type": "text", "text": "Work out the instalment."}]},
        {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "Calculating."},
                {
                    "type": "tool_use",
                    "id": "call_1",
                    "name": "finance_apr",
                    "input": {"principal": 1000},
                },
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "call_1",
                    "content": "0.1375",
                    "is_error": False,
                },
                {"type": "text", "text": "Thank you."},
            ],
        },
    ]
    assert payload["tools"] == [
        {
            "name": "finance_apr",
            "description": "Annual cost rate of a cash-flow schedule.",
            "input_schema": {"type": "object", "properties": {"principal": {"type": "integer"}}},
        }
    ]


def test_anthropic_response_is_parsed() -> None:
    raw: JsonObject = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [
            {"type": "text", "text": "Looking."},
            {"type": "tool_use", "id": "toolu_1", "name": "finance_apr", "input": {"principal": 5}},
        ],
        "stop_reason": "tool_use",
        "stop_sequence": None,
        "usage": {
            "input_tokens": 100,
            "output_tokens": 20,
            "cache_read_input_tokens": 50,
            "cache_creation_input_tokens": 10,
        },
    }
    parsed = anthropic.parse_response(HAIKU, raw)
    assert parsed.message.text == "Looking."
    assert parsed.message.tool_calls == (
        ToolCall(id="toolu_1", name="finance_apr", arguments={"principal": 5}),
    )
    assert parsed.stop_reason == "tool_use"
    assert (parsed.usage.input_tokens, parsed.usage.cache_read_tokens) == (100, 50)
    assert (parsed.usage.cache_write_tokens, parsed.usage.output_tokens) == (10, 20)


def test_responses_request_uses_function_call_items() -> None:
    payload = responses.build_request(LUNA, tool_round_trip())
    assert payload["instructions"] == "You are a payment plan assistant."
    assert payload["store"] is False
    assert payload["input"] == [
        {"role": "user", "content": "Work out the instalment."},
        {"role": "assistant", "content": "Calculating."},
        {
            "type": "function_call",
            "call_id": "call_1",
            "name": "finance_apr",
            "arguments": '{"principal": 1000}',
        },
        {"type": "function_call_output", "call_id": "call_1", "output": "0.1375"},
        {"role": "user", "content": "Thank you."},
    ]


def test_responses_response_is_parsed_with_cached_tokens_split_out() -> None:
    raw: JsonObject = {
        "id": "resp_1",
        "object": "response",
        "created_at": 1,
        "model": "gpt-6-luna",
        "status": "completed",
        "output": [
            {
                "type": "function_call",
                "id": "fc_1",
                "call_id": "call_9",
                "name": "finance_apr",
                "arguments": '{"principal": 7}',
                "status": "completed",
            }
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {
            "input_tokens": 120,
            "input_tokens_details": {"cached_tokens": 20, "cache_write_tokens": 0},
            "output_tokens": 15,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": 135,
        },
    }
    parsed = responses.parse_response(LUNA, raw)
    assert parsed.message.tool_calls == (
        ToolCall(id="call_9", name="finance_apr", arguments={"principal": 7}),
    )
    assert parsed.stop_reason == "tool_use"
    assert (parsed.usage.input_tokens, parsed.usage.cache_read_tokens) == (100, 20)


def test_chat_request_carries_tool_messages() -> None:
    payload = chat.build_request(engine(), tool_round_trip())
    assert payload["messages"] == [
        {"role": "system", "content": "You are a payment plan assistant."},
        {"role": "user", "content": "Work out the instalment."},
        {
            "role": "assistant",
            "content": "Calculating.",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "finance_apr", "arguments": '{"principal": 1000}'},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "call_1", "content": "0.1375"},
        {"role": "user", "content": "Thank you."},
    ]


def _chat_raw(message: JsonObject, finish: str, usage: JsonObject) -> JsonObject:
    return {
        "id": "gen-1",
        "object": "chat.completion",
        "created": 1,
        "model": "z-ai/glm-5.3-flash",
        "provider": "Z.AI",
        "choices": [
            {"index": 0, "finish_reason": finish, "message": {"role": "assistant", **message}}
        ],
        "usage": usage,
    }


def test_chat_response_reports_provider_cost_and_reasoning_tokens() -> None:
    raw = _chat_raw(
        {"content": "All right.", "reasoning": "a short thought"},
        "stop",
        {
            "prompt_tokens": 300,
            "completion_tokens": 40,
            "total_tokens": 340,
            "prompt_tokens_details": {"cached_tokens": 100},
            "completion_tokens_details": {"reasoning_tokens": 12},
            "cost": 0.0001234,
        },
    )
    parsed = chat.parse_response(GLM, raw)
    assert parsed.message.text == "All right."
    assert parsed.stop_reason == "end"
    assert parsed.served_by == "Z.AI"
    assert parsed.reported_cost_usd == Decimal("0.0001234")
    assert (parsed.usage.input_tokens, parsed.usage.cache_read_tokens) == (200, 100)
    assert parsed.usage.thinking_tokens == 12


def test_local_engine_uses_the_same_chat_format_without_routing() -> None:
    payload = chat.build_request(LOCAL, tool_round_trip())
    assert payload["model"] == "qwen3.5:4b"
    assert "provider" not in payload
    assert payload["reasoning_effort"] == "none"
