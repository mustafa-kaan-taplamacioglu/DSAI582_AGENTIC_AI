"""Adapter policy, prereg deviations 7 and 8: for Ollama, an assistant turn with neither text nor
a tool call is sent as an empty string, because Ollama rejects `"content": null` there (HTTP 400,
"invalid message content type: <nil>"). Every other provider is sent exactly what it was sent
before, null included, so only the local model's requests change."""

from pydantic import JsonValue
from support.llm import GLM, LOCAL

from medivade.llm.adapters import chat
from medivade.llm.engines import EngineConfig
from medivade.llm.types import LLMRequest, Message, ToolCall


def _assistant_turn(engine: EngineConfig, turn: Message) -> dict[str, JsonValue]:
    request = LLMRequest(
        system="s",
        messages=(Message(role="user", text="Hi."), turn, Message(role="user", text="Again.")),
        max_output_tokens=16,
    )
    messages = chat.build_request(engine, request)["messages"]
    assert isinstance(messages, list)
    sent = messages[2]
    assert isinstance(sent, dict)
    return sent


def test_ollama_gets_an_empty_string_for_a_turn_with_neither_text_nor_a_tool_call() -> None:
    assert LOCAL.provider == "ollama"
    assert _assistant_turn(LOCAL, Message(role="assistant")) == {"role": "assistant", "content": ""}


def test_openrouter_still_gets_null_for_that_turn() -> None:
    assert GLM.provider == "openrouter"
    assert _assistant_turn(GLM, Message(role="assistant")) == {"role": "assistant", "content": None}


def test_a_tool_call_turn_without_text_keeps_null_content_everywhere() -> None:
    call = ToolCall(id="call_1", name="finance_apr", arguments={})
    for engine in (LOCAL, GLM):
        sent = _assistant_turn(engine, Message(role="assistant", tool_calls=(call,)))
        assert sent["content"] is None and "tool_calls" in sent


def test_text_is_sent_as_it_is() -> None:
    for engine in (LOCAL, GLM):
        assert _assistant_turn(engine, Message(role="assistant", text="OK."))["content"] == "OK."
