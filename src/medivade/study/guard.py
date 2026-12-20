"""The study's gate (spec RN-5, amendment A5): `prereg-models.md` and the tag `eval-models` exist,
and the code that runs is the tagged code. Nothing under src/ or data/, nor engines.toml, the
budget files, pyproject.toml or uv.lock, may differ from the tag or be uncommitted, except two
kinds of change the prereg allows once it lists their commits by hash: adapter fixes (the
adapter policy of intent/model-study.md) and a cap raised with Kaan's yes. The runners check it
again before every run they start.

One model per provider account runs at a time (Kaan, 2026-12-08): a `study run` stage holds its
model's lock alone; a model's two self-improvement loops may share it, since the prereg runs
them side by side, except on the local model, whose loops run one after the other (A12); and a
command for another model on the same account refuses."""

import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

STUDY_TAG = "eval-models"
PREREG = Path("prereg-models.md")
WATCHED = ("src", "data", "engines.toml", "budget.*.toml", "pyproject.toml", "uv.lock")
LOCKS = Path("runs") / "models" / "locks"
LISTED_PATHS = frozenset(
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


def _listable(path: str) -> bool:
    """A change the prereg may allow by listing its commit: an adapter fix or a budget file."""
    return path in LISTED_PATHS or (path.startswith("budget.") and path.endswith(".toml"))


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
    other = sorted(p for p in changed if not _listable(p))
    if other:
        return f"the code differs from {STUDY_TAG}: {other}"
    if changed:
        listed = (repo / PREREG).read_text()
        commits = _git(repo, "log", "--format=%h", f"{STUDY_TAG}..HEAD", "--", *sorted(changed))
        unlisted = [c for c in commits.split() if c not in listed]
        if unlisted:
            return f"changes not listed in {PREREG}: {unlisted}"
    return None


def head(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").strip()


class AccountBusy(Exception):
    """Another study command is running on the same provider account."""


@contextmanager
def account_lock(
    provider: str, engine: str, *, shared: bool, locks: Path | None = None
) -> Iterator[None]:
    """Hold `engine`'s lock on its account: shared by its two loops, alone for a stage. Refuses
    while another model of the same account holds its lock. The locks use `fcntl`, which Windows
    lacks, so there a study command stops here; the study ran on macOS."""
    if sys.platform == "win32":
        raise OSError("the study's locks need fcntl, which Windows lacks; use macOS or Linux")
    import fcntl

    folder = (locks or LOCKS) / provider
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{engine}.lock").open("a") as mine:
        try:
            fcntl.flock(mine, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise AccountBusy(f"another study command runs on {engine}") from error
        try:
            for other in sorted(folder.glob("*.lock")):
                if other.name == f"{engine}.lock":
                    continue
                with other.open("a") as handle:
                    try:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError as error:
                        raise AccountBusy(f"{other.stem} runs on the {provider} account") from error
                    fcntl.flock(handle, fcntl.LOCK_UN)
            yield
        finally:
            fcntl.flock(mine, fcntl.LOCK_UN)
