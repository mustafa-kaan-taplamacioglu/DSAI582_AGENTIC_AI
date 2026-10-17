"""Wire-format adapters: pure functions from `LLMRequest` to a payload, and back (MOD-1)."""

from collections.abc import Callable
from typing import NamedTuple

from medivade.llm.adapters import anthropic, chat, responses
from medivade.llm.engines import EngineConfig
from medivade.llm.types import JsonObject, LLMRequest, ParsedResponse


class Adapter(NamedTuple):
    path: str
    """Endpoint path relative to the client's base URL."""
    build_request: Callable[[EngineConfig, LLMRequest], JsonObject]
    parse_response: Callable[[EngineConfig, JsonObject], ParsedResponse]


ADAPTERS: dict[str, Adapter] = {
    "anthropic": Adapter("/v1/messages", anthropic.build_request, anthropic.parse_response),
    "openai_responses": Adapter("/responses", responses.build_request, responses.parse_response),
    "openai_chat": Adapter("/chat/completions", chat.build_request, chat.parse_response),
}
