"""MOD-1 to MOD-3 on responses recorded from the real endpoint by spikes/engines.py: the
adapter parses them, the tool call is understood, and thinking stays off. The recorded texts
were translated into English on 2026-10-19 (plan/english-system.md); structure and numbers are
as recorded."""

import json
from pathlib import Path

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
