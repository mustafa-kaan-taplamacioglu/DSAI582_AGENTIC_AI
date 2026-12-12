"""The model study's queue launcher (updates.md, Next 2; prereg-models.md, "Models, accounts and
order"). It is not part of the frozen code: it only calls the tagged `medivade study` commands.

One queue per provider account, the four side by side, each in its own process group:

    uv run --env-file .env python tools/study_queue.py start local|anthropic|openai|openrouter

`start` spawns `caffeinate -dims <python> tools/study_queue.py run <queue>` in a new session (the
`setsid(2)` call that macOS ships no `setsid` command for), appends its output to
`runs/models/queues/<queue>.log` and writes its process group to `<queue>.pgid`. Stop a queue
with `kill -INT -<pgid>`, never `kill <pid>`: the study's commands then record every started run,
and the launcher waits for them, starts nothing new and exits 130.

Each model runs the prereg's sequence: the price check (OpenRouter), the spike, off dev and run0
(not Haiku), the two self-improvement loops (side by side; the local model's one after the
other, A12), a commit of `runs/models/<E>` (the on instructions are committed before any on
run), on dev and run0, off repeats and blind (not Haiku), on repeats and blind, then the reports,
`queue.json` and a commit. Exit 3 (the cap) ends the model with its reports; exit 5 (the provider
unreachable) reruns the step after 15 minutes, at most three times; any other non-zero exit stops
the queue for triage, and so does a copy the frozen runner records as failed (its stage still
exits 0) or a commit that fails. A restart skips models with `queue.json` (retrying their last
commit) or `skipped.json`, and a passed spike; the rest resumes (`medivade run --resume`, the
loops' logs). After an adapter fix the prereg restarts that model at its spike: delete its
`spike.json`, and set its runs aside, before starting the queue again.

Prereg deviation 2 (Kaan, 2026-12-09): when neither loop kept an edit, so that both on
instruction folders equal eval-v2's, the on stages are not run; the off stages still are, and
when the model ends `skipped.json` records why, which `study compare` reports as a skip.
"""

import argparse
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from collections.abc import Callable, Sequence
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from types import FrameType
from typing import IO, Literal, NamedTuple

from pydantic import BaseModel, ValidationError

from medivade.improve.loop import set_hash
from medivade.instructions import EVAL_V2, InstructionsError
from medivade.llm.engines import load_engines

ROOT = Path(__file__).resolve().parents[1]
MODELS = Path("runs") / "models"
QUEUE_DIR = MODELS / "queues"
HAIKU, LOCAL = "haiku-5-5", "qwen3-5-4b-local"
QUEUES: dict[str, tuple[str, ...]] = {
    "local": (LOCAL,),
    "anthropic": (HAIKU,),
    "openai": ("gpt-6-luna",),
    "openrouter": (
        "deepseek-v4-1-flash-1017",
        "mimo-v2-6-flash",
        "qwen3-8-flash",
        "glm-5-3-flash",
    ),
}
type Price = tuple[Decimal | None, Decimal | None, Decimal | None, Decimal | None]
PRICES: dict[str, Price] = {
    "deepseek-v4-1-flash-1017": (
        Decimal("0.000000098"),
        Decimal("0.000000294"),
        Decimal("0.00000000294"),
        None,
    ),
    "mimo-v2-6-flash": (
        Decimal("0.00000014"),
        Decimal("0.00000028"),
        Decimal("0.0000000028"),
        None,
    ),
    "qwen3-8-flash": (
        Decimal("0.000000113"),
        Decimal("0.000000382"),
        Decimal("0.000000014"),
        Decimal("0.000000177"),
    ),
    "glm-5-3-flash": (Decimal("0.00000015"), Decimal("0.0000005"), Decimal("0.00000003"), None),
}
"""USD per token (input, output, cache read, cache write; None where none is listed) of each
pinned OpenRouter endpoint, as OpenRouter lists them; prereg-models.md records them per million
tokens (A14 and the checks after it)."""
CAP, UNREACHABLE, INTERRUPTED = 3, 5, 130
RETRIES = 3
RETRY_WAIT = 900.0
STAGGER = 15.0
"""Seconds between jobs started side by side: the frozen account lock (guard.py) briefly takes
the other models' lock files exclusively, and two loops doing that at once can refuse each other."""
STOP = threading.Event()
"""Set by SIGINT: the running step finishes recording, and nothing new starts."""
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
NO_EDIT = (
    "no edit was kept by either self-improvement loop, so the on instructions are eval-v2's and "
    "the on condition is not run (prereg-models.md, deviation 2)"
)
type Ended = Literal["done", "cap", "skipped"]


