"""The self-improvement loop of one system on one model (spec IM-6 to IM-9; prereg-models.md).

Rounds 1 to 8: the Improver reads the digest of the champion's failed training cases and edits
one file of a fresh copy of the champion; the candidate runs the held-out tasks and is kept only
if it solves at least the champion's count + 4, otherwise it is dropped. After rounds 3 and 6
the Improver rewrites its own instructions. The loop stops at the round ceiling, at three rounds
in a row with no valid edit (futility), at the cap, or for now at an error that stops a batch.

It resumes from its log. Candidate folders never change once written; the champion is the last
kept candidate (or eval-v2's files); run folders are named by the prompt set's hash, so no
candidate's traces stand for another's (amendment A13). A round's record is written as soon as
its held-out score decides it, before anything else can stop; the champion's training run is
made, resumably, at the start of the round that reads it; and a rewrite a stop interrupted runs
on resume. The digest gets the room left in the request after the Improver's instructions, its
files, the last rounds and a reserve for its replies, at most half the ceiling (amendment A7).
Every round and rewrite is a line of `log.jsonl`; the final champion is copied to
`instructions-on/<system>`."""

import difflib
import json
import shutil
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from medivade.domain.base import Frozen
from medivade.improve.agent import (
    LOG_ROUNDS,
    Model,
    Round,
    rewrite_message,
    round_message,
    run_round,
)
from medivade.improve.files import (
    MAX_GROWTH,
    OWN,
    SEED,
    Workspace,
    baseline_sizes,
    edit_key,
    editable,
)
from medivade.instructions import EVAL_V2, P_FILES, S_FILES, folder_hash, read_folder
from medivade.llm.errors import BudgetExceeded, InfraUnavailable, RequestRejected

ROUNDS = 8
MARGIN = 4
RECURSION_AFTER = (3, 6)
FUTILITY = 3
DIFF_CLIP = 1_200
"""Characters of an edit's diff the Improver's log shows (the whole diff is in log.jsonl)."""
OVERHEAD = 2_000
"""Characters for the message headings and the two tools' schemas."""


class LoopStopped(Exception):
    """An error that stops a batch: a rejected request, an unreachable provider, a refusal."""

    def __init__(self, reason: str, code: int) -> None:
        super().__init__(reason)
        self.reason = reason
        self.code = code


class Failures(Frozen):
    """The digest of the champion's failed training cases, and how many it holds and drops."""

    text: str
    failures: int
    shown: int
    dropped: int


class Outcome(Frozen):
    stop: str
    resumable: bool
    code: int
    """0 when the loop ended; else the exit that stopped it for now."""


type Evaluate = Callable[[Path, str, Path], dict[str, bool]]
"""(prompt folder, split, run folder) -> success per task; raises LoopStopped or BudgetExceeded."""
type Digest = Callable[[Path, int], Failures]
"""(the champion's training run folder, a character budget) -> its failed cases."""


class Paths(Frozen):
    root: Path
    """runs/models/<engine>/improve-<system>"""
    final: Path
    """runs/models/<engine>/instructions-on/<system>"""


def set_hash(folder: Path, system: str) -> str:
    return folder_hash(read_folder(folder, P_FILES if system == "p" else S_FILES))


def run_folder(paths: Paths, folder: Path, system: str, split: str) -> Path:
    return paths.root / "runs" / set_hash(folder, system)[:12] / f"{split}-{system}-r0"


def read_log(paths: Paths) -> list[dict[str, object]]:
    log = paths.root / "log.jsonl"
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text().splitlines() if line.strip()]


def _append(paths: Paths, record: dict[str, object]) -> None:
    paths.root.mkdir(parents=True, exist_ok=True)
    stamped = {"at": datetime.now(UTC).isoformat(), **record}
    with (paths.root / "log.jsonl").open("a") as out:
        out.write(json.dumps(stamped, ensure_ascii=False) + "\n")


def _diff(before: str, after: str, name: str) -> str:
    lines = difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True), name, name
    )
    return "".join(lines)


