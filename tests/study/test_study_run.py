"""RN-3, RN-5, RN-6 and A5: the study's protocol, gate and runner."""

import json
import subprocess
import sys
import threading
import time
from contextlib import AbstractContextManager
from pathlib import Path

import pytest

from medivade.cli import ROWS
from medivade.study import guard, protocol, skip
from medivade.study.protocol import Job, StudyError, blind_originals, command, jobs
from medivade.study.runner import StageRunner, copy_traces

POSIX_ONLY = pytest.mark.skipif(
    sys.platform == "win32",
    reason="the study's account locks use fcntl, which Windows lacks; the study ran on macOS",
)
"""The lock tests run where the study can (plan/onboarding-platforms.md, D-1)."""

DATA = Path(__file__).resolve().parents[2] / "data"
ORIGINALS = blind_originals(DATA)


def test_each_stage_holds_the_prereg_runs_in_eval_v2s_order() -> None:
    dev = jobs("gpt-6-luna", "off", "dev", ORIGINALS)
    assert [(j.row, j.split, j.run) for j in dev] == [(r, "dev", 0) for r in ROWS]
    assert dev[0].out == Path("runs/models/gpt-6-luna/off/dev-p-r0")
    run0 = jobs("gpt-6-luna", "off", "run0", ORIGINALS)
    assert [(j.row, j.split, j.run) for j in run0] == [(r, "test", 0) for r in ROWS]
    repeats = jobs("gpt-6-luna", "off", "repeats", ORIGINALS)
    assert [(j.row, j.run) for j in repeats] == [("P", 1), ("S", 1), ("P", 2), ("S", 2)]
    blind = jobs("gpt-6-luna", "off", "blind", ORIGINALS)
    assert [(j.row, j.split, j.out.name) for j in blind] == [
        ("P", "healthblind", "hb-p-r0"),
        ("S", "healthblind", "hb-s-r0"),
        ("NoTools", "healthblind", "hb-notools-r0"),
        ("NoTools", "test", "test-notools-r1"),
    ]
    assert len(blind[-1].tasks) == 20 and all(not t.endswith("-hb") for t in blind[-1].tasks)


def test_haiku_has_no_off_condition_to_run() -> None:
    with pytest.raises(StudyError):
        jobs("haiku-5-5", "off", "run0", ORIGINALS)


def test_the_on_condition_improves_p_and_s_and_copies_the_rest() -> None:
    on = {j.row: j for j in jobs("mimo-v2-6-flash", "on", "run0", ORIGINALS)}
    root = Path("runs/models/mimo-v2-6-flash")
    for row in ("P", "P-plan", "P-feedback", "P-solver"):
        assert on[row].instructions == root / "instructions-on" / "p" and on[row].copy_from is None
    assert on["S"].instructions == root / "instructions-on" / "s"
    for row, slug in (("NoTools", "notools"), ("R", "r"), ("R-gold", "rgold")):
        assert on[row].copy_from == root / "off" / f"test-{slug}-r0"
    haiku = {j.row: j for j in jobs("haiku-5-5", "on", "dev", ORIGINALS)}
    assert haiku["NoTools"].copy_from == Path("runs/dev-en-notools-1")
    assert haiku["R-gold"].copy_from == Path("runs/dev-en-rgold-1")


def test_a_run_resumes_and_pays_from_its_models_budget_only_when_it_calls_a_model() -> None:
    p_job, r_job = (Job(row=row, split="test", run=0, out=Path("o")) for row in ("P", "R"))
    p_cmd, r_cmd = command(p_job, "glm-5-3-flash", "py"), command(r_job, "glm-5-3-flash", "py")
    assert p_cmd[:5] == ["py", "-m", "medivade.cli", "run", "--resume"]
    assert p_cmd[p_cmd.index("--budget") + 1] == "budget.models-glm-5-3-flash.toml"
    assert "--budget" not in r_cmd and "--instructions" not in p_cmd