class Job(NamedTuple):
    command: list[str]
    log: str | None = None
    """A file in runs/models/queues/ for this job's output; None: the queue's own log."""


@dataclass(frozen=True)
class Effects:
    """What a queue does outside its own logic; the tests pass fakes."""

    launch: Callable[[Sequence[Job]], list[int]]
    """Run the jobs side by side and return their exits in order."""
    commit: Callable[[str, Sequence[Path]], str]
    """Commit the paths: 'committed <hash>', 'nothing to commit' or 'failed: <why>'."""
    price: Callable[[str], str | None]
    """None when the live price is the recorded one, else why the queue must stop."""
    pause: Callable[[float], bool]
    """Wait; True when a stop signal ended the wait."""


class Stopped(NamedTuple):
    code: int
    reason: str


def log(queue: str, text: str) -> None:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"{now} [{queue}] {text}", flush=True)


def study(*args: str) -> list[str]:
    return [sys.executable, "-m", "medivade.cli", "study", *args]


def steps(engine: str) -> list[tuple[str, list[Job]]]:
    """A model's steps after its spike, in the prereg's order. The step named 'commit' commits
    the on instructions the loops left."""

    def stage(condition: str, name: str) -> tuple[str, list[Job]]:
        command = study("run", "--engine", engine, "--condition", condition, "--stage", name)
        return f"{condition} {name}", [Job(command)]

    def loop(system: str) -> Job:
        command = study("improve", "--engine", engine, "--system", system)
        return Job(command, f"{engine}-improve-{system}.log")

    loops = (
        [("loop p", [loop("p")]), ("loop s", [loop("s")])]
        if engine == LOCAL
        else [("loops p and s", [loop("p"), loop("s")])]
    )
    off = engine != HAIKU
    return [
        *([stage("off", "dev"), stage("off", "run0")] if off else []),
        *loops,
        ("commit", []),
        stage("on", "dev"),
        stage("on", "run0"),
        *([stage("off", "repeats"), stage("off", "blind")] if off else []),
        stage("on", "repeats"),
        stage("on", "blind"),
    ]


def attempt(queue: str, label: str, jobs: list[Job], effects: Effects) -> int:
    """Run one step. Jobs whose provider stayed unreachable rerun after a pause, at most RETRIES
    times. Returns 0, CAP, INTERRUPTED, UNREACHABLE or the first other exit."""
    pending = jobs
    for tries in range(RETRIES + 1):
        log(queue, f"START {label}")
        codes = effects.launch(pending)
        log(queue, f"END {label} exit {codes}")
        if STOP.is_set():
            return INTERRUPTED
        failed = [code for code in codes if code not in (0, CAP, UNREACHABLE)]
        if failed:
            return failed[0]
        if CAP in codes:
            return CAP
        pending = [job for job, code in zip(pending, codes, strict=True) if code == UNREACHABLE]
        if not pending:
            return 0
        if tries < RETRIES:
            log(queue, f"provider unreachable: {label} reruns in {RETRY_WAIT:.0f} s")
            if effects.pause(RETRY_WAIT):
                return INTERRUPTED
    return UNREACHABLE


def spike_passed(model: Path) -> bool:
    record = model / "spike.json"
    return record.is_file() and json.loads(record.read_text()).get("passed") is True


def steps_seen(model: Path) -> int:
    record = model / "steps.jsonl"
    return len(record.read_text().splitlines()) if record.is_file() else 0


