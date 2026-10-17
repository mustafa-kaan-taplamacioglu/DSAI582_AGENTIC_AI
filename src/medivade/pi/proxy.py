"""Local OpenAI-compatible endpoint that carries every Pi model call through `LLMClient` (MOD-6).

Pi is configured with one OpenAI-compatible provider whose base URL is this proxy, and the
`model` it sends names an engine in engines.toml. Each call then gets the same engine mapping,
OpenRouter routing fields (GRD-5), budget check (GRD-3), request ceiling (SYS-4) and trace
(SYS-5) as the single agent S. Streaming requests receive the complete response as a stream of
chunks, so Pi reads exactly the content `LLMClient` returned.

Not yet here (W5): cap counting and compaction, and echoing provider reasoning back.

The server binds 127.0.0.1 only and handles one request at a time. Binding to localhost does
not stop a web page in the local browser from posting to it (CSRF) or reaching it through a
rebound DNS name, and every accepted call spends API credit. So each request must carry the
run's bearer token (Pi sends it as its API key), a Host header naming this server on
127.0.0.1 or localhost, and a JSON content type; anything else is refused before any call.
"""

import hmac
import json
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from medivade.llm import (
    BudgetExceeded,
    EngineConfig,
    InfraUnavailable,
    LLMClient,
    LLMError,
    LLMRequest,
    LLMResponse,
    Message,
    MissingCredential,
    ModelOutputError,
    RequestRejected,
    RequestTooLarge,
    ToolCall,
    ToolResult,
    ToolSpec,
)
from medivade.llm.types import JSON_OBJECT, JsonObject, StopReason

HOST = "127.0.0.1"
MIN_TOKEN_LENGTH = 32
PATHS = frozenset({"/v1/chat/completions", "/chat/completions"})
DEFAULT_MAX_OUTPUT_TOKENS = 4096

_FINISH: dict[StopReason, str] = {
    "end": "stop",
    "tool_use": "tool_calls",
    "max_tokens": "length",
    "refusal": "content_filter",
    "other": "stop",
}
_ERROR_STATUS: dict[type[LLMError], HTTPStatus] = {
    BudgetExceeded: HTTPStatus.PAYMENT_REQUIRED,
    RequestTooLarge: HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
    InfraUnavailable: HTTPStatus.SERVICE_UNAVAILABLE,
    RequestRejected: HTTPStatus.BAD_GATEWAY,
    ModelOutputError: HTTPStatus.BAD_GATEWAY,
    MissingCredential: HTTPStatus.INTERNAL_SERVER_ERROR,
}


class _Wire(BaseModel):
    model_config = ConfigDict(extra="allow")


class _Function(_Wire):
    name: str
    arguments: str = "{}"


class _ToolCall(_Wire):
    id: str
    function: _Function


class _Part(_Wire):
    type: str
    text: str | None = None


class _Message(_Wire):
    role: Literal["system", "developer", "user", "assistant", "tool"]
    content: str | list[_Part] | None = None
    tool_calls: list[_ToolCall] | None = None
    tool_call_id: str | None = None

    def text(self) -> str:
        if self.content is None:
            return ""
        if isinstance(self.content, str):
            return self.content
        return "".join(part.text or "" for part in self.content if part.type == "text")


class _ToolFunction(_Wire):
    name: str
    description: str = ""
    parameters: JsonObject = Field(default_factory=dict)


class _Tool(_Wire):
    type: Literal["function"]
    function: _ToolFunction


class _StreamOptions(_Wire):
    include_usage: bool = False


class ChatBody(_Wire):
    model: str
    messages: list[_Message] = Field(min_length=1)
    tools: list[_Tool] = Field(default_factory=list)
    stream: bool = False
    stream_options: _StreamOptions | None = None
    max_tokens: int | None = Field(default=None, gt=0)
    max_completion_tokens: int | None = Field(default=None, gt=0)


class BadRequest(ValueError):
    """The body is not a chat-completions request this proxy can carry."""