# ---------------------------------------------------------------------------- the gate (A5)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for name in ("src/medivade/llm/adapters/chat.py", "src/medivade/agents/system.py", "data/a"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("v1\n")
    (tmp_path / "engines.toml").write_text("x = 1\n")
    (tmp_path / "prereg-models.md").write_text("# prereg\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
    return tmp_path


def commit(repo: Path, name: str, text: str) -> str:
    (repo / name).write_text(text)
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", name)
    return git(repo, "log", "-1", "--format=%h")


def test_the_gate_needs_the_tag_and_the_tagged_code(repo: Path) -> None:
    assert guard.refusal(repo) == "git tag eval-models is missing"
    git(repo, "tag", "eval-models")
    assert guard.refusal(repo) is None
    (repo / "src/medivade/agents/system.py").write_text("v2\n")
    assert "uncommitted" in str(guard.refusal(repo))
    commit(repo, "src/medivade/agents/system.py", "v2\n")
    assert "differs from eval-models" in str(guard.refusal(repo))


def test_an_adapter_fix_runs_only_once_the_prereg_lists_it(repo: Path) -> None:
    git(repo, "tag", "eval-models")
    fix = commit(repo, "src/medivade/llm/adapters/chat.py", "fixed\n")
    assert f"not listed in prereg-models.md: ['{fix}']" in str(guard.refusal(repo))
    commit(repo, "prereg-models.md", f"# prereg\n1. Adapter fix {fix}.\n")
    assert guard.refusal(repo) is None


def test_the_gate_needs_the_preregistration(repo: Path) -> None:
    git(repo, "tag", "eval-models")
    (repo / "prereg-models.md").unlink()
    assert guard.refusal(repo) == "prereg-models.md is missing"


# ---------------------------------------------------------------------------- the runner


class Fake:
    """A launch that records how many runs, and how many S runs, overlap."""

    def __init__(self, codes: dict[str, list[int]] | None = None) -> None:
        self.codes = codes or {}
        self.running: list[str] = []
        self.peak = self.peak_s = 0
        self.lock = threading.Lock()
        self.calls: list[str] = []

    def __call__(self, cmd: list[str]) -> int:
        out = cmd[cmd.index("--out") + 1]
        row = cmd[cmd.index("--row") + 1]
        with self.lock:
            self.calls.append(out)
            self.running.append(row)
            self.peak = max(self.peak, len(self.running))
            self.peak_s = max(self.peak_s, self.running.count("S"))
        time.sleep(0.02)
        with self.lock:
            self.running.remove(row)
            queue = self.codes.get(out, [0])
            return queue.pop(0) if len(queue) > 1 else queue[0]


def stage(engine: str, launch: Fake, tmp_path: Path) -> StageRunner:
    return StageRunner(
        engine,
        "off",
        "run0",
        launch=launch,
        log=tmp_path / "steps.jsonl",
        head="abc",
        python="py",
        retry_delay=0,
    )


def many(n: int, row: str = "P") -> list[Job]:
    return [
        Job(row=row if i % 2 else "S", split="test", run=0, out=Path(f"o{i}")) for i in range(n)
    ]


def test_at_most_three_runs_at_once_and_one_s(tmp_path: Path) -> None:
    launch = Fake()
    assert stage("glm-5-3-flash", launch, tmp_path).run(many(9)) == 0
    assert launch.peak == 3 and launch.peak_s == 1 and len(launch.calls) == 9


def test_the_local_model_runs_one_row_at_a_time(tmp_path: Path) -> None:
    launch = Fake()
    assert stage("qwen3-5-4b-local", launch, tmp_path).run(many(4)) == 0
    assert launch.peak == 1


def test_a_cap_stops_the_runs_not_yet_started(tmp_path: Path) -> None:
    launch = Fake({"o0": [3]})
    runner = stage("glm-5-3-flash", launch, tmp_path)
    jobs_ = [Job(row="S", split="test", run=0, out=Path(f"o{i}")) for i in range(4)]
    assert runner.run(jobs_) == 3
    lines = [json.loads(x) for x in (tmp_path / "steps.jsonl").read_text().splitlines()]
    assert launch.calls == ["o0"]
    assert sorted(line["exit"] is None for line in lines) == [False, True, True, True]


def test_an_unreachable_provider_gets_one_more_try(tmp_path: Path) -> None:
    launch = Fake({"o0": [5, 0]})
    assert stage("glm-5-3-flash", launch, tmp_path).run(many(1)) == 0
    assert launch.calls == ["o0", "o0"]


def test_a_copy_takes_only_the_named_tasks(tmp_path: Path) -> None:
    source = tmp_path / "src" / "traces"
    source.mkdir(parents=True)
    for task in ("test-001", "test-002"):
        (source / f"{task}-r0.jsonl").write_text("{}\n")
    job = Job(
        row="NoTools",
        split="test",
        run=0,
        out=tmp_path / "out",
        tasks=("test-002",),
        copy_from=tmp_path / "src",
    )
    assert copy_traces(job) == 0
    assert [p.name for p in (tmp_path / "out" / "traces").iterdir()] == ["test-002-r0.jsonl"]
    assert copy_traces(job.model_copy(update={"copy_from": tmp_path / "none"})) == 6


def test_the_free_rows_run_end_to_end(tmp_path: Path) -> None:
    """R and R-gold through real `medivade run` processes, as a study stage starts them."""
    rows = [
        Job(row=row, split="dev", run=0, out=tmp_path / f"dev-{slug}-r0")
        for row, slug in (("R", "r"), ("R-gold", "rgold"))
    ]

    def launch(cmd: list[str]) -> int:
        return subprocess.run(cmd, check=False, capture_output=True).returncode

    runner = StageRunner(
        "gpt-6-luna",
        "off",
        "dev",
        launch=launch,
        log=tmp_path / "steps.jsonl",
        head="abc",
        python=sys.executable,
    )
    assert runner.run(rows) == 0
    lines = [json.loads(x) for x in (tmp_path / "steps.jsonl").read_text().splitlines()]
    assert sorted((line["row"], line["exit"], line["complete"]) for line in lines) == [
        ("R", 0, 22),
        ("R-gold", 0, 22),
    ]
    assert skip.solved(tmp_path / "dev-rgold-r0", DATA, "dev") > skip.solved(
        tmp_path / "dev-r-r0", DATA, "dev"
    )


def test_a_model_that_solves_nothing_on_dev_is_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(protocol, "MODELS", tmp_path)
    monkeypatch.setattr(skip, "model_root", lambda engine: tmp_path / engine)
    (tmp_path / "m").mkdir()
    monkeypatch.setattr(skip, "solved", lambda folder, data, split: 0)
    assert skip.apply_dev_rule("m", DATA) is not None and skip.marker("m").is_file()
    skip.marker("m").unlink()
    monkeypatch.setattr(
        skip, "solved", lambda folder, data, split: 1 if "dev-s" in str(folder) else 0
    )
    assert skip.apply_dev_rule("m", DATA) is None and not skip.marker("m").exists()


def test_a_cap_raise_runs_only_once_the_prereg_lists_it(repo: Path) -> None:
    (repo / "budget.models-m.toml").write_text('total_usd = "29"\n')
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "budget")
    git(repo, "tag", "eval-models")
    raised = commit(repo, "budget.models-m.toml", 'total_usd = "35"\n')
    assert f"not listed in prereg-models.md: ['{raised}']" in str(guard.refusal(repo))
    commit(repo, "prereg-models.md", f"# prereg\n1. Cap raised with Kaan's yes, {raised}.\n")
    assert guard.refusal(repo) is None