def failed_copies(model: Path, seen: int) -> list[str]:
    """Copies recorded as failed after line `seen` of `steps.jsonl`. The frozen runner records a
    copy whose source is missing (exit 6) but lets its stage exit 0 (runner.py, `_one`)."""
    record = model / "steps.jsonl"
    if not record.is_file():
        return []
    lines = [json.loads(line) for line in record.read_text().splitlines()[seen:]]
    return [str(r["out"]) for r in lines if r.get("note") == "copied" and r.get("exit") != 0]


def edits_kept(model: Path) -> bool:
    """Whether either loop's on instructions differ from eval-v2's (prereg deviation 2). Both
    folders are read, so an unreadable one is never skipped."""
    differs = [
        set_hash(model / "instructions-on" / s, s) != set_hash(EVAL_V2 / s, s) for s in ("p", "s")
    ]
    return any(differs)


def no_edit_kept(model: Path) -> bool:
    folders = [model / "instructions-on" / s for s in ("p", "s")]
    return all(f.is_dir() for f in folders) and not edits_kept(model)


def run_model(queue: str, engine: str, model: Path, effects: Effects) -> Ended | Stopped:
    if (model / "skipped.json").exists():
        log(queue, f"{engine}: the dev skip rule was recorded before; every study command refuses")
        return "skipped"
    if engine in PRICES:
        why = effects.price(engine)
        if why is not None:
            return Stopped(1, f"price check: {why}")
        log(queue, f"{engine}: the live price is the recorded one")
    spike = [("spike", [Job(study("spike", "--engine", engine))])]
    if spike_passed(model):
        log(queue, f"{engine}: the spike passed before; not rerun")
        spike = []
    on_runs = True
    for label, jobs in [*spike, *steps(engine)]:
        if STOP.is_set():
            return Stopped(INTERRUPTED, "stop signal")
        if not on_runs and label.startswith("on "):
            continue
        if label == "commit":
            missing = [s for s in ("p", "s") if not (model / "instructions-on" / s).is_dir()]
            if missing:
                return Stopped(1, f"the loops left no instructions-on/{missing[0]}")
            subject = f"chore(runs): {engine}'s on instructions, committed before its on runs"
            result = effects.commit(subject + TRAILER, [model])
            log(queue, f"{engine}: on instructions {result}")
            if result.startswith("failed"):
                return Stopped(1, f"the commit of the on instructions {result}")
            try:
                on_runs = edits_kept(model)
            except InstructionsError as error:
                return Stopped(1, f"the on instructions cannot be read: {error}")
            if not on_runs:
                log(queue, f"{engine}: {NO_EDIT}")
            continue
        seen = steps_seen(model)
        code = attempt(queue, f"{engine} {label}", jobs, effects)
        if code == CAP:
            return "cap"
        if code != 0:
            return Stopped(code, f"{label} exit {code}")
        copies = failed_copies(model, seen)
        if copies:
            return Stopped(1, f"{label}: copies recorded as failed (a missing source): {copies}")
        if label == "off dev" and (model / "skipped.json").exists():
            return "skipped"
    return "done"


def reports(queue: str, engine: str, model: Path, effects: Effects) -> None:
    """Each condition's reports on what finished; a refusal or failure is logged, not fatal."""
    for condition in ("off", "on"):
        if not (model / condition).is_dir():
            continue
        for prefix in ("test", "dev"):
            if STOP.is_set():
                return
            label = f"{engine} report {condition} {prefix}"
            log(queue, f"START {label}")
            command = ["report", "--engine", engine, "--condition", condition, "--prefix", prefix]
            [code] = effects.launch([Job(study(*command))])
            state = {0: "written", 2: "refused: no task finished by every row"}.get(
                code, f"FAILED (exit {code})"
            )
            log(queue, f"END {label}: {state}")


ACCOUNT_ID = re.compile(r"'user_id': '[^']*'")
"""OpenRouter quotes the account's id in its error bodies; logs are committed without it."""


def redact(path: Path) -> None:
    """Remove the provider account id from a log before it is committed."""
    if path.is_file():
        text = path.read_text(errors="replace")
        if ACCOUNT_ID.search(text):
            path.write_text(ACCOUNT_ID.sub("'user_id': '[redacted]'", text))


