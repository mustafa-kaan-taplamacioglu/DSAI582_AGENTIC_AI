"""IM-6 to IM-9: the loop keeps an edit only at the margin, rewrites its own instructions after
rounds 3 and 6, stops at its ceilings, logs what each round cost, and resumes from its log
without losing a keep or a rewrite and without mixing candidates."""

from pathlib import Path

from support.improve import Scripted, Turn, score_of

from medivade.improve.agent import Model
from medivade.improve.loop import (
    DIFF_CLIP,
    MARGIN,
    Failures,
    LoopStopped,
    Outcome,
    Paths,
    _line,
    digest_room,
    read_log,
    run_loop,
)
from medivade.instructions import EVAL_V2
from medivade.llm.errors import BudgetExceeded, InfraUnavailable, RequestRejected
from medivade.llm.types import LLMRequest, LLMResponse

PLANNER = (EVAL_V2 / "p" / "planner.md").read_text()
CEILING = 60_000


def edit(score: int, note: str = "") -> list[Turn]:
    text = f"{PLANNER}\nAsk before softening a stated budget.{note}\nSCORE={score}"
    write: Turn = [("write_file", {"name": "planner.md", "text": text})]
    return [write, [("finish", {"summary": f"to {score}"})]]


def no_failures(folder: Path, room: int) -> Failures:
    return Failures(text="## Case train-001", failures=3, shown=2, dropped=1)


class Evaluation:
    """A fake evaluation scoring a prompt folder by its SCORE= marker; it can stop at a call."""

    def __init__(self, stop_at: int | None = None) -> None:
        self.calls: list[tuple[str, Path, int]] = []
        self.stop_at = stop_at

    def __call__(self, folder: Path, split: str, out: Path) -> dict[str, bool]:
        if self.stop_at is not None and len(self.calls) + 1 == self.stop_at:
            self.stop_at = None
            raise LoopStopped("exit 5: the provider is unreachable", 5)
        n = score_of(folder)
        self.calls.append((split, out, n))
        return {f"t{i:02d}": i < n for i in range(50)}


def paths(tmp_path: Path) -> Paths:
    return Paths(root=tmp_path / "improve-p", final=tmp_path / "instructions-on" / "p")


def rounds(p: Paths) -> list[dict[str, object]]:
    return [r for r in read_log(p) if r["event"] == "round"]


def loop(p: Paths, model: Model, evaluation: Evaluation) -> Outcome:
    return run_loop(p, "p", model, evaluation, no_failures, CEILING)


def test_an_edit_is_kept_only_at_the_margin(tmp_path: Path) -> None:
    p = paths(tmp_path)
    found = loop(p, Scripted([*edit(40 + MARGIN - 1), *edit(40 + MARGIN)]), Evaluation())
    assert [r["outcome"] for r in rounds(p)][:2] == ["reverted", "kept"]
    assert found == Outcome(stop="futility", resumable=False, code=0)
    assert score_of(p.final) == 44
    for name in ("ask.md", "clinical.md", "planner-single.md"):
        assert (p.final / name).read_bytes() == (EVAL_V2 / "p" / name).read_bytes()


def test_a_reverted_edit_leaves_the_champion_byte_for_byte(tmp_path: Path) -> None:
    p = paths(tmp_path)
    assert loop(p, Scripted(edit(41)), Evaluation()).stop == "futility"
    assert [r["outcome"] for r in rounds(p)] == ["reverted", "no edit", "no edit", "no edit"]
    assert {f.name: f.read_bytes() for f in p.final.iterdir()} == {
        f.name: f.read_bytes() for f in (EVAL_V2 / "p").iterdir()
    }


def test_each_round_logs_what_it_cost_and_what_its_digest_held(tmp_path: Path) -> None:
    p = paths(tmp_path)
    loop(p, Scripted(edit(41)), Evaluation())
    first = rounds(p)[0]
    assert (first["calls"], first["input_tokens"], first["output_tokens"]) == (2, 20, 10)
    assert (first["digest_failures"], first["digest_shown"], first["digest_dropped"]) == (3, 2, 1)
    assert first["stop"] == "finished" and first["cost_usd"] == "0.002"


class Behaving:
    """Writes a new, losing Planner edit every round and rewrites its own file when asked; it
    can raise once, on a chosen rewrite, as an unreachable provider would."""

    def __init__(self, fail_rewrite: int | None = None) -> None:
        self.script = Scripted([])
        self.round = 0
        self.rewrites = 0
        self.fail_rewrite = fail_rewrite

    def complete(self, request: LLMRequest) -> LLMResponse:
        if len(request.messages) == 1:
            if "Rewrite your own instructions" in request.messages[0].text:
                self.rewrites += 1
                if self.rewrites == self.fail_rewrite:
                    self.fail_rewrite = None
                    raise InfraUnavailable("HTTP 503 after retries")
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
    assert loop(p, Behaving(), Evaluation()).stop == "rounds"
    log = read_log(p)
    assert [r["round"] for r in log if r["event"] == "rewrite"] == [3, 6]
    assert all(
        r["outcome"] == "written" and r["calls"] == 2 for r in log if r["event"] == "rewrite"
    )
    assert [r["outcome"] for r in rounds(p)] == ["reverted"] * 8


