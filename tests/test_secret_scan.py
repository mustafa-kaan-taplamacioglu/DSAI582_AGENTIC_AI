"""GRD-4: no key-like string in the repository, and the scan flags a planted fake key.

Fake keys are assembled at run time, so this file never contains one.
"""

import subprocess
from pathlib import Path

import pytest

from medivade.llm.secrets import find_key_like, mask

REPO_ROOT = Path(__file__).resolve().parents[1]


def _fake(prefix: str, body_length: int) -> str:
    return prefix + "Ab3" * (body_length // 3) + "Zq9x"


@pytest.mark.parametrize(
    "key",
    [_fake("sk-ant-api03-", 90), _fake("sk-or-v1-", 60), _fake("sk-proj-", 48), _fake("sk-", 45)],
)
def test_planted_fake_keys_are_flagged_and_shown_masked(key: str) -> None:
    found = find_key_like(f'trace line {{"auth": "{key}"}}')
    assert found == ["…Zq9x"]
    assert key not in found[0]


def test_ordinary_text_is_not_flagged() -> None:
    assert find_key_like("risk-adjusted rate; task-graph; sk-short") == []


def test_mask_keeps_only_the_last_four_characters() -> None:
    assert mask(_fake("sk-ant-", 30)) == "…Zq9x"


def test_repository_holds_no_key_like_string() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    assert "pyproject.toml" in listed
    hits: list[str] = []
    for name in listed:
        path = REPO_ROOT / name
        if path.suffix in {".pdf", ".lock"} or not path.is_file():
            continue
        found = find_key_like(path.read_text(errors="ignore"))
        hits.extend(f"{name}: {k}" for k in found)
    assert hits == []
