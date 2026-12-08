"""The study's comparison across models and conditions (spec AN-4, amendment A11).

It reads each model's report and coverage, and re-scores P's and S's run-0 traces to pair the
two conditions task by task. The two confirmatory families of `prereg-models.md` are adjusted by
Holm over the tests that ran: P-on against P-off and S-on against S-off for each model, and P
against S for each model in each condition. A report that is missing must match a recorded skip
or stop; a report whose sha256 differs from the one recorded when it was written is refused."""

import json
from collections.abc import Callable
from pathlib import Path

from pydantic import Field

from medivade.domain.base import Frozen
from medivade.evaluation.report import Comparison, Report
from medivade.evaluation.scoring import score
from medivade.groundtruth import Task
from medivade.stats.inference import holm, mcnemar_exact, pair
from medivade.study.report import Coverage, finished, sha256
from medivade.trace import read_trace
from medivade.world import World

HAIKU = "haiku-5-5"
EVAL_V2_REPORT = Path("runs/results/test-v2/report.json")
EVAL_V2_RUNS = Path("runs")


class CompareError(ValueError):
    """A report the comparison may not use."""


class Cell(Frozen):
    engine: str
    condition: str
    status: str
    """"reported", or why it was not: a recorded skip or stop."""
    tasks: int = 0
    rows: dict[str, list[float]] = Field(default_factory=dict)
    """Row -> [successes, n, Wilson low, Wilson high, cost in USD]."""
    p_minus_s: list[float] = Field(default_factory=list)
    """[difference, low, high, exact McNemar p] of P against S."""


class Test(Frozen):
    engine: str
    name: str
    n: int
    first_only: int
    second_only: int
    p: float
    p_holm: float


class Summary(Frozen):
    cells: list[Cell]
    self_improvement: list[Test]
    p_vs_s: list[Test]


def load_report(path: Path) -> Report:
    return Report.model_validate(json.loads(path.read_text())["report"])


def successes(folder: Path, tasks: dict[str, Task], world: World) -> dict[str, bool]:
    return {
        task: score(read_trace(path), tasks[task], world).success
        for task, path in finished(folder).items()
        if task in tasks
    }


def _against_s(report: Report) -> Comparison | None:
    """P against S, or None when S has no run in the report (a row never started)."""
    return next((c for c in report.comparisons if c.other == "S"), None)


def _cell(engine: str, condition: str, report: Report, tasks: int) -> Cell:
    rows = {
        r.row: [
            float(r.success.successes),
            float(r.success.n),
            r.success.interval.low,
            r.success.interval.high,
            r.cost_usd,
        ]
        for r in report.rows
    }
    s = _against_s(report)
    against = [] if s is None else [s.difference, s.interval.low, s.interval.high, s.p]
    return Cell(
        engine=engine,
        condition=condition,
        status="reported",
        tasks=tasks,
        rows=rows,
        p_minus_s=against,
    )


def _adjusted(tests: list[Test]) -> list[Test]:
    adjusted = holm([t.p for t in tests]) if tests else []
    return [t.model_copy(update={"p_holm": a}) for t, a in zip(tests, adjusted, strict=True)]


def _paired(engine: str, name: str, first: dict[str, bool], second: dict[str, bool]) -> Test | None:
    shared = sorted(first.keys() & second.keys())
    if not shared:
        return None
    cells = pair([first[t] for t in shared], [second[t] for t in shared])
    return Test(
        engine=engine,
        name=name,
        n=cells.n,
        first_only=cells.first_only,
        second_only=cells.second_only,
        p=mcnemar_exact(cells),
        p_holm=1.0,
    )


def stop_recorded(models: Path, engine: str, condition: str) -> str | None:
    """Why a condition has no report, when a skip or a stop is recorded: the dev rule's skip, a
    self-improvement loop that ended at the cap (for the on condition), or a run whose latest
    record in `steps.jsonl` did not end well."""
    if (models / engine / "skipped.json").is_file():
        reason = json.loads((models / engine / "skipped.json").read_text())["reason"]
        return f"skipped: {reason}"
    if condition == "on":
        for system in ("p", "s"):
            log = models / engine / f"improve-{system}" / "log.jsonl"
            if log.is_file():
                ends = [json.loads(x) for x in log.read_text().splitlines() if '"end"' in x]
                if ends and str(ends[-1].get("stop", "")).startswith("budget"):
                    return f"stopped: the {system.upper()} loop reached the cap"
    steps = models / engine / "steps.jsonl"
    if steps.is_file():
        latest: dict[str, dict[str, object]] = {}
        for line in steps.read_text().splitlines():
            found = json.loads(line)
            if found["condition"] == condition:
                latest[str(found["out"])] = found
        for out, found in latest.items():
            if found["exit"] != 0:
                return f"stopped: {out} ended with exit {found['exit']}"
    return None


