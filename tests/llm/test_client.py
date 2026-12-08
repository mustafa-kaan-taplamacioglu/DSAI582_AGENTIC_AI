"""LLMClient call path: transient errors are retried 3 times with logging, then `error_infra`;
a rejected request is a loud harness error; the response keeps what the trace needs."""

import pytest
from pydantic import ValidationError
from support.llm import BudgetFactory, FakeTransport, engine, tool_round_trip

from medivade.llm.ceiling import check_ceiling
from medivade.llm.client import LLMClient, make_transport
from medivade.llm.errors import (
    InfraUnavailable,
    MissingCredential,
    ModelOutputError,
    RequestRejected,
    TransportError,
)
from medivade.llm.transport import AnthropicTransport, OpenAITransport
from medivade.llm.types import JsonObject

REPLY: JsonObject = {
    "model": "vendor/model",
    "provider": "Vendor",
    "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "ok"}}],
    "usage": {"prompt_tokens": 10, "completion_tokens": 2},
}


def _busy() -> TransportError:
    return TransportError("HTTP 429: busy", retryable=True, status=429)


def test_transient_errors_are_retried_with_backoff(
    budget: BudgetFactory, caplog: pytest.LogCaptureFixture
) -> None:
    delays: list[float] = []
    client = LLMClient(
        engine(), FakeTransport([_busy(), _busy(), REPLY]), budget(), sleep=delays.append
    )
    response = client.complete(tool_round_trip())
    assert response.attempts == 3
    assert delays == [1.0, 2.0]
    assert caplog.text.count("transient error") == 2


def test_exhausted_retries_end_in_infra_unavailable(budget: BudgetFactory) -> None:
    transport = FakeTransport([_busy(), _busy(), _busy(), _busy()])
    client = LLMClient(engine(), transport, budget(), sleep=lambda _: None)
    with pytest.raises(InfraUnavailable):
        client.complete(tool_round_trip())
    assert len(transport.sent) == 4


def test_a_rejected_request_is_not_retried(budget: BudgetFactory) -> None:
    transport = FakeTransport(
        [TransportError("HTTP 400: bad tool schema", retryable=False, status=400)]
    )
    client = LLMClient(engine(), transport, budget(), sleep=lambda _: None)
    with pytest.raises(RequestRejected):
        client.complete(tool_round_trip())
    assert len(transport.sent) == 1


def test_response_keeps_payload_raw_body_and_served_provider(
    budget: BudgetFactory,
) -> None:
    transport = FakeTransport([REPLY])
    response = LLMClient(engine(), transport, budget()).complete(tool_round_trip())
    assert transport.sent[0][0] == "/chat/completions"
    assert response.request == transport.sent[0][1]
    assert response.raw_response == REPLY
    assert response.served_by == "Vendor"
    assert response.estimated_input_tokens > 0


def test_make_transport_reads_the_key_from_the_environment_only() -> None:
    with pytest.raises(MissingCredential, match="OPENROUTER_API_KEY"):
        make_transport(engine(), environ={})
    fake_key = "sk-or-v1-" + "0" * 64
    assert isinstance(
        make_transport(engine(), environ={"OPENROUTER_API_KEY": fake_key}), OpenAITransport
    )
    haiku = engine(
        adapter="anthropic",
        provider="anthropic",
        base_url=None,
        api_key_env="ANTHROPIC_API_KEY",
        openrouter_provider_order=(),
    )
    assert isinstance(make_transport(haiku, environ={"ANTHROPIC_API_KEY": "k"}), AnthropicTransport)


def _two_choices() -> JsonObject:
    choices = REPLY["choices"]
    assert isinstance(choices, list)
    return REPLY | {"choices": [*choices, *choices]}


@pytest.mark.parametrize(
    ("reply", "error"),
    [(_two_choices(), ModelOutputError), (REPLY | {"choices": "none"}, ModelOutputError)],
)
def test_a_reply_that_does_not_parse_is_recorded_at_its_worst_case_cost(
    budget: BudgetFactory, reply: JsonObject, error: type[Exception]
) -> None:
    """Amendment A3: the provider answered and charged, so the cap must count the call."""
    guard, found, request = budget(), engine(), tool_round_trip()
    with pytest.raises(error):
        LLMClient(found, FakeTransport([reply]), guard).complete(request)
    estimate = check_ceiling(request, found.request_ceiling)
    assert guard.spent_usd() == found.worst_case_cost_usd(estimate, request.max_output_tokens)


def test_a_reply_the_adapters_schema_rejects_is_a_model_output_error(budget: BudgetFactory) -> None:
    """Spec RN-1: such a reply fails its task as model_error; the parser's message is the cause."""
    guard = budget()
    with pytest.raises(ModelOutputError) as raised:
        LLMClient(engine(), FakeTransport([REPLY | {"choices": "none"}]), guard).complete(
            tool_round_trip()
        )
    assert isinstance(raised.value.__cause__, ValidationError)
    assert len(guard.records()) == 1
