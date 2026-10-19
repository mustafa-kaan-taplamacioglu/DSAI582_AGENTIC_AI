"""AS-6 and the S row's loop, with a scripted LLM (no API call): the run is traced step by
step, the trace round-trips through JSONL, a replay from the trace reproduces the outcome, a
replay that diverges stops, and a model that never submits ends at the call cap."""

from decimal import Decimal
from pathlib import Path

import pytest

from medivade.baselines.react import ReactAgent
from medivade.case import CaseInput
from medivade.groundtruth import Task, load_tasks
from medivade.llm.adapters import ADAPTERS
from medivade.llm.engines import load_engines
from medivade.llm.types import (
    JSON_OBJECT,
    JsonObject,
    LLMRequest,
    LLMResponse,
    Message,
    ToolCall,
    Usage,
)
from medivade.runner import SimulatedPatient, run_case, run_task
from medivade.session import MAX_LLM_CALLS, ReplayDiverged, ReplayLLM, Session
from medivade.tools.toolbox import STANDARD
from medivade.trace import End, Event, LLMStep, Start, ToolStep, read_trace, write_trace
from medivade.world import load_world

REPO = Path(__file__).resolve().parents[1]
WORLD = load_world(REPO / "data")
ENGINE = load_engines(REPO / "engines.toml")["haiku-5-5"]
DEV = load_tasks(REPO / "data" / "tasks" / "dev.jsonl")
TASK = next(t for t in DEV if t.kind == "plain")


class ScriptedLLM:
    """Answers each request with the next scripted turn: tool calls, or plain text."""

    def __init__(self, turns: list[list[tuple[str, JsonObject]] | str]) -> None:
        self._turns = turns
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        assert len(self.requests) <= MAX_LLM_CALLS, "the call cap did not stop the run"
        turn = self._turns[min(len(self.requests), len(self._turns)) - 1]
        if isinstance(turn, str):
            message = Message(role="assistant", text=turn)
        else:
            calls = tuple(
                ToolCall(id=f"call-{len(self.requests)}-{i}", name=name, arguments=args)
                for i, (name, args) in enumerate(turn)
            )
            message = Message(role="assistant", tool_calls=calls)
        return LLMResponse(
            engine=ENGINE.name,
            provider=ENGINE.provider,
            model_id=ENGINE.model_id,
            served_by=None,
            message=message,
            stop_reason="end" if isinstance(turn, str) else "tool_use",
            raw_stop_reason="scripted",
            usage=Usage(input_tokens=100, output_tokens=10),
            cost_usd=Decimal("0"),
            reported_cost_usd=None,
            estimated_input_tokens=100,
            latency_s=0.0,
            attempts=1,
            request=ADAPTERS[ENGINE.adapter].build_request(ENGINE, request),
            raw_response={},
        )


def _script(task: Task) -> list[list[tuple[str, JsonObject]] | str]:
    p = task.truth.preferences
    assert p.monthly_budget_kurus is not None and p.down_budget_kurus is not None
    solve: JsonObject = {
        "quote_id": "quote-2",
        "due_day_of_month": task.truth.due_day_of_month,
        "monthly_budget_tl": p.monthly_budget_kurus / 100,
        "down_budget_tl": p.down_budget_kurus / 100,
    }
    return [
        [("catalog_search", {"text": task.case.request})],
        [
            (
                "pathway_build",
                {
                    "template_ids": list(task.truth.template_ids),
                    "choices": JSON_OBJECT.validate_python(task.truth.choices),
                },
            )
        ],
        "Let me price it.",
        [("price_quote", {"pathway_id": "pathway-1"}), ("credit_assess", {})],
        [("plan_solve", solve)],
        [("patient_ask", {"question": "Does this plan suit you?", "offer_plan_id": "plan-3"})],
        [
            (
                "submit",
                {"action": "offer", "plan_id": "plan-3", "explanation": "Your plan is ready."},
            )
        ],
    ]


