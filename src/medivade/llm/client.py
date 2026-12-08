"""`LLMClient`: one call path for every engine (MOD-1).

Order of a call: request ceiling (SYS-4) → spend check (GRD-3) → send, with up to 3 logged
retries for transient transport errors (spec §2.10) → parse → record the actual cost.
"""

import logging
import os
import time
from collections.abc import Callable, Mapping

from pydantic import ValidationError

from medivade.llm.adapters import ADAPTERS
from medivade.llm.budget import BudgetGuard
from medivade.llm.ceiling import check_ceiling
from medivade.llm.engines import EngineConfig
from medivade.llm.errors import (
    InfraUnavailable,
    ModelOutputError,
    RequestRejected,
    TransportError,
)
from medivade.llm.secrets import api_key
from medivade.llm.transport import AnthropicTransport, OpenAITransport, Transport
from medivade.llm.types import LLMRequest, LLMResponse

log = logging.getLogger(__name__)

MAX_RETRIES = 3
OLLAMA_PLACEHOLDER_KEY = "ollama"
"""The OpenAI SDK requires a key; a local Ollama server ignores it."""


class LLMClient:
    def __init__(
        self,
        engine: EngineConfig,
        transport: Transport,
        budget: BudgetGuard,
        *,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.engine = engine
        self._adapter = ADAPTERS[engine.adapter]
        self._transport = transport
        self._budget = budget
        self._sleep = sleep
        self._clock = clock

    def complete(self, request: LLMRequest) -> LLMResponse:
        engine = self.engine
        estimate = check_ceiling(request, engine.request_ceiling)
        payload = self._adapter.build_request(engine, request)
        worst = engine.worst_case_cost_usd(estimate, request.max_output_tokens)
        self._budget.check(engine.provider, worst)
        started = self._clock()
        attempts = 0
        while True:
            attempts += 1
            try:
                raw = self._transport.send(self._adapter.path, payload)
                break
            except TransportError as error:
                if not error.retryable:
                    raise RequestRejected(f"{engine.name}: {error}") from error
                if attempts > MAX_RETRIES:
                    raise InfraUnavailable(
                        f"{engine.name}: {MAX_RETRIES} retries exhausted, last error: {error}"
                    ) from error
                delay = float(2 ** (attempts - 1))
                log.warning(
                    "%s: transient error (%s), retry %d of %d in %.0fs",
                    engine.name,
                    error,
                    attempts,
                    MAX_RETRIES,
                    delay,
                )
                self._sleep(delay)
        latency = self._clock() - started
        try:
            parsed = self._adapter.parse_response(engine, raw)
        except ModelOutputError:
            # Amendment A3: the provider answered, so the call cost money. A reply that does not
            # parse is recorded at the call's worst-case cost, so the cap never undercounts.
            self._budget.record(engine.name, engine.provider, worst)
            raise
        except ValidationError as error:
            # A reply whose shape the adapter's schema rejects is a malformed reply as well
            # (spec RN-1): the task fails as model_error and the batch goes on. The prereg's
            # triage reads every such note on the spike and the dev runs, so an adapter bug
            # still shows.
            self._budget.record(engine.name, engine.provider, worst)
            raise ModelOutputError(f"{engine.name} returned a reply the adapter rejects") from error
        cost = engine.cost_usd(parsed.usage)
        if parsed.reported_cost_usd is not None:
            cost = max(cost, parsed.reported_cost_usd)
        self._budget.record(engine.name, engine.provider, cost)
        return LLMResponse(
            engine=engine.name,
            provider=engine.provider,
            model_id=parsed.model_id,
            served_by=parsed.served_by,
            message=parsed.message,
            stop_reason=parsed.stop_reason,
            raw_stop_reason=parsed.raw_stop_reason,
            usage=parsed.usage,
            cost_usd=cost,
            reported_cost_usd=parsed.reported_cost_usd,
            estimated_input_tokens=estimate,
            latency_s=latency,
            attempts=attempts,
            request=payload,
            raw_response=raw,
        )


def make_transport(engine: EngineConfig, environ: Mapping[str, str] = os.environ) -> Transport:
    """The real HTTP transport for an engine; the key is read from the environment."""
    if engine.api_key_env is None:
        return OpenAITransport(OLLAMA_PLACEHOLDER_KEY, engine.base_url, engine.timeout_s)
    key = api_key(engine.api_key_env, environ)
    if engine.provider == "anthropic":
        return AnthropicTransport(key, engine.timeout_s)
    return OpenAITransport(key, engine.base_url, engine.timeout_s)
