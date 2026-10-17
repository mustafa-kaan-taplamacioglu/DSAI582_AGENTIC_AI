"""SYS-4 and MOD-5: the request ceiling is min(60k, context - 4k); a request over it is refused
before sending, never truncated."""

import pytest
from support.llm import LOCAL, BudgetFactory, FakeTransport, engine

from medivade.llm.ceiling import estimate_input_tokens
from medivade.llm.client import LLMClient
from medivade.llm.errors import RequestTooLarge
from medivade.llm.types import LLMRequest, Message


def _request(characters: int) -> LLMRequest:
    return LLMRequest(
        system="",
        messages=(Message(role="user", text="a" * characters),),
        max_output_tokens=10,
    )


def test_ceiling_is_capped_at_60k_and_leaves_4k_of_context() -> None:
    assert engine(context_window=1_000_000).request_ceiling == 60_000
    assert engine(context_window=50_000).request_ceiling == 46_000
    assert LOCAL.request_ceiling == 12_384


def test_estimate_is_one_token_per_three_characters_of_the_serialised_request() -> None:
    small = estimate_input_tokens(_request(0))
    assert estimate_input_tokens(_request(3_000)) == small + 1_000


def test_a_request_over_the_local_ceiling_is_refused_and_not_sent(
    budget: BudgetFactory,
) -> None:
    transport = FakeTransport([])
    client = LLMClient(LOCAL, transport, budget(ollama="0"))
    with pytest.raises(RequestTooLarge) as caught:
        client.complete(_request(40_000))
    assert caught.value.ceiling == 12_384
    assert transport.sent == []
