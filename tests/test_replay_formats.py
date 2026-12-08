"""AN-1: replay attributes an LLM step to its agent from the system prompt in each adapter's wire
format, so the loop statistics exist for every engine and not only for Anthropic's."""

from pathlib import Path

import pytest
from support.llm import GLM, HAIKU, LOCAL, LUNA

from medivade.agents.system import PLANNER
from medivade.llm.adapters import ADAPTERS
from medivade.llm.engines import EngineConfig
from medivade.llm.types import LLMRequest, Message
from medivade.replay import _actor, _system_text
from medivade.trace import LLMStep, read_trace

FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / "traces" / "eval-v2" / "p-test-112-r0.jsonl"
)
REQUEST = LLMRequest(
    system=PLANNER, messages=(Message(role="user", text="{}"),), tools=(), max_output_tokens=64
)


@pytest.mark.parametrize(
    "engine", [HAIKU, LUNA, GLM, LOCAL], ids=lambda e: e.adapter + "-" + e.name
)
def test_each_wire_format_gives_back_the_system_prompt(engine: EngineConfig) -> None:
    payload = ADAPTERS[engine.adapter].build_request(engine, REQUEST)
    assert _system_text(payload) == PLANNER


@pytest.mark.parametrize(
    "engine", [HAIKU, LUNA, GLM, LOCAL], ids=lambda e: e.adapter + "-" + e.name
)
def test_a_planner_step_is_the_planners_in_every_format(engine: EngineConfig) -> None:
    recorded = next(e for e in read_trace(FIXTURE) if isinstance(e, LLMStep))
    payload = ADAPTERS[engine.adapter].build_request(engine, REQUEST)
    step = recorded.model_copy(
        update={"response": recorded.response.model_copy(update={"request": payload})}
    )
    assert _actor(step, "P") == "Planner"


def test_a_request_with_no_system_prompt_falls_back_to_the_row() -> None:
    recorded = next(e for e in read_trace(FIXTURE) if isinstance(e, LLMStep))
    step = recorded.model_copy(
        update={"response": recorded.response.model_copy(update={"request": {"messages": []}})}
    )
    assert _actor(step, "S") == "S"