def _line(record: dict[str, object]) -> str:
    """One round as the Improver's log shows it, its diff clipped."""
    diff = str(record.get("diff", ""))
    if len(diff) > DIFF_CLIP:
        diff = diff[:DIFF_CLIP] + "\n[diff cut]\n"
    return (
        f"Round {record['round']}: {record['outcome']}"
        f" ({record.get('file') or 'no file'}; held-out {record.get('candidate_heldout', '-')}"
        f" against {record.get('champion_heldout', '-')}). {str(record.get('summary', ''))[:300]}\n"
        f"{diff}"
    )


def _spent(found: Round) -> dict[str, object]:
    return {
        "stop": found.stop,
        "calls": found.calls,
        "input_tokens": found.input_tokens,
        "output_tokens": found.output_tokens,
        "cost_usd": str(found.cost_usd),
        "refusals": found.refusals,
    }


class State(Frozen):
    champion: Path
    champion_heldout: int
    own: Path
    reverted: frozenset[str]
    done: int
    idle: int
    """Rounds in a row that ended with no valid edit."""
    pending_rewrite: int | None
    """A recursion round whose rewrite a stop interrupted."""


def _state(system: str, log: list[dict[str, object]]) -> State:
    champion, held = EVAL_V2 / system, 0
    own, reverted, done, idle = SEED, set(), 0, 0
    rewritten: set[int] = set()
    for record in log:
        if record["event"] == "start":
            held = int(str(record["heldout"]))
        elif record["event"] == "round":
            done = int(str(record["round"]))
            outcome = record["outcome"]
            if outcome == "kept":
                champion = Path(str(record["candidate"]))
                held = int(str(record["candidate_heldout"]))
            if outcome == "reverted":
                reverted.add(str(record["edit_key"]))
            idle = idle + 1 if outcome in ("no edit", "refused") else 0
        elif record["event"] == "rewrite":
            rewritten.add(int(str(record["round"])))
            if record["outcome"] == "written":
                own = Path(str(record["own"]))
    pending = done if done in RECURSION_AFTER and done not in rewritten else None
    return State(
        champion=champion,
        champion_heldout=held,
        own=own,
        reverted=frozenset(reverted),
        done=done,
        idle=idle,
        pending_rewrite=pending,
    )


def _files(folder: Path, names: tuple[str, ...]) -> dict[str, str]:
    return {name: (folder / name).read_text(encoding="utf-8") for name in names}


