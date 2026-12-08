"""IM-2, IM-3 and A2: the Improver's write tool writes one allowed file once a round, and
refuses everything else without writing."""

import shutil
from pathlib import Path

import pytest

from medivade.improve.files import (
    P_EDITABLE,
    SEED,
    Workspace,
    baseline_sizes,
    edit_key,
    editable,
)
from medivade.instructions import EVAL_V2, load_p


@pytest.fixture
def workspace(tmp_path: Path) -> Workspace:
    folder = tmp_path / "candidate"
    shutil.copytree(EVAL_V2 / "p", folder)
    return Workspace(folder, editable("p"), baseline_sizes("p"))


def planner_edit(extra: str = "Ask before you soften a stated budget.") -> str:
    return (EVAL_V2 / "p" / "planner.md").read_text() + "\n" + extra


def test_an_allowed_edit_is_written_and_only_that_file_changes(workspace: Workspace) -> None:
    before = {p.name: p.read_bytes() for p in workspace.folder.iterdir()}
    assert workspace.write("planner.md", planner_edit()) == "written"
    after = {p.name: p.read_bytes() for p in workspace.folder.iterdir()}
    assert [n for n in before if before[n] != after[n]] == ["planner.md"]
    assert load_p(workspace.folder).planner == planner_edit()


@pytest.mark.parametrize(
    "name",
    [
        "../planner.md",
        "/tmp/planner.md",
        "p/planner.md",
        "notes.md",
        "planner-single.md",
        "planner-propose.md",
        "improver.md",
    ],
)
def test_a_name_outside_the_allow_list_is_refused(workspace: Workspace, name: str) -> None:
    assert workspace.write(name, planner_edit()).startswith("refused")
    assert workspace.written is None


def test_a_second_write_in_a_round_is_refused(workspace: Workspace) -> None:
    assert workspace.write("planner.md", planner_edit()) == "written"
    explainer = (workspace.folder / "explainer.md").read_text() + "\nBe brief."
    assert "one file a round" in workspace.write("explainer.md", explainer)


def test_bad_edits_are_refused_and_nothing_is_written(workspace: Workspace) -> None:
    original = (workspace.folder / "planner.md").read_bytes()
    first, rest = planner_edit().split("\n", 1)
    cases = {
        "empty": " \n",
        "first line": "You are the Planner of everything.\n" + rest,
        "too long": planner_edit("x" * 3 * len(original)),
        "unchanged": original.decode(),
    }
    for reason, text in cases.items():
        assert workspace.write("planner.md", text).startswith("refused"), reason
    assert (workspace.folder / "planner.md").read_bytes() == original
    assert len(workspace.refusals) == 4 and first.startswith("You are the Planner")


def test_an_edit_already_reverted_is_refused(tmp_path: Path) -> None:
    folder = tmp_path / "candidate"
    shutil.copytree(EVAL_V2 / "p", folder)
    tried = edit_key("planner.md", planner_edit())
    workspace = Workspace(folder, P_EDITABLE, baseline_sizes("p"), frozenset({tried}))
    assert "reverted" in workspace.write("planner.md", planner_edit())
    assert workspace.write("planner.md", planner_edit("A different rule.")) == "written"


def test_the_seed_instructions_name_the_tools_and_the_rules() -> None:
    seed = SEED.read_text()
    assert seed.startswith("You are the Improver")
    for phrase in ("write_file(name, text)", "finish", "first line", "three times", "reverted"):
        assert phrase in seed
    assert baseline_sizes("s")["improver.md"] == len(SEED.read_bytes())


def test_the_size_limit_is_three_times_the_eval_v2_file(workspace: Workspace) -> None:
    """IM-3's boundary: exactly three times the eval-v2 size is allowed, one byte more is not."""
    limit = 3 * baseline_sizes("p")["planner.md"]
    first = PLANNER_FIRST + "\n"
    at_limit = first + "x" * (limit - len(first.encode()))
    assert "at most" in workspace.write("planner.md", at_limit + "x")
    assert workspace.write("planner.md", at_limit) == "written"


PLANNER_FIRST = (EVAL_V2 / "p" / "planner.md").read_text().splitlines()[0]
