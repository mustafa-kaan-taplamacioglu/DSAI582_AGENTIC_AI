"""MOD-6 and GRD-5: Pi's calls pass through LLMClient, carry the routing fields, respect the
budget, are traced, and reach Pi intact whether streamed or not."""

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from support.llm import GLM, FakeTransport

from medivade.llm.budget import BudgetConfig, BudgetGuard
from medivade.llm.client import LLMClient
from medivade.llm.engines import EngineConfig
from medivade.llm.secrets import find_key_like
from medivade.llm.types import JsonObject
from medivade.pi.proxy import BadRequest, ChatBody, Proxy, make_server, to_llm_request

TOKEN = "t" * 40

UPSTREAM_REPLY: JsonObject = {
    "model": "z-ai/glm-5.3-flash",
    "provider": "Z.AI",
    "choices": [
        {
            "finish_reason": "tool_calls",
            "message": {
                "role": "assistant",
                "content": "Calculating.",
                "tool_calls": [
                    {
                        "id": "call_7",
                        "type": "function",
                        "function": {"name": "finance_apr", "arguments": '{"months": 12}'},
                    }
                ],
            },
        }
    ],
    "usage": {"prompt_tokens": 120, "completion_tokens": 30},
}

PI_REQUEST: JsonObject = {
    "model": "glm",
    "messages": [
        {"role": "system", "content": "You are a payment plan assistant."},
        {"role": "user", "content": [{"type": "text", "text": "What is the annual cost rate?"}]},
    ],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "finance_apr",
                "description": "Annual cost rate",
                "parameters": {"type": "object", "properties": {"months": {"type": "integer"}}},
            },
        }
    ],
    "max_tokens": 512,
    "temperature": 0.3,
}


class Running:
    def __init__(self, url: str, transport: FakeTransport, trace: Path, guard: BudgetGuard) -> None:
        self.url = url
        self.transport = transport
        self.trace = trace
        self.guard = guard

    def post(self, body: JsonObject, **header_overrides: str) -> tuple[int, bytes]:
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"}
        headers.update(header_overrides)
        request = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode(),
            headers={k: v for k, v in headers.items() if v},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as reply:
                return reply.status, reply.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()


