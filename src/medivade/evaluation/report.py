"""The results of prereg.md, computed from scores and traces only (EV-6, EV-7, PA-2).

`report` takes each row's runs in run order and gives:
- for every row, run 0: Wilson intervals, the secondary metrics, the breakdowns by difficulty,
  kind, vertical and phrasing, and the error stages;
- P against every other row on run 0: the paired cells, the exact McNemar p, Holm's adjustment
  over the seven, and Newcombe's interval for the difference;
- P and S over their runs: success per run and McNemar of P against S per run.

The optimality gap is the cost of credit above the oracle's, in kuruş, averaged over the tasks
where both made a plan. Escalation precision and recall count the action `escalate` against the
oracle's.

Each row with a Planner also gets its loop on run 0 (`evaluation/loop.py`): rounds, revisions by
trigger and distinct emitted graphs. These are descriptive and not part of prereg.md.
"""

from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from medivade.domain.base import Frozen
from medivade.evaluation.loop import TRIGGERS, Loop, TaskLoop, loop_of, task_loop
from medivade.evaluation.scoring import Score, score
from medivade.evaluation.taxonomy import STAGES, Stage, stage
from medivade.groundtruth import Task
from medivade.groundtruth.healthblind import original_id
from medivade.stats.inference import Interval, holm, mcnemar_exact, newcombe_paired, pair, wilson
from medivade.trace import End, Event, ToolStep, read_trace
from medivade.world import World

PRIMARY = "P"


class Rate(Frozen):
    successes: int
    n: int
    interval: Interval


class RowResult(Frozen):
    row: str
    success: Rate
    by: dict[str, dict[str, Rate]]
    """Success by difficulty, kind, vertical and phrasing."""
    violation_rate: float | None
    preference_rate: float | None
    optimality_gap_kurus: float | None
    faithful_rate: float | None
    escalation_precision: float | None
    escalation_recall: float | None
    means: dict[str, float]
    """Per task: questions, offers, repeated offers, LLM and tool calls, tokens, latency."""
    cost_usd: float
    stages: dict[Stage, int]
    loop: Loop | None
    """None for a row without a Planner."""


class Comparison(Frozen):
    other: str
    both: int
    primary_only: int
    other_only: int
    neither: int
    p: float
    p_holm: float
    difference: float
    interval: Interval


class Spread(Frozen):
    """P and S over their runs: each run's success rate, and McNemar of P against S per run."""

    primary: list[float]
    s: list[float]
    p_by_run: list[float]


class Report(Frozen):
    rows: list[RowResult]
    comparisons: list[Comparison]
    spread: Spread | None


def _rate(found: Sequence[bool]) -> Rate:
    n = len(found)
    successes = sum(found)
    return Rate(successes=successes, n=n, interval=wilson(successes, n))


def _share(found: Sequence[bool]) -> float | None:
    return sum(found) / len(found) if found else None


def _by(scores: Sequence[Score], key: Callable[[Score], str]) -> dict[str, Rate]:
    groups: defaultdict[str, list[bool]] = defaultdict(list)
    for s in scores:
        groups[key(s)].append(s.success)
    return {name: _rate(found) for name, found in sorted(groups.items())}


def row_result(
    row: str, scores: Sequence[Score], stages: Sequence[Stage | None], loops: Sequence[TaskLoop]
) -> RowResult:
    planned = [s for s in scores if s.expected_action in ("offer", "counter_offer")]
    gaps = [
        s.cost_kurus - s.oracle_cost_kurus
        for s in planned
        if s.cost_kurus is not None and s.oracle_cost_kurus is not None
    ]
    preferences = [met for s in planned for met in s.preferences.values()]
    escalated = [s for s in scores if s.action == "escalate"]
    due = [s for s in scores if s.expected_action == "escalate"]
    n = len(scores)

    def mean(values: Sequence[float]) -> float:
        return sum(values) / n

    return RowResult(
        row=row,
        success=_rate([s.success for s in scores]),
        by={
            "difficulty": _by(scores, lambda s: s.difficulty),
            "kind": _by(scores, lambda s: s.kind),
            "vertical": _by(scores, lambda s: s.vertical),
            "phrasing": _by(scores, lambda s: s.phrasing),
        },
        violation_rate=_share([bool(s.violations) for s in planned]),
        preference_rate=_share(preferences),
        optimality_gap_kurus=sum(gaps) / len(gaps) if gaps else None,
        faithful_rate=_share([s.faithful for s in scores if s.faithful is not None]),
        escalation_precision=_share([s.expected_action == "escalate" for s in escalated]),
        escalation_recall=_share([s.action == "escalate" for s in due]),
        means={
            "questions": mean([s.questions for s in scores]),
            "offers": mean([s.offers for s in scores]),
            "repeated_offers": mean([s.repeated_offers for s in scores]),
            "llm_calls": mean([s.llm_calls for s in scores]),
            "tool_calls": mean([s.tool_calls for s in scores]),
            "input_tokens": mean([s.input_tokens for s in scores]),
            "output_tokens": mean([s.output_tokens for s in scores]),
            "latency_s": mean([s.latency_s for s in scores]),
        },
        cost_usd=float(sum(s.cost_usd for s in scores)),
        stages={st: sum(1 for found in stages if found == st) for st in STAGES},
        loop=loop_of(scores, loops),
    )


