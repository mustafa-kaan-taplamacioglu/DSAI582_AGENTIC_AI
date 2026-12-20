"""The oracle on this platform against the committed task files (plan/onboarding-platforms.md).

On macOS on Apple silicon, where the task files were made, the oracle reaches every committed
label and plan exactly. Elsewhere CP-SAT may pick another optimal plan of the same objective
(`support/platform.py`), so only the plan's segments may differ there: the action, the core, the
softened preferences and where the plan lands on them, the red flags, the reason codes, and the
plan's status, objective and phase starts may not."""

from pathlib import Path

import pytest
from support.platform import REFERENCE

from medivade.groundtruth import load_tasks
from medivade.groundtruth.oracle import oracle
from medivade.groundtruth.task import Expected
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[1] / "data"
WORLD = load_world(DATA)
LABEL = ("action", "core", "relaxed", "achieved", "red_flags", "reason_codes")
PLAN = ("status", "objective", "phase_starts")


def differences(fresh: Expected, committed: Expected, *, exact: bool) -> list[str]:
    """What differs between two labels of one task; the segments count only when `exact`."""
    found = [name for name in LABEL if getattr(fresh, name) != getattr(committed, name)]
    if (fresh.solution is None) != (committed.solution is None):
        return [*found, "solution"]
    if fresh.solution is not None and committed.solution is not None:
        fields = (*PLAN, "segments") if exact else PLAN
        found += [
            f"solution.{name}"
            for name in fields
            if getattr(fresh.solution, name) != getattr(committed.solution, name)
        ]
    return found


@pytest.mark.parametrize("split", ["dev", "pilot", "test", "healthblind", "train", "heldout"])
def test_the_oracle_reaches_every_committed_label_on_this_platform(split: str) -> None:
    differ = {}
    for task in load_tasks(DATA / "tasks" / f"{split}.jsonl"):
        found = differences(oracle(task.case, task.truth, WORLD), task.expected, exact=REFERENCE)
        if found:
            differ[task.case.task_id] = found
    assert differ == {}


def test_only_the_segments_may_differ_off_the_reference_platform() -> None:
    task = next(t for t in load_tasks(DATA / "tasks" / "dev.jsonl") if t.expected.solution)
    committed = task.expected
    assert committed.solution is not None
    other_plan = committed.model_copy(
        update={"solution": committed.solution.model_copy(update={"segments": ()})}
    )
    assert differences(other_plan, committed, exact=False) == []
    assert differences(other_plan, committed, exact=True) == ["solution.segments"]
    cost = committed.model_copy(
        update={
            "solution": committed.solution.model_copy(
                update={"objective": committed.solution.objective + 1}
            )
        }
    )
    assert differences(cost, committed, exact=False) == ["solution.objective"]
    label = committed.model_copy(update={"action": "counter_offer", "solution": None})
    assert differences(label, committed, exact=False) == ["action", "solution"]
