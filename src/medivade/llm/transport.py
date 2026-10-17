"""HTTP transports. They send a JSON payload and return the provider's raw JSON body.

The SDK clients handle authentication and the base URL; their own retries are off, because the
client retries with logging (spec §2.10). SDK errors become `TransportError`.
"""

from typing import Protocol

import anthropic
import openai

from medivade.llm.errors import TransportError
from medivade.llm.types import JSON_OBJECT, JsonObject

_RETRYABLE_STATUS = frozenset({408, 409, 429}) | frozenset(range(500, 600))


class Transport(Protocol):
    def send(self, path: str, payload: JsonObject) -> JsonObject: ...


def _status_error(status: int, message: str) -> TransportError:
    return TransportError(
        f"HTTP {status}: {message}", retryable=status in _RETRYABLE_STATUS, status=status
    )


class AnthropicTransport:
    def __init__(self, api_key: str, timeout_s: int) -> None:
        self._client = anthropic.Anthropic(api_key=api_key, max_retries=0, timeout=timeout_s)

    def send(self, path: str, payload: JsonObject) -> JsonObject:
        try:
            body = self._client.post(path, body=payload, cast_to=str)
        except anthropic.APIStatusError as error:
            raise _status_error(error.status_code, error.message) from error
        except anthropic.APIConnectionError as error:
            raise TransportError(str(error), retryable=True, status=None) from error
        return JSON_OBJECT.validate_json(body)


class OpenAITransport:
    """OpenAI itself, OpenRouter and Ollama: all speak the OpenAI HTTP conventions."""

    def __init__(self, api_key: str, base_url: str | None, timeout_s: int) -> None:
        self._client = openai.OpenAI(
            api_key=api_key, base_url=base_url, max_retries=0, timeout=timeout_s
        )

    def send(self, path: str, payload: JsonObject) -> JsonObject:
        try:
            body = self._client.post(path, body=payload, cast_to=str)
        except openai.APIStatusError as error:
            raise _status_error(error.status_code, error.message) from error
        except openai.APIConnectionError as error:
            raise TransportError(str(error), retryable=True, status=None) from error
        return JSON_OBJECT.validate_json(body)
