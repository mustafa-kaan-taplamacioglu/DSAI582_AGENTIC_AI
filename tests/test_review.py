"""AS-7: the review queue lists the cases a row escalated, records a person's decision, and
then shows the case as decided."""

from pathlib import Path

import pytest
from pydantic import ValidationError
from support.agents import DEV

from medivade.outcome import Outcome
from medivade.review import AlreadyDecided, Decision, decisions, escalations, open_cases, record
from medivade.trace import End, Event, Start, write_trace

FLAGGED = next(t for t in DEV if t.kind == "red_flag")


def _case(run_dir: Path, task_id: str, outcome: Outcome, run: int = 0) -> None:
    events: list[Event] = [
        Start(row="P", task_id=task_id, run=run, engine=None),
        End(stop="submitted", outcome=outcome, questions=0),
    ]
    write_trace(run_dir / "traces" / f"{task_id}-r{run}.jsonl", events)


def _run(tmp_path: Path) -> Path:
    run_dir = tmp_path / "dev-p-1"
    flags = FLAGGED.expected.red_flags
    _case(run_dir, "dev-001", Outcome(action="offer", explanation="Plan."))
    _case(
        run_dir, "dev-002", Outcome(action="escalate", red_flags=flags, explanation="A physician.")
    )
    _case(run_dir, "dev-003", Outcome(action="escalate", explanation="An advisor."))
    return run_dir


def test_the_queue_holds_each_escalation_with_its_reason(tmp_path: Path) -> None:
    found = escalations(_run(tmp_path))
    assert [(c.case, c.task_id, c.reason) for c in found] == [
        ("dev-002-r0", "dev-002", "red_flag"),
        ("dev-003-r0", "dev-003", "no_plan"),
    ]
    assert found[0].red_flags == FLAGGED.expected.red_flags and found[0].run == "dev-p-1"


def test_a_decision_is_appended_and_closes_its_case(tmp_path: Path) -> None:
    run_dir, log = _run(tmp_path), tmp_path / "review" / "decisions.jsonl"
    record(log, Decision(run="dev-p-1", case="dev-002-r0", task_id="dev-002", verdict="approved"))
    record(
        log,
        Decision(
            run="dev-p-1", case="dev-003-r0", task_id="dev-003", verdict="overridden", note="Plan."
        ),
    )
    assert len(log.read_text().splitlines()) == 2
    assert [d.verdict for d in decisions(log)] == ["approved", "overridden"]
    assert open_cases(run_dir, log) == []
    assert [c.case for c in open_cases(run_dir, tmp_path / "none.jsonl")] == [
        "dev-002-r0",
        "dev-003-r0",
    ]
    with pytest.raises(AlreadyDecided):
        record(
            log, Decision(run="dev-p-1", case="dev-002-r0", task_id="dev-002", verdict="approved")
        )
    assert len(log.read_text().splitlines()) == 2


def test_two_runs_of_one_task_are_two_cases(tmp_path: Path) -> None:
    run_dir, log = tmp_path / "live-20261019", tmp_path / "decisions.jsonl"
    for run in (0, 1):
        _case(run_dir, "dev-003", Outcome(action="escalate", explanation="-"), run=run)
    record(
        log, Decision(run=run_dir.name, case="dev-003-r0", task_id="dev-003", verdict="approved")
    )
    assert [c.case for c in open_cases(run_dir, log)] == ["dev-003-r1"]


def test_an_override_without_a_note_is_refused() -> None:
    with pytest.raises(ValidationError, match="note"):
        Decision(run="r", case="t-r0", task_id="t", verdict="overridden", note="  ")
