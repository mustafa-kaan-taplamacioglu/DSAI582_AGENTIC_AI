"""Engine-neutral messages, tool calls and responses (MOD-1, MOD-2).

Every arm talks to every engine through these types; the adapters translate them to and from
each provider's wire format.
"""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, TypeAdapter, model_validator

type JsonObject = dict[str, JsonValue]
JSON_OBJECT: TypeAdapter[JsonObject] = TypeAdapter(JsonObject)

type StopReason = Literal["end", "tool_use", "max_tokens", "refusal", "other"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ToolSpec(Frozen):
    name: str
    description: str
    parameters: JsonObject
    """JSON Schema of the arguments object."""


class ToolCall(Frozen):
    id: str
    name: str
    arguments: JsonObject


class ToolResult(Frozen):
    call_id: str
    content: str
    is_error: bool = False


class Message(Frozen):
    role: Literal["user", "assistant", "tool"]
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    tool_results: tuple[ToolResult, ...] = ()
    provider_state: JsonObject | None = None
    """Adapter-native data, such as reasoning, that must be sent back on the next turn."""

    @model_validator(mode="after")
    def _fields_match_role(self) -> "Message":
        if self.role != "assistant" and (self.tool_calls or self.provider_state is not None):
            raise ValueError(f"a {self.role} message cannot carry tool calls or provider state")
        if self.role != "tool" and self.tool_results:
            raise ValueError(f"a {self.role} message cannot carry tool results")
        if self.role == "tool" and (self.text or not self.tool_results):
            raise ValueError("a tool message carries tool results and no text")
        return self


class LLMRequest(Frozen):
    system: str
    messages: tuple[Message, ...] = Field(min_length=1)
    tools: tuple[ToolSpec, ...] = ()
    max_output_tokens: int = Field(gt=0)


class Usage(Frozen):
    input_tokens: int
    """Input tokens billed at the full input price (cache reads and writes excluded)."""
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int
    """All output tokens, thinking included."""
    thinking_tokens: int = 0


class ParsedResponse(Frozen):
    message: Message
    stop_reason: StopReason
    raw_stop_reason: str
    usage: Usage
    model_id: str
    served_by: str | None
    """The upstream provider that served the call, when the gateway reports it."""
    reported_cost_usd: Decimal | None


class LLMResponse(Frozen):
    engine: str
    provider: str
    model_id: str
    served_by: str | None
    message: Message
    stop_reason: StopReason
    raw_stop_reason: str
    usage: Usage
    cost_usd: Decimal
    reported_cost_usd: Decimal | None
    estimated_input_tokens: int
    latency_s: float
    attempts: int
    request: JsonObject
    raw_response: JsonObject
