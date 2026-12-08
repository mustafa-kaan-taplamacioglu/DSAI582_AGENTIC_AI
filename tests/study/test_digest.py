"""IM-4, IM-5 and A7: the Improver sees the scorer's fields, the failure stage and a condensed
transcript of each failed case, never the task's truth, within its character budget."""

from collections import Counter
from pathlib import Path

import pytest
from support.agents import WORLD

from medivade.baselines.rules import RuleAgent
from medivade.finance import format_tl
from medivade.groundtruth import Task, load_tasks
from medivade.runner import run_task
from medivade.study.digest import build, round_robin
from medivade.trace import write_trace

DATA = Path(__file__).resolve().parents[2] / "data"
TRAIN = {t.case.task_id: t for t in load_tasks(DATA / "tasks" / "train.jsonl")}


@pytest.fixture(scope="module")
def r_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """R, which calls no model, on the 50 training tasks; it fails some of them."""
    folder = tmp_path_factory.mktemp("train-r-r0")
    for task in TRAIN.values():
        write_trace(
            folder / "traces" / f"{task.case.task_id}-r0.jsonl",
            run_task(RuleAgent(), task, WORLD, None),
        )
    return folder


def amounts(task: Task) -> list[int]:
    p = task.truth.preferences
    return [v for v in (p.monthly_budget_kurus, p.down_budget_kurus) if v is not None]


def test_a_value_the_patient_never_stated_never_reaches_the_digest(r_folder: Path) -> None:
    digest = build(r_folder, TRAIN, WORLD, 10_000_000)
    assert digest.failures > 0 and digest.shown == digest.failures and digest.dropped == 0
    checked = 0
    for case in digest.text.split("## Case ")[1:]:
        task = TRAIN[case.split()[0]]
        raw = (r_folder / "traces" / f"{task.case.task_id}-r0.jsonl").read_text()
        for value in amounts(task):
            if format_tl(value) not in raw and str(value) not in raw:
                assert format_tl(value) not in case and str(value) not in case
                checked += 1
    assert checked > 0


def test_each_case_carries_the_scorers_fields_and_a_transcript(r_folder: Path) -> None:
    text = build(r_folder, TRAIN, WORLD, 10_000_000).text
    for field in ("Expected action:", "Rules broken:", "Stage where it went wrong:", "Transcript:"):
        assert field in text
    assert "truth" not in text and "hidden" not in text
    for task in TRAIN.values():
        assert f"## Case {task.case.task_id} (" not in text


def test_cases_alternate_across_stages_then_go_in_task_order() -> None:
    failed = [
        ("pathway", "t3", "a3"),
        ("pathway", "t1", "a1"),
        ("gave_up", "t2", "b2"),
        ("action_label", "t4", "c4"),
        ("gave_up", "t5", "b5"),
    ]
    assert round_robin(failed) == ["a1", "b2", "c4", "a3", "b5"]


def test_the_digest_stays_within_its_budget(r_folder: Path) -> None:
    whole = build(r_folder, TRAIN, WORLD, 10_000_000)
    small = build(r_folder, TRAIN, WORLD, len(whole.text) // 3)
    assert small.dropped > 0 and len(small.text) <= len(whole.text) // 3
    assert small.shown + small.dropped == whole.failures


def test_the_digest_alternates_across_failure_stages(r_folder: Path) -> None:
    """A7: cases come one stage after another, so in the first (stages x fewest cases) cases
    every stage appears equally often; task-ID order would bunch the commonest stage first."""
    text = build(r_folder, TRAIN, WORLD, 10_000_000).text
    stages = [
        line.split(": ", 1)[1].split(";")[0]
        for line in text.splitlines()
        if line.startswith("Stage where")
    ]
    counts = Counter(stages)
    fewest = min(counts.values())
    assert len(counts) > 1
    assert set(Counter(stages[: len(counts) * fewest]).values()) == {fewest}
    for start in range(0, len(counts) * fewest, len(counts)):
        assert len(set(stages[start : start + len(counts)])) == len(counts)