def summarize(
    engines: list[str],
    *,
    results: Path,
    models: Path,
    prereg: Path,
    scorer: Callable[[Path], dict[str, bool]],
    cut_off: bool = False,
) -> Summary:
    """`scorer` gives a run folder's success per task (`successes` with the tasks and world)."""
    cells: list[Cell] = []
    scored: dict[tuple[str, str, str], dict[str, bool]] = {}
    for engine in engines:
        for condition in ("off", "on"):
            if engine == HAIKU and condition == "off":
                path = EVAL_V2_REPORT
                if sha256(path) not in prereg.read_text():
                    raise CompareError(f"{path}'s sha256 is not the one {prereg} records")
                p_row = next(r for r in load_report(path).rows if r.row == "P")
                runs, covered = EVAL_V2_RUNS, p_row.success.n
            else:
                path = results / engine / condition / "report.json"
                coverage_path = path.parent / "coverage.json"
                if not path.is_file():
                    reason = stop_recorded(models, engine, condition)
                    if reason is None and cut_off:
                        if any((models / engine / condition).glob("*/traces/*.jsonl")):
                            raise CompareError(
                                f"{path} is missing but {condition} has runs: run `study report`"
                            )
                        reason = "not run by the cut-off"
                    if reason is None:
                        raise CompareError(f"{path} is missing and no skip or stop is recorded")
                    cells.append(Cell(engine=engine, condition=condition, status=reason))
                    continue
                if not coverage_path.is_file():
                    raise CompareError(f"{coverage_path} is missing: run `study report`")
                coverage = Coverage.model_validate_json(coverage_path.read_text())
                if coverage.report_sha256 != sha256(path):
                    raise CompareError(f"{path} was altered after `study report` wrote it")
                runs, covered = models / engine / condition, coverage.tasks
            report = load_report(path)
            cells.append(_cell(engine, condition, report, covered))
            for system in ("p", "s"):
                scored[engine, condition, system] = scorer(runs / f"test-{system}-r0")
    self_improvement: list[Test] = []
    p_vs_s: dict[str, list[Test]] = {"off": [], "on": []}
    for engine in engines:
        for system in ("p", "s"):
            on, off = (engine, "on", system), (engine, "off", system)
            if on in scored and off in scored:
                name = f"{system.upper()}-on vs {system.upper()}-off"
                found = _paired(engine, name, scored[on], scored[off])
                if found is not None:
                    self_improvement.append(found)
        for condition in ("off", "on"):
            first, second = (engine, condition, "p"), (engine, condition, "s")
            if first in scored and second in scored:
                found = _paired(engine, f"P vs S ({condition})", scored[first], scored[second])
                if found is not None:
                    p_vs_s[condition].append(found)
    return Summary(
        cells=cells,
        self_improvement=_adjusted(self_improvement),
        p_vs_s=_adjusted(p_vs_s["off"]) + _adjusted(p_vs_s["on"]),
    )


def _pct(successes: float, n: float) -> str:
    return f"{100 * successes / n:.1f}" if n else "-"


def render(summary: Summary) -> str:
    lines = [
        "# Model study: seven models, self-improvement off and on",
        "",
        "Generated by `medivade study compare` from each model's report. Do not edit.",
        "",
        "| Model | Condition | Status | Tasks | P % | S % | P - S [95% CI] | McNemar p |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for cell in summary.cells:
        if cell.status != "reported":
            lines.append(f"| {cell.engine} | {cell.condition} | {cell.status} | | | | | |")
            continue
        p, s = cell.rows["P"], cell.rows.get("S")
        against, pvalue = "-", "-"
        if cell.p_minus_s:
            diff, low, high, found = cell.p_minus_s
            against = f"{100 * diff:+.1f} [{100 * low:+.1f}, {100 * high:+.1f}]"
            pvalue = f"{found:.3f}"
        s_rate = _pct(s[0], s[1]) if s else "-"
        lines.append(
            f"| {cell.engine} | {cell.condition} | reported | {cell.tasks} | "
            f"{_pct(p[0], p[1])} | {s_rate} | {against} | {pvalue} |"
        )
    for title, tests in (
        ("Self-improvement (Holm over the tests that ran)", summary.self_improvement),
        ("P against S (Holm per condition)", summary.p_vs_s),
    ):
        lines += [
            "",
            f"## {title}",
            "",
            "| Model | Test | n | first only | second only | p | Holm p |",
        ]
        lines.append("|---|---|---|---|---|---|---|")
        lines += [
            f"| {t.engine} | {t.name} | {t.n} | {t.first_only} | {t.second_only} | "
            f"{t.p:.3f} | {t.p_holm:.3f} |"
            for t in tests
        ]
    return "\n".join(lines) + "\n"
