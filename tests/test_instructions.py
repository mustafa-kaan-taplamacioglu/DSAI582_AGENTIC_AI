"""IN-1: the prompt files equal, byte for byte, the prompt constants of the commit tagged
`eval-v2`, so the off condition of the model study is eval-v2's system."""

import ast
import subprocess
from pathlib import Path

import pytest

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
    found = sorted(str(p.relative_to(EVAL_V2)) for p in EVAL_V2.rglob("*") if p.is_file())
    assert found == sorted(SOURCES)