def _start(tmp_path: Path, replies: list[JsonObject], total: str = "1.00") -> Iterator[Running]:
    transport = FakeTransport([*replies])
    guard = BudgetGuard(
        BudgetConfig(
            name="proxy-test",
            approved_by="Kaan",
            approved_on=date(2026, 10, 18),
            total_usd=Decimal(total),
            providers={"openrouter": Decimal(total)},
            ledger="spend.jsonl",
        ),
        tmp_path / "spend.jsonl",
    )

    def make_client(engine: EngineConfig) -> LLMClient:
        return LLMClient(engine, transport, guard)

    trace = tmp_path / "trace.jsonl"
    server = make_server(Proxy({"glm": GLM}, make_client, trace, TOKEN), 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[0], server.server_address[1]
    assert host == "127.0.0.1"
    try:
        yield Running(f"http://{host}:{port}/v1/chat/completions", transport, trace, guard)
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def proxy(tmp_path: Path) -> Iterator[Running]:
    yield from _start(tmp_path, [UPSTREAM_REPLY])


def test_pi_request_reaches_upstream_with_routing_fields(proxy: Running) -> None:
    status, body = proxy.post(PI_REQUEST)
    assert status == 200
    path, payload = proxy.transport.sent[0]
    assert path == "/chat/completions"
    assert payload["provider"] == {
        "order": ["Z.AI"],
        "allow_fallbacks": False,
        "data_collection": "deny",
        "require_parameters": True,
    }
    assert "temperature" not in payload
    reply = json.loads(body)
    message = reply["choices"][0]["message"]
    assert message["content"] == "Calculating."
    assert message["tool_calls"][0]["function"] == {
        "name": "finance_apr",
        "arguments": '{"months": 12}',
    }
    assert reply["choices"][0]["finish_reason"] == "tool_calls"


def test_streamed_reply_reassembles_to_the_same_message(proxy: Running) -> None:
    status, body = proxy.post(
        {**PI_REQUEST, "stream": True, "stream_options": {"include_usage": True}}
    )
    assert status == 200
    events = [line.removeprefix("data: ") for line in body.decode().split("\n\n") if line]
    assert events[-1] == "[DONE]"
    chunks = [json.loads(e) for e in events[:-1]]
    text = "".join(c["choices"][0]["delta"].get("content", "") for c in chunks if c["choices"])
    calls = [
        tc for c in chunks if c["choices"] for tc in c["choices"][0]["delta"].get("tool_calls", [])
    ]
    finishes = [c["choices"][0]["finish_reason"] for c in chunks if c["choices"]]
    assert text == "Calculating."
    assert [(c["id"], c["function"]["name"], c["function"]["arguments"]) for c in calls] == [
        ("call_7", "finance_apr", '{"months": 12}')
    ]
    assert finishes[-1] == "tool_calls"
    assert chunks[-1]["usage"] == {
        "prompt_tokens": 120,
        "completion_tokens": 30,
        "total_tokens": 150,
    }


def test_every_call_is_traced_without_keys(proxy: Running) -> None:
    proxy.post(PI_REQUEST)
    records = [json.loads(line) for line in proxy.trace.read_text().splitlines()]
    assert len(records) == 1
    assert records[0]["engine"] == "glm"
    assert records[0]["response"]["served_by"] == "Z.AI"
    assert records[0]["pi_request"]["temperature"] == 0.3
    assert find_key_like(proxy.trace.read_text()) == []
    assert proxy.guard.spent_usd() > 0


def test_a_call_over_budget_is_refused_and_never_sent(tmp_path: Path) -> None:
    for running in _start(tmp_path, [UPSTREAM_REPLY], total="0.0000001"):
        status, body = running.post(PI_REQUEST)
        assert status == 402
        assert json.loads(body)["error"]["type"] == "BudgetExceeded"
        assert running.transport.sent == []
        traced = json.loads(running.trace.read_text().splitlines()[-1])
        assert traced["error"] == "BudgetExceeded"
        assert traced["pi_request"]["model"] == "glm"


def test_an_unknown_engine_is_refused(proxy: Running) -> None:
    status, _ = proxy.post({**PI_REQUEST, "model": "gpt-9"})
    assert status == 404
    assert proxy.transport.sent == []


def test_consecutive_tool_messages_become_one_tool_turn() -> None:
    body = ChatBody.model_validate(
        {
            "model": "glm",
            "messages": [
                {"role": "user", "content": "x"},
                {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "a",
                            "type": "function",
                            "function": {"name": "f", "arguments": "{}"},
                        },
                        {
                            "id": "b",
                            "type": "function",
                            "function": {"name": "f", "arguments": "{}"},
                        },
                    ],
                },
                {"role": "tool", "tool_call_id": "a", "content": "1"},
                {"role": "tool", "tool_call_id": "b", "content": "2"},
            ],
        }
    )
    request = to_llm_request(body)
    assert [m.role for m in request.messages] == ["user", "assistant", "tool"]
    assert [r.call_id for r in request.messages[2].tool_results] == ["a", "b"]


@pytest.mark.parametrize(
    "messages",
    [
        [{"role": "tool", "content": "orphan"}],
        [{"role": "system", "content": "only a system prompt"}],
        [
            {
                "role": "assistant",
                "tool_calls": [
                    {"id": "a", "type": "function", "function": {"name": "f", "arguments": "[1]"}}
                ],
            }
        ],
    ],
)
def test_malformed_pi_requests_are_bad_requests(messages: list[JsonObject]) -> None:
    with pytest.raises(BadRequest):
        to_llm_request(ChatBody.model_validate({"model": "glm", "messages": messages}))


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({"Authorization": ""}, 401),
        ({"Authorization": "Bearer " + "x" * 40}, 401),
        ({"Host": "attacker.example:8787"}, 403),
        ({"Content-Type": "text/plain"}, 415),
    ],
)
def test_requests_without_token_local_host_or_json_are_refused_unsent(
    proxy: Running, headers: dict[str, str], status: int
) -> None:
    got, _ = proxy.post(PI_REQUEST, **headers)
    assert got == status
    assert proxy.transport.sent == []


def test_a_short_token_is_rejected_at_start(tmp_path: Path) -> None:
    def never(engine: EngineConfig) -> LLMClient:
        raise AssertionError(f"no client should be built for {engine.name}")

    with pytest.raises(ValueError, match="at least 32"):
        Proxy({}, never, tmp_path / "trace.jsonl", "short")