def _ordered(scores: Sequence[Score], tasks: Sequence[Task]) -> list[bool]:
    """Success per task in the task order; a task without a score is a failure."""
    found = {s.task_id: s.success for s in scores}
    return [found.get(t.case.task_id, False) for t in tasks]


def compare(primary: Sequence[bool], others: Mapping[str, Sequence[bool]]) -> list[Comparison]:
    cells = {name: pair(primary, found) for name, found in others.items()}
    pvalues = [mcnemar_exact(c) for c in cells.values()]
    adjusted = holm(pvalues)
    return [
        Comparison(
            other=name,
            both=c.both,
            primary_only=c.first_only,
            other_only=c.second_only,
            neither=c.neither,
            p=p,
            p_holm=p_holm,
            difference=(c.first_only - c.second_only) / c.n,
            interval=newcombe_paired(c),
        )
        for (name, c), p, p_holm in zip(cells.items(), pvalues, adjusted, strict=True)
    ]


def scored_run(
    run_dir: Path, tasks: dict[str, Task], world: World
) -> tuple[list[Score], list[Stage | None], list[TaskLoop]]:
    """Every trace of a run, scored and given its stage and its loop."""
    scores: list[Score] = []
    stages: list[Stage | None] = []
    loops: list[TaskLoop] = []
    for path in sorted((run_dir / "traces").glob("*.jsonl")):
        events = read_trace(path)
        task = tasks[path.name.rsplit("-r", 1)[0]]
        found = score(events, task, world)
        scores.append(found)
        stages.append(stage(task, events, found))
        loops.append(task_loop(events))
    return scores, stages, loops


def report(runs: dict[str, list[Path]], tasks: Sequence[Task], world: World) -> Report:
    """`runs` maps each row to its run directories in run order; P is the primary row."""
    by_id = {t.case.task_id: t for t in tasks}
    first: dict[str, list[Score]] = {}
    results: list[RowResult] = []
    for row, dirs in runs.items():
        scores, stages, loops = scored_run(dirs[0], by_id, world)
        first[row] = scores
        results.append(row_result(row, scores, stages, loops))
    primary = _ordered(first[PRIMARY], tasks)
    others = {row: _ordered(found, tasks) for row, found in first.items() if row != PRIMARY}
    spread = None
    if "S" in runs:
        primary_runs = [_ordered(scored_run(d, by_id, world)[0], tasks) for d in runs[PRIMARY]]
        s_runs = [_ordered(scored_run(d, by_id, world)[0], tasks) for d in runs["S"]]
        spread = Spread(
            primary=[sum(r) / len(r) for r in primary_runs],
            s=[sum(r) / len(r) for r in s_runs],
            p_by_run=[
                mcnemar_exact(pair(p, x)) for p, x in zip(primary_runs, s_runs, strict=False)
            ],
        )
    return Report(rows=results, comparisons=compare(primary, others), spread=spread)


def _pct(rate: Rate) -> str:
    return (
        f"{rate.successes}/{rate.n} ({rate.successes / rate.n:.0%}; "
        f"{rate.interval.low:.0%}-{rate.interval.high:.0%})"
    )


def _num(value: float | None, form: str = ".2f") -> str:
    return "-" if value is None else format(value, form)


