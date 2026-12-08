"""IM-6 to IM-9: the loop keeps an edit only at the margin, rewrites its own instructions after
rounds 3 and 6, stops at its ceilings, and resumes from its log without mixing candidates."""

from pathlib import Path

from support.improve import Scripted, Turn, score_of

from medivade.improve.loop import (
    MARGIN,
    LoopStopped,
    Paths,
    read_log,
    run_loop,
)
from medivade.instructions import EVAL_V2
from medivade.llm.errors import BudgetExceeded
from medivade.llm.types import LLMRequest, LLMResponse

PLANNER = (EVAL_V2 / "p" / "planner.md").read_text()


def edit(score: int, note: str = "") -> list[Turn]:
    text = f"{PLANNER}\nAsk before softening a stated budget.{note}\nSCORE={score}"
    return [
        [("write_file", {"name": "planner.md", "text": text})],
        [("finish", {"summary": f"to {score}"})],
    ]


class Evaluation:
    def __init__(self, stop_after: int | None = None) -> None:
        self.calls: list[tuple[str, Path, int]] = []
        self.stop_after = stop_after

    def __call__(self, folder: Path, split: str, out: Path) -> dict[str, bool]:
        if self.stop_after is not None and len(self.calls) >= self.stop_after:
            raise LoopStopped("exit 5: the provider is unreachable")
        n = score_of(folder)
        self.calls.append((split, out, n))
        return {f"t{i:02d}": i < n for i in range(50)}


def paths(tmp_path: Path) -> Paths:
    return Paths(root=tmp_path / "improve-p", final=tmp_path / "instructions-on" / "p")


def rounds(p: Paths) -> list[dict[str, object]]:
    return [r for r in read_log(p) if r["event"] == "round"]


def test_an_edit_is_kept_only_at_the_margin(tmp_path: Path) -> None:
    p = paths(tmp_path)
    model = Scripted([*edit(40 + MARGIN - 1), *edit(40 + MARGIN)])
    stop = run_loop(p, "p", model, Evaluation(), lambda folder: "## Case train-001")
    assert [r["outcome"] for r in rounds(p)][:2] == ["reverted", "kept"]
    assert stop == "futility"
    assert score_of(p.final) == 44
    for name in ("ask.md", "clinical.md", "planner-single.md"):
        assert (p.final / name).read_bytes() == (EVAL_V2 / "p" / name).read_bytes()


def test_a_reverted_edit_leaves_the_champion_byte_for_byte(tmp_path: Path) -> None:
    p = paths(tmp_path)
    stop = run_loop(p, "p", Scripted(edit(41)), Evaluation(), lambda folder: "")
    assert stop == "futility"
    assert [r["outcome"] for r in rounds(p)] == ["reverted", "no edit", "no edit", "no edit"]
    assert {f.name: f.read_bytes() for f in p.final.iterdir()} == {
        f.name: f.read_bytes() for f in (EVAL_V2 / "p").iterdir()
    }


class Behaving:
    """Writes a new, losing Planner edit every round and rewrites its own file when asked."""

    def __init__(self) -> None:
        self.script = Scripted([])
        self.round = 0

    def complete(self, request: LLMRequest) -> LLMResponse:
        first = request.messages[0].text
        if len(request.messages) == 1:
            own = "Rewrite your own instructions" in first
            if own:
                text = request.system + "\nPrefer small edits to the Planner."
                self.script.turns = [
                    [("write_file", {"name": "improver.md", "text": text})],
                    [("finish", {"summary": "own"})],
                ]
            else:
                self.round += 1
                self.script.turns = list(edit(41, f" Rule {self.round}."))
        return self.script.complete(request)


def test_the_improver_rewrites_its_instructions_after_rounds_3_and_6(tmp_path: Path) -> None:
    p = paths(tmp_path)
    assert run_loop(p, "p", Behaving(), Evaluation(), lambda folder: "") == "rounds"
    log = read_log(p)
    assert [r["round"] for r in log if r["event"] == "rewrite"] == [3, 6]
    assert all(r["outcome"] == "written" for r in log if r["event"] == "rewrite")
    assert [r["outcome"] for r in rounds(p)] == ["reverted"] * 8
    assert log[-1]["event"] == "end" and log[-1]["rounds"] == 8


def test_the_cap_ends_the_loop_and_still_writes_the_final_folder(tmp_path: Path) -> None:
    p = paths(tmp_path)
    model = Scripted([*edit(44), BudgetExceeded("openrouter would reach $65.01 > $65")])
    stop = run_loop(p, "p", model, Evaluation(), lambda folder: "")
    assert stop.startswith("budget") and score_of(p.final) == 44


def test_a_stopped_loop_resumes_where_it_stopped(tmp_path: Path) -> None:
    p = paths(tmp_path)
    first = Evaluation(stop_after=3)
    turns = [*edit(41, " a"), *edit(42, " b"), *edit(45, " c")]
    assert run_loop(p, "p", Scripted(list(turns)), first, lambda f: "").startswith(
        "stopped for now"
    )
    assert [r["round"] for r in rounds(p)] == [1]
    second = Evaluation()
    run_loop(p, "p", Scripted(turns[2:]), second, lambda f: "")
    numbers = [r["round"] for r in rounds(p)]
    assert numbers[:3] == [1, 2, 3] and len(numbers) == len(set(numbers))
    held = [(out, n) for split, out, n in first.calls + second.calls if split == "heldout"]
    assert len({out for out, _ in held}) == len({n for _, n in held})
