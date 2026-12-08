"""MOD-1 to MOD-3 on responses recorded from the real endpoint by spikes/engines.py: the
adapter parses them, the tool call is understood, and thinking stays off. The recorded texts
were translated into English on 2026-10-19 (plan/english-system.md); structure and numbers are
as recorded."""

import json
from pathlib import Path

import pytest

from medivade.llm.adapters import ADAPTERS
from medivade.llm.engines import load_engines
from medivade.llm.types import JSON_OBJECT

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "llm"
ENGINES = load_engines(REPO / "engines.toml")


def _turn(engine: str, turn: int) -> tuple[dict[str, object], dict[str, object]]:
    document = json.loads((FIXTURES / engine / f"turn{turn}.json").read_text())
    return document["request"], document["response"]


def test_haiku_recording_exists() -> None:
    assert (FIXTURES / "haiku-5-5" / "turn1.json").is_file()
    assert (FIXTURES / "haiku-5-5" / "turn2.json").is_file()


def test_haiku_turn_one_is_a_finance_apr_call_without_thinking() -> None:
    engine = ENGINES["haiku-5-5"]
    request, response = _turn("haiku-5-5", 1)
    assert request["thinking"] == {"type": "disabled"}
    parsed = ADAPTERS[engine.adapter].parse_response(engine, JSON_OBJECT.validate_python(response))
    assert parsed.stop_reason == "tool_use"
    [call] = parsed.message.tool_calls
    assert call.name == "finance_apr"
    assert call.arguments == {
        "net_disbursed_kurus": 995_000,
        "instalment_kurus": 88_849,
        "months": 12,
    }
    assert parsed.usage.thinking_tokens == 0


def test_haiku_turn_two_answers_with_the_tool_result() -> None:
    engine = ENGINES["haiku-5-5"]
    _, response = _turn("haiku-5-5", 2)
    parsed = ADAPTERS[engine.adapter].parse_response(engine, JSON_OBJECT.validate_python(response))
    assert parsed.stop_reason == "end"
    assert "13.75%" in parsed.message.text
    assert parsed.usage.thinking_tokens == 0


SPIKED = {
    "deepseek-v4-1-flash-1017": "DeepInfra",
    "gpt-6-luna": None,
    "mimo-v2-6-flash": "Xiaomi",
    "qwen3-8-flash": "Alibaba",
    "glm-5-3-flash": "Z.AI",
    "qwen3-5-4b-local": None,
}
"""Engines recorded by the 2026-12-08 spike (plan/model-study.md, steps 10-11), with the
provider OpenRouter says served them; OpenAI and the local engine report none. In the Qwen3.8-Flash
recording the model wrote the currency subunit with its Turkish letter; it is spelled "kurus"
here, as everywhere in the repo (tests/test_english_only.py). Nothing else was changed."""


@pytest.mark.parametrize("name", sorted(SPIKED))
def test_a_spiked_engine_calls_the_tool_then_answers(name: str) -> None:
    engine = ENGINES[name]
    parse = ADAPTERS[engine.adapter].parse_response
    first = parse(engine, JSON_OBJECT.validate_python(_turn(name, 1)[1]))
    second = parse(engine, JSON_OBJECT.validate_python(_turn(name, 2)[1]))
    assert first.stop_reason == "tool_use" and second.stop_reason == "end"
    assert [call.name for call in first.message.tool_calls] == ["finance_apr"]
    assert first.served_by == SPIKED[name] and second.served_by == SPIKED[name]
    if engine.thinking == "off":
        assert first.usage.thinking_tokens == second.usage.thinking_tokens == 0


@pytest.mark.parametrize("name", sorted(SPIKED))
def test_a_spiked_request_carries_the_engines_routing_and_thinking(name: str) -> None:
    engine = ENGINES[name]
    request = _turn(name, 1)[0]
    if engine.provider == "openrouter":
        assert request["provider"] == {
            "order": list(engine.openrouter_provider_order),
            "allow_fallbacks": False,
            "data_collection": "deny",
            "require_parameters": True,
        }
    elif engine.adapter == "openai_responses":
        assert request["reasoning"] == {"effort": "none"} and request["store"] is False
    else:
        assert request["reasoning_effort"] == "none" and "provider" not in request
