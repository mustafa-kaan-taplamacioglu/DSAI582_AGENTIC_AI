"""The study's queue launcher, `tools/study_queue.py` (updates.md, Next 2): each model's steps in
the prereg's order ("Models, accounts and order"), and what each exit does to the queue."""

import importlib.util
import json
import shutil
import subprocess
import sys
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Protocol

import pytest

from medivade.cli import build_parser
from medivade.instructions import EVAL_V2

ROOT = Path(__file__).resolve().parents[2]
if sys.platform == "win32":
    pytest.skip(
        "the queue launcher uses fcntl and POSIX process groups; the study ran on macOS",
        allow_module_level=True,
    )


def _load() -> ModuleType:
    """The launcher lives outside the package (the frozen pyproject has no path for it)."""
    spec = importlib.util.spec_from_file_location("study_queue", ROOT / "tools" / "study_queue.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["study_queue"] = module
    spec.loader.exec_module(module)
    return module


sq = _load()
OPENROUTER = ("deepseek-v4-1-flash-1017", "mimo-v2-6-flash", "qwen3-8-flash", "glm-5-3-flash")


class Job(Protocol):
    command: list[str]


def key(command: Sequence[str]) -> str:
    """`run E off dev` for `python -m medivade.cli study run --engine E --condition off ...`."""
    assert list(command[1:4]) == ["-m", "medivade.cli", "study"]
    return " ".join([command[4], *(a for a in command[5:] if not a.startswith("--"))])


class Fake:
    """Scripted exits per step; records the steps, launch groups, commits, prices and pauses."""

    def __init__(
        self,
        root: Path,
        exits: dict[str, list[int]] | None = None,
        *,
        price: str | None = None,
        commits: tuple[str, ...] = (),
        skip: tuple[str, ...] = (),
        interrupt: str = "",
        copy_fails: str = "",
        keep: tuple[str, ...] | None = None,
    ) -> None:
        self.root, self.exits, self.price_answer = root, exits or {}, price
        self.commit_answers, self.skip, self.interrupt = list(commits), skip, interrupt
        self.copy_fails, self.keep = copy_fails, keep
        self.ran: list[str] = []
        self.groups: list[list[str]] = []
        self.commands: list[list[str]] = []
        self.messages: list[str] = []
        self.committed: list[list[Path]] = []
        self.priced: list[str] = []
        self.paused: list[float] = []

    def model(self, engine: str) -> Path:
        return self.root / "runs" / "models" / engine

    def launch(self, jobs: Sequence[Job]) -> list[int]:
        codes: list[int] = []
        group: list[str] = []
        for job in jobs:
            command = job.command
            k = key(command)
            group.append(k)
            self.ran.append(k)
            self.commands.append(command)
            queued = self.exits.get(k, [])
            code = queued.pop(0) if queued else 0
            words = k.split()
            if code == 0 and words[0] == "run":
                (self.model(words[1]) / words[2]).mkdir(parents=True, exist_ok=True)
                if words[2:] == ["off", "dev"] and words[1] in self.skip:
                    (self.model(words[1]) / "skipped.json").write_text("{}\n")
            if code == 0 and words[0] == "improve":
                self.loop_ends(words[1], words[2])
            if k == self.copy_fails:
                with (self.model(words[1]) / "steps.jsonl").open("a") as steps:
                    steps.write(json.dumps({"note": "copied", "exit": 0, "out": "a"}) + "\n")
                    steps.write(json.dumps({"note": "copied", "exit": 6, "out": "b"}) + "\n")
            if k == self.interrupt:
                sq.STOP.set()
            codes.append(code)
        self.groups.append(group)
        return codes

    def loop_ends(self, engine: str, system: str) -> None:
        """The loop's champion becomes the on instructions: eval-v2's files, edited when this
        loop kept an edit (every loop does unless `keep` names the ones that do)."""
        final = self.model(engine) / "instructions-on" / system
        shutil.copytree(EVAL_V2 / system, final)
        if self.keep is None or f"{engine} {system}" in self.keep:
            edited = sorted(final.iterdir())[0]
            edited.write_text(edited.read_text() + "\nA kept edit.\n")

    def commit(self, message: str, paths: Sequence[Path]) -> str:
        self.ran.append("commit")
        self.messages.append(message)
        self.committed.append(list(paths))
        return self.commit_answers.pop(0) if self.commit_answers else "committed abc1234"

    def price(self, engine: str) -> str | None:
        self.priced.append(engine)
        return self.price_answer

    def pause(self, seconds: float) -> bool:
        self.paused.append(seconds)
        stopped: bool = sq.STOP.is_set()
        return stopped

    def effects(self) -> object:
        return sq.Effects(
            launch=self.launch, commit=self.commit, price=self.price, pause=self.pause
        )


@pytest.fixture(autouse=True)
def _clear_stop() -> None:
    sq.STOP.clear()


def ended(fake: Fake, engine: str) -> str | None:
    marker = fake.model(engine) / "queue.json"
    return str(json.loads(marker.read_text())["ended"]) if marker.exists() else None


def sequence(engine: str, *, off: bool = True) -> list[str]:
    e = engine
    first = [f"run {e} off dev", f"run {e} off run0"] if off else []
    later = [f"run {e} off repeats", f"run {e} off blind"] if off else []
    reports = [f"report {e} off test", f"report {e} off dev"] if off else []
    return [
        f"spike {e}",
        *first,
        f"improve {e} p",
        f"improve {e} s",
        "commit",
        f"run {e} on dev",
        f"run {e} on run0",
        *later,
        f"run {e} on repeats",
        f"run {e} on blind",
        *reports,
        f"report {e} on test",
        f"report {e} on dev",
        "commit",
    ]


def test_a_remote_model_runs_the_prereg_sequence_and_commits_before_its_on_runs(
    tmp_path: Path,
) -> None:
    fake = Fake(tmp_path)
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.ran == [step for engine in OPENROUTER for step in sequence(engine)]
    assert fake.priced == list(OPENROUTER)
    assert [ended(fake, e) for e in OPENROUTER] == ["done"] * 4
    assert ["improve mimo-v2-6-flash p", "improve mimo-v2-6-flash s"] in fake.groups
    assert "on instructions" in fake.messages[0] and "Co-Authored-By" in fake.messages[0]


def test_every_command_is_one_the_cli_accepts(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    sq.run_queue("openrouter", tmp_path, fake.effects())
    for command in fake.commands:
        build_parser().parse_args(command[3:])


def test_haiku_runs_only_the_on_condition_and_checks_no_openrouter_price(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    assert sq.run_queue("anthropic", tmp_path, fake.effects()) == 0
    assert fake.ran == sequence("haiku-5-5", off=False)
    assert fake.priced == []


def test_the_local_models_loops_run_one_after_the_other(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    assert sq.run_queue("local", tmp_path, fake.effects()) == 0
    local = "qwen3-5-4b-local"
    assert fake.ran == sequence(local)
    assert [f"improve {local} p"] in fake.groups and [f"improve {local} s"] in fake.groups


def test_the_cap_ends_the_model_with_its_reports_and_the_next_model_starts(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, {f"run {deepseek} off run0": [3]})
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.ran[: fake.ran.index(f"spike {OPENROUTER[1]}")] == [
        f"spike {deepseek}",
        f"run {deepseek} off dev",
        f"run {deepseek} off run0",
        f"report {deepseek} off test",
        f"report {deepseek} off dev",
        "commit",
    ]
    assert ended(fake, deepseek) == "cap" and ended(fake, OPENROUTER[1]) == "done"


@pytest.mark.parametrize("code", [1, 2, 4, 6, -2])
def test_a_failed_refused_or_rejected_step_stops_the_queue(tmp_path: Path, code: int) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, {f"run {deepseek} on dev": [code]})
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 1
    assert fake.ran[-1] == f"run {deepseek} on dev"
    assert ended(fake, deepseek) is None and fake.priced == [deepseek]


def test_an_unreachable_provider_is_retried_after_a_pause(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, {f"run {deepseek} off dev": [5, 0]})
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.ran.count(f"run {deepseek} off dev") == 2
    assert fake.paused == [sq.RETRY_WAIT] and sq.RETRY_WAIT == 900


def test_an_unreachable_provider_stops_the_queue_after_three_reruns(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, {f"run {deepseek} off dev": [5, 5, 5, 5]})
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 1
    assert fake.ran.count(f"run {deepseek} off dev") == 4
    assert fake.paused == [900, 900, 900] and fake.ran[-1] == f"run {deepseek} off dev"


def test_only_the_unreachable_loop_is_rerun(tmp_path: Path) -> None:
    mimo = OPENROUTER[1]
    fake = Fake(tmp_path, {f"improve {mimo} s": [5, 0]})
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.groups.count([f"improve {mimo} p", f"improve {mimo} s"]) == 1
    assert [f"improve {mimo} s"] in fake.groups and ended(fake, mimo) == "done"


def test_the_dev_skip_rule_ends_the_model_and_the_next_model_starts(tmp_path: Path) -> None:
    qwen = OPENROUTER[2]
    fake = Fake(tmp_path, skip=(qwen,))
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    start = fake.ran.index(f"spike {qwen}")
    assert fake.ran[start : fake.ran.index(f"spike {OPENROUTER[3]}")] == [
        f"spike {qwen}",
        f"run {qwen} off dev",
        f"report {qwen} off test",
        f"report {qwen} off dev",
        "commit",
    ]
    assert ended(fake, qwen) == "skipped"


def test_a_restart_skips_finished_models_and_a_passed_spike(tmp_path: Path) -> None:
    deepseek, mimo = OPENROUTER[:2]
    fake = Fake(tmp_path)
    fake.model(deepseek).mkdir(parents=True)
    (fake.model(deepseek) / "queue.json").write_text('{"ended": "done"}\n')
    fake.model(mimo).mkdir(parents=True)
    (fake.model(mimo) / "spike.json").write_text('{"passed": true}\n')
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.ran[:2] == ["commit", f"run {mimo} off dev"] and fake.priced[0] == mimo
    assert "deepseek-v4-1-flash-1017's study runs and reports (done)" in fake.messages[0]
    assert not any(deepseek in step for step in fake.ran)


def test_a_failed_spike_is_run_again_on_restart(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path)
    fake.model(deepseek).mkdir(parents=True)
    (fake.model(deepseek) / "spike.json").write_text('{"passed": false}\n')
    sq.run_queue("openrouter", tmp_path, fake.effects())
    assert fake.ran[0] == f"spike {deepseek}"


def test_a_changed_or_unread_price_stops_the_queue_before_any_paid_call(tmp_path: Path) -> None:
    fake = Fake(tmp_path, price="price changed")
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 1
    assert fake.ran == [] and fake.priced == [OPENROUTER[0]]


def test_the_on_runs_wait_for_the_instructions_commit(tmp_path: Path) -> None:
    fake = Fake(tmp_path, commits=("failed: index.lock",))
    assert sq.run_queue("local", tmp_path, fake.effects()) == 1
    assert fake.ran[-1] == "commit" and not any(" on " in step for step in fake.ran)


def test_loops_that_leave_no_on_instructions_stop_the_queue(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    local = fake.model("qwen3-5-4b-local")

    def launch(jobs: Sequence[Job]) -> list[int]:
        codes = fake.launch(jobs)
        if (local / "instructions-on" / "s").exists():
            shutil.rmtree(local / "instructions-on" / "s")
        return codes

    effects = sq.Effects(launch=launch, commit=fake.commit, price=fake.price, pause=fake.pause)
    assert sq.run_queue("local", tmp_path, effects) == 1
    assert "commit" not in fake.ran and fake.ran[-1] == "improve qwen3-5-4b-local s"


def test_nothing_to_commit_is_not_a_failure(tmp_path: Path) -> None:
    fake = Fake(tmp_path, commits=("nothing to commit", "nothing to commit"))
    assert sq.run_queue("anthropic", tmp_path, fake.effects()) == 0
    assert ended(fake, "haiku-5-5") == "done"


def test_a_failed_last_commit_stops_the_queue_and_a_restart_retries_it(tmp_path: Path) -> None:
    fake = Fake(tmp_path, commits=("committed abc1234", "failed: index.lock"))
    assert sq.run_queue("anthropic", tmp_path, fake.effects()) == 1
    assert ended(fake, "haiku-5-5") == "done"
    again = Fake(tmp_path)
    assert sq.run_queue("anthropic", tmp_path, again.effects()) == 0
    assert again.ran == ["commit"] and "(done)" in again.messages[0]


def test_the_last_commit_holds_the_runs_reports_ledger_and_logs(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    sq.run_queue("anthropic", tmp_path, fake.effects())
    names = {str(p.relative_to(tmp_path)) for p in fake.committed[-1]}
    assert names == {
        "runs/models/haiku-5-5",
        "runs/results/models/haiku-5-5",
        "runs/spend/models-haiku-5-5.jsonl",
        "runs/models/queues/anthropic.log",
        "runs/models/queues/haiku-5-5-improve-p.log",
        "runs/models/queues/haiku-5-5-improve-s.log",
    }
    assert [str(p.relative_to(tmp_path)) for p in fake.committed[0]] == ["runs/models/haiku-5-5"]


def test_the_logs_are_committed_without_the_provider_account_id(tmp_path: Path) -> None:
    folder = tmp_path / "runs" / "models" / "queues"
    folder.mkdir(parents=True)
    line = "stopped (RequestRejected): x: HTTP 400 {'code': 400, 'user_id': 'user_ABC123'}\n"
    (folder / "anthropic.log").write_text(line)
    (folder / "haiku-5-5-improve-p.log").write_text(line)
    fake = Fake(tmp_path)
    assert sq.run_queue("anthropic", tmp_path, fake.effects()) == 0
    for name in ("anthropic.log", "haiku-5-5-improve-p.log"):
        text = (folder / name).read_text()
        assert "user_ABC123" not in text and "'user_id': '[redacted]'" in text


def test_a_copy_recorded_as_failed_stops_the_queue(tmp_path: Path) -> None:
    mimo = OPENROUTER[1]
    fake = Fake(tmp_path, copy_fails=f"run {mimo} on run0")
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 1
    assert fake.ran[-1] == f"run {mimo} on run0" and ended(fake, mimo) is None


def test_a_copy_failure_recorded_before_the_step_is_not_counted(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path)
    fake.model(deepseek).mkdir(parents=True)
    line = json.dumps({"note": "copied", "exit": 6, "out": "old"}) + "\n"
    (fake.model(deepseek) / "steps.jsonl").write_text(line)
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0


def test_a_restart_after_a_recorded_skip_ends_the_model_as_skipped(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path)
    (fake.model(deepseek) / "off").mkdir(parents=True)
    (fake.model(deepseek) / "skipped.json").write_text("{}\n")
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.ran[: fake.ran.index(f"spike {OPENROUTER[1]}")] == [
        f"report {deepseek} off test",
        f"report {deepseek} off dev",
        "commit",
    ]
    assert ended(fake, deepseek) == "skipped" and deepseek not in fake.priced


def test_no_kept_edit_skips_the_on_stages_and_records_why(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, keep=())
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert fake.ran[: fake.ran.index(f"spike {OPENROUTER[1]}")] == [
        f"spike {deepseek}",
        f"run {deepseek} off dev",
        f"run {deepseek} off run0",
        f"improve {deepseek} p",
        f"improve {deepseek} s",
        "commit",
        f"run {deepseek} off repeats",
        f"run {deepseek} off blind",
        f"report {deepseek} off test",
        f"report {deepseek} off dev",
        "commit",
    ]
    record = json.loads((fake.model(deepseek) / "skipped.json").read_text())
    assert "deviation 2" in record["reason"] and ended(fake, deepseek) == "done"


def test_haiku_with_no_kept_edit_ends_after_its_loops(tmp_path: Path) -> None:
    fake = Fake(tmp_path, keep=())
    assert sq.run_queue("anthropic", tmp_path, fake.effects()) == 0
    loops = ["improve haiku-5-5 p", "improve haiku-5-5 s"]
    assert fake.ran == ["spike haiku-5-5", *loops, "commit", "commit"]
    assert (fake.model("haiku-5-5") / "skipped.json").is_file()


def test_one_kept_edit_runs_the_whole_on_condition(tmp_path: Path) -> None:
    fake = Fake(tmp_path, keep=("haiku-5-5 s",))
    assert sq.run_queue("anthropic", tmp_path, fake.effects()) == 0
    assert fake.ran == sequence("haiku-5-5", off=False)
    assert not (fake.model("haiku-5-5") / "skipped.json").exists()


def test_unreadable_on_instructions_stop_the_queue(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    local = fake.model("qwen3-5-4b-local")

    def launch(jobs: Sequence[Job]) -> list[int]:
        codes = fake.launch(jobs)
        extra = local / "instructions-on" / "s" / "stray.md"
        if extra.parent.is_dir():
            extra.write_text("not a prompt file\n")
        return codes

    effects = sq.Effects(launch=launch, commit=fake.commit, price=fake.price, pause=fake.pause)
    assert sq.run_queue("local", tmp_path, effects) == 1
    assert fake.ran[-1] == "commit" and not any(" on " in step for step in fake.ran)


def test_a_stop_signal_starts_nothing_new(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, interrupt=f"run {deepseek} off dev")
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 130
    assert fake.ran[-1] == f"run {deepseek} off dev" and ended(fake, deepseek) is None


def test_a_stop_signal_ends_the_wait_for_an_unreachable_provider(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, {f"run {deepseek} off dev": [5, 0]})

    def pause(seconds: float) -> bool:
        fake.paused.append(seconds)
        sq.STOP.set()
        return True

    effects = sq.Effects(launch=fake.launch, commit=fake.commit, price=fake.price, pause=pause)
    assert sq.run_queue("openrouter", tmp_path, effects) == 130
    assert fake.ran == [f"spike {deepseek}", f"run {deepseek} off dev"] and fake.paused == [900]


def test_a_stop_before_a_queue_starts_runs_nothing(tmp_path: Path) -> None:
    fake = Fake(tmp_path)
    sq.STOP.set()
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 130
    assert fake.ran == []


def test_a_refused_or_failed_report_does_not_stop_the_queue(tmp_path: Path) -> None:
    deepseek = OPENROUTER[0]
    fake = Fake(tmp_path, {f"report {deepseek} off test": [2], f"report {deepseek} on dev": [1]})
    assert sq.run_queue("openrouter", tmp_path, fake.effects()) == 0
    assert ended(fake, deepseek) == "done" and ended(fake, OPENROUTER[3]) == "done"


ENDPOINTS = {
    "data": {
        "endpoints": [
            {
                "tag": "deepinfra/fp8/flex",
                "pricing": {
                    "prompt": "0.0000000784",
                    "completion": "0.0000002352",
                    "input_cache_read": "0.000000002352",
                },
            },
            {
                "tag": "deepinfra/fp8",
                "pricing": {
                    "prompt": "0.000000098",
                    "completion": "0.000000294",
                    "input_cache_read": "0.00000000294",
                },
            },
            {
                "tag": "xiaomi/fp8",
                "pricing": {
                    "prompt": "0.00000014",
                    "completion": "0.00000028",
                    "input_cache_read": "0.0000000028",
                },
            },
            {"tag": "some-host/fp4", "pricing": {"prompt": "0.0000001"}},
            {
                "tag": "alibaba",
                "pricing": {
                    "prompt": "0.000000113",
                    "completion": "0.000000382",
                    "input_cache_read": "0.000000014",
                    "input_cache_write": "0.0000002",
                },
            },
        ]
    }
}


def test_the_price_check_reads_the_pinned_endpoint() -> None:
    body = json.dumps(ENDPOINTS).encode()
    assert sq.match_price("deepseek-v4-1-flash-1017", "deepinfra/fp8", body) is None
    assert sq.match_price("mimo-v2-6-flash", "xiaomi", body) is None
    changed = sq.match_price("mimo-v2-6-flash", "deepinfra/fp8", body)
    assert changed is not None and changed.startswith("price changed")
    missing = sq.match_price("glm-5-3-flash", "z-ai", body)
    assert missing is not None and "z-ai" in missing
    cache_write = sq.match_price("qwen3-8-flash", "alibaba", body)
    assert cache_write is not None and cache_write.startswith("price changed")
    recorded = body.replace(
        b'"input_cache_write": "0.0000002"', b'"input_cache_write": "0.000000177"'
    )
    assert sq.match_price("qwen3-8-flash", "alibaba", recorded) is None


def test_the_recorded_prices_are_the_ones_checked_on_2026_12_08() -> None:
    """Per million tokens, as prereg-models.md records them (A14 and the checks after it)."""
    per_million = {
        e: tuple(None if p is None else p * 1_000_000 for p in prices)
        for e, prices in sq.PRICES.items()
    }
    assert per_million == {
        "deepseek-v4-1-flash-1017": (
            Decimal("0.098"),
            Decimal("0.294"),
            Decimal("0.00294"),
            None,
        ),
        "mimo-v2-6-flash": (Decimal("0.14"), Decimal("0.28"), Decimal("0.0028"), None),
        "qwen3-8-flash": (Decimal("0.113"), Decimal("0.382"), Decimal("0.014"), Decimal("0.177")),
        "glm-5-3-flash": (Decimal("0.15"), Decimal("0.50"), Decimal("0.03"), None),
    }


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_git_commit_commits_only_its_paths_and_says_when_nothing_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "test")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / ".gitignore").write_text("runs/**/traces/\n")
    model = tmp_path / "runs" / "models" / "m"
    (model / "traces").mkdir(parents=True)
    (model / "traces" / "t-r0.jsonl").write_text("{}\n")
    (model / "steps.jsonl").write_text("{}\n")
    (tmp_path / "other.txt").write_text("staged elsewhere\n")
    _git(tmp_path, "add", "other.txt")
    result = sq.git_commit("chore(runs): m", [model, tmp_path / "runs" / "absent"], tmp_path)
    assert result.startswith("committed ")
    assert _git(tmp_path, "show", "--name-only", "--format=", "HEAD").split() == [
        "runs/models/m/steps.jsonl"
    ]
    assert _git(tmp_path, "diff", "--cached", "--name-only").split() == ["other.txt"]
    assert sq.git_commit("chore(runs): m", [model], tmp_path) == "nothing to commit"
    (tmp_path / ".git" / "index.lock").write_text("")
    (model / "steps.jsonl").write_text("{}\n{}\n")
    monkeypatch.setattr(sq.time, "sleep", lambda seconds: None)
    assert sq.git_commit("chore(runs): m", [model], tmp_path).startswith("failed: ")


def test_jobs_side_by_side_start_a_stagger_apart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert sq.STAGGER == 15
    monkeypatch.setattr(sq, "STAGGER", 1.0)
    (tmp_path / "runs" / "models" / "queues").mkdir(parents=True)
    stamp = [sys.executable, "-c", "import time; print(time.time())"]
    jobs = [sq.Job(stamp, "a.log"), sq.Job(stamp, "b.log")]
    assert sq.launch(jobs, tmp_path) == [0, 0]
    folder = tmp_path / "runs" / "models" / "queues"
    a, b = (float((folder / n).read_text()) for n in ("a.log", "b.log"))
    assert b - a >= 0.8, "the two start-ups may differ by milliseconds, not by the stagger"
    sq.STOP.set()
    assert sq.launch(jobs, tmp_path) == [0, 130]
