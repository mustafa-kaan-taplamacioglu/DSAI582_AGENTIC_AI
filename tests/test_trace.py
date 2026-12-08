"""IN-4: a trace's start line names the prompt set that produced it, and eval-v2's start lines,
which have no such field, read and write back byte for byte."""

from pathlib import Path

import pytest
from support.agents import WORLD, _task

from medivade.baselines.rules import RuleAgent
from medivade.runner import run_task
from medivade.trace import EVENT, Start

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "traces" / "eval-v2"
OLD_LINES = [path.read_text().splitlines()[0] for path in sorted(FIXTURES.glob("*.jsonl"))] + [
    '{"kind":"start","row":"R","task_id":"test-000","run":0,"engine":null}'
]


@pytest.mark.parametrize("line", OLD_LINES)
def test_an_eval_v2_start_line_round_trips_byte_for_byte(line: str) -> None:
    event = EVENT.validate_json(line)
    assert isinstance(event, Start) and event.instructions is None
    assert EVENT.dump_json(event).decode() == line


def test_a_start_with_a_prompt_set_keeps_its_hash() -> None:
    start = Start(row="P", task_id="test-000", run=0, engine="haiku-5-5", instructions="ab12")
    line = EVENT.dump_json(start).decode()
    assert '"instructions":"ab12"' in line
    assert EVENT.validate_json(line) == start


def test_run_task_records_the_prompt_set_only_when_given() -> None:
    task = _task("plain")
    plain = run_task(RuleAgent(), task, WORLD, None)
    named = run_task(RuleAgent(), task, WORLD, None, instructions="ab12")
    assert isinstance(plain[0], Start) and plain[0].instructions is None
    assert isinstance(named[0], Start) and named[0].instructions == "ab12"
