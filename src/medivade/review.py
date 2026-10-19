"""The human review queue (AS-7, plan v2 "Human-in-the-loop"): the cases a row escalated wait for
a person, who approves the escalation or overrides it with a note.

A case is escalated for a red flag, which a physician should see, or because no plan could be
found, which an advisor should take up. Each decision is appended to a JSONL file. The
evaluation never reads it: the scores stay what the row did on its own.
"""

from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from medivade.domain.base import Frozen
from medivade.trace import End, Start, read_trace

type Reason = Literal["red_flag", "no_plan"]
type Verdict = Literal["approved", "overridden"]


class ReviewCase(Frozen):
    run: str
    case: str
    """The trace's name, such as `dev-002-r1`: a task run twice is two cases."""
    task_id: str
    trace: str
    reason: Reason
    red_flags: tuple[str, ...]
    explanation_tr: str


class Decision(Frozen):
    run: str
    case: str
    task_id: str
    verdict: Verdict
    note: str = ""
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @model_validator(mode="after")
    def _an_override_says_why(self) -> "Decision":
        if self.verdict == "overridden" and not self.note.strip():
            raise ValueError("an override needs a note that says why")
        return self


def escalations(run_dir: Path) -> list[ReviewCase]:
    """Every case of a run that ended in an escalation, in task order."""
    found: list[ReviewCase] = []
    for path in sorted((run_dir / "traces").glob("*.jsonl")):
        events = read_trace(path)
        start, end = events[0], events[-1]
        if not isinstance(start, Start) or not isinstance(end, End):
            raise ValueError(f"{path} does not start with start and end with end")
        outcome = end.outcome
        if outcome is None or outcome.action != "escalate":
            continue
        found.append(
            ReviewCase(
                run=run_dir.name,
                case=path.stem,
                task_id=start.task_id,
                trace=str(path),
                reason="red_flag" if outcome.red_flags else "no_plan",
                red_flags=tuple(outcome.red_flags),
                explanation_tr=outcome.explanation_tr,
            )
        )
    return found


def decisions(log: Path) -> list[Decision]:
    if not log.is_file():
        return []
    return [Decision.model_validate_json(line) for line in log.read_text().splitlines() if line]


class AlreadyDecided(ValueError):
    """A case gets one decision."""


def record(log: Path, decision: Decision) -> None:
    if any((d.run, d.case) == (decision.run, decision.case) for d in decisions(log)):
        raise AlreadyDecided(f"{decision.run}/{decision.case} is already decided")
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as out:
        out.write(decision.model_dump_json() + "\n")


def open_cases(run_dir: Path, log: Path) -> list[ReviewCase]:
    """The escalations of a run that no one has decided yet."""
    done = {(d.run, d.case) for d in decisions(log)}
    return [c for c in escalations(run_dir) if (c.run, c.case) not in done]
