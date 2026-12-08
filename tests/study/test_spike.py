"""RN-8: the spike's five checks pass on a good trace and fail on each kind of bad one."""

from pathlib import Path

from medivade.llm.engines import load_engines
from medivade.study.spike import checks
from medivade.trace import End, Event, LLMStep, read_trace

REPO = Path(__file__).resolve().parents[2]
ENGINES = load_engines(REPO / "engines.toml")
TRACE = read_trace(REPO / "tests" / "fixtures" / "traces" / "eval-v2" / "s-test-029-r0.jsonl")


def served(events: list[Event], host: str | None, thinking: int = 0) -> list[Event]:
    """The trace as if another host had served it, with `thinking` tokens on each call."""
    found: list[Event] = []
    for e in events:
        if isinstance(e, LLMStep):
            usage = e.response.usage.model_copy(update={"thinking_tokens": thinking})
            response = e.response.model_copy(update={"served_by": host, "usage": usage})
            found.append(e.model_copy(update={"response": response}))
        else:
            found.append(e)
    return found


def test_a_good_haiku_trace_passes_every_check() -> None:
    assert checks(TRACE, ENGINES["haiku-5-5"]) == dict.fromkeys(
        ("adapter", "tool_calls", "routing", "data_collection", "thinking_off"), True
    )


def test_routing_needs_the_pinned_host_on_every_call() -> None:
    mimo = ENGINES["mimo-v2-6-flash"]
    assert checks(served(TRACE, "Xiaomi"), mimo)["routing"]
    assert not checks(served(TRACE, "SomeOtherHost"), mimo)["routing"]


def test_thinking_tokens_fail_an_engine_whose_thinking_is_off() -> None:
    assert not checks(served(TRACE, "Xiaomi", thinking=12), ENGINES["mimo-v2-6-flash"])[
        "thinking_off"
    ]
    assert checks(served(TRACE, "Z.AI", thinking=12), ENGINES["glm-5-3-flash"])["thinking_off"]


def test_a_malformed_reply_fails_the_adapter_check() -> None:
    end = TRACE[-1]
    assert isinstance(end, End)
    broken = [*TRACE[:-1], end.model_copy(update={"stop": "model_error", "outcome": None})]
    assert not checks(broken, ENGINES["haiku-5-5"])["adapter"]


def test_the_data_rule_check_needs_deny_on_every_recorded_request() -> None:
    mimo = ENGINES["mimo-v2-6-flash"]
    plain = served(TRACE, "Xiaomi")
    assert not checks(plain, mimo)["data_collection"]
    denied: list[Event] = []
    for e in plain:
        if isinstance(e, LLMStep):
            request = e.response.request | {"provider": {"data_collection": "deny"}}
            e = e.model_copy(
                update={"response": e.response.model_copy(update={"request": request})}
            )
        denied.append(e)
    assert checks(denied, mimo)["data_collection"]
    assert checks(plain, ENGINES["haiku-5-5"])["data_collection"]
