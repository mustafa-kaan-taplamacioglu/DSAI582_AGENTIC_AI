"""Temporary (plan/onboarding-platforms.md): the oracle run on this platform against the labels
committed from macOS on Apple silicon, field by field, for every task file."""

import platform
from pathlib import Path

from medivade.groundtruth import load_tasks
from medivade.groundtruth.oracle import oracle
from medivade.world import load_world

FIELDS = ("action", "core", "relaxed", "achieved", "red_flags", "reason_codes")
PLAN = ("status", "objective", "phase_starts", "segments")

world = load_world(Path("data"))
print(platform.platform(), platform.machine())
for path in sorted(Path("data/tasks").glob("*.jsonl")):
    tasks = load_tasks(path)
    differ = []
    for task in tasks:
        fresh, ref = oracle(task.case, task.truth, world), task.expected
        diffs = [f for f in FIELDS if getattr(fresh, f) != getattr(ref, f)]
        if (fresh.solution is None) != (ref.solution is None):
            diffs.append("solution")
        elif fresh.solution is not None and ref.solution is not None:
            a, b = fresh.solution, ref.solution
            diffs += [f"solution.{f}" for f in PLAN if getattr(a, f) != getattr(b, f)]
        if diffs:
            differ.append(f"{task.case.task_id} ({ref.action}): {', '.join(diffs)}")
    print(f"{path.stem}: {len(tasks)} tasks, {len(differ)} differ")
    for line in differ:
        print("  ", line)