def test_a_rewrite_a_stop_interrupted_runs_on_resume(tmp_path: Path) -> None:
    p = paths(tmp_path)
    model = Behaving(fail_rewrite=1)
    first = loop(p, model, Evaluation())
    assert (first.resumable, first.code) == (True, 5)
    assert [r["round"] for r in rounds(p)] == [1, 2, 3]
    assert loop(p, model, Evaluation()).stop == "rounds"
    order = [(r["event"], r["round"]) for r in read_log(p) if r["event"] in ("round", "rewrite")]
    assert order.index(("rewrite", 3)) < order.index(("round", 4))


class StopsOnTheNewChampion(Evaluation):
    """Stops the first time the kept candidate (SCORE=45) runs the training tasks: before the fix
    that run came between the keep and its record, which a stop then lost."""

    def __call__(self, folder: Path, split: str, out: Path) -> dict[str, bool]:
        if split == "train" and score_of(folder) == 45 and not getattr(self, "stopped", False):
            self.stopped = True
            raise LoopStopped("exit 5: the provider is unreachable", 5)
        return super().__call__(folder, split, out)


def test_a_keep_survives_a_stop_right_after_it(tmp_path: Path) -> None:
    p = paths(tmp_path)
    turns = [*edit(45), *edit(41, " later")]
    first = loop(p, Scripted(list(turns)), StopsOnTheNewChampion())
    assert first.resumable and [r["outcome"] for r in rounds(p)] == ["kept"]
    loop(p, Scripted(turns[2:]), Evaluation())
    outcomes = [r["outcome"] for r in rounds(p)]
    assert outcomes[:2] == ["kept", "reverted"] and score_of(p.final) == 45


def test_an_unreachable_provider_during_a_round_stops_for_now(tmp_path: Path) -> None:
    p = paths(tmp_path)
    found = loop(p, Scripted([InfraUnavailable("HTTP 503 after retries")]), Evaluation())
    assert (found.resumable, found.code) == (True, 5) and rounds(p) == []
    assert not p.final.exists()


def test_the_cap_ends_the_loop_and_still_writes_the_final_folder(tmp_path: Path) -> None:
    p = paths(tmp_path)
    model = Scripted([*edit(44), BudgetExceeded("openrouter would reach $65.01 > $65")])
    found = loop(p, model, Evaluation())
    assert found.stop.startswith("budget") and not found.resumable and score_of(p.final) == 44


def test_a_stopped_loop_resumes_without_mixing_candidates(tmp_path: Path) -> None:
    p = paths(tmp_path)
    first = Evaluation(stop_at=6)
    turns = [*edit(41, " a"), *edit(42, " b"), *edit(45, " c")]
    assert loop(p, Scripted(list(turns)), first).resumable
    done = [r["round"] for r in rounds(p)]
    second = Evaluation()
    loop(p, Scripted(turns[2 * len(done) :]), second)
    numbers = [r["round"] for r in rounds(p)]
    assert numbers[:3] == [1, 2, 3] and len(numbers) == len(set(numbers))
    held = [(out, n) for split, out, n in first.calls + second.calls if split == "heldout"]
    assert len({out for out, _ in held}) == len({n for _, n in held})


def test_the_digest_gets_the_room_the_request_leaves() -> None:
    small = digest_room(12_384, ["x" * 1_000], 1_000)
    large = digest_room(12_384, ["x" * 20_000], 1_000)
    assert small == 3 * 12_384 // 2 and 0 < large < small
    assert digest_room(12_384, ["x" * 40_000], 2_000) == 0


def test_a_rejected_improver_call_stops_for_now_with_exit_4(tmp_path: Path) -> None:
    p = paths(tmp_path)
    found = loop(p, Scripted([RequestRejected("HTTP 400: bad parameter")]), Evaluation())
    assert (found.resumable, found.code) == (True, 4)


def test_the_log_the_improver_reads_clips_each_diff_and_summary() -> None:
    record: dict[str, object] = {
        "round": 1,
        "outcome": "reverted",
        "summary": "s" * 5_000,
        "diff": "d" * 50_000,
    }
    line = _line(record)
    assert len(line) < DIFF_CLIP + 600 and "[diff cut]" in line
