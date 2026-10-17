"""GRD-5: every OpenRouter request pins its provider, allows no fallback, excludes providers
that train on prompts, and requires tool support."""

import pytest
from support.llm import GLM, engine, tool_round_trip

from medivade.llm.adapters import chat


def test_openrouter_payload_carries_all_routing_fields() -> None:
    payload = chat.build_request(GLM, tool_round_trip())
    assert payload["provider"] == {
        "order": ["Z.AI"],
        "allow_fallbacks": False,
        "data_collection": "deny",
        "require_parameters": True,
    }


def test_an_openrouter_engine_without_a_pinned_provider_is_rejected() -> None:
    with pytest.raises(ValueError, match="pin"):
        engine(openrouter_provider_order=())


def test_a_non_openrouter_engine_cannot_take_a_provider_order() -> None:
    with pytest.raises(ValueError, match="only OpenRouter"):
        engine(
            adapter="anthropic",
            provider="anthropic",
            base_url=None,
            api_key_env="ANTHROPIC_API_KEY",
        )