def test_a_dependency_change_after_the_tag_is_refused(repo: Path) -> None:
    (repo / "pyproject.toml").write_text("[project]\n")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "deps")
    git(repo, "tag", "eval-models")
    change = commit(repo, "pyproject.toml", "[project]\nname = 'x'\n")
    commit(repo, "prereg-models.md", f"# prereg\n{change}\n")
    assert "differs from eval-models: ['pyproject.toml']" in str(guard.refusal(repo))


def test_the_lock_stops_a_study_command_on_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    with (
        pytest.raises(OSError, match="Windows lacks"),
        guard.account_lock("openrouter", "glm-5-3-flash", shared=False, locks=tmp_path),
    ):
        pass
    assert not (tmp_path / "openrouter").exists(), "no lock file is made before the refusal"


@POSIX_ONLY
def test_a_models_two_loops_share_its_lock_and_nothing_else_does(tmp_path: Path) -> None:
    def lock(
        engine: str, shared: bool, provider: str = "openrouter"
    ) -> AbstractContextManager[None]:
        return guard.account_lock(provider, engine, shared=shared, locks=tmp_path)

    with lock("mimo", True), lock("mimo", True):
        with pytest.raises(guard.AccountBusy), lock("mimo", False):
            pass
        with (
            pytest.raises(guard.AccountBusy, match="mimo runs on the openrouter"),
            lock("glm", True),
        ):
            pass
        with lock("luna", False, "openai"):
            pass
    with (
        lock("local", False, "ollama"),
        pytest.raises(guard.AccountBusy),
        lock("local", False, "ollama"),
    ):
        pass
    with lock("glm", False):
        pass


def test_a_run_whose_gate_fails_is_not_started(tmp_path: Path) -> None:
    launch = Fake()
    runner = StageRunner(
        "glm-5-3-flash",
        "off",
        "run0",
        launch=launch,
        log=tmp_path / "steps.jsonl",
        head="abc",
        python="py",
        check=lambda: "the code differs from eval-models",
    )
    assert runner.run(many(2)) == 2 and launch.calls == []
    notes = [json.loads(x)["note"] for x in (tmp_path / "steps.jsonl").read_text().splitlines()]
    assert all("differs from eval-models" in n or "stopped" in n for n in notes)


def test_a_retry_checks_the_gate_again(tmp_path: Path) -> None:
    checks = iter([None, "the code differs from eval-models"])
    launch = Fake({"o0": [5, 0]})
    runner = StageRunner(
        "glm-5-3-flash",
        "off",
        "run0",
        launch=launch,
        log=tmp_path / "steps.jsonl",
        head="abc",
        python="py",
        check=lambda: next(checks),
        retry_delay=0,
    )
    assert runner.run(many(1)) == 2 and launch.calls == ["o0"]


@POSIX_ONLY
def test_study_run_holds_the_models_lock_and_checks_the_gate_per_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, object] = {}

    def run(self: StageRunner, jobs_: list[Job]) -> int:
        seen["check"] = self._check is not None and self._check() == "checked"
        with pytest.raises(guard.AccountBusy):
            with guard.account_lock("openrouter", "glm-5-3-flash", shared=True, locks=tmp_path):
                pass
        return 0

    monkeypatch.setattr(guard, "LOCKS", tmp_path)
    monkeypatch.setattr(guard, "refusal", lambda repo: None)
    monkeypatch.setattr(guard, "head", lambda repo: "abc")
    monkeypatch.setattr(StageRunner, "run", run)
    calls = iter([None, "checked"])
    real = guard.refusal
    monkeypatch.setattr(guard, "refusal", lambda repo: next(calls, real(repo)))
    from medivade.cli import main

    code = main(
        ["study", "run", "--engine", "glm-5-3-flash", "--condition", "off", "--stage", "run0"]
    )
    assert code == 0 and seen["check"] is True
