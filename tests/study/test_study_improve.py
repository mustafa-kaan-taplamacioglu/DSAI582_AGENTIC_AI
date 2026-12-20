"""IM and prereg-models.md: the loop's constants are the pre-registered numbers, and each
evaluation is a gated, resumable run of the system with the candidate's prompts."""

import sys
from pathlib import Path

import pytest
from support.agents import WORLD

from medivade.groundtruth.generate import SIZES
from medivade.improve.agent import MAX_CALLS
from medivade.improve.loop import FUTILITY, MARGIN, RECURSION_AFTER, ROUNDS, LoopStopped
from medivade.llm.errors import BudgetExceeded
from medivade.study.improve import evaluator, splits

POSIX_ONLY = pytest.mark.skipif(
    sys.platform == "win32",
    reason="the study's account locks use fcntl, which Windows lacks; the study ran on macOS",
)
"""The lock tests run where the study can (plan/onboarding-platforms.md, D-1)."""

REPO = Path(__file__).resolve().parents[2]
PREREG = " ".join((REPO / "prereg-models.md").read_text().split())
TASKS = splits(REPO / "data")


def test_the_loops_constants_are_the_preregistered_numbers() -> None:
    assert f"**Rounds:** at most {ROUNDS}." in PREREG
    assert f"champion's + {MARGIN}." in PREREG
    assert f"after rounds {RECURSION_AFTER[0]} and {RECURSION_AFTER[1]}," in PREREG
    assert FUTILITY == 3 and "three consecutive rounds that end with no valid edit" in PREREG
    assert f"at most {MAX_CALLS} LLM calls and one valid edit per round" in PREREG
    assert SIZES["train"] == SIZES["heldout"] == 50
    assert "`train` (50 tasks)" in PREREG and "`heldout` (50 tasks)" in PREREG


class Launches:
    def __init__(self, codes: list[int]) -> None:
        self.codes = codes
        self.commands: list[list[str]] = []

    def __call__(self, command: list[str]) -> int:
        self.commands.append(command)
        return self.codes.pop(0)


def test_an_evaluation_is_a_resumable_run_with_the_candidates_prompts(tmp_path: Path) -> None:
    launch = Launches([0])
    run = evaluator("mimo-v2-6-flash", "s", TASKS, WORLD, launch=launch, python="py")
    assert run(tmp_path / "cand", "heldout", tmp_path / "out") == {}
    command = launch.commands[0]
    assert command[:5] == ["py", "-m", "medivade.cli", "run", "--resume"]
    for flag, value in (
        ("--row", "S"),
        ("--split", "heldout"),
        ("--instructions", str(tmp_path / "cand")),
        ("--budget", "budget.models-mimo-v2-6-flash.toml"),
    ):
        assert command[command.index(flag) + 1] == value


def test_the_cap_ends_the_loop_and_an_unreachable_provider_gets_one_more_try(
    tmp_path: Path,
) -> None:
    capped = evaluator("e", "p", TASKS, WORLD, launch=Launches([3]), python="py")
    with pytest.raises(BudgetExceeded):
        capped(tmp_path, "train", tmp_path / "o")
    retried = Launches([5, 0])
    evaluator("e", "p", TASKS, WORLD, launch=retried, python="py", sleep=lambda s: None)(
        tmp_path, "train", tmp_path / "o"
    )
    assert len(retried.commands) == 2
    rejected = evaluator("e", "p", TASKS, WORLD, launch=Launches([4]), python="py")
    with pytest.raises(LoopStopped, match="exit 4"):
        rejected(tmp_path, "train", tmp_path / "o")


def test_a_launch_the_gate_refuses_stops_the_loop_with_its_exit(tmp_path: Path) -> None:
    launch = Launches([0])
    refused = evaluator(
        "e", "p", TASKS, WORLD, launch=launch, python="py", check=lambda: "dirty src"
    )
    with pytest.raises(LoopStopped) as raised:
        refused(tmp_path, "train", tmp_path / "o")
    assert raised.value.code == 2 and launch.commands == []


@POSIX_ONLY
@pytest.mark.parametrize(
    ("engine", "provider", "joins"),
    [("mimo-v2-6-flash", "openrouter", True), ("qwen3-5-4b-local", "ollama", False)],
)
def test_study_improve_holds_the_models_lock_and_exits_3_at_the_cap(
    engine: str, provider: str, joins: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The prereg runs a remote model's two loops side by side; the local model's one after the
    other (A12). A loop that ends at the cap exits 3, as a stage does."""
    from medivade.cli import main
    from medivade.improve import loop as improve_loop
    from medivade.improve.loop import Outcome
    from medivade.study import guard, protocol

    seen: dict[str, bool] = {}

    def run_loop(*args: object, **kwargs: object) -> Outcome:
        try:
            with guard.account_lock(provider, engine, shared=True, locks=tmp_path):
                seen["joined"] = True
        except guard.AccountBusy:
            seen["joined"] = False
        return Outcome(stop="budget: the cap", resumable=False, code=0)

    # The model's folder is the test's own, so a skip the study later recorded in the repository
    # (runs/models/<engine>/skipped.json) does not decide this test.
    monkeypatch.setattr(protocol, "MODELS", tmp_path / "models")
    monkeypatch.setattr(guard, "LOCKS", tmp_path)
    monkeypatch.setattr(guard, "refusal", lambda repo: None)
    monkeypatch.setattr(improve_loop, "run_loop", run_loop)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    assert main(["study", "improve", "--engine", engine, "--system", "p"]) == 3
    assert seen["joined"] is joins
