"""RN-7: run traces stay out of git at every depth, so the study's nested folders
(`runs/models/<engine>/<condition>/<run>/traces/`) cannot enter a commit."""

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def ignored(path: str) -> bool:
    found = subprocess.run(
        ["git", "check-ignore", "--quiet", "--no-index", path], cwd=REPO_ROOT, check=False
    )
    return found.returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        "runs/test-p-r0/traces/test-000-r0.jsonl",
        "runs/models/gpt-6-luna/off/test-p-r0/traces/test-000-r0.jsonl",
        "runs/models/haiku-5-5/improve-p/round-1/heldout-p-r0/traces/heldout-000-r0.jsonl",
    ],
)
def test_traces_are_ignored_at_every_depth(path: str) -> None:
    assert ignored(path)


@pytest.mark.parametrize(
    "path",
    [
        "runs/test-p-r0/scores.jsonl",
        "runs/results/models/gpt-6-luna/off/report.json",
        "runs/models/gpt-6-luna/improve-p/log.jsonl",
    ],
)
def test_results_next_to_the_traces_are_kept(path: str) -> None:
    assert not ignored(path)
