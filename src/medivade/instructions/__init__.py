"""The prompt files the agents read (spec IN-1 to IN-4, amendment A1).

One folder per system: P's eight files, or S's one. Files are read as bytes and decoded as
UTF-8, so no newline is added or translated. A folder must hold exactly its system's files;
hidden files (a name starting with ".", such as macOS's .DS_Store) are not prompt files and are
skipped. The folder's hash names the prompt set in every trace it produces.
"""

import hashlib
from pathlib import Path

from medivade.domain.base import Frozen

EVAL_V2 = Path(__file__).parent / "eval-v2"
"""The eval-v2 prompts: the off condition, and the default of every run."""

P_FILES = (
    "ask.md",
    "clinical.md",
    "explainer.md",
    "intake.md",
    "orchestrator.md",
    "planner-propose.md",
    "planner-single.md",
    "planner.md",
)
S_FILES = ("react.md",)


class InstructionsError(ValueError):
    """A prompt folder that is missing, holds the wrong files, or holds an empty file."""


class PInstructions(Frozen):
    """P's prompts; P-plan, P-feedback and P-solver read the same set."""

    orchestrator: str
    intake: str
    ask: str
    clinical: str
    planner: str
    planner_single: str
    planner_propose: str
    explainer: str
    sha256: str


class SInstructions(Frozen):
    """S's one prompt."""

    react: str
    sha256: str


def folder_hash(files: dict[str, bytes]) -> str:
    """sha256 over the sorted names: for each, the UTF-8 name, a NUL byte, the byte length in
    decimal, a NUL byte, then the bytes. Pinned: traces and `prereg-models.md` record it."""
    digest = hashlib.sha256()
    for name in sorted(files):
        data = files[name]
        digest.update(name.encode("utf-8") + b"\0" + str(len(data)).encode("ascii") + b"\0")
        digest.update(data)
    return digest.hexdigest()


def read_folder(folder: Path, names: tuple[str, ...]) -> dict[str, bytes]:
    """The bytes of each named file, refusing a folder that does not hold exactly those files."""
    if not folder.is_dir():
        raise InstructionsError(f"{folder} is not a folder")
    entries = sorted(p.name for p in folder.iterdir() if not p.name.startswith("."))
    if entries != sorted(names):
        missing = sorted(set(names) - set(entries))
        extra = sorted(set(entries) - set(names))
        raise InstructionsError(f"{folder}: missing {missing}, unexpected {extra}")
    found: dict[str, bytes] = {}
    for name in names:
        path = folder / name
        if not path.is_file():
            raise InstructionsError(f"{path} is not a file")
        data = path.read_bytes()
        if not data.strip():
            raise InstructionsError(f"{path} is empty")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as error:
            raise InstructionsError(f"{path} is not UTF-8: {error}") from error
        found[name] = data
    return found


def load_p(folder: Path = EVAL_V2 / "p") -> PInstructions:
    files = read_folder(folder, P_FILES)
    text = {name: data.decode("utf-8") for name, data in files.items()}
    return PInstructions(
        orchestrator=text["orchestrator.md"],
        intake=text["intake.md"],
        ask=text["ask.md"],
        clinical=text["clinical.md"],
        planner=text["planner.md"],
        planner_single=text["planner-single.md"],
        planner_propose=text["planner-propose.md"],
        explainer=text["explainer.md"],
        sha256=folder_hash(files),
    )


def load_s(folder: Path = EVAL_V2 / "s") -> SInstructions:
    files = read_folder(folder, S_FILES)
    return SInstructions(react=files["react.md"].decode("utf-8"), sha256=folder_hash(files))