def end_commit(queue: str, engine: str, ended: str, root: Path, effects: Effects) -> bool:
    """Commit a finished model's runs, reports, ledger and logs; False when the commit failed."""
    folder = root / QUEUE_DIR
    paths = [
        root / MODELS / engine,
        root / "runs" / "results" / "models" / engine,
        root / "runs" / "spend" / f"models-{engine}.jsonl",
        folder / f"{queue}.log",
        folder / f"{engine}-improve-p.log",
        folder / f"{engine}-improve-s.log",
    ]
    for path in paths[3:]:
        redact(path)
    subject = f"chore(runs): {engine}'s study runs and reports ({ended})"
    result = effects.commit(subject + TRAILER, paths)
    log(queue, f"{engine}: runs and reports {result}")
    return not result.startswith("failed")


def run_queue(queue: str, root: Path, effects: Effects) -> int:
    """0 when every model ended, 1 when a step stopped the queue for triage, 130 on a stop."""
    for engine in QUEUES[queue]:
        if STOP.is_set():
            log(queue, "stopped by SIGINT; nothing new starts")
            return INTERRUPTED
        model = root / MODELS / engine
        marker = model / "queue.json"
        if marker.exists():
            before = str(json.loads(marker.read_text())["ended"])
            log(queue, f"{engine}: ended before ({before}); its last commit is retried")
            if not end_commit(queue, engine, before, root, effects):
                log(queue, f"STOPPED: {engine}'s last commit failed; the queue waits for triage")
                return 1
            continue
        ended = run_model(queue, engine, model, effects)
        if isinstance(ended, Stopped):
            if STOP.is_set():
                log(queue, f"stopped by SIGINT in {engine}; nothing new starts")
                return INTERRUPTED
            log(queue, f"STOPPED: {engine} {ended.reason}; the queue waits for triage")
            return 1
        log(queue, f"{engine}: ended ({ended})")
        reports(queue, engine, model, effects)
        if STOP.is_set():
            log(queue, f"stopped by SIGINT in {engine}'s reports; nothing new starts")
            return INTERRUPTED
        if ended != "skipped" and no_edit_kept(model):
            record = json.dumps({"engine": engine, "reason": NO_EDIT})
            (model / "skipped.json").write_text(record + "\n")
            log(queue, f"{engine}: skipped.json records that its on condition is not run")
        model.mkdir(parents=True, exist_ok=True)
        at = datetime.now().astimezone().isoformat(timespec="seconds")
        marker.write_text(json.dumps({"engine": engine, "ended": ended, "at": at}) + "\n")
        if not end_commit(queue, engine, ended, root, effects):
            log(queue, f"STOPPED: {engine}'s last commit failed; the queue waits for triage")
            return 1
    log(queue, "queue done")
    return 0


class _Pricing(BaseModel):
    prompt: Decimal | None = None
    completion: Decimal | None = None
    input_cache_read: Decimal | None = None
    input_cache_write: Decimal | None = None


class _Endpoint(BaseModel):
    tag: str = ""
    pricing: _Pricing = _Pricing()


class _Endpoints(BaseModel):
    endpoints: list[_Endpoint]


class _Listing(BaseModel):
    data: _Endpoints


def match_price(engine: str, pin: str, body: bytes) -> str | None:
    """None when the pinned endpoint's listed price is the recorded one, else why not."""
    endpoints = _Listing.model_validate_json(body).data.endpoints
    exact = [e for e in endpoints if e.tag == pin]
    found = exact or [e for e in endpoints if e.tag.startswith(pin + "/")]
    if len(found) != 1:
        return f"{len(found)} endpoints match the pin {pin}"
    p = found[0].pricing
    live = (p.prompt, p.completion, p.input_cache_read, p.input_cache_write)
    if live != PRICES[engine]:
        return f"price changed at {found[0].tag}: recorded {PRICES[engine]}, live {live}"
    return None


