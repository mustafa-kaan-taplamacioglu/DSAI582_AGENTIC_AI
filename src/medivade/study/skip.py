"""The prereg's rule for a model that cannot work: if P and S both solve none of the 22 dev
tasks in the off condition, that model's test runs and its on condition are skipped and
recorded (prereg-models.md, "Rules for problem cases")."""

import json
from pathlib import Path

from medivade.evaluation.scoring import score
from medivade.groundtruth import load_tasks
from medivade.study.protocol import model_root
from medivade.trace import complete_start, read_trace
from medivade.world import load_world


def solved(folder: Path, data: Path, split: str) -> int:
    """Tasks of `split` whose complete trace in `folder` scores a success."""
    tasks = {t.case.task_id: t for t in load_tasks(data / "tasks" / f"{split}.jsonl")}
    world = load_world(data)
    count = 0
    for path in sorted((folder / "traces").glob("*.jsonl")):
        start = complete_start(path)
        if start is None or start.task_id not in tasks:
            continue
        count += score(read_trace(path), tasks[start.task_id], world).success
    return count


def marker(engine: str) -> Path:
    return model_root(engine) / "skipped.json"


def apply_dev_rule(engine: str, data: Path) -> str | None:
    """Write the skip marker and say why, when P and S both solved nothing on dev."""
    off = model_root(engine) / "off"
    found = {row: solved(off / f"dev-{row}-r0", data, "dev") for row in ("p", "s")}
    if found["p"] or found["s"]:
        return None
    reason = f"P and S solved 0 of the dev tasks (P {found['p']}, S {found['s']})"
    marker(engine).write_text(json.dumps({"engine": engine, "reason": reason}) + "\n")
    return reason
