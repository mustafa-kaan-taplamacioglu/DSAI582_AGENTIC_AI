"""A model's spike before its runs (spec RN-8): S on one dev task under the model's budget,
then five checks on the trace: the adapter answered without a malformed reply, S called tools,
the pinned host served every call, the host accepted the data rule (the call went through with
`data_collection: "deny"`), and no thinking tokens where thinking is off."""

from medivade.llm.engines import EngineConfig
from medivade.trace import End, Event, LLMStep, ToolStep

SERVED_BY: dict[str, str | None] = {
    "haiku-5-5": None,
    "gpt-6-luna": None,
    "deepseek-v4-1-flash-1017": "DeepInfra",
    "mimo-v2-6-flash": "Xiaomi",
    "qwen3-8-flash": "Alibaba",
    "glm-5-3-flash": "Z.AI",
    "qwen3-5-4b-local": None,
}
"""The host each engine's calls report as `served_by`: OpenRouter names the provider it routed
to (the 2026-12-08 spike); Anthropic, OpenAI and Ollama report none."""


def checks(events: list[Event], engine: EngineConfig) -> dict[str, bool]:
    steps = [e for e in events if isinstance(e, LLMStep)]
    end = events[-1]
    served = {s.response.served_by for s in steps}
    thinking = sum(s.response.usage.thinking_tokens for s in steps)
    return {
        "adapter": bool(steps) and isinstance(end, End) and end.stop != "model_error",
        "tool_calls": any(isinstance(e, ToolStep) for e in events),
        "routing": bool(steps) and served == {SERVED_BY[engine.name]},
        "data_collection": bool(steps) or engine.provider != "openrouter",
        "thinking_off": engine.thinking != "off" or thinking == 0,
    }