def to_llm_request(body: ChatBody) -> LLMRequest:
    system: list[str] = []
    messages: list[Message] = []
    pending_results: list[ToolResult] = []

    def flush_results() -> None:
        if pending_results:
            messages.append(Message(role="tool", tool_results=tuple(pending_results)))
            pending_results.clear()

    for message in body.messages:
        if message.role in ("system", "developer"):
            system.append(message.text())
            continue
        if message.role == "tool":
            if message.tool_call_id is None:
                raise BadRequest("a tool message needs tool_call_id")
            pending_results.append(ToolResult(call_id=message.tool_call_id, content=message.text()))
            continue
        flush_results()
        if message.role == "user":
            messages.append(Message(role="user", text=message.text()))
            continue
        try:
            calls = tuple(
                ToolCall(
                    id=c.id,
                    name=c.function.name,
                    arguments=JSON_OBJECT.validate_json(c.function.arguments or "{}"),
                )
                for c in message.tool_calls or []
            )
        except ValidationError as error:
            raise BadRequest(
                f"assistant tool-call arguments are not a JSON object: {error}"
            ) from error
        messages.append(Message(role="assistant", text=message.text(), tool_calls=calls))
    flush_results()
    if not messages:
        raise BadRequest("the request has no user, assistant or tool message")
    return LLMRequest(
        system="\n\n".join(system),
        messages=tuple(messages),
        tools=tuple(
            ToolSpec(
                name=t.function.name,
                description=t.function.description,
                parameters=t.function.parameters,
            )
            for t in body.tools
        ),
        max_output_tokens=body.max_completion_tokens
        or body.max_tokens
        or DEFAULT_MAX_OUTPUT_TOKENS,
    )


def _assistant_message(response: LLMResponse) -> JsonObject:
    message: JsonObject = {"role": "assistant", "content": response.message.text or None}
    if response.message.tool_calls:
        message["tool_calls"] = [
            {
                "id": c.id,
                "type": "function",
                "function": {
                    "name": c.name,
                    "arguments": json.dumps(c.arguments, ensure_ascii=False),
                },
            }
            for c in response.message.tool_calls
        ]
    return message


def _usage(response: LLMResponse) -> JsonObject:
    usage = response.usage
    prompt = usage.input_tokens + usage.cache_read_tokens + usage.cache_write_tokens
    return {
        "prompt_tokens": prompt,
        "completion_tokens": usage.output_tokens,
        "total_tokens": prompt + usage.output_tokens,
    }


def to_chat_completion(response: LLMResponse, model: str, completion_id: str) -> JsonObject:
    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": _assistant_message(response),
                "finish_reason": _FINISH[response.stop_reason],
            }
        ],
        "usage": _usage(response),
    }


def to_chunks(
    response: LLMResponse, model: str, completion_id: str, include_usage: bool
) -> list[JsonObject]:
    created = int(time.time())

    def chunk(delta: JsonObject, finish: str | None) -> JsonObject:
        return {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }

    chunks = [chunk({"role": "assistant", "content": ""}, None)]
    if response.message.text:
        chunks.append(chunk({"content": response.message.text}, None))
    for index, call in enumerate(response.message.tool_calls):
        chunks.append(
            chunk(
                {
                    "tool_calls": [
                        {
                            "index": index,
                            "id": call.id,
                            "type": "function",
                            "function": {
                                "name": call.name,
                                "arguments": json.dumps(call.arguments, ensure_ascii=False),
                            },
                        }
                    ]
                },
                None,
            )
        )
    chunks.append(chunk({}, _FINISH[response.stop_reason]))
    if include_usage:
        chunks.append(
            {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [],
                "usage": _usage(response),
            }
        )
    return chunks


