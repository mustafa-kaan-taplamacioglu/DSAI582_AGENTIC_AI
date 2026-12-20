"""MS4 and the freeze (plan/model-study.md, step 25): the hashes `prereg-models.md` records are
the files' hashes, and every change since `eval-v2` lies in the paths the intent, the spec and
amendments A3, A10 and A16 allow."""

import hashlib
import re
import subprocess
from pathlib import Path

import pytest

from medivade.improve.agent import MAX_OUTPUT_TOKENS
from medivade.instructions import load_p, load_s

REPO = Path(__file__).resolve().parents[1]
PREREG = (REPO / "prereg-models.md").read_text()
PROSE = " ".join(PREREG.split())
"""The prereg with its line wrapping undone, for phrases that wrap."""
RECORD = re.compile(r"^- `([^`]+)`: `([0-9a-f]{64})`$", re.MULTILINE)
RECORDED = dict(RECORD.findall(PREREG))
ALLOWED_PREFIXES = ("src/medivade/instructions/", "src/medivade/improve/", "src/medivade/study/")
ALLOWED = {
    "src/medivade/agents/system.py",
    "src/medivade/agents/orchestrator.py",
    "src/medivade/baselines/react.py",
    "src/medivade/groundtruth/task.py",
    "src/medivade/groundtruth/generate.py",
    "src/medivade/cli.py",
    "src/medivade/replay.py",
    "src/medivade/runner.py",
    "src/medivade/trace.py",
    "src/medivade/llm/client.py",
    "src/medivade/llm/adapters/chat.py",
    "src/medivade/llm/adapters/responses.py",
    "src/medivade/llm/transport.py",
    "src/medivade/ui/app.py",
    "src/medivade/ui/screens/overview.py",
    "src/medivade/ui/screens/results.py",
    "src/medivade/ui/views.py",
    "src/medivade/ui/screens/start.py",  # the app's guide, after the study (note of 2026-12-20)
    "src/medivade/ui/live.py",  # the model choice, after the study (note of 2026-12-20)
    "src/medivade/pi/__init__.py",  # removed after the study, used by no row (note of 2026-12-20)
    "src/medivade/pi/proxy.py",  # removed with it
    "src/medivade/tools/mcp_server.py",  # removed with it
    "src/medivade/ui/screens/new_case.py",
    "src/medivade/ui/screens/samples.py",
    "src/medivade/evaluation/latex.py",  # A15: written after the tag, it formats summary.json
    "data/tasks/train.jsonl",
    "data/tasks/heldout.jsonl",
    "engines.toml",
}
"""The allowed paths of prereg-models.md ("What is frozen"); the four ui/ files and cli.py came
with eval-v2's results commit `75df5ea`, after its tag (amendment A10), and the Start here page
and the model choice after the study, and the removal of the Pi proxy and the MCP server (the
notes of 2026-12-20)."""


def test_the_prereg_records_every_frozen_hash() -> None:
    assert set(RECORDED) == {
        "data/tasks/train.jsonl",
        "data/tasks/heldout.jsonl",
        "src/medivade/instructions/improver.md",
        "runs/results/test-v2/report.json",
        "src/medivade/instructions/eval-v2/p",
        "src/medivade/instructions/eval-v2/s",
    }


@pytest.mark.parametrize(
    "path", sorted(p for p in RECORDED if p.endswith((".jsonl", ".md", ".json")))
)
def test_each_recorded_file_hash_is_the_files(path: str) -> None:
    assert hashlib.sha256((REPO / path).read_bytes()).hexdigest() == RECORDED[path]


def test_the_recorded_prompt_sets_are_the_eval_v2_files() -> None:
    assert RECORDED["src/medivade/instructions/eval-v2/p"] == load_p().sha256
    assert RECORDED["src/medivade/instructions/eval-v2/s"] == load_s().sha256


def test_every_change_since_eval_v2_is_in_an_allowed_path() -> None:
    changed = subprocess.run(
        [
            "git",
            "-C",
            str(REPO),
            "diff",
            "--name-only",
            "eval-v2",
            "HEAD",
            "--",
            "src",
            "data",
            "engines.toml",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    outside = [p for p in changed if p not in ALLOWED and not p.startswith(ALLOWED_PREFIXES)]
    assert changed and outside == []


def test_the_improvers_output_cap_is_the_registered_one() -> None:
    assert f"at most {MAX_OUTPUT_TOKENS:,} output tokens per call" in PROSE
