"""MOD-3: every engine is asked for its lowest thinking setting; GLM, which cannot turn
thinking off, runs at effort low. Recorded responses (W1 step 4) add the zero-token check."""

from support.llm import GLM, HAIKU, LOCAL, LUNA, engine, tool_round_trip

from medivade.llm.adapters import anthropic, chat, responses


def test_haiku_thinking_is_disabled() -> None:
    assert anthropic.build_request(HAIKU, tool_round_trip())["thinking"] == {"type": "disabled"}


def test_luna_reasoning_effort_is_none() -> None:
    assert responses.build_request(LUNA, tool_round_trip())["reasoning"] == {"effort": "none"}


def test_openrouter_reasoning_is_disabled_unless_the_engine_says_low() -> None:
    assert chat.build_request(engine(), tool_round_trip())["reasoning"] == {"enabled": False}
    assert chat.build_request(GLM, tool_round_trip())["reasoning"] == {"effort": "low"}


def test_local_reasoning_effort_is_none() -> None:
    assert chat.build_request(LOCAL, tool_round_trip())["reasoning_effort"] == "none"
