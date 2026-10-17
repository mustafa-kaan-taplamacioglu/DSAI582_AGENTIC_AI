"""Engine configurations, requests and a fake transport for the LLM-layer tests."""

from typing import Protocol

from medivade.llm.budget import BudgetGuard
from medivade.llm.engines import EngineConfig
from medivade.llm.errors import TransportError
from medivade.llm.types import JsonObject, LLMRequest, Message, ToolCall, ToolResult, ToolSpec


def engine(**overrides: str | int | float | tuple[str, ...] | None) -> EngineConfig:
    """An OpenRouter engine by default; overrides switch it to another provider."""
    fields: dict[str, str | int | float | tuple[str, ...] | None] = {
        "name": "test-engine",
        "adapter": "openai_chat",
        "provider": "openrouter",
        "model_id": "vendor/model",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "openrouter_provider_order": ("Vendor",),
        "thinking": "off",
        "context_window": 128_000,
        "timeout_s": 120,
        "price_in_per_mtok": "1.00",
        "price_out_per_mtok": "2.00",
        "prices_checked_on": "2026-10-18",
    }
    fields.update(overrides)
    return EngineConfig.model_validate(fields)


HAIKU = engine(
    name="haiku",
    adapter="anthropic",
    provider="anthropic",
    model_id="claude-haiku-5-5",
    base_url=None,
    api_key_env="ANTHROPIC_API_KEY",
    openrouter_provider_order=(),
)
LUNA = engine(
    name="luna",
    adapter="openai_responses",
    provider="openai",
    model_id="gpt-6-luna",
    base_url=None,
    api_key_env="OPENAI_API_KEY",
    openrouter_provider_order=(),
)
GLM = engine(
    name="glm", model_id="z-ai/glm-5.3-flash", openrouter_provider_order=("Z.AI",), thinking="low"
)
LOCAL = engine(
    name="local",
    provider="ollama",
    model_id="qwen3.5:4b",
    base_url="http://localhost:11434/v1",
    api_key_env=None,
    openrouter_provider_order=(),
    context_window=16_384,
    timeout_s=600,
    price_in_per_mtok="0",
    price_out_per_mtok="0",
)

LOOKUP = ToolSpec(
    name="finance_apr",
    description="Annual cost rate of a cash-flow schedule.",
    parameters={"type": "object", "properties": {"principal": {"type": "integer"}}},
)


def tool_round_trip(state: JsonObject | None = None) -> LLMRequest:
    """user → assistant tool call → tool result → user, the shape every engine must carry."""
    return LLMRequest(
        system="Sen bir ödeme planı asistanısın.",
        messages=(
            Message(role="user", text="Taksit tutarını hesapla."),
            Message(
                role="assistant",
                text="Hesaplıyorum.",
                tool_calls=(
                    ToolCall(id="call_1", name="finance_apr", arguments={"principal": 1000}),
                ),
                provider_state=state,
            ),
            Message(role="tool", tool_results=(ToolResult(call_id="call_1", content="0.1375"),)),
            Message(role="user", text="Teşekkürler."),
        ),
        tools=(LOOKUP,),
        max_output_tokens=256,
    )


class FakeTransport:
    """Replays scripted replies: a raw JSON body, or a TransportError to raise."""

    def __init__(self, replies: list[JsonObject | TransportError]) -> None:
        self.replies = replies
        self.sent: list[tuple[str, JsonObject]] = []

    def send(self, path: str, payload: JsonObject) -> JsonObject:
        self.sent.append((path, payload))
        reply = self.replies.pop(0)
        if isinstance(reply, TransportError):
            raise reply
        return reply


class BudgetFactory(Protocol):
    """Builds a budget with a total and per-provider ceilings, in USD strings."""

    def __call__(self, total: str = "5.00", **providers: str) -> BudgetGuard: ...