def test_a_scripted_run_is_traced_step_by_step(tmp_path: Path) -> None:
    llm = ScriptedLLM(_script(TASK))
    events = run_task(ReactAgent(), TASK, WORLD, llm, engine=ENGINE.name)
    assert isinstance(events[0], Start) and events[0].row == "S"
    end = events[-1]
    assert isinstance(end, End) and end.stop == "submitted"
    assert end.outcome is not None and end.outcome.action == "offer"
    kinds = [e.kind for e in events]
    assert kinds.count("llm") == 7 and kinds.count("tool") == 7
    tools = [e.event.name for e in events if isinstance(e, ToolStep)]
    assert tools == [
        "catalog_search",
        "pathway_build",
        "price_quote",
        "credit_assess",
        "plan_solve",
        "patient_ask",
        "submit",
    ]
    # The text-only turn is answered with a nudge back to the tools.
    assert llm.requests[3].messages[-1].text.startswith("Continue with the tools")
    path = tmp_path / "trace.jsonl"
    write_trace(path, events)
    assert read_trace(path) == events


def _timeless(events: list[Event]) -> list[Event]:
    """The events, with the seconds each tool call took set to zero."""
    return [
        ToolStep(event=e.event.model_copy(update={"seconds": 0.0}))
        if isinstance(e, ToolStep)
        else e
        for e in events
    ]


def test_run_case_with_the_tasks_simulator_leaves_the_trace_run_task_does() -> None:
    """The app runs every case through run_case; the evaluation's run_task is that path with
    the task's simulator, so its traces do not change."""
    by_task = run_task(ReactAgent(), TASK, WORLD, ScriptedLLM(_script(TASK)), run=2, engine="e")
    by_case = run_case(
        ReactAgent(),
        TASK.case,
        WORLD,
        ScriptedLLM(_script(TASK)),
        SimulatedPatient(TASK),
        run=2,
        engine="e",
    )
    assert by_task[0] == Start(row="S", task_id=TASK.case.task_id, run=2, engine="e")
    assert len(by_task) == 16
    assert _timeless(by_case) == _timeless(by_task)


def test_a_replay_from_the_trace_reproduces_the_outcome() -> None:
    recorded = run_task(ReactAgent(), TASK, WORLD, ScriptedLLM(_script(TASK)), engine=ENGINE.name)
    responses = [e.response for e in recorded if isinstance(e, LLMStep)]
    replayed = run_task(ReactAgent(), TASK, WORLD, ReplayLLM(ENGINE, responses), engine=ENGINE.name)
    assert replayed[-1] == recorded[-1]
    strip = {"seconds"}
    assert [e.event.model_dump(exclude=strip) for e in replayed if isinstance(e, ToolStep)] == [
        e.event.model_dump(exclude=strip) for e in recorded if isinstance(e, ToolStep)
    ]


def test_a_replay_that_diverges_stops() -> None:
    recorded = run_task(ReactAgent(), TASK, WORLD, ScriptedLLM(_script(TASK)), engine=ENGINE.name)
    responses = [e.response for e in recorded if isinstance(e, LLMStep)]
    other = next(t for t in DEV if t.kind == "plain" and t.case.request != TASK.case.request)
    with pytest.raises(ReplayDiverged):
        run_task(ReactAgent(), other, WORLD, ReplayLLM(ENGINE, responses), engine=ENGINE.name)


def test_a_model_that_never_submits_ends_at_the_call_cap() -> None:
    events = run_task(ReactAgent(), TASK, WORLD, ScriptedLLM(["Hmm."]), engine=ENGINE.name)
    end = events[-1]
    assert isinstance(end, End) and (end.stop, end.outcome) == ("call_cap", None)
    assert sum(isinstance(e, LLMStep) for e in events) == MAX_LLM_CALLS


class Quitter:
    row = "X"
    tools = STANDARD

    def run(self, case: CaseInput, session: Session) -> None:
        return None


def test_an_arm_that_returns_without_submitting_is_recorded_as_such() -> None:
    end = run_task(Quitter(), TASK, WORLD, None)[-1]
    assert isinstance(end, End) and (end.stop, end.outcome) == ("no_submit", None)


class Narrow:
    row = "X"
    tools: tuple[str, ...] = ("credit_assess",)

    def run(self, case: CaseInput, session: Session) -> None:
        session.call(ToolCall(id="a", name="credit_assess", arguments={}))
        session.call(ToolCall(id="b", name="catalog_search", arguments={"text": "implant"}))


def test_an_arm_reaches_only_the_tools_it_declares() -> None:
    events = run_task(Narrow(), TASK, WORLD, None)
    called = [
        (e.event.name, e.event.result.get("error")) for e in events if isinstance(e, ToolStep)
    ]
    assert called == [("credit_assess", None), ("catalog_search", "UNKNOWN_TOOL")]