def openrouter_price(engine: str, root: Path) -> str | None:
    config = load_engines(root / "engines.toml")[engine]
    url = f"https://openrouter.ai/api/v1/models/{config.model_id}/endpoints"
    request = urllib.request.Request(url, headers={"User-Agent": "medivade-study-queue"})
    error = ""
    for tries in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body: bytes = response.read()
            return match_price(engine, config.openrouter_provider_order[0], body)
        except (OSError, ValidationError) as caught:
            error = f"{type(caught).__name__}: {caught}"
        if tries < 2 and STOP.wait(60):
            break
    return f"could not read {url} ({error})"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
    )


def git_commit(message: str, paths: Sequence[Path], root: Path) -> str:
    """Commit only `paths` (`git commit -- <paths>`), one queue at a time; a busy index is
    retried five times, two seconds apart."""
    names = [str(p.relative_to(root)) for p in paths if p.exists()]
    if not names:
        return "nothing to commit"
    folder = root / QUEUE_DIR
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "git.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        why = ""
        for tries in range(5):
            if tries:
                time.sleep(2)
            added = _git(root, "add", "--", *names)
            if added.returncode != 0:
                why = added.stderr.strip()
                continue
            staged = _git(root, "diff", "--cached", "--quiet", "--", *names)
            if staged.returncode == 0:
                return "nothing to commit"
            if staged.returncode != 1:
                why = staged.stderr.strip()
                continue
            done = _git(root, "commit", "-q", "-m", message, "--", *names)
            if done.returncode == 0:
                return "committed " + _git(root, "rev-parse", "--short", "HEAD").stdout.strip()
            why = done.stderr.strip()
        return f"failed: {why}"


def launch(jobs: Sequence[Job], root: Path) -> list[int]:
    """Start the jobs in this process group and wait for all of them; SIGINT only sets STOP, so
    the waits go on while the children record their runs."""
    with ExitStack() as files:
        children: list[subprocess.Popen[bytes]] = []
        for index, job in enumerate(jobs):
            if index and STOP.wait(STAGGER):
                break
            out: IO[bytes] | None = None
            if job.log is not None:
                out = files.enter_context((root / QUEUE_DIR / job.log).open("ab"))
            children.append(
                subprocess.Popen(
                    job.command,
                    cwd=root,
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=subprocess.STDOUT if out is not None else None,
                )
            )
        codes = [child.wait() for child in children]
    return codes + [INTERRUPTED] * (len(jobs) - len(children))


def _on_stop(signum: int, frame: FrameType | None) -> None:
    STOP.set()


def run(queue: str, root: Path) -> int:
    signal.signal(signal.SIGINT, _on_stop)
    effects = Effects(
        launch=lambda jobs: launch(jobs, root),
        commit=lambda message, paths: git_commit(message, paths, root),
        price=lambda engine: openrouter_price(engine, root),
        pause=STOP.wait,
    )
    log(queue, f"queue starts in process group {os.getpgrp()}")
    return run_queue(queue, root, effects)


def start(queue: str, root: Path) -> int:
    folder = root / QUEUE_DIR
    folder.mkdir(parents=True, exist_ok=True)
    pgid_file = folder / f"{queue}.pgid"
    if pgid_file.exists():
        pgid = int(pgid_file.read_text())
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            pass
        else:
            print(f"refused: queue {queue} still runs as process group {pgid}", file=sys.stderr)
            return 2
    log_file = folder / f"{queue}.log"
    with log_file.open("ab") as out:
        child = subprocess.Popen(
            ["caffeinate", "-dims", sys.executable, str(Path(__file__).resolve()), "run", queue],
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    pgid_file.write_text(f"{child.pid}\n")
    print(f"{queue}: process group {child.pid}, log {log_file}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The model study's queues (updates.md, Next 2).")
    parser.add_argument("action", choices=["start", "run"])
    parser.add_argument("queue", choices=list(QUEUES))
    args = parser.parse_args(argv)
    queue: str = args.queue
    return start(queue, ROOT) if args.action == "start" else run(queue, ROOT)


if __name__ == "__main__":
    sys.exit(main())
