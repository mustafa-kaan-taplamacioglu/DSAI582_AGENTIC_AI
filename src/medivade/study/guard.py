"""The study's gate (spec RN-5, amendment A5): `prereg-models.md` and the tag `eval-models` exist,
and the code that runs is the tagged code. Nothing under src/, data/ or engines.toml may differ
from the tag or be uncommitted, except adapter fixes whose commits the prereg lists by hash (the
adapter policy of intent/model-study.md)."""

import subprocess
from pathlib import Path

STUDY_TAG = "eval-models"
PREREG = Path("prereg-models.md")
WATCHED = ("src", "data", "engines.toml")
ADAPTER_PATHS = frozenset(
    {
        "src/medivade/llm/adapters/chat.py",
        "src/medivade/llm/adapters/responses.py",
        "src/medivade/llm/transport.py",
    }
)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout


def refusal(repo: Path) -> str | None:
    """Why a study run may not start here, or None when it may."""
    if not (repo / PREREG).is_file():
        return f"{PREREG} is missing"
    if STUDY_TAG not in _git(repo, "tag", "--list", STUDY_TAG).split():
        return f"git tag {STUDY_TAG} is missing"
    dirty = _git(repo, "status", "--porcelain", "--", *WATCHED).splitlines()
    if dirty:
        return f"uncommitted changes under {', '.join(WATCHED)}, e.g. {dirty[0].strip()}"
    changed = set(_git(repo, "diff", "--name-only", STUDY_TAG, "HEAD", "--", *WATCHED).split())
    other = sorted(changed - ADAPTER_PATHS)
    if other:
        return f"the code differs from {STUDY_TAG}: {other}"
    if changed:
        listed = (repo / PREREG).read_text()
        commits = _git(repo, "log", "--format=%h", f"{STUDY_TAG}..HEAD", "--", *sorted(changed))
        unlisted = [c for c in commits.split() if c not in listed]
        if unlisted:
            return f"adapter fixes not listed in {PREREG}: {unlisted}"
    return None


def head(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").strip()
