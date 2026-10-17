"""Engine definitions loaded from `engines.toml` (spec §2.7).

The model is configuration, not code: every agent calls the same `LLMClient`, and the engine
decides the adapter, endpoint, thinking setting, prices and request ceiling.
"""

import tomllib
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from medivade.domain.base import Frozen
from medivade.llm.types import Usage

MAX_REQUEST_TOKENS = 60_000
"""Per-request input ceiling for every engine (D5). Below Haiku's long-prompt price tier."""
CONTEXT_HEADROOM = 4_000
_PER_MTOK = Decimal(1_000_000)


class EngineConfig(Frozen):
    name: str
    role: Literal["arm", "paraphrase"] = "arm"
    adapter: Literal["anthropic", "openai_responses", "openai_chat"]
    provider: Literal["anthropic", "openai", "openrouter", "ollama"]
    model_id: str
    base_url: str | None = None
    api_key_env: str | None = None
    openrouter_provider_order: tuple[str, ...] = ()
    thinking: Literal["off", "low"]
    context_window: int = Field(gt=CONTEXT_HEADROOM)
    timeout_s: int = Field(gt=0)
    temperature: float | None = None
    top_p: float | None = None
    price_in_per_mtok: Decimal = Field(ge=0)
    price_out_per_mtok: Decimal = Field(ge=0)
    price_cache_read_per_mtok: Decimal | None = Field(default=None, ge=0)
    price_cache_write_per_mtok: Decimal | None = Field(default=None, ge=0)
    prices_checked_on: date

    @model_validator(mode="after")
    def _consistent(self) -> "EngineConfig":
        expected_adapter = {
            "anthropic": "anthropic",
            "openai": "openai_responses",
            "openrouter": "openai_chat",
            "ollama": "openai_chat",
        }[self.provider]
        if self.adapter != expected_adapter:
            raise ValueError(f"provider {self.provider} uses adapter {expected_adapter}")
        if self.provider == "openrouter" and not self.openrouter_provider_order:
            raise ValueError("an OpenRouter engine must pin its upstream provider (GRD-5)")
        if self.provider != "openrouter" and self.openrouter_provider_order:
            raise ValueError("only OpenRouter engines take a provider order")
        if self.provider == "ollama":
            if self.api_key_env is not None or self.base_url is None:
                raise ValueError("an Ollama engine has a base_url and no API key")
        elif self.api_key_env is None:
            raise ValueError(f"a {self.provider} engine needs api_key_env")
        if self.provider == "anthropic" and (
            self.temperature is not None or self.top_p is not None
        ):
            raise ValueError("Haiku 5.5 rejects sampling parameters; leave them unset")
        if self.thinking == "low" and self.provider not in {"openrouter", "openai"}:
            raise ValueError(f"thinking 'low' is not supported for provider {self.provider}")
        return self

    @property
    def request_ceiling(self) -> int:
        """min(60k, context window - 4k) input tokens (D5)."""
        return min(MAX_REQUEST_TOKENS, self.context_window - CONTEXT_HEADROOM)

    def cost_usd(self, usage: Usage) -> Decimal:
        cache_read = self.price_cache_read_per_mtok
        cache_write = self.price_cache_write_per_mtok
        total = (
            usage.input_tokens * self.price_in_per_mtok
            + usage.cache_read_tokens
            * (self.price_in_per_mtok if cache_read is None else cache_read)
            + usage.cache_write_tokens
            * (self.price_in_per_mtok if cache_write is None else cache_write)
            + usage.output_tokens * self.price_out_per_mtok
        )
        return total / _PER_MTOK

    def worst_case_cost_usd(self, input_tokens: int, max_output_tokens: int) -> Decimal:
        """Upper bound used before a call: every input token at the full input price."""
        return (
            input_tokens * self.price_in_per_mtok + max_output_tokens * self.price_out_per_mtok
        ) / _PER_MTOK


def load_engines(path: Path) -> dict[str, EngineConfig]:
    with path.open("rb") as handle:
        document = tomllib.load(handle)
    tables = document.get("engines")
    if not isinstance(tables, dict) or not tables:
        raise ValueError(f"{path} has no [engines.<name>] tables")
    engines: dict[str, EngineConfig] = {}
    for name, table in tables.items():
        if not isinstance(table, dict):
            raise ValueError(f"engines.{name} in {path} is not a table")
        engines[name] = EngineConfig.model_validate({"name": name, **table})
    return engines
