"""IN-5: real eval-v2 traces replay unchanged through today's prompt plumbing.

`ReplayLLM` rebuilds every request with the adapter and compares it with the wire payload the
trace recorded, so a prompt that differs by one byte stops the replay. The three traces are
test-set offers of rows P, P - solver and S, copied from `runs/test-*-r0/traces/`.
"""

from pathlib import Path

import pytest
from support.platform import REFERENCE_ONLY

from medivade.cli import make_arm
from medivade.groundtruth import load_tasks
from medivade.llm.engines import load_engines
from medivade.runner import run_task
from medivade.session import ReplayDiverged, ReplayLLM
from medivade.trace import End, LLMStep, Start, read_trace
from medivade.world import load_world

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "tests" / "fixtures" / "traces" / "eval-v2"
WORLD = load_world(REPO / "data")
ENGINE = load_engines(REPO / "engines.toml")["haiku-5-5"]
TEST = {t.case.task_id: t for t in load_tasks(REPO / "data" / "tasks" / "test.jsonl")}
TRACES = ("p-test-112-r0.jsonl", "psolver-test-119-r0.jsonl", "s-test-029-r0.jsonl")


@REFERENCE_ONLY
@pytest.mark.parametrize("name", TRACES)
def test_a_real_eval_v2_trace_replays_unchanged(name: str) -> None:
    events = read_trace(FIXTURES / name)
    start, end = events[0], events[-1]
    assert isinstance(start, Start) and isinstance(end, End)
    task = TEST[start.task_id]
    responses = [e.response for e in events if isinstance(e, LLMStep)]
    replayed = run_task(
        make_arm(start.row, task),
        task,
        WORLD,
        ReplayLLM(ENGINE, responses),
        run=start.run,
        engine=start.engine,
    )
    assert replayed[-1] == end
    assert sum(isinstance(e, LLMStep) for e in replayed) == len(responses)


def test_a_replay_with_another_prompt_diverges() -> None:
    events = read_trace(FIXTURES / "s-test-029-r0.jsonl")
    start = events[0]
    assert isinstance(start, Start)
    responses = [e.response for e in events if isinstance(e, LLMStep)]
    changed = responses[0].request | {"system": "You are someone else."}
    responses[0] = responses[0].model_copy(update={"request": changed})
    with pytest.raises(ReplayDiverged):
        run_task(
            make_arm("S", TEST[start.task_id]),
            TEST[start.task_id],
            WORLD,
            ReplayLLM(ENGINE, responses),
            run=start.run,
            engine=start.engine,
        )