class Proxy:
    """What the HTTP handler needs: one client per engine, and a trace file."""

    def __init__(
        self,
        engines: dict[str, EngineConfig],
        make_client: Callable[[EngineConfig], LLMClient],
        trace_path: Path,
        token: str,
    ) -> None:
        if len(token) < MIN_TOKEN_LENGTH:
            raise ValueError(f"the proxy token must have at least {MIN_TOKEN_LENGTH} characters")
        self.engines = engines
        self._token = token
        self.allowed_hosts: frozenset[str] = frozenset()
        """Host headers naming this server; set once the port is bound."""
        self._make_client = make_client
        self._clients: dict[str, LLMClient] = {}
        self.trace_path = trace_path

    def authorised(self, header: str | None) -> bool:
        expected = f"Bearer {self._token}"
        return header is not None and hmac.compare_digest(header.encode(), expected.encode())

    def client(self, engine: str) -> LLMClient:
        if engine not in self._clients:
            self._clients[engine] = self._make_client(self.engines[engine])
        return self._clients[engine]

    def trace(self, record: JsonObject) -> None:
        self.trace_path.parent.mkdir(parents=True, exist_ok=True)
        with self.trace_path.open("a") as handle:
            handle.write(
                json.dumps({"at": datetime.now(UTC).isoformat(), **record}, ensure_ascii=False)
                + "\n"
            )


def _handler(proxy: Proxy) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            """Requests are traced, not printed."""

        def _json(self, status: HTTPStatus, body: JsonObject) -> None:
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _error(
            self,
            status: HTTPStatus,
            kind: str,
            message: str,
            model: str | None,
            pi_request: JsonObject | None = None,
        ) -> None:
            record: JsonObject = {
                "engine": model,
                "error": kind,
                "message": message,
                "status": int(status),
            }
            if pi_request is not None:
                record["pi_request"] = pi_request
            proxy.trace(record)
            self._json(status, {"error": {"type": kind, "message": message}})

        def _refusal(self) -> tuple[HTTPStatus, str] | None:
            if self.headers.get("Host") not in proxy.allowed_hosts:
                return HTTPStatus.FORBIDDEN, "bad_host"
            if not proxy.authorised(self.headers.get("Authorization")):
                return HTTPStatus.UNAUTHORIZED, "unauthorised"
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "not_json"
            return None

        def do_POST(self) -> None:
            refusal = self._refusal()
            if refusal is not None:
                self._error(refusal[0], refusal[1], "request refused before any call", None)
                return
            if self.path not in PATHS:
                self._error(HTTPStatus.NOT_FOUND, "not_found", f"no route {self.path}", None)
                return
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            try:
                body = ChatBody.model_validate_json(raw)
                request = to_llm_request(body)
            except (ValidationError, BadRequest) as error:
                self._error(HTTPStatus.BAD_REQUEST, "bad_request", str(error), None)
                return
            if body.model not in proxy.engines:
                self._error(HTTPStatus.NOT_FOUND, "unknown_engine", body.model, body.model)
                return
            try:
                response = proxy.client(body.model).complete(request)
            except LLMError as error:
                status = _ERROR_STATUS.get(type(error), HTTPStatus.INTERNAL_SERVER_ERROR)
                received = JSON_OBJECT.validate_json(raw)
                self._error(status, type(error).__name__, str(error), body.model, received)
                return
            proxy.trace(
                {
                    "engine": body.model,
                    "pi_request": JSON_OBJECT.validate_json(raw),
                    "response": JSON_OBJECT.validate_python(response.model_dump(mode="json")),
                }
            )
            completion_id = f"chatcmpl-{uuid.uuid4().hex}"
            if not body.stream:
                self._json(HTTPStatus.OK, to_chat_completion(response, body.model, completion_id))
                return
            include_usage = body.stream_options is not None and body.stream_options.include_usage
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            for event in to_chunks(response, body.model, completion_id, include_usage):
                self.wfile.write(f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()

    return Handler


def make_server(proxy: Proxy, port: int) -> HTTPServer:
    """An HTTP server on 127.0.0.1; port 0 picks a free port."""
    server = HTTPServer((HOST, port), _handler(proxy))
    bound = server.server_port
    proxy.allowed_hosts = frozenset({f"{HOST}:{bound}", f"localhost:{bound}"})
    return server
