"""One client interface for every engine (MOD-1 to MOD-3, GRD-3 to GRD-5, SYS-4)."""

from medivade.llm.budget import BudgetGuard
from medivade.llm.client import LLMClient, make_transport
from medivade.llm.engines import EngineConfig, load_engines
from medivade.llm.errors import (
    BudgetExceeded,
    InfraUnavailable,
    LLMError,
    MissingCredential,
    ModelOutputError,
    RequestRejected,
    RequestTooLarge,
)
from medivade.llm.types import LLMRequest, LLMResponse, Message, ToolCall, ToolResult, ToolSpec

__all__ = [
    "BudgetExceeded",
    "BudgetGuard",
    "EngineConfig",
    "InfraUnavailable",
    "LLMClient",
    "LLMError",
    "LLMRequest",
    "LLMResponse",
    "Message",
    "MissingCredential",
    "ModelOutputError",
    "RequestRejected",
    "RequestTooLarge",
    "ToolCall",
    "ToolResult",
    "ToolSpec",
    "load_engines",
    "make_transport",
]
