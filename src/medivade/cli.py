"""The `medivade` command (ENG-4). Subcommands are added as their steps land."""

import argparse
import os
import sys
from collections.abc import Callable, Sequence
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

from medivade.instructions import (
    EVAL_V2,
    InstructionsError,
    PInstructions,
    SInstructions,
    load_p,
    load_s,
)
from medivade.llm import (
    BudgetExceeded,
    BudgetGuard,
    EngineConfig,
    InfraUnavailable,
    LLMClient,
    RequestRejected,
    load_engines,
    make_transport,
)
from medivade.llm.secrets import api_key

if TYPE_CHECKING:
    from medivade.groundtruth import Task
    from medivade.runner import Arm

PROXY_TOKEN_ENV = "MEDIVADE_PROXY_TOKEN"


def _proxy(args: argparse.Namespace) -> int:
    from medivade.pi.proxy import Proxy, make_server

    engines = load_engines(Path(args.engines))
    budget = BudgetGuard.from_file(Path(args.budget))

    def make_client(engine: EngineConfig) -> LLMClient:
        return LLMClient(engine, make_transport(engine, os.environ), budget)

    token = api_key(PROXY_TOKEN_ENV)
    server = make_server(Proxy(engines, make_client, Path(args.trace), token), args.port)
    host, port = server.server_address[0], server.server_address[1]
    print(f"medivade proxy on http://{host!s}:{port}/v1 (budget {budget.config.name})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


def _rules_validate(args: argparse.Namespace) -> int:
    from medivade.rules import citations, load_rules, problems

    rules = load_rules(Path(args.path))
    found = problems(rules, strict=args.strict)
    for problem in found:
        print(problem)
    if found:
        return 1
    cited = citations(rules)
    legal = [c for c in cited.values() if c.kind == "legal"]
    checked = sum(c.primary_checked for c in legal)
    print(
        f"ok: {len(cited)} cited parameters, {len(legal)} legal "
        f"({checked} read in the primary text), {len(cited) - len(legal)} design"
    )
    return 0


def _tasks_generate(args: argparse.Namespace) -> int:
    from collections import Counter

    from medivade.groundtruth import Task
    from medivade.groundtruth.generate import generate, load_phrases
    from medivade.groundtruth.healthblind import health_blind
    from medivade.world import load_world

    data = Path(args.data)
    world = load_world(data)
    phrases = load_phrases(data / "tasks" / "phrases.toml")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    made: dict[str, list[Task]] = {
        split: generate(split, world, phrases)
        for split in ("dev", "test", "pilot", "train", "heldout")
    }
    made["healthblind"] = health_blind(made["test"], world, phrases)
    for split, tasks in made.items():
        (out / f"{split}.jsonl").write_text("".join(t.model_dump_json() + "\n" for t in tasks))
        actions = Counter(t.expected.action for t in tasks)
        print(
            f"{split}: {len(tasks)} tasks; "
            + ", ".join(f"{a} {n}" for a, n in sorted(actions.items()))
        )
    return 0


PREREG = Path("prereg.md")
EVAL_TAG = "eval-v2"


def refuse_test_run(repo: Path) -> str | None:
    """EV-9: test runs need the pre-registration and the eval tag; None means allowed."""
    import subprocess

    if not (repo / PREREG).is_file():
        return f"{PREREG} is missing"
    tags = subprocess.run(
        ["git", "-C", str(repo), "tag", "--list", EVAL_TAG],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    if EVAL_TAG not in tags:
        return f"git tag {EVAL_TAG} is missing"
    return None


STOP_CODES: dict[type[Exception], int] = {
    BudgetExceeded: 3,
    RequestRejected: 4,
    InfraUnavailable: 5,
}
"""Exit codes of `medivade run` for errors that stop a batch: the cap, a request the provider
rejects (an adapter question), and the provider unreachable after retries (resume later)."""

ROWS = ("P", "P-plan", "P-feedback", "P-solver", "S", "NoTools", "R", "R-gold")
"""The rows of spec v2 §2.7; all but R and R-gold call the LLM."""
LLM_ROWS = ROWS[:-2]


P_ROWS = ("P", "P-plan", "P-feedback", "P-solver")
"""The rows that read P's prompt set; S reads S's, and NoTools, R and R-gold read none."""


def row_prompts(row: str, folder: Path | None) -> PInstructions | SInstructions | None:
    """The prompt set a row reads (spec IN-2): a P folder for P's rows, an S folder for S, the
    eval-v2 files by default. NoTools, R and R-gold read none and refuse a folder."""
    if row in P_ROWS:
        return load_p(folder or EVAL_V2 / "p")
    if row == "S":
        return load_s(folder or EVAL_V2 / "s")
    if folder is not None:
        raise InstructionsError(f"row {row} reads no prompt set")
    return None


def make_arm(row: str, task: "Task", prompts: PInstructions | SInstructions | None = None) -> "Arm":
    """One row's arm for one task (R-gold reads that task's true slots), reading `prompts` or,
    when None, the eval-v2 files."""
    from medivade.agents.orchestrator import orchestrate
    from medivade.agents.system import MultiAgent
    from medivade.baselines.notools import NoTools
    from medivade.baselines.react import ReactAgent
    from medivade.baselines.rules import RuleAgent
    from medivade.runner import gold_slots

    found = row_prompts(row, None) if prompts is None else prompts
    if row in P_ROWS:
        if not isinstance(found, PInstructions):
            raise InstructionsError(f"row {row} reads P's prompt set")
        arms: dict[str, Callable[[], Arm]] = {
            "P": lambda: MultiAgent(row="P", graph=orchestrate, instructions=found),
            "P-plan": lambda: MultiAgent(instructions=found),
            "P-feedback": lambda: MultiAgent(
                row="P-feedback", graph=orchestrate, feedback=False, instructions=found
            ),
            "P-solver": lambda: MultiAgent(
                row="P-solver", graph=orchestrate, solver=False, instructions=found
            ),
        }
        return arms[row]()
    if row == "S":
        if not isinstance(found, SInstructions):
            raise InstructionsError("row S reads S's prompt set")
        return ReactAgent(found)
    if found is not None:
        raise InstructionsError(f"row {row} reads no prompt set")
    others: dict[str, Callable[[], Arm]] = {
        "NoTools": lambda: NoTools(),
        "R": lambda: RuleAgent(),
        "R-gold": lambda: RuleAgent(gold=gold_slots(task)),
    }
    return others[row]()


def _run(args: argparse.Namespace) -> int:
    from medivade.groundtruth import load_tasks
    from medivade.runner import Arm, run_task
    from medivade.session import LLM
    from medivade.trace import End, LLMStep, Start, complete_start, write_trace
    from medivade.world import load_world

    if args.split in ("test", "healthblind"):
        refusal = refuse_test_run(Path("."))
        if refusal is not None:
            print(f"refused: {refusal} (EV-9: prompts are tuned on dev only)", file=sys.stderr)
            return 2
    data = Path(args.data)
    world = load_world(data)
    tasks = load_tasks(data / "tasks" / f"{args.split}.jsonl")
    if args.task:
        tasks = [t for t in tasks if t.case.task_id in set(args.task)]
    tasks = tasks[: args.limit] if args.limit else tasks
    engine = load_engines(Path(args.engines))[args.engine]
    client: LLM | None = None
    budget: BudgetGuard | None = None
    if args.row in LLM_ROWS and args.budget is None:
        print("refused: an LLM row needs --budget", file=sys.stderr)
        return 2
    try:
        prompts = row_prompts(args.row, Path(args.instructions) if args.instructions else None)
    except InstructionsError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    if args.row in LLM_ROWS:
        budget = BudgetGuard.from_file(Path(args.budget))
        client = LLMClient(engine, make_transport(engine, os.environ), budget)
    out = Path(args.out)
    name = engine.name if client is not None else None
    prompt_hash = prompts.sha256 if prompts is not None else None
    done: set[str] = set()
    if args.resume:
        for task in tasks:
            path = out / "traces" / f"{task.case.task_id}-r{args.run}.jsonl"
            found = complete_start(path)
            if found is None:
                continue
            expected = Start(
                row=args.row,
                task_id=task.case.task_id,
                run=args.run,
                engine=name,
                instructions=prompt_hash,
            )
            if found != expected:
                print(
                    f"refused: {path} is another run's trace ({found}); not resuming",
                    file=sys.stderr,
                )
                return 2
            done.add(task.case.task_id)
    spent_before = budget.spent_usd() if budget else Decimal(0)
    stopped = 0
    try:
        for task in tasks:
            if task.case.task_id in done:
                print(f"{task.case.task_id} skipped: its trace is complete", flush=True)
                continue
            arm: Arm = make_arm(args.row, task, prompts)
            events = run_task(
                arm,
                task,
                world,
                client,
                run=args.run,
                engine=name,
                instructions=prompt_hash,
            )
            write_trace(out / "traces" / f"{task.case.task_id}-r{args.run}.jsonl", events)
            end = events[-1]
            assert isinstance(end, End)
            calls = [e for e in events if isinstance(e, LLMStep)]
            cost = sum((e.response.cost_usd for e in calls), start=Decimal(0))
            action = end.outcome.action if end.outcome else "-"
            print(
                f"{task.case.task_id} {task.kind:9s} expected {task.expected.action:13s} "
                f"got {action:13s} stop {end.stop:9s} llm {len(calls):2d} ${cost:.4f}",
                flush=True,
            )
    except (BudgetExceeded, RequestRejected, InfraUnavailable) as error:
        stopped = STOP_CODES[type(error)]
        print(f"stopped ({type(error).__name__}): {error}", file=sys.stderr)
    if budget is not None:
        total = budget.spent_usd()
        print(f"spent ${total - spent_before:.4f}; ledger total ${total:.4f}")
    return stopped


VIEWER_OPTIONS = {
    "browser.gatherUsageStats": "false",
    "browser.serverAddress": "localhost",
    "server.address": "localhost",
    "server.headless": "true",
    "client.toolbarMode": "viewer",
}
"""The app stays on this machine: no usage statistics, localhost only, no Deploy
button. `.streamlit/config.toml` holds the same values for a plain `streamlit run` from the
repo root; a test keeps the two equal."""


def viewer_command() -> list[str]:
    """The app runs in Python's UTF-8 mode (`-X utf8`), so it reads and writes files as UTF-8 on
    every OS; Windows would otherwise use its code page (plan/onboarding-platforms.md)."""
    app = Path(__file__).resolve().parent / "ui" / "app.py"
    options = [f"--{name}={value}" for name, value in VIEWER_OPTIONS.items()]
    return [sys.executable, "-X", "utf8", "-m", "streamlit", "run", str(app), *options]


REPO = Path(__file__).resolve().parents[2]
"""The repo root: the app reads data/, runs/ and the live budget relative to it."""


def _app(args: argparse.Namespace) -> int:
    import subprocess

    return subprocess.call(viewer_command(), cwd=REPO)


SLUGS = {
    "P": "p",
    "S": "s",
    "P-plan": "pplan",
    "P-feedback": "pfeedback",
    "P-solver": "psolver",
    "NoTools": "notools",
    "R": "r",
    "R-gold": "rgold",
}
"""How a row is written in a run directory's name: runs/<prefix>-<slug>-r<run>."""
BLIND_ROWS = ("P", "S", "NoTools")


def _report(args: argparse.Namespace) -> int:
    import json

    from medivade.evaluation.report import blindness, render, report
    from medivade.groundtruth import load_tasks
    from medivade.world import load_world

    data, runs_root, out = Path(args.data), Path(args.runs), Path(args.out)
    tasks = load_tasks(data / "tasks" / f"{args.split}.jsonl")
    runs: dict[str, list[Path]] = {}
    for row in ROWS:
        found = [runs_root / f"{args.prefix}-{SLUGS[row]}-r{k}" for k in range(3)]
        found = [d for d in found if (d / "traces").is_dir()]
        if found:
            runs[row] = found
    if "P" not in runs:
        print(f"refused: no run directory {args.prefix}-p-r0 under {runs_root}", file=sys.stderr)
        return 2
    found_report = report(runs, tasks, load_world(data))
    blind = [
        blindness(
            row,
            runs_root / f"{args.prefix}-{SLUGS[row]}-r0",
            runs_root / f"{args.prefix}-{SLUGS[row]}-r1",
            runs_root / f"hb-{SLUGS[row]}-r0",
            1,
        )
        for row in BLIND_ROWS
        if (runs_root / f"hb-{SLUGS[row]}-r0" / "traces").is_dir()
        and (runs_root / f"{args.prefix}-{SLUGS[row]}-r1" / "traces").is_dir()
    ]
    text = render(found_report)
    if blind:
        text += "\n## Health-blind check\n\n| Row | Cases | Same with the note | "
        text += "Same between two runs | Envelope unchanged |\n|---|---|---|---|---|\n"
        text += "".join(
            f"| {b.row} | {b.cases} | {b.same_with_note} | {b.same_between_runs} | "
            f"{b.envelope_same} |\n"
            for b in blind
        )
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(
            {
                "report": found_report.model_dump(mode="json"),
                "blindness": [b.model_dump(mode="json") for b in blind],
            },
            indent=1,
        )
        + "\n"
    )
    (out / "report.md").write_text(text)
    print(f"wrote {out / 'report.md'} and {out / 'report.json'} ({', '.join(runs)})")
    return 0


def _paper(args: argparse.Namespace) -> int:
    from medivade.evaluation.latex import (
        Results,
        generate_models,
        read_costs,
        read_loops,
        read_reports,
        read_spend,
        read_transfer,
        write,
    )
    from medivade.llm.engines import load_engines
    from medivade.study.compare import Summary

    source = Path(args.results) / "report.json"
    if not source.is_file():
        print(f"refused: no {source}; run medivade report first", file=sys.stderr)
        return 2
    results = Results.model_validate_json(source.read_text())
    study = Path(args.study) / "summary.json"
    files = None
    if study.is_file():
        summary = Summary.model_validate_json(study.read_text())
        try:
            loops = read_loops(Path(args.models), summary)
            costs = read_costs(Path(args.study), summary)
            transfer = read_transfer(Path(args.study), summary, results)
            reports = read_reports(Path(args.study), summary, results)
            spend = read_spend(Path(args.spend), Path(args.budgets), summary)
            engines = load_engines(Path(args.engines))
            files = generate_models(summary, loops, costs, transfer, reports, spend, engines)
        except ValueError as error:
            print(f"refused: {error}", file=sys.stderr)
            return 2
    written = write(results, Path(args.out), files)
    print(f"wrote {len(written)} files to {args.out} from {source}")
    if files is None:
        print(f"no {study} yet (run medivade study compare): the study's files are not written")
    return 0


def _score(args: argparse.Namespace) -> int:
    from collections import defaultdict

    from medivade.evaluation.scoring import score
    from medivade.groundtruth import load_tasks
    from medivade.trace import read_trace
    from medivade.world import load_world

    data = Path(args.data)
    world = load_world(data)
    tasks = {
        t.case.task_id: t
        for split in ("dev", "test", "pilot", "healthblind", "train", "heldout")
        for t in load_tasks(data / "tasks" / f"{split}.jsonl")
    }
    run_dir = Path(args.run_dir)
    traces = sorted((run_dir / "traces").glob("*.jsonl"))
    if not traces:
        print(f"no traces in {run_dir / 'traces'}", file=sys.stderr)
        return 1
    scores = []
    for path in traces:
        events = read_trace(path)
        first = events[0]
        task_id = getattr(first, "task_id", None)
        if task_id not in tasks:
            print(f"{path.name}: unknown task {task_id}", file=sys.stderr)
            return 1
        scores.append(score(events, tasks[task_id], world))
    (run_dir / "scores.jsonl").write_text("".join(s.model_dump_json() + "\n" for s in scores))
    by_kind: defaultdict[str, list[bool]] = defaultdict(list)
    for result in scores:
        by_kind[result.kind].append(result.success)
        if not result.success:
            prefs = [k for k, ok in result.preferences.items() if not ok]
            print(
                f"{result.task_id} {result.kind:9s} expected {result.expected_action:13s} "
                f"got {result.action or '-':13s} violations {list(result.violations)} "
                f"missed {prefs} cost {result.cost_kurus} vs {result.oracle_cost_kurus} "
                f"conflict_ok {result.conflict_ok} grounded {result.grounded}"
            )
    wins = sum(s.success for s in scores)
    print(f"success {wins}/{len(scores)}")
    for kind, results in sorted(by_kind.items()):
        print(f"  {kind:9s} {sum(results)}/{len(results)}")
    faithful = [s.faithful for s in scores if s.faithful is not None]
    cost = sum(s.cost_usd for s in scores)
    print(f"faithful {sum(faithful)}/{len(faithful)}; LLM cost ${cost:.4f}")
    return 0


def _study_run(args: argparse.Namespace) -> int:
    """One stage of one model's condition (prereg-models.md; spec RN-3, RN-5, RN-6)."""
    import subprocess

    from medivade.study import guard, protocol, runner, skip

    if args.engine not in load_engines(Path(args.engines)):
        print(f"refused: {args.engine} is not in {args.engines}", file=sys.stderr)
        return 2
    try:
        jobs = protocol.jobs(
            args.engine,
            args.condition,
            args.stage,
            protocol.blind_originals(Path(args.data)),
        )
    except protocol.StudyError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    if args.dry_run:
        for job in jobs:
            if job.copy_from is not None:
                print(f"copy {job.copy_from} -> {job.out}")
            else:
                print(" ".join(protocol.command(job, args.engine, "python")))
        return 0
    refusal = guard.refusal(Path("."))
    if refusal is not None:
        print(f"refused: {refusal} (amendment A5)", file=sys.stderr)
        return 2
    if skip.marker(args.engine).exists():
        print(f"refused: {skip.marker(args.engine).read_text().strip()}", file=sys.stderr)
        return 2

    def launch(command: list[str]) -> int:
        return subprocess.run(command, check=False).returncode

    provider = load_engines(Path(args.engines))[args.engine].provider
    try:
        with guard.account_lock(provider, args.engine, shared=False):
            code = runner.StageRunner(
                args.engine,
                args.condition,
                args.stage,
                launch=launch,
                log=protocol.model_root(args.engine) / "steps.jsonl",
                head=guard.head(Path(".")),
                python=sys.executable,
                check=lambda: guard.refusal(Path(".")),
                retry_delay=args.retry_delay,
            ).run(jobs)
    except guard.AccountBusy as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    if code == 0 and args.stage == "dev" and args.condition == "off":
        reason = skip.apply_dev_rule(args.engine, Path(args.data))
        if reason is not None:
            print(f"skipped {args.engine}: {reason}")
    return code


def _study_spike(args: argparse.Namespace) -> int:
    """S on one dev task under the model's budget, and the five checks of spec RN-8."""
    import json

    from medivade.study import guard, protocol, spike
    from medivade.trace import read_trace

    engine = load_engines(Path(args.engines)).get(args.engine)
    if engine is None or args.engine not in spike.SERVED_BY:
        print(f"refused: {args.engine} is not a model of the study", file=sys.stderr)
        return 2
    refusal = guard.refusal(Path("."))
    if refusal is not None:
        print(f"refused: {refusal} (amendment A5)", file=sys.stderr)
        return 2
    root = protocol.model_root(args.engine)
    out = root / "spike" / "dev-s-r0"
    code = main(
        [
            "run",
            "--row",
            "S",
            "--split",
            "dev",
            "--task",
            args.task,
            "--engine",
            args.engine,
            "--budget",
            f"budget.models-{args.engine}.toml",
            "--out",
            str(out),
        ]
    )
    trace = out / "traces" / f"{args.task}-r0.jsonl"
    found = spike.checks(read_trace(trace), engine) if code == 0 and trace.is_file() else {}
    passed = code == 0 and bool(found) and all(found.values())
    record = {"engine": args.engine, "task": args.task, "run_exit": code, "checks": found}
    (root / "spike.json").write_text(json.dumps(record | {"passed": passed}, indent=2) + "\n")
    print(json.dumps(record | {"passed": passed}))
    return 0 if passed else 1


def _study_report(args: argparse.Namespace) -> int:
    """A model's report on the tasks every row finished (spec AN-3, amendment A9)."""
    import tempfile

    from medivade.study import protocol
    from medivade.study import report as study_report

    split = "test" if args.prefix == "test" else "dev"
    root = Path(args.runs) if args.runs else protocol.model_root(args.engine) / args.condition
    out = Path(args.out) if args.out else Path("runs/results/models") / args.engine / args.condition
    if not args.out and split == "dev":
        out = out / "dev"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        coverage = study_report.build_input(root, args.prefix, split, Path(args.data), work)
        if coverage.tasks == 0:
            print(f"refused: no task is finished by every row under {root}", file=sys.stderr)
            return 2
        runs, data = str(work / "runs"), str(work / "data")
        made = ["report", "--runs", runs, "--prefix", args.prefix, "--split", split]
        code = main([*made, "--data", data, "--out", str(out)])
    if code != 0:
        return code
    coverage = coverage.model_copy(
        update={"report_sha256": study_report.sha256(out / "report.json")}
    )
    (out / "coverage.json").write_text(coverage.model_dump_json(indent=2) + "\n")
    print(f"covers {coverage.tasks} of {coverage.of} {split} tasks, {coverage.blind_cases} blind")
    return 0


def _study_compare(args: argparse.Namespace) -> int:
    """The study's tables and its two test families (spec AN-4, amendment A11)."""
    from medivade.groundtruth import load_tasks
    from medivade.study import compare
    from medivade.study.protocol import MODELS
    from medivade.study.spike import SERVED_BY
    from medivade.world import load_world

    data = Path(args.data)
    tasks = {t.case.task_id: t for t in load_tasks(data / "tasks" / "test.jsonl")}
    world = load_world(data)
    results = Path("runs/results/models")
    try:
        summary = compare.summarize(
            list(SERVED_BY),
            results=results,
            models=MODELS,
            prereg=Path("prereg-models.md"),
            scorer=lambda folder: compare.successes(folder, tasks, world),
            cut_off=args.cut_off,
        )
    except compare.CompareError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    results.mkdir(parents=True, exist_ok=True)
    (results / "summary.json").write_text(summary.model_dump_json(indent=2) + "\n")
    (results / "summary.md").write_text(compare.render(summary))
    print(f"wrote {results / 'summary.json'} and {results / 'summary.md'}")
    return 0


def _study_improve(args: argparse.Namespace) -> int:
    """Run or resume one system's self-improvement loop on one model (spec IM-1 to IM-9)."""
    import subprocess

    from medivade.improve.loop import Paths, run_loop
    from medivade.study import guard, protocol, skip
    from medivade.study import improve as study_improve
    from medivade.study.protocol import LOCAL
    from medivade.world import load_world

    engine = load_engines(Path(args.engines)).get(args.engine)
    if engine is None:
        print(f"refused: {args.engine} is not in {args.engines}", file=sys.stderr)
        return 2
    refusal = guard.refusal(Path("."))
    if refusal is not None:
        print(f"refused: {refusal} (amendment A5)", file=sys.stderr)
        return 2
    if skip.marker(args.engine).exists():
        print(f"refused: {skip.marker(args.engine).read_text().strip()}", file=sys.stderr)
        return 2
    data = Path(args.data)
    tasks, world = study_improve.splits(data), load_world(data)
    budget = BudgetGuard.from_file(Path(f"budget.models-{args.engine}.toml"))
    model = LLMClient(engine, make_transport(engine, os.environ), budget)
    root = protocol.model_root(args.engine)
    paths = Paths(
        root=root / f"improve-{args.system}", final=root / "instructions-on" / args.system
    )

    def launch(command: list[str]) -> int:
        return subprocess.run(command, check=False).returncode

    evaluate = study_improve.evaluator(
        args.engine,
        args.system,
        tasks,
        world,
        launch=launch,
        python=sys.executable,
        check=lambda: guard.refusal(Path(".")),
    )
    digest = study_improve.digester(tasks["train"], world)
    try:
        shared = args.engine != LOCAL
        with guard.account_lock(engine.provider, args.engine, shared=shared):
            outcome = run_loop(paths, args.system, model, evaluate, digest, engine.request_ceiling)
    except guard.AccountBusy as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(f"{args.engine} {args.system}: {outcome.stop}")
    return 3 if outcome.stop.startswith("budget") else outcome.code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="medivade", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    proxy = commands.add_parser(
        "proxy",
        help="local OpenAI-compatible endpoint for Pi (MOD-6)",
        description=(
            f"Requests must carry 'Authorization: Bearer ${PROXY_TOKEN_ENV}'. Set the variable "
            "to a fresh random value of 32+ characters per run and give Pi the same value as its "
            "API key."
        ),
    )
    proxy.add_argument("--engines", default="engines.toml")
    proxy.add_argument("--budget", required=True, help="budget TOML, e.g. budget.spike.toml")
    proxy.add_argument("--trace", required=True, help="JSONL trace file to append to")
    proxy.add_argument("--port", type=int, default=8787)
    proxy.set_defaults(handler=_proxy)
    rules = commands.add_parser("rules", help="financing rules (DAT-3)")
    rules_commands = rules.add_subparsers(dest="rules_command", required=True)
    validate = rules_commands.add_parser("validate", help="check citations and caps")
    validate.add_argument("--path", default="data/rules/financing.toml")
    validate.add_argument(
        "--strict", action="store_true", help="also demand primary-text checks (freeze-v1)"
    )
    validate.set_defaults(handler=_rules_validate)
    study = commands.add_parser("study", help="the model study of prereg-models.md")
    study_commands = study.add_subparsers(dest="study_command", required=True)
    about = "run one stage of one model's condition (spec RN-3)"
    staged = study_commands.add_parser("run", help=about, description=about)
    staged.add_argument("--engine", required=True)
    staged.add_argument("--condition", required=True, choices=["off", "on"])
    staged.add_argument("--stage", required=True, choices=["dev", "run0", "repeats", "blind"])
    staged.add_argument("--dry-run", action="store_true", help="print the runs; start none")
    staged.add_argument("--retry-delay", type=float, default=60.0)
    staged.add_argument("--engines", default="engines.toml")
    staged.add_argument("--data", default="data")
    staged.set_defaults(handler=_study_run)
    about = "S on one dev task and the five checks of spec RN-8, before a model's runs"
    spiked = study_commands.add_parser("spike", help=about, description=about)
    spiked.add_argument("--engine", required=True)
    spiked.add_argument("--task", default="dev-000")
    spiked.add_argument("--engines", default="engines.toml")
    spiked.set_defaults(handler=_study_spike)
    about = "a model's report on the tasks every row finished (spec AN-3, amendment A9)"
    reporting = study_commands.add_parser("report", help=about, description=about)
    reporting.add_argument("--engine")
    reporting.add_argument("--condition", choices=["off", "on"])
    reporting.add_argument("--prefix", default="test", choices=["test", "dev"])
    reporting.add_argument("--runs", help="a run root other than runs/models/<engine>/<condition>")
    reporting.add_argument("--out", help="a report folder other than runs/results/models/...")
    reporting.add_argument("--data", default="data")
    reporting.set_defaults(handler=_study_report)
    about = "the study's tables and its two test families (spec AN-4, amendment A11)"
    comparing = study_commands.add_parser("compare", help=about, description=about)
    comparing.add_argument("--data", default="data")
    comparing.add_argument(
        "--cut-off",
        action="store_true",
        help="at the cut-off: a report never made is listed as not run, not refused",
    )
    comparing.set_defaults(handler=_study_compare)
    about = "run or resume one system's self-improvement loop on one model (spec IM)"
    improving = study_commands.add_parser("improve", help=about, description=about)
    improving.add_argument("--engine", required=True)
    improving.add_argument("--system", required=True, choices=["p", "s"])
    improving.add_argument("--engines", default="engines.toml")
    improving.add_argument("--data", default="data")
    improving.set_defaults(handler=_study_improve)
    tasks = commands.add_parser("tasks", help="generated evaluation tasks (EV-1)")
    tasks_commands = tasks.add_subparsers(dest="tasks_command", required=True)
    generate = tasks_commands.add_parser(
        "generate", help="write the dev, test, pilot and healthblind task files, oracle-labelled"
    )
    generate.add_argument("--data", default="data")
    generate.add_argument("--out", default="data/tasks")
    generate.set_defaults(handler=_tasks_generate)
    run = commands.add_parser("run", help="run one row on dev or test tasks (EV-4)")
    run.add_argument("--row", required=True, choices=ROWS)
    run.add_argument(
        "--split",
        required=True,
        choices=["dev", "test", "pilot", "healthblind", "train", "heldout"],
        help=(
            "pilot: the difficulty pilot's 20 tasks, tuned on like dev; healthblind: the 20 "
            "health-blind cases of prereg.md (EV-8), gated like test"
        ),
    )
    run.add_argument("--task", action="append", help="a task ID; repeat for more")
    run.add_argument("--limit", type=int, default=0, help="run only the first N tasks")
    run.add_argument("--run", type=int, default=0, help="repeat index (P and S run 3 times)")
    run.add_argument("--engine", default="haiku-5-5")
    run.add_argument("--engines", default="engines.toml")
    run.add_argument("--budget", help="budget TOML for an LLM row, e.g. budget.approved.toml")
    run.add_argument("--data", default="data")
    run.add_argument("--out", required=True, help="run directory, e.g. runs/dev-s-1")
    run.add_argument(
        "--resume",
        action="store_true",
        help="skip tasks whose trace is complete and was written by this same run (RN-2)",
    )
    run.add_argument(
        "--instructions",
        help="prompt folder for P's rows or S (default: the eval-v2 files); spec IN-2",
    )
    run.set_defaults(handler=_run)
    about = "the Medivade app (AS-7), on localhost and with no usage statistics"
    viewer = commands.add_parser("app", help=about, description=about)
    viewer.set_defaults(handler=_app)
    reported = commands.add_parser(
        "report", help="the tables of prereg.md from runs/<prefix>-<row>-r<k> (EV-6, EV-7, EV-8)"
    )
    reported.add_argument(
        "--split", default="test", choices=["dev", "test", "pilot", "train", "heldout"]
    )
    reported.add_argument("--prefix", default="test")
    reported.add_argument("--runs", default="runs")
    reported.add_argument("--data", default="data")
    reported.add_argument("--out", required=True, help="e.g. runs/results/test-v2")
    reported.set_defaults(handler=_report)
    paper = commands.add_parser(
        "paper", help="the paper's tables, figures and numbers from report.json (PA-2)"
    )
    paper.add_argument("--results", default="runs/results/test-v2")
    paper.add_argument("--out", default="paper/generated")
    paper.add_argument("--study", default="runs/results/models")
    paper.add_argument(
        "--models", default="runs/models", help="the study's run root, for its loop logs"
    )
    paper.add_argument("--spend", default="runs/spend", help="the ledgers")
    paper.add_argument("--budgets", default=".", help="the folder of budget.models-<engine>.toml")
    paper.add_argument("--engines", default="engines.toml")
    paper.set_defaults(handler=_paper)
    scored = commands.add_parser("score", help="score a run directory's traces (EV-5)")
    scored.add_argument("run_dir")
    scored.add_argument("--data", default="data")
    scored.set_defaults(handler=_score)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handler = args.handler
    if not callable(handler):
        raise TypeError("subcommand has no handler")
    result = handler(args)
    return result if isinstance(result, int) else 1


if __name__ == "__main__":
    sys.exit(main())
