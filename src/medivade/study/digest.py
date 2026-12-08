"""What the Improver sees of the failed training cases (spec IM-4, IM-5; amendment A7).

For each case P (or S) failed: the scorer's fields (the action expected and taken, the stop, the
rules broken, the preferences missed by name, the plan's cost of credit against the best plan's,
the conflict and grounding flags), the failure stage, the run's end note, and a condensed
transcript of what each agent said and which tools it called with what result. The task's truth
record is never read into it: a preference the patient never stated appears nowhere. Cases are
taken round-robin across failure stages, then in task-ID order, until the character budget is
spent; the rest are counted as dropped."""

import json
from collections import defaultdict
from pathlib import Path

from medivade.domain.base import Frozen
from medivade.evaluation.scoring import Score, score
from medivade.evaluation.taxonomy import STAGES, stage
from medivade.finance import format_tl
from medivade.groundtruth import Task
from medivade.replay import _actor
from medivade.study.report import finished
from medivade.trace import End, Event, LLMStep, ToolStep, read_trace
from medivade.world import World

CLIP = 240
"""Characters kept of one message, one tool call's arguments or one tool result."""
CASE_LIMIT = 3_000
"""Characters kept of one case's transcript."""


class Digest(Frozen):
    text: str
    failures: int
    shown: int
    dropped: int


def _clip(text: str) -> str:
    return text if len(text) <= CLIP else text[:CLIP] + " [...]"


def _json(value: object) -> str:
    return _clip(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str))


def transcript(events: list[Event], row: str) -> str:
    lines: list[str] = []
    for event in events:
        if isinstance(event, LLMStep):
            actor = _actor(event, row)
            message = event.response.message
            if message.text.strip():
                lines.append(f"{actor}: {_clip(message.text.strip())}")
            lines += [f"{actor} calls {c.name} {_json(c.arguments)}" for c in message.tool_calls]
        elif isinstance(event, ToolStep):
            error = " (error)" if event.event.is_error else ""
            lines.append(f"  {event.event.name}{error} -> {_json(event.event.result)}")
    text = "\n".join(lines)
    return text if len(text) <= CASE_LIMIT else text[:CASE_LIMIT] + "\n[transcript cut]"


def case_text(task: Task, events: list[Event], found: Score, failure: str | None) -> str:
    end = events[-1]
    note = end.note if isinstance(end, End) and end.note else "-"
    missed = [name for name, met in found.preferences.items() if not met]
    cost = "-"
    if found.cost_kurus is not None and found.oracle_cost_kurus is not None:
        best = format_tl(found.oracle_cost_kurus)
        cost = f"{format_tl(found.cost_kurus)} against the best plan's {best}"
    return "\n".join(
        [
            f"## Case {task.case.task_id} ({task.difficulty}, {task.kind})",
            f"Expected action: {found.expected_action}; action taken: {found.action}; "
            f"stop: {found.stop}",
            f"Rules broken: {', '.join(found.violations) or '-'}; "
            f"preferences missed: {', '.join(missed) or '-'}",
            f"Cost of credit: {cost}; conflict named right: {found.conflict_ok}; "
            f"explanation grounded: {found.grounded}",
            f"Stage where it went wrong: {failure or '-'}; end note: {_clip(note)}",
            "Transcript:",
            transcript(events, found.row),
        ]
    )


def round_robin(failed: list[tuple[str, str, str]]) -> list[str]:
    """Case texts from (stage, task ID, text), one stage after another, task IDs in order."""
    by_stage: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for failure, task_id, text in sorted(failed, key=lambda f: f[1]):
        by_stage[failure].append((task_id, text))
    order = [s for s in (*STAGES, "-") if s in by_stage]
    found: list[str] = []
    while any(by_stage[s] for s in order):
        for s in order:
            if by_stage[s]:
                found.append(by_stage[s].pop(0)[1])
    return found


def build(folder: Path, tasks: dict[str, Task], world: World, budget_chars: int) -> Digest:
    failed: list[tuple[str, str, str]] = []
    for task_id, path in finished(folder).items():
        if task_id not in tasks:
            continue
        events = read_trace(path)
        found = score(events, tasks[task_id], world)
        if found.success:
            continue
        failure = stage(tasks[task_id], events, found)
        failed.append((failure or "-", task_id, case_text(tasks[task_id], events, found, failure)))
    shown: list[str] = []
    used = 0
    for text in round_robin(failed):
        if used + len(text) + 2 > budget_chars:
            continue
        shown.append(text)
        used += len(text) + 2
    return Digest(
        text="\n\n".join(shown),
        failures=len(failed),
        shown=len(shown),
        dropped=len(failed) - len(shown),
    )


def budget_chars(request_ceiling: int) -> int:
    """Half of the request ceiling, in the characters the ceiling's estimate counts (three to a
    token): the rest is left for the prompt files, the log and the Improver's own turns (A7)."""
    return 3 * request_ceiling // 2
