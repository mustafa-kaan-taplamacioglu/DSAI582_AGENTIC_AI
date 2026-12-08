"""The self-improvement loop wired to real runs (spec IM-1; prereg-models.md).

Each evaluation is a `medivade run --resume` of P (or S) on the training or held-out tasks with
the candidate's prompt folder, under the model's budget, scored like every run. The study's gate
is checked again before every launch (amendment A5). The cap (exit 3) ends the loop; an
unreachable provider (exit 5) gets one more try after a pause; any other failure stops the loop
for now with its exit, to be resumed. The Improver's digest reads the champion's training run
within the room the loop gives it."""

import time
from collections.abc import Callable
from pathlib import Path

from medivade.groundtruth import Task, load_tasks
from medivade.improve.loop import Digest, Evaluate, Failures, LoopStopped
from medivade.llm.errors import BudgetExceeded
from medivade.study import digest
from medivade.study.compare import successes
from medivade.world import World

type Launch = Callable[[list[str]], int]


def splits(data: Path) -> dict[str, dict[str, Task]]:
    return {
        split: {t.case.task_id: t for t in load_tasks(data / "tasks" / f"{split}.jsonl")}
        for split in ("train", "heldout")
    }


def evaluator(
    engine: str,
    system: str,
    tasks: dict[str, dict[str, Task]],
    world: World,
    *,
    launch: Launch,
    python: str,
    check: Callable[[], str | None] = lambda: None,
    retry_delay: float = 60.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Evaluate:
    row = "P" if system == "p" else "S"

    def evaluate(folder: Path, split: str, out: Path) -> dict[str, bool]:
        command = [python, "-m", "medivade.cli", "run", "--resume", "--row", row]
        command += ["--split", split, "--run", "0", "--engine", engine]
        command += ["--budget", f"budget.models-{engine}.toml"]
        command += ["--instructions", str(folder), "--out", str(out)]
        refusal = check()
        if refusal is not None:
            raise LoopStopped(f"refused: {refusal}", 2)
        code = launch(command)
        if code == 5:
            sleep(retry_delay)
            refusal = check()
            if refusal is not None:
                raise LoopStopped(f"refused: {refusal}", 2)
            code = launch(command)
        if code == 3:
            raise BudgetExceeded(f"{out}: the model's cap was reached (exit 3)")
        if code != 0:
            raise LoopStopped(f"{out}: exit {code}", code)
        return successes(out, tasks[split], world)

    return evaluate


def digester(tasks: dict[str, Task], world: World) -> Digest:
    def build(folder: Path, room: int) -> Failures:
        found = digest.build(folder, tasks, world, room)
        return Failures(
            text=found.text, failures=found.failures, shown=found.shown, dropped=found.dropped
        )

    return build