def digest_room(ceiling: int, fixed: list[str], largest_file: int) -> int:
    """Characters left for the digest (amendment A7): the request ceiling in the characters its
    estimate counts (three to a token), less the fixed parts of the first request and a reserve
    for two whole-file replies; at most half the ceiling."""
    total = 3 * ceiling
    reserve = 2 * MAX_GROWTH * largest_file + OVERHEAD
    left = total - sum(len(part) for part in fixed) - OVERHEAD - reserve
    return max(0, min(total // 2, left))


def run_loop(
    paths: Paths,
    system: str,
    model: Model,
    evaluate: Evaluate,
    digest: Digest,
    ceiling: int,
) -> Outcome:
    """Run or resume the loop: how it ended, or why it stopped for now."""
    log = read_log(paths)
    ended = [r for r in log if r["event"] == "end"]
    if ended:
        return Outcome(stop=str(ended[-1]["stop"]), resumable=False, code=0)
    allowed, sizes = editable(system), baseline_sizes(system)
    largest = max(sizes[name] for name in allowed)
    try:
        if not any(r["event"] == "start" for r in log):
            start = EVAL_V2 / system
            train = evaluate(start, "train", run_folder(paths, start, system, "train"))
            held = evaluate(start, "heldout", run_folder(paths, start, system, "heldout"))
            _append(
                paths,
                {
                    "event": "start",
                    "system": system,
                    "champion": set_hash(start, system),
                    "train": sum(train.values()),
                    "heldout": sum(held.values()),
                },
            )
            log = read_log(paths)
        state = _state(system, log)
        if state.pending_rewrite is not None:
            _rewrite(paths, state.pending_rewrite, model, state.own, log)
            log = read_log(paths)
            state = _state(system, log)
        for number in range(state.done + 1, ROUNDS + 1):
            if state.idle >= FUTILITY:
                return _end(paths, system, state, "futility")
            train_run = run_folder(paths, state.champion, system, "train")
            evaluate(state.champion, "train", train_run)
            lines = [_line(r) for r in log if r["event"] == "round"]
            own = state.own.read_text(encoding="utf-8")
            files = _files(state.champion, allowed)
            room = digest_room(ceiling, [own, *files.values(), *lines[-LOG_ROUNDS:]], largest)
            failures = digest(train_run, room)
            candidate = paths.root / "rounds" / f"r{number}"
            if candidate.exists():
                shutil.rmtree(candidate)
            shutil.copytree(state.champion, candidate)
            space = Workspace(candidate, allowed, sizes, state.reverted)
            message = round_message(files, failures.text, lines)
            found = run_round(model, own, message, space)
            record: dict[str, object] = {
                "event": "round",
                "round": number,
                "summary": found.summary,
                "champion_heldout": state.champion_heldout,
                "digest_failures": failures.failures,
                "digest_shown": failures.shown,
                "digest_dropped": failures.dropped,
                **_spent(found),
            }
            if found.written is None:
                record["outcome"] = "refused" if found.refusals else "no edit"
            else:
                name = found.written
                after = (candidate / name).read_text(encoding="utf-8")
                before = (state.champion / name).read_text(encoding="utf-8")
                held = evaluate(
                    candidate, "heldout", run_folder(paths, candidate, system, "heldout")
                )
                kept = sum(held.values()) >= state.champion_heldout + MARGIN
                record |= {
                    "outcome": "kept" if kept else "reverted",
                    "file": name,
                    "diff": _diff(before, after, name),
                    "edit_key": edit_key(name, after),
                    "candidate": str(candidate),
                    "candidate_set": set_hash(candidate, system),
                    "candidate_heldout": sum(held.values()),
                }
            _append(paths, record)
            log = read_log(paths)
            if number in RECURSION_AFTER:
                _rewrite(paths, number, model, state.own, log)
                log = read_log(paths)
            state = _state(system, log)
        return _end(paths, system, state, "rounds")
    except BudgetExceeded as error:
        stop = _end(paths, system, _state(system, read_log(paths)), f"budget: {error}")
        return stop
    except LoopStopped as stopped:
        return Outcome(stop=f"stopped for now: {stopped.reason}", resumable=True, code=stopped.code)
    except (InfraUnavailable, RequestRejected) as error:
        code = 5 if isinstance(error, InfraUnavailable) else 4
        return Outcome(
            stop=f"stopped for now: the Improver's call: {error}", resumable=True, code=code
        )


def _rewrite(
    paths: Paths, number: int, model: Model, own: Path, log: list[dict[str, object]]
) -> None:
    """The recursive step (spec IM-7): the Improver rewrites its own instructions."""
    folder = paths.root / "own" / f"r{number}"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    shutil.copy2(own, folder / "improver.md")
    text = own.read_text(encoding="utf-8")
    space = Workspace(folder, OWN, {"improver.md": len(SEED.read_bytes())})
    lines = [_line(r) for r in log if r["event"] == "round"]
    found = run_round(model, text, rewrite_message(text, lines), space)
    after = (folder / "improver.md").read_text(encoding="utf-8")
    _append(
        paths,
        {
            "event": "rewrite",
            "round": number,
            "outcome": "written" if found.written else "no edit",
            "own": str(folder / "improver.md"),
            "diff": _diff(text, after, "improver.md"),
            "summary": found.summary,
            **_spent(found),
        },
    )


def _end(paths: Paths, system: str, state: State, stop: str) -> Outcome:
    if paths.final.exists():
        shutil.rmtree(paths.final)
    shutil.copytree(state.champion, paths.final)
    _append(
        paths,
        {
            "event": "end",
            "stop": stop,
            "rounds": state.done,
            "champion": str(state.champion),
            "champion_set": set_hash(state.champion, system),
            "final": str(paths.final),
        },
    )
    return Outcome(stop=stop, resumable=False, code=0)