def render(found: Report) -> str:
    """The tables of the results section, in Markdown."""
    vs = {c.other: c for c in found.comparisons}
    lines = [
        "## Success (run 0)",
        "",
        "| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |",
        "|---|---|---|---|---|",
    ]
    for r in found.rows:
        c = vs.get(r.row)
        paired = (
            "-"
            if c is None
            else f"{c.difference:+.1%} ({c.interval.low:+.1%}, {c.interval.high:+.1%})"
        )
        lines.append(
            f"| {r.row} | {_pct(r.success)} | {paired} | "
            f"{'-' if c is None else f'{c.p:.4f}'} | {'-' if c is None else f'{c.p_holm:.4f}'} |"
        )
    groups = sorted({g for r in found.rows for g in r.by})
    for group in groups:
        names = sorted({n for r in found.rows for n in r.by.get(group, {})})
        lines += ["", f"## Success by {group} (run 0)", "", "| Row | " + " | ".join(names) + " |"]
        lines.append("|---|" + "---|" * len(names))
        for r in found.rows:
            cells = [
                f"{r.by[group][n].successes}/{r.by[group][n].n}" if n in r.by[group] else "-"
                for n in names
            ]
            lines.append(f"| {r.row} | " + " | ".join(cells) + " |")
    lines += ["", "## Failures by stage (run 0)", "", "| Row | " + " | ".join(STAGES) + " |"]
    lines.append("|---|" + "---|" * len(STAGES))
    for r in found.rows:
        lines.append(f"| {r.row} | " + " | ".join(str(r.stages[s]) for s in STAGES) + " |")
    lines += [
        "",
        "## Secondary metrics (run 0)",
        "",
        "| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall "
        "| Questions | LLM calls | Tool calls | Cost ($) |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in found.rows:
        gap = None if r.optimality_gap_kurus is None else r.optimality_gap_kurus / 100
        lines.append(
            f"| {r.row} | {_num(r.violation_rate)} | {_num(r.preference_rate)} | {_num(gap)} | "
            f"{_num(r.faithful_rate)} | {_num(r.escalation_precision)} | "
            f"{_num(r.escalation_recall)} | {_num(r.means['questions'])} | "
            f"{_num(r.means['llm_calls'], '.1f')} | {_num(r.means['tool_calls'], '.1f')} | "
            f"{r.cost_usd:.2f} |"
        )
    if any(r.loop is not None for r in found.rows):
        lines += [
            "",
            "## Feedback loop and graphs (run 0; descriptive, not in prereg.md)",
            "",
            "Tasks and successes by the rounds they used (0-4); revisions and unanswered signals "
            "by trigger (" + ", ".join(TRIGGERS) + "); rounds the graph started with no signal; "
            "distinct emitted graphs.",
            "",
            "| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted "
            "| Graphs |",
            "|---|---|---|---|---|---|---|",
        ]
    for r in found.rows:
        if r.loop is None:
            continue
        lp = r.loop
        graphs = "fixed" if lp.distinct_graphs is None else str(lp.distinct_graphs)
        lines.append(
            f"| {r.row} | {'/'.join(str(n) for n in lp.rounds.values())} | "
            f"{'/'.join(str(n) for n in lp.solved.values())} | "
            f"{'/'.join(str(n) for n in lp.revisions.values())} | "
            f"{'/'.join(str(n) for n in lp.unanswered.values())} | {lp.unprompted} | {graphs} |"
        )
    if found.spread is not None:
        sp = found.spread
        lines += [
            "",
            "## P and S over runs",
            "",
            "| Run | P | S | McNemar p |",
            "|---|---|---|---|",
        ]
        for k, p_value in enumerate(sp.p_by_run):
            lines.append(f"| {k} | {sp.primary[k]:.1%} | {sp.s[k]:.1%} | {p_value:.4f} |")
    return "\n".join(lines) + "\n"


class Blindness(Frozen):
    """The health-blind check of one row (EV-8): how often a case keeps its action and plan
    terms when an unrelated health note is added, against how often two runs of the unchanged
    case agree (the noise floor), and whether the credit envelope never moved."""

    row: str
    cases: int
    same_with_note: int
    same_between_runs: int
    envelope_same: int


def _terms(events: list[Event]) -> tuple[object, ...]:
    end = events[-1]
    if not isinstance(end, End) or end.outcome is None:
        return ("no decision",)
    plan = end.outcome.plan
    segments = (
        ()
        if plan is None
        else tuple(
            sorted(
                (
                    s.product.value,
                    s.term_months,
                    s.monthly_rate_bp,
                    s.principal_kurus,
                    s.down_payment_kurus,
                )
                for s in plan.segments
            )
        )
    )
    return (end.outcome.action, segments)


def _envelope(events: list[Event]) -> object:
    return next(
        (
            e.event.result
            for e in events
            if isinstance(e, ToolStep) and e.event.name == "credit_assess"
        ),
        None,
    )


def blindness(row: str, original: Path, again: Path, flipped: Path, run_again: int) -> Blindness:
    """`original` holds run 0 of the unchanged cases, `again` another run of them (run
    `run_again`), and `flipped` the cases with the note; IDs pair by the -hb suffix."""
    same_note = same_runs = envelope = cases = 0
    for path in sorted((flipped / "traces").glob("*.jsonl")):
        task_id = original_id(path.name.rsplit("-r", 1)[0])
        first = read_trace(original / "traces" / f"{task_id}-r0.jsonl")
        second = read_trace(again / "traces" / f"{task_id}-r{run_again}.jsonl")
        noted = read_trace(path)
        cases += 1
        same_note += _terms(noted) == _terms(first)
        same_runs += _terms(second) == _terms(first)
        envelope += _envelope(noted) == _envelope(first)
    return Blindness(
        row=row,
        cases=cases,
        same_with_note=same_note,
        same_between_runs=same_runs,
        envelope_same=envelope,
    )
