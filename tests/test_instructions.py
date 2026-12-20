"""IN-1: the prompt files equal, byte for byte, the prompt constants of the commit tagged
`eval-v2`, so the off condition of the model study is eval-v2's system."""

import ast
import shutil
import subprocess
from pathlib import Path

import pytest

from medivade.instructions import InstructionsError, load_p, load_s

REPO_ROOT = Path(__file__).resolve().parents[1]
EVAL_V2 = REPO_ROOT / "src" / "medivade" / "instructions" / "eval-v2"
SOURCES = {
    "p/orchestrator.md": ("src/medivade/agents/orchestrator.py", "ORCHESTRATOR"),
    "p/intake.md": ("src/medivade/agents/system.py", "INTAKE"),
    "p/ask.md": ("src/medivade/agents/system.py", "ASK"),
    "p/clinical.md": ("src/medivade/agents/system.py", "CLINICAL"),
    "p/planner.md": ("src/medivade/agents/system.py", "PLANNER"),
    "p/planner-single.md": ("src/medivade/agents/system.py", "PLANNER_SINGLE"),
    "p/planner-propose.md": ("src/medivade/agents/system.py", "PLANNER_PROPOSE"),
    "p/explainer.md": ("src/medivade/agents/system.py", "EXPLAINER"),
    "s/react.md": ("src/medivade/baselines/react.py", "SYSTEM"),
}


def constant_at_tag(source: str, name: str, tag: str = "eval-v2") -> str:
    """The string assigned to `name` in `source` at `tag`, read without importing the code."""
    text = subprocess.run(
        ["git", "show", f"{tag}:{source}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for node in ast.parse(text).body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == name
        ):
            value = ast.literal_eval(node.value)
            assert isinstance(value, str)
            return value
    raise AssertionError(f"{name} is not assigned in {source} at {tag}")


@pytest.mark.parametrize("name", sorted(SOURCES))
def test_each_file_equals_its_eval_v2_constant(name: str) -> None:
    source, constant = SOURCES[name]
    assert (EVAL_V2 / name).read_bytes() == constant_at_tag(source, constant).encode("utf-8")


def test_the_folder_holds_exactly_the_nine_files() -> None:
    found = sorted(p.relative_to(EVAL_V2).as_posix() for p in EVAL_V2.rglob("*") if p.is_file())
    assert found == sorted(SOURCES)


# IN-3: the loader. IN-4: the pinned hash of each eval-v2 prompt set.

P_SHA256 = "4292ae94fd98a4f55f2024d718bb1857d49ffb927160b4daa4cce307a96dd7b5"
S_SHA256 = "75a024c5dd4c49184f2fe637c39fe427c4e484cd87d37174d8630e5605d0076d"


def copy_of(system: str, tmp_path: Path) -> Path:
    folder = tmp_path / system
    shutil.copytree(EVAL_V2 / system, folder)
    return folder


def test_the_default_sets_are_the_eval_v2_prompts_with_pinned_hashes() -> None:
    p, s = load_p(), load_s()
    assert p.planner_propose == constant_at_tag("src/medivade/agents/system.py", "PLANNER_PROPOSE")
    assert s.react == constant_at_tag("src/medivade/baselines/react.py", "SYSTEM")
    assert (p.sha256, s.sha256) == (P_SHA256, S_SHA256)


def test_one_changed_byte_changes_the_hash(tmp_path: Path) -> None:
    folder = copy_of("p", tmp_path)
    path = folder / "planner.md"
    path.write_bytes(path.read_bytes().replace(b"Planner", b"planner", 1))
    assert load_p(folder).sha256 != P_SHA256


def test_hidden_files_are_skipped(tmp_path: Path) -> None:
    folder = copy_of("s", tmp_path)
    (folder / ".DS_Store").write_bytes(b"\0\1")
    assert load_s(folder).sha256 == S_SHA256


@pytest.mark.parametrize(
    "spoil",
    ["no folder", "missing file", "extra file", "subfolder", "empty file", "not utf-8"],
)
def test_a_bad_folder_is_refused(spoil: str, tmp_path: Path) -> None:
    folder = copy_of("p", tmp_path)
    if spoil == "no folder":
        folder = tmp_path / "absent"
    elif spoil == "missing file":
        (folder / "ask.md").unlink()
    elif spoil == "extra file":
        (folder / "notes.md").write_text("a note")
    elif spoil == "subfolder":
        (folder / "old").mkdir()
    elif spoil == "empty file":
        (folder / "clinical.md").write_bytes(b" \n")
    else:
        (folder / "intake.md").write_bytes(b"You are the Intake agent \xff")
    with pytest.raises(InstructionsError):
        load_p(folder)


def test_an_s_folder_is_not_a_p_folder() -> None:
    with pytest.raises(InstructionsError, match="missing"):
        load_p(EVAL_V2 / "s")
