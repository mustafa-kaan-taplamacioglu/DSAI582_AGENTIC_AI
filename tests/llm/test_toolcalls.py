"""MOD-2: one internal tool-call format; reasoning that an engine returns is sent back."""

import pytest
from support.llm import GLM, LUNA, tool_round_trip

from medivade.llm.adapters import chat, responses
from medivade.llm.errors import ModelOutputError
from medivade.llm.types import JsonObject, Message, ToolCall


def test_chat_reasoning_details_are_kept_and_echoed_on_the_next_turn() -> None:
    details: list[JsonObject] = [{"type": "reasoning.text", "text": "interest first", "index": 0}]
    raw: JsonObject = {
        "model": "z-ai/glm-5.3-flash",
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "content": None,
                    "reasoning_details": [*details],
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "finance_apr", "arguments": '{"principal": 1000}'},
                        }
                    ],
                },
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    }
    parsed = chat.parse_response(GLM, raw)
    assert parsed.message.provider_state == {"reasoning_details": [*details]}
    assert parsed.message.tool_calls == (
        ToolCall(id="call_1", name="finance_apr", arguments={"principal": 1000}),
    )
    payload = chat.build_request(GLM, tool_round_trip(state=parsed.message.provider_state))
    messages = payload["messages"]
    assert isinstance(messages, list)
    assistant = messages[2]
    assert isinstance(assistant, dict)
    assert assistant["reasoning_details"] == [*details]


def test_responses_reasoning_items_are_sent_back_before_the_call() -> None:
    item: JsonObject = {"type": "reasoning", "id": "rs_1", "summary": []}
    payload = responses.build_request(LUNA, tool_round_trip(state={"reasoning_items": [item]}))
    items = payload["input"]
    assert isinstance(items, list)
    assert items[1] == item
    assert isinstance(items[3], dict)
    assert items[3]["type"] == "function_call"


@pytest.mark.parametrize("arguments", ['{"principal": ', "[1, 2]", '"text"'])
def test_tool_arguments_that_are_not_a_json_object_are_a_model_error(arguments: str) -> None:
    raw: JsonObject = {
        "model": "m",
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "id": "c",
                            "type": "function",
                            "function": {"name": "f", "arguments": arguments},
                        }
                    ],
                },
            }
        ],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1},
    }
    with pytest.raises(ModelOutputError):
        chat.parse_response(GLM, raw)


@pytest.mark.parametrize(
    "fields",
    [
        {"role": "user", "tool_calls": (ToolCall(id="c", name="f", arguments={}),)},
        {"role": "tool", "text": "free text"},
        {"role": "tool"},
        {"role": "user", "provider_state": {"reasoning_content": "x"}},
    ],
)
def test_messages_that_mix_roles_are_rejected(fields: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Message.model_validate(fields)
