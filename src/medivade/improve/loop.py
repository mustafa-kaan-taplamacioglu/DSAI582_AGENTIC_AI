"""The self-improvement loop of one system on one model (spec IM-6 to IM-9; prereg-models.md).

Rounds 1 to 8: the Improver reads the digest of the champion's failed training cases and edits
one file of a fresh copy of the champion; the candidate runs the held-out tasks and is kept only
if it solves at least the champion's count + 4, otherwise it is dropped. After rounds 3 and 6
the Improver rewrites its own instructions from the log. The loop stops at the round ceiling,
at three rounds in a row with no valid edit (futility), at the cap, or at an error that stops a
batch, which it can resume from: candidate folders never change once written, the champion is
the last kept candidate (or eval-v2's files), and run folders are named by the prompt set's
hash, so no candidate's traces stand for another's (amendment A13). Every round is a line of
`log.jsonl`; the final champion is copied to `instructions-on/<system>`."""

import difflib
import json
import shutil
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from medivade.domain.base import Frozen
from medivade.improve.agent import Model, rewrite_message, round_message, run_round
from medivade.improve.files import OWN, SEED, Workspace, baseline_sizes, edit_key, editable
from medivade.instructions import EVAL_V2, P_FILES, S_FILES, folder_hash, read_folder
from medivade.llm.errors import BudgetExceeded

ROUNDS = 8
MARGIN = 4
RECURSION_AFTER = (3, 6)
FUTILITY = 3


class LoopStopped(Exception):
    """An error that stops a batch (the cap, a rejected request, an unreachable provider)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


type Evaluate = Callable[[Path, str, Path], dict[str, bool]]
"""(prompt folder, split, run folder) -> success per task; raises LoopStopped."""
type Digest = Callable[[Path], str]
"""(the champion's training run folder) -> the digest of its failed cases."""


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
    """One round as the Improver's log shows it."""
    return (
        f"Round {record['round']}: {record['outcome']}"
        f" ({record.get('file') or 'no file'}; held-out {record.get('candidate_heldout', '-')}"
        f" against {record.get('champion_heldout', '-')}). {record.get('summary', '')}\n"
        f"{record.get('diff', '')}"
    )


class State(Frozen):
    champion: Path
    champion_heldout: int
    own: Path
    reverted: frozenset[str]
    done: int
    idle: int
    """Rounds in a row that ended with no valid edit."""


def _state(paths: Paths, system: str, log: list[dict[str, object]]) -> State:
    champion, held = EVAL_V2 / system, 0
    own, reverted, done, idle = SEED, set(), 0, 0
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
        elif record["event"] == "rewrite" and record["outcome"] == "written":
            own = Path(str(record["own"]))
    return State(
        champion=champion,
        champion_heldout=held,
        own=own,
        reverted=frozenset(reverted),
        done=done,
        idle=idle,
    )


def _files(folder: Path, names: tuple[str, ...]) -> dict[str, str]:
    return {name: (folder / name).read_text(encoding="utf-8") for name in names}


def run_loop(paths: Paths, system: str, model: Model, evaluate: Evaluate, digest: Digest) -> str:
    """Run or resume the loop; the stop it ended with, or why it stopped for now."""
    log = read_log(paths)
    ended = [r for r in log if r["event"] == "end"]
    if ended:
        return str(ended[-1]["stop"])
    allowed, sizes = editable(system), baseline_sizes(system)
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
        state = _state(paths, system, log)
        for number in range(state.done + 1, ROUNDS + 1):
            if state.idle >= FUTILITY:
                return _end(paths, system, state, "futility")
            text = digest(run_folder(paths, state.champion, system, "train"))
            candidate = paths.root / "rounds" / f"r{number}"
            if candidate.exists():
                shutil.rmtree(candidate)
            shutil.copytree(state.champion, candidate)
            space = Workspace(candidate, allowed, sizes, state.reverted)
            lines = [_line(r) for r in log if r["event"] == "round"]
            own = state.own.read_text(encoding="utf-8")
            found = run_round(
                model, own, round_message(_files(candidate, allowed), text, lines), space
            )
            record: dict[str, object] = {
                "event": "round",
                "round": number,
                "summary": found.summary,
                "stop": found.stop,
                "calls": found.calls,
                "cost_usd": str(found.cost_usd),
                "refusals": found.refusals,
                "champion_heldout": state.champion_heldout,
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
                if kept:
                    evaluate(candidate, "train", run_folder(paths, candidate, system, "train"))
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
            if number in RECURSION_AFTER:
                _rewrite(paths, number, model, state.own, read_log(paths))
            log = read_log(paths)
            state = _state(paths, system, log)
        return _end(paths, system, state, "rounds")
    except BudgetExceeded as error:
        return _end(paths, system, _state(paths, system, read_log(paths)), f"budget: {error}")
    except LoopStopped as stopped:
        return f"stopped for now: {stopped.reason}"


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
            "cost_usd": str(found.cost_usd),
        },
    )


def _end(paths: Paths, system: str, state: State, stop: str) -> str:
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
    return stop
