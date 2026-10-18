"""What an arm works through: an LLM and the tools, both recorded, within the call caps.

Every row gets the same caps (EV-4). `ReplayLLM` gives back a trace's recorded responses, so a
run can be rerun offline; a request that differs from the recorded one means the run diverged,
and replay stops there.
"""

import threading
from typing import Protocol

from medivade.llm.adapters import ADAPTERS
from medivade.llm.engines import EngineConfig
from medivade.llm.types import LLMRequest, LLMResponse, ToolCall, ToolResult
from medivade.tools.toolbox import Toolbox
from medivade.trace import Event, GraphStep, LLMStep, ToolStep

MAX_LLM_CALLS = 30
MAX_TOOL_CALLS = 60


class LLM(Protocol):
    def complete(self, request: LLMRequest) -> LLMResponse: ...


class CallCapReached(Exception):
    """The run used up its LLM or tool calls before submitting."""


class ArmGaveUp(Exception):
    """An arm could not go on, such as an agent that never gave a valid report: a failure of
    the arm, recorded in its trace, not a reason to stop the batch."""


class ReplayDiverged(Exception):
    """A replayed run sent a request the trace does not hold."""


class Session:
    def __init__(
        self,
        toolbox: Toolbox,
        llm: LLM | None,
        *,
        max_llm_calls: int = MAX_LLM_CALLS,
        max_tool_calls: int = MAX_TOOL_CALLS,
    ) -> None:
        self.toolbox = toolbox
        self._llm = llm
        self._max_llm_calls = max_llm_calls
        self._max_tool_calls = max_tool_calls
        self.llm_calls = 0
        self.events: list[Event] = []
        self._lock = threading.Lock()

    def complete(self, request: LLMRequest) -> LLMResponse:
        if self._llm is None:
            raise RuntimeError("this arm runs without an LLM")
        with self._lock:
            if self.llm_calls >= self._max_llm_calls:
                raise CallCapReached(f"{self._max_llm_calls} LLM calls")
            self.llm_calls += 1
        response = self._llm.complete(request)
        with self._lock:
            self.events.append(LLMStep(response=response))
        return response

    def call(self, call: ToolCall) -> ToolResult:
        """Tools run one at a time, so two agents in parallel never interleave tool state."""
        with self._lock:
            if len(self.toolbox.events) >= self._max_tool_calls:
                raise CallCapReached(f"{self._max_tool_calls} tool calls")
            result = self.toolbox.call(call)
            self.events.append(ToolStep(event=self.toolbox.events[-1]))
        return result

    def record_step(self, step: GraphStep) -> None:
        """The dispatcher's record of a graph step, in order with the calls."""
        with self._lock:
            self.events.append(step)


class ReplayLLM:
    def __init__(self, engine: EngineConfig, responses: list[LLMResponse]) -> None:
        self._engine = engine
        self._responses = list(responses)
        self._next = 0

    def complete(self, request: LLMRequest) -> LLMResponse:
        if self._next >= len(self._responses):
            raise ReplayDiverged(f"the trace holds {len(self._responses)} LLM calls; one more came")
        recorded = self._responses[self._next]
        sent = ADAPTERS[self._engine.adapter].build_request(self._engine, request)
        if sent != recorded.request:
            raise ReplayDiverged(f"LLM call {self._next + 1} differs from the recorded request")
        self._next += 1
        return recorded
