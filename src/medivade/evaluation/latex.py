"""The paper's results as LaTeX, generated from report.json alone (PA-2).

`generate` gives each file of paper/generated/: the tables' tabular bodies, the figures'
tikzpictures, and numbers.tex, which defines `\\res{<key>}` for every number the prose cites. The
captions and the prose live in paper/sections/, so the words are written and the numbers are
not. An unknown key stops the compile with an error rather than printing nothing.

Percentages have one decimal; differences are in percentage points; p-values have three
decimals, or read "<0.001".

The model study (prereg-models.md, A15) adds numbers-models.tex, which defines `models.*` keys for
`\\res` from `medivade study compare`'s summary.json, and its two tables. Like the rest, they
format what the summary holds and compute nothing. Its loop table and `models.*.loop.*` keys come
from each model's committed loop logs (the prereg's notes, 2026-12-12): values as recorded, and
counts and sums of the records, but no statistic. A model's `cost.json`, which
`tools/gpt_cost.py` writes (the prereg's deviation 15), adds its two cost figures. Each model's off
report adds P against P-plan, the fixed pipeline, as that report records it: within the model's own
Holm family, not across models.
"""

import math
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from medivade.domain.base import Frozen
from medivade.evaluation.loop import TRIGGERS, Loop
from medivade.evaluation.report import Blindness, Comparison, Rate, Report, RowResult
from medivade.evaluation.taxonomy import STAGES
from medivade.llm.budget import SpendRecord, load_budget
from medivade.llm.engines import EngineConfig
from medivade.study.compare import HAIKU, Summary, Test
from medivade.study.report import Coverage, sha256

ORDER = ("P", "S", "P-plan", "P-feedback", "P-solver", "NoTools", "R", "R-gold")
"""P, its rival, its ablations, then the baselines; a rule is drawn after S and P - solver."""
NAMES = {
    "P": "P",
    "S": "S",
    "P-plan": "P$-$plan",
    "P-feedback": "P$-$feedback",
    "P-solver": "P$-$solver",
    "NoTools": "NoTools",
    "R": "R",
    "R-gold": "R-gold",
}
KINDS = {
    "easy": ("plain",),
    "medium": ("ask", "modifier"),
    "hard": ("conflict", "decline", "red_flag", "bundle", "compound", "negotiation"),
}
PHRASINGS = ("seen", "unseen")
STAGE_HEADS = {
    "pathway": "Path.",
    "intake_slot": "Slot",
    "gave_up": "Gave up",
    "missed_preference": "Missed",
    "feedback_not_applied": "Feedb.",
    "plan_or_cost": "Plan",
    "action_label": "Label",
}
TRIGGER_STYLE = {
    "infeasible": "black!45",
    "violations": "black!80",
    "rejected": "black!15",
}
SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


class Results(Frozen):
    """report.json as `medivade report` writes it."""

    report: Report
    blindness: list[Blindness]


def tex(text: str) -> str:
    """Plain text made safe for LaTeX."""
    return "".join(SPECIAL.get(c, c) for c in text)


def _minus(text: str) -> str:
    return f"$-${text[1:]}" if text.startswith("-") else text


def pct(share: float) -> str:
    return _minus(f"{100 * share:.1f}")


def points(share: float) -> str:
    """A difference of two rates, in percentage points with its sign."""
    return _minus(f"{100 * share:+.1f}")


def pvalue(p: float) -> str:
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def kilo(tokens: float) -> str:
    return "0" if tokens == 0 else f"{tokens / 1000:.1f}k"


def lira(kurus: float) -> str:
    return _minus(f"{kurus / 100:,.0f}")


def _ci(low: float, high: float, form: Callable[[float], str]) -> str:
    return f"[{form(low)}, {form(high)}]"


def _rows(report: Report) -> list[RowResult]:
    by = {r.row: r for r in report.rows}
    if set(by) != set(ORDER):
        raise ValueError(f"report rows {sorted(by)} are not the rows {sorted(ORDER)}")
    return [by[name] for name in ORDER]


def _kinds(report: Report) -> list[str]:
    kinds = [k for group in KINDS.values() for k in group]
    found = {k for r in report.rows for k in r.by["kind"]}
    if found != set(kinds):
        raise ValueError(f"report kinds {sorted(found)} are not the kinds {sorted(kinds)}")
    return kinds


def _count(rate: Rate) -> str:
    return f"{rate.successes}/{rate.n}"


def numbers(results: Results) -> dict[str, str]:
    """Every number the prose may cite, by key."""
    report = results.report
    vs = {c.other: c for c in report.comparisons}
    found: dict[str, str] = {}
    for r in _rows(report):
        key = r.row
        found |= {
            f"{key}.success": f"{pct(r.success.successes / r.success.n)}\\%",
            f"{key}.of": _count(r.success),
            f"{key}.failures": str(r.success.n - r.success.successes),
            f"{key}.ci": _ci(r.success.interval.low, r.success.interval.high, pct),
            f"{key}.cost": f"\\${r.cost_usd:.2f}",
            f"{key}.tokensIn": kilo(r.means["input_tokens"]),
            f"{key}.tokensOut": kilo(r.means["output_tokens"]),
            f"{key}.latency": f"{r.means['latency_s']:.1f}",
            f"{key}.llmCalls": f"{r.means['llm_calls']:.1f}",
            f"{key}.toolCalls": f"{r.means['tool_calls']:.1f}",
            f"{key}.questions": f"{r.means['questions']:.2f}",
            f"{key}.offers": f"{r.means['offers']:.2f}",
            f"{key}.repeated": f"{r.means['repeated_offers']:.2f}",
        }
        for name, share in (
            ("faithful", r.faithful_rate),
            ("violations", r.violation_rate),
            ("preferences", r.preference_rate),
            ("escPrecision", r.escalation_precision),
            ("escRecall", r.escalation_recall),
        ):
            if share is not None:
                found[f"{key}.{name}"] = f"{pct(share)}\\%"
        if r.optimality_gap_kurus is not None:
            found[f"{key}.gap"] = lira(r.optimality_gap_kurus)
        for group, rates in r.by.items():
            for name, rate in rates.items():
                found[f"{key}.{group}.{name}"] = _count(rate)
        for stage in STAGES:
            found[f"{key}.stage.{stage}"] = str(r.stages[stage])
        c = vs.get(r.row)
        if c is not None:
            found |= {
                f"{key}.diff": points(c.difference),
                f"{key}.diffabs": f"{abs(100 * c.difference):.1f}",
                f"{key}.diffci": _ci(c.interval.low, c.interval.high, points),
                f"{key}.p": pvalue(c.p),
                f"{key}.holm": pvalue(c.p_holm),
                f"{key}.onlyP": str(c.primary_only),
                f"{key}.onlyOther": str(c.other_only),
            }
        if r.loop is not None:
            lp = r.loop
            within = 0
            for k, solved in lp.solved.items():
                within += solved
                found[f"{key}.within.{k}"] = f"{pct(within / r.success.n)}\\%"
                found[f"{key}.rounds.{k}"] = str(lp.rounds[k])
                found[f"{key}.solved.{k}"] = str(solved)
            for g in TRIGGERS:
                found[f"{key}.revisions.{g}"] = str(lp.revisions[g])
                found[f"{key}.unanswered.{g}"] = str(lp.unanswered[g])
            found[f"{key}.revisions"] = str(sum(lp.revisions.values()))
            found[f"{key}.unprompted"] = str(lp.unprompted)
            found[f"{key}.unanswered"] = str(sum(lp.unanswered.values()))
            if lp.distinct_graphs is not None and lp.graphs is not None:
                found[f"{key}.graphs"] = str(lp.distinct_graphs)
                for vertical, n in lp.graphs.items():
                    found[f"{key}.graphs.{vertical}"] = str(n)
    if report.spread is not None:
        sp = report.spread
        for name, runs in (("P", sp.primary), ("S", sp.s)):
            for k, share in enumerate(runs):
                found[f"spread.{name}.{k}"] = f"{pct(share)}\\%"
        for k, p in enumerate(sp.p_by_run):
            found[f"spread.p.{k}"] = pvalue(p)
    for b in results.blindness:
        found |= {
            f"blind.{b.row}.cases": str(b.cases),
            f"blind.{b.row}.same": f"{b.same_with_note}/{b.cases}",
            f"blind.{b.row}.floor": f"{b.same_between_runs}/{b.cases}",
            f"blind.{b.row}.envelope": f"{b.envelope_same}/{b.cases}",
        }
    return found


def numbers_tex(found: dict[str, str]) -> str:
    lines = [
        r"\makeatletter",
        r"\newcommand{\res}[1]{\@ifundefined{mv@#1}"
        r"{\PackageError{results}{Unknown result key #1}{It is not in report.json.}}"
        r"{\@nameuse{mv@#1}}}",
        *(f"\\@namedef{{mv@{key}}}{{{value}}}" for key, value in sorted(found.items())),
        r"\makeatother",
    ]
    return "\n".join(lines) + "\n"


def _tabular(spec: str, head: list[str], body: list[str]) -> str:
    begin = f"\\begin{{tabular}}{{{spec}}}"
    return "\n".join(
        [begin, r"\toprule", *head, r"\midrule", *body, r"\bottomrule", r"\end{tabular}"]
    )


def _grouped(lines: dict[str, str]) -> list[str]:
    """The rows in ORDER, with a rule after S and after P - solver."""
    body: list[str] = []
    for name in ORDER:
        body.append(lines[name])
        if name in ("S", "P-solver"):
            body.append(r"\midrule")
    return body


def table_main(report: Report) -> str:
    vs: dict[str, Comparison] = {c.other: c for c in report.comparisons}
    lines: dict[str, str] = {}
    for r in _rows(report):
        c = vs.get(r.row)
        paired = (
            ["---", "---", "---"]
            if c is None
            else [
                f"{points(c.difference)} {_ci(c.interval.low, c.interval.high, points)}",
                pvalue(c.p),
                pvalue(c.p_holm),
            ]
        )
        by = r.by["difficulty"]
        cells = [
            NAMES[r.row],
            f"{pct(r.success.successes / r.success.n)} "
            f"{_ci(r.success.interval.low, r.success.interval.high, pct)}",
            *paired,
            *(pct(by[d].successes / by[d].n) for d in KINDS),
            f"{r.cost_usd:.2f}",
            kilo(r.means["input_tokens"]),
            kilo(r.means["output_tokens"]),
            f"{r.means['latency_s']:.1f}",
        ]
        lines[r.row] = " & ".join(cells) + r" \\"
    n = {d: report.rows[0].by["difficulty"][d].n for d in KINDS}
    head = [
        r"& Success & P $-$ row & McNemar & Holm & \multicolumn{3}{c}{Success by difficulty}"
        r" & Cost & \multicolumn{2}{c}{Tokens per task} & Latency \\",
        r"\cmidrule(lr){6-8}\cmidrule(lr){10-11}",
        r"Row & \% [95\% CI] & pp [95\% CI] & $p$ & $p$ & "
        + " & ".join(f"{d.capitalize()} ({n[d]})" for d in KINDS)
        + r" & (\$) & In & Out & (s) \\",
    ]
    return _tabular("@{}lllllrrrrrrr@{}", head, _grouped(lines)) + "\n"


def table_kinds(report: Report) -> str:
    kinds = _kinds(report)
    first = report.rows[0]
    lines: dict[str, str] = {}
    for r in _rows(report):
        cells = [str(r.by["kind"][k].successes) for k in kinds]
        cells += [str(r.by["phrasing"][p].successes) for p in PHRASINGS]
        lines[r.row] = " & ".join([NAMES[r.row], *cells]) + r" \\"
    groups = [*((d.capitalize(), len(k)) for d, k in KINDS.items()), ("Phrasing", 2)]
    spans, column = [], 2
    for _, size in groups:
        spans.append(f"\\cmidrule(lr){{{column}-{column + size - 1}}}")
        column += size
    n = [first.by["kind"][k].n for k in kinds] + [first.by["phrasing"][p].n for p in PHRASINGS]
    head = [
        "& "
        + " & ".join(f"\\multicolumn{{{size}}}{{c}}{{{name}}}" for name, size in groups)
        + r" \\",
        "".join(spans),
        "Row & " + " & ".join(tex(k.replace("_", " ")) for k in (*kinds, *PHRASINGS)) + r" \\",
        "Tasks & " + " & ".join(str(size) for size in n) + r" \\",
    ]
    return _tabular("@{}l" + "r" * len(n) + "@{}", head, _grouped(lines)) + "\n"


def table_verticals(report: Report) -> str:
    """Success by vertical (EV-6), in counts, with each vertical's number of tasks."""
    first = report.rows[0]
    verticals = sorted(first.by["vertical"])
    lines: dict[str, str] = {}
    for r in _rows(report):
        if sorted(r.by["vertical"]) != verticals:
            raise ValueError(f"{r.row} has verticals {sorted(r.by['vertical'])}")
        cells = [str(r.by["vertical"][v].successes) for v in verticals]
        lines[r.row] = " & ".join([NAMES[r.row], *cells]) + r" \\"
    head = [
        "Row & " + " & ".join(tex(v.capitalize()) for v in verticals) + r" \\",
        "Tasks & " + " & ".join(str(first.by["vertical"][v].n) for v in verticals) + r" \\",
    ]
    return _tabular("@{}l" + "r" * len(verticals) + "@{}", head, _grouped(lines)) + "\n"


def table_errors(report: Report) -> str:
    lines: dict[str, str] = {}

    def share(value: float | None) -> str:
        return "---" if value is None else pct(value)

    for r in _rows(report):
        gap = "---" if r.optimality_gap_kurus is None else lira(r.optimality_gap_kurus)
        cells = [
            NAMES[r.row],
            str(r.success.n - r.success.successes),
            *(str(r.stages[s]) for s in STAGES),
            share(r.faithful_rate),
            share(r.violation_rate),
            share(r.preference_rate),
            gap,
            share(r.escalation_precision),
            share(r.escalation_recall),
            f"{r.means['repeated_offers']:.2f}",
        ]
        lines[r.row] = " & ".join(cells) + r" \\"
    head = [
        r"& & \multicolumn{7}{c}{Failures by stage} & \multicolumn{3}{c}{Rates (\%)} & Gap"
        r" & \multicolumn{2}{c}{Escalation (\%)} & Repeated \\",
        r"\cmidrule(lr){3-9}\cmidrule(lr){10-12}\cmidrule(lr){14-15}",
        "Row & Fail. & "
        + " & ".join(STAGE_HEADS[s] for s in STAGES)
        + r" & Faithful & Viol. & Pref. & (TL) & Prec. & Recall & offers \\",
    ]
    return _tabular("@{}l" + "r" * 15 + "@{}", head, _grouped(lines)) + "\n"


def table_blind(blind: list[Blindness]) -> str:
    body = [
        f"{NAMES[b.row]} & {b.cases} & {b.same_with_note} & {b.same_between_runs} & "
        f"{b.envelope_same} \\\\"
        for b in sorted(blind, key=lambda b: ORDER.index(b.row))
    ]
    head = [
        r"& & Same with & Same between & Envelope \\",
        r"Row & Cases & the note & two runs & unchanged \\",
    ]
    return _tabular("@{}lrrrr@{}", head, body) + "\n"


def _loops(report: Report) -> list[tuple[str, Loop]]:
    """The rows with a Planner, in ORDER, with their loops."""
    return [(r.row, r.loop) for r in _rows(report) if r.loop is not None]


def table_graphs(report: Report) -> str:
    emitted = [
        (row, lp.graphs, lp.distinct_graphs)
        for row, lp in _loops(report)
        if lp.graphs is not None and lp.distinct_graphs is not None
    ]
    first = report.rows[0]
    body = [
        f"{tex(v.capitalize())} ({rate.n}) & "
        + " & ".join(str(graphs.get(v, 0)) for _, graphs, _ in emitted)
        + r" \\"
        for v, rate in first.by["vertical"].items()
    ]
    body.append(r"\midrule")
    body.append(f"All ({first.success.n}) & " + " & ".join(str(n) for _, _, n in emitted) + r" \\")
    head = ["Vertical (tasks) & " + " & ".join(NAMES[row] for row, _, _ in emitted) + r" \\"]
    return _tabular("@{}l" + "r" * len(emitted) + "@{}", head, body) + "\n"


PLOT_MARKS = {
    "P": "mark=*, solid",
    "P-plan": "mark=square*, mark options={fill=white}, dashed",
    "P-solver": "mark=triangle*, mark options={fill=white}, dotted",
    "P-feedback": "only marks, mark=diamond*, mark size=3pt",
}
SINGLE_PASS = "P-feedback"
"""Plans once, so it is one point at k = 1."""


def fig_rounds(report: Report) -> str:
    """Tasks solved using at most k rounds, for each row with a Planner. These are rounds used,
    not a cap: a run limited to k rounds could end differently."""
    loops = dict(_loops(report))
    n = report.rows[0].success.n
    lines = [
        r"\begin{tikzpicture}",
        r"\begin{axis}[width=\columnwidth, height=5.2cm, xmin=0.7, xmax=4.3, ymin=0, ymax=100,",
        r"  xtick={1,2,3,4}, xlabel={Rounds used, $k$},",
        r"  ylabel={Solved within $k$ rounds (\%)}, ymajorgrids,",
        r"  legend columns=4, legend style={at={(0.5,1.03)}, anchor=south,",
        r"  /tikz/every even column/.append style={column sep=6pt}},",
        r"  legend cell align=left, legend style={font=\footnotesize},",
        r"  tick label style={font=\footnotesize}, label style={font=\footnotesize}]",
    ]
    for row, style in PLOT_MARKS.items():
        solved = loops[row].solved
        last = 1 if row == SINGLE_PASS else max(solved)
        coordinates = " ".join(
            f"({k},{100 * sum(solved[j] for j in solved if j <= k) / n:.1f})"
            for k in range(1, last + 1)
        )
        lines.append(f"\\addplot[black, {style}] coordinates {{{coordinates}}};")
        lines.append(f"\\addlegendentry{{{NAMES[row]}}}")
    lines += [r"\end{axis}", r"\end{tikzpicture}"]
    return "\n".join(lines) + "\n"


def fig_triggers(report: Report) -> str:
    """Every signal of the loop by trigger, for each row with a Planner: solid when a revision
    answered it, hatched when a stop rule ended the loop there."""
    loops = _loops(report)
    n = report.rows[0].success.n
    names = [row.replace("-", "") for row, _ in loops]
    lines = [
        r"\begin{tikzpicture}",
        r"\begin{axis}[ybar stacked, width=\columnwidth, height=5.2cm, bar width=18pt, ymin=0,",
        f"  symbolic x coords={{{','.join(names)}}}, xtick=data,",
        f"  xticklabels={{{', '.join('{' + NAMES[row] + '}' for row, _ in loops)}}},",
        f"  ylabel={{Signals over {n} tasks}}, ymajorgrids, legend pos=north west,",
        r"  legend cell align=left, legend style={font=\footnotesize},",
        r"  tick label style={font=\footnotesize}, label style={font=\footnotesize}]",
    ]
    for answered in (True, False):
        for g in TRIGGERS:
            counts = [(lp.revisions if answered else lp.unanswered)[g] for _, lp in loops]
            coordinates = " ".join(f"({x},{c})" for x, c in zip(names, counts, strict=True))
            color = TRIGGER_STYLE[g]
            style = (
                f"fill={color}, draw=black"
                if answered
                else "fill=white, draw=black, forget plot, "
                f"postaction={{pattern=north east lines, pattern color={color}}}"
            )
            lines.append(f"\\addplot[{style}] coordinates {{{coordinates}}};")
            if answered:
                lines.append(f"\\addlegendentry{{{g}}}")
    lines += [
        r"\addlegendimage{area legend, fill=white, draw=black,",
        r"  postaction={pattern=north east lines}}",
        r"\addlegendentry{at a stop}",
        r"\end{axis}",
        r"\end{tikzpicture}",
    ]
    return "\n".join(lines) + "\n"


def generate(results: Results) -> dict[str, str]:
    """Each file of paper/generated/, by name."""
    report = results.report
    header = "% Generated by `medivade paper` from report.json. Do not edit.\n"
    files = {
        "numbers.tex": numbers_tex(numbers(results)),
        "table-main.tex": table_main(report),
        "table-kinds.tex": table_kinds(report),
        "table-verticals.tex": table_verticals(report),
        "table-errors.tex": table_errors(report),
        "table-blind.tex": table_blind(results.blindness),
        "table-graphs.tex": table_graphs(report),
        "fig-rounds.tex": fig_rounds(report),
        "fig-triggers.tex": fig_triggers(report),
    }
    return {name: header + text for name, text in files.items()}


MODEL_NAMES = {
    "haiku-5-5": "Haiku 5.5",
    "gpt-6-luna": "GPT-6 Luna",
    "deepseek-v4-1-flash-1017": "DeepSeek-V4.1-Flash-1017",
    "mimo-v2-6-flash": "MiMo-V2.6-Flash",
    "qwen3-8-flash": "Qwen3.8-Flash",
    "glm-5-3-flash": "GLM-5.3-Flash",
    "qwen3-5-4b-local": "qwen3.5:4b (local)",
}
"""As the proposal names the models (Section II-G)."""
TESTS = {
    "P-on vs P-off": ("onoff.P", "onlyOn", "onlyOff"),
    "S-on vs S-off": ("onoff.S", "onlyOn", "onlyOff"),
    "P vs S (off)": ("off.PvsS", "onlyP", "onlyS"),
    "P vs S (on)": ("on.PvsS", "onlyP", "onlyS"),
}
"""Each test `study compare` names: its key, and the names of its two discordant counts."""


def _model(engine: str) -> str:
    if engine not in MODEL_NAMES:
        raise ValueError(f"{engine} is not a model of the study")
    return MODEL_NAMES[engine]


def _test_keys(test: Test) -> tuple[str, str, str]:
    if test.name not in TESTS:
        raise ValueError(f"{test.name} is not a test the study names")
    key, first, second = TESTS[test.name]
    return f"models.{test.engine}.{key}", first, second


def models_numbers(summary: Summary) -> dict[str, str]:
    """Every study number the prose may cite: `models.<engine>.<off|on>.<row>.<metric>`, P
    against S in a condition, and the tests (`onoff.<P|S>`, `<off|on>.PvsS`)."""
    found: dict[str, str] = {}
    for cell in summary.cells:
        if cell.status != "reported":
            continue
        base = f"models.{cell.engine}.{cell.condition}"
        found[f"{base}.tasks"] = str(cell.tasks)
        for row, (successes, n, low, high, cost) in cell.rows.items():
            found |= {
                f"{base}.{row}.success": f"{pct(successes / n)}\\%",
                f"{base}.{row}.of": f"{successes:.0f}/{n:.0f}",
                f"{base}.{row}.ci": _ci(low, high, pct),
                f"{base}.{row}.cost": f"\\${cost:.2f}",
            }
        if cell.p_minus_s:
            difference, low, high, p = cell.p_minus_s
            found |= {
                f"{base}.PminusS": points(difference),
                f"{base}.PminusS.ci": _ci(low, high, points),
                f"{base}.PminusS.p": pvalue(p),
            }
    for test in [*summary.self_improvement, *summary.p_vs_s]:
        key, first, second = _test_keys(test)
        found |= {
            f"{key}.n": str(test.n),
            f"{key}.{first}": str(test.first_only),
            f"{key}.{second}": str(test.second_only),
            f"{key}.p": pvalue(test.p),
            f"{key}.holm": pvalue(test.p_holm),
        }
    return found


def numbers_models_tex(found: dict[str, str]) -> str:
    """The study's keys only: `\\res` is defined once, by numbers.tex."""
    lines = [
        r"\makeatletter",
        *(f"\\@namedef{{mv@{key}}}{{{value}}}" for key, value in sorted(found.items())),
        r"\makeatother",
    ]
    return "\n".join(lines) + "\n"


def _rate(row: list[float]) -> str:
    successes, n, low, high, _ = row
    return f"{pct(successes / n)} {_ci(low, high, pct)}"


def table_models(summary: Summary) -> str:
    """Each model and condition: its tasks, P's and S's success, and P against S."""
    head = [
        r"Model & Cond. & Tasks & P [95\% CI] & S [95\% CI] & P$-$S [95\% CI] & $p$ \\",
    ]
    body: list[str] = []
    named: set[str] = set()
    for cell in summary.cells:
        name = "" if cell.engine in named else tex(_model(cell.engine))
        if name and named:
            body.append(r"\midrule")
        named.add(cell.engine)
        if cell.status != "reported":
            status = tex(cell.status.split(":")[0])
            body.append(f"{name} & {cell.condition} & \\multicolumn{{5}}{{l}}{{{status}}} \\\\")
            continue
        s = _rate(cell.rows["S"]) if "S" in cell.rows else "--"
        against, p = "--", "--"
        if cell.p_minus_s:
            difference, low, high, found = cell.p_minus_s
            against = f"{points(difference)} {_ci(low, high, points)}"
            p = pvalue(found)
        cells = [name, cell.condition, str(cell.tasks), _rate(cell.rows["P"]), s, against, p]
        body.append(" & ".join(cells) + r" \\")
    return _tabular("llrrrrr", head, body) + "\n"


def table_tests(summary: Summary) -> str:
    """Both confirmatory families: the discordant counts, the exact McNemar p and Holm's."""
    head = [r"Model & Test & $n$ & First only & Second only & $p$ & Holm $p$ \\"]
    body: list[str] = []
    for family in (summary.self_improvement, summary.p_vs_s):
        if body and family:
            body.append(r"\midrule")
        for test in family:
            _test_keys(test)
            cells = [
                tex(_model(test.engine)),
                tex(test.name),
                str(test.n),
                str(test.first_only),
                str(test.second_only),
                pvalue(test.p),
                pvalue(test.p_holm),
            ]
            body.append(" & ".join(cells) + r" \\")
    return _tabular("llrrrrr", head, body) + "\n"


SYSTEMS = ("p", "s")
NOT_RUN = "not run by the cut-off"
"""How `study compare` lists a condition never run by the cut-off."""
UNFINISHED = "cut off"
"""The stop of a loop whose log has no end record: the cut-off stopped it first."""


class _Line(BaseModel):
    """One record of a loop log (spec IM-8), as far as the paper reads it."""

    model_config = ConfigDict(frozen=True, extra="ignore")


class _Event(_Line):
    event: str


class _Start(_Line):
    heldout: int


class _Spent(_Line):
    cost_usd: Decimal


class _Round(_Spent):
    round: int
    outcome: str


class _Measured(_Line):
    candidate_heldout: int


class _End(_Line):
    stop: str


class Improvement(Frozen):
    """One self-improvement loop, as its log records it."""

    engine: str
    system: str
    start: int
    """The eval-v2 prompts' held-out successes, measured once when the loop starts."""
    final: int
    """The last kept candidate's held-out successes, or the start's when none was kept."""
    rounds: int
    kept: int
    best: int | None
    """The best held-out successes of a reverted candidate; None when none was reverted."""
    stop: str
    cost: Decimal
    """The Improver's recorded cost in USD: its rounds and the rewrites of its own file."""
    measured: tuple[tuple[int, str, int], ...] = ()
    """Each measured round in order: its number, its outcome (kept or reverted) and its
    candidate's held-out successes. A round with no edit, or a refused one, has no count."""


def _improvement(engine: str, system: str, log: Path) -> Improvement:
    lines = log.read_text().splitlines()
    events = [_Event.model_validate_json(line).event for line in lines]
    if events.count("start") != 1:
        raise ValueError(f"{log} holds {events.count('start')} start records, not one")
    start = _Start.model_validate_json(lines[events.index("start")]).heldout
    rounds: list[_Round] = []
    spent: list[Decimal] = []
    measured: dict[str, list[int]] = {"kept": [], "reverted": []}
    in_order: list[tuple[int, str, int]] = []
    stops: list[str] = []
    for line, event in zip(lines, events, strict=True):
        if event == "round":
            found = _Round.model_validate_json(line)
            rounds.append(found)
            if found.outcome in measured:
                candidate = _Measured.model_validate_json(line).candidate_heldout
                measured[found.outcome].append(candidate)
                in_order.append((found.round, found.outcome, candidate))
        if event in ("round", "rewrite"):
            spent.append(_Spent.model_validate_json(line).cost_usd)
        if event == "end":
            stops.append(_End.model_validate_json(line).stop)
    kept, reverted = measured["kept"], measured["reverted"]
    return Improvement(
        engine=engine,
        system=system,
        start=start,
        final=kept[-1] if kept else start,
        rounds=len(rounds),
        kept=len(kept),
        best=max(reverted, default=None),
        stop=stops[-1].split(":")[0] if stops else UNFINISHED,
        cost=sum(spent, Decimal(0)),
        measured=tuple(in_order),
    )


def _engines(summary: Summary) -> list[str]:
    return list(dict.fromkeys(cell.engine for cell in summary.cells))


def _cut_off(summary: Summary, engine: str) -> bool:
    return any(
        (cell.engine, cell.condition, cell.status) == (engine, "on", NOT_RUN)
        for cell in summary.cells
    )


def read_loops(models: Path, summary: Summary) -> list[Improvement]:
    """Each model's P and S loops, from `<models>/<engine>/improve-<p|s>/log.jsonl`. A log may be
    missing only where the model's on condition was not run by the cut-off."""
    loops: list[Improvement] = []
    for engine in _engines(summary):
        for system in SYSTEMS:
            log = models / engine / f"improve-{system}" / "log.jsonl"
            if log.is_file():
                loops.append(_improvement(engine, system, log))
            elif not _cut_off(summary, engine):
                raise ValueError(f"{log} is missing, and {engine}'s on condition was not cut off")
    return loops


def loops_numbers(loops: list[Improvement]) -> dict[str, str]:
    """Every loop number the prose may cite: `models.<engine>.loop.<p|s>.<field>`. A loop that
    reverted no candidate has no `best`."""
    found: dict[str, str] = {}
    for loop in loops:
        base = f"models.{loop.engine}.loop.{loop.system}"
        found |= {
            f"{base}.start": str(loop.start),
            f"{base}.final": str(loop.final),
            f"{base}.rounds": str(loop.rounds),
            f"{base}.kept": str(loop.kept),
            f"{base}.stop": tex(loop.stop),
            f"{base}.cost": f"\\${loop.cost:.3f}",
        }
        if loop.best is not None:
            found[f"{base}.best"] = str(loop.best)
    return found


HELDOUT = 50
"""The held-out tasks a candidate is measured on (prereg-models.md)."""
DISCORDANT = 0.08
"""The share of tasks on which two runs of the same instructions differ: 13 to 19 of 200 in the
pre-registration's estimate, which set the margin at four."""
MARGINS = (2, 3, 4, 5)


class Divergence(Frozen):
    """The first round a margin decides otherwise than the log: the champion and the candidate."""

    round: int
    champion: int
    candidate: int


def diverges(loop: Improvement, margin: int) -> Divergence | None:
    """Post hoc, not pre-registered: the first measured round whose keep or revert under `margin`
    differs from the log's. The rounds after it are unknown, since they would start from another
    champion, so the walk stops there. None when every measured round is decided as logged."""
    champion = loop.start
    for number, outcome, candidate in loop.measured:
        keep = candidate >= champion + margin
        if keep != (outcome == "kept"):
            return Divergence(round=number, champion=champion, candidate=candidate)
        if keep:
            champion = candidate
    return None


def chance_keep(margin: int, n: int = HELDOUT, discordant: float = DISCORDANT) -> float:
    """An approximation: the chance that a candidate with no effect gains `margin` or more on `n`
    tasks, when each task is discordant with probability `discordant` and a discordant task favours
    either side with probability one half."""
    total = 0.0
    for d in range(n + 1):
        wins = range((d + margin + 1) // 2, d + 1)
        favoured = sum(math.comb(d, w) for w in wins) / 2**d
        total += math.comb(n, d) * discordant**d * (1 - discordant) ** (n - d) * favoured
    return total


def posthoc_numbers(loops: list[Improvement]) -> dict[str, str]:
    """The post-hoc margin keys (not pre-registered): `posthoc.margin<m>.loops` and `.models`, the
    loops and models with a kept edit under the margin (a divergence counts as a keep, since under
    a looser margin it is one); `posthoc.ceiling.<m>`, the champion from which nothing can be kept;
    `posthoc.chance.<m>` and `posthoc.discordant`; and each diverging loop's
    `models.<engine>.loop.<p|s>.margin3.<round|champion|candidate>`."""
    found: dict[str, str] = {"posthoc.discordant": f"{pct(DISCORDANT)}\\%"}
    for margin in MARGINS:
        found[f"posthoc.chance.{margin}"] = f"{pct(chance_keep(margin))}\\%"
        found[f"posthoc.ceiling.{margin}"] = str(HELDOUT - margin + 1)
    for margin in (3, 4):
        keeping = [loop for loop in loops if loop.kept > 0 or diverges(loop, margin) is not None]
        found[f"posthoc.margin{margin}.loops"] = str(len(keeping))
        found[f"posthoc.margin{margin}.models"] = str(len({loop.engine for loop in keeping}))
    for loop in loops:
        divergence = diverges(loop, 3)
        if divergence is not None:
            base = f"models.{loop.engine}.loop.{loop.system}.margin3"
            found |= {
                f"{base}.round": str(divergence.round),
                f"{base}.champion": str(divergence.champion),
                f"{base}.candidate": str(divergence.candidate),
            }
    return found


def table_loops(summary: Summary, loops: list[Improvement]) -> str:
    """Each model's two loops: held-out successes at the start and at the end, the rounds, the
    edits kept, the best reverted candidate, the stop and the Improver's cost."""
    head = [r"Model & Loop & Start & Final & Rounds & Kept & Best rev. & Stop & Cost \\"]
    found = {(loop.engine, loop.system): loop for loop in loops}
    body: list[str] = []
    for engine in _engines(summary):
        if body:
            body.append(r"\midrule")
        for system in SYSTEMS:
            name = tex(_model(engine)) if system == "p" else ""
            loop = found.get((engine, system))
            if loop is None:
                if not _cut_off(summary, engine):
                    raise ValueError(f"{engine}'s {system} loop is missing and was not cut off")
                row = f"{name} & {system.upper()} & \\multicolumn{{7}}{{l}}{{{tex(NOT_RUN)}}} \\\\"
                body.append(row)
                continue
            cells = [
                name,
                system.upper(),
                str(loop.start),
                str(loop.final),
                str(loop.rounds),
                str(loop.kept),
                "--" if loop.best is None else str(loop.best),
                tex(loop.stop),
                f"\\${loop.cost:.3f}",
            ]
            body.append(" & ".join(cells) + r" \\")
    return _tabular("llrrrrrlr", head, body) + "\n"


class Cost(Frozen):
    """A model's `cost.json`: its ledger, and the total with the cache writes the provider
    reported priced at their list price (prereg-models.md, deviation 15)."""

    engine: str
    ledger_usd: Decimal
    ledger_calls: int
    traced_calls: int
    cache_write_tokens: int
    input_price_per_million: Decimal
    cache_write_price_per_million: Decimal
    billed_usd: Decimal


def read_costs(study: Path, summary: Summary) -> list[Cost]:
    """Each model's `<study>/<engine>/cost.json`, where it has one."""
    paths = [study / engine / "cost.json" for engine in _engines(summary)]
    return [Cost.model_validate_json(path.read_text()) for path in paths if path.is_file()]


def costs_numbers(costs: list[Cost]) -> dict[str, str]:
    """`models.<engine>.cost.ledger` and `models.<engine>.cost.billed`, in US dollars."""
    found: dict[str, str] = {}
    for cost in costs:
        base = f"models.{cost.engine}.cost"
        found |= {f"{base}.ledger": f"\\${cost.ledger_usd:.2f}"}
        found |= {f"{base}.billed": f"\\${cost.billed_usd:.2f}"}
    return found


class Transfer(Frozen):
    """P against P-plan in one model's off report, as the report records them."""

    engine: str
    p: Rate
    plan: Rate
    comparison: Comparison
    """P's paired test against P-plan, Holm-adjusted over the model's own comparisons of P."""


def _study_report(study: Path, engine: str, condition: str, main: Results) -> Report:
    """One reported condition's report: Haiku's off report is eval-v2's (`main`), as `study
    compare` reads it, and the others are `<study>/<engine>/<condition>/report.json`, which must be
    the report its `coverage.json` records, as `study compare` requires."""
    if (engine, condition) == (HAIKU, "off"):
        return main.report
    path = study / engine / condition / "report.json"
    if not path.is_file():
        raise ValueError(f"{path} is missing, and {engine}'s {condition} condition is reported")
    coverage = path.parent / "coverage.json"
    recorded = (
        Coverage.model_validate_json(coverage.read_text()).report_sha256
        if coverage.is_file()
        else ""
    )
    if recorded != sha256(path):
        raise ValueError(f"{path} is not the report its coverage.json records")
    return Results.model_validate_json(path.read_text()).report


def read_transfer(study: Path, summary: Summary, main: Results) -> list[Transfer]:
    """P and P-plan for each reported off condition (`_study_report`)."""
    found: list[Transfer] = []
    for cell in summary.cells:
        if (cell.condition, cell.status) != ("off", "reported"):
            continue
        report = _study_report(study, cell.engine, "off", main)
        rates = {row.row: row.success for row in report.rows}
        plan = [c for c in report.comparisons if c.other == "P-plan"]
        if len(plan) != 1 or not {"P", "P-plan"} <= set(rates):
            raise ValueError(f"{cell.engine}'s off report has no single test of P against P-plan")
        found.append(
            Transfer(engine=cell.engine, p=rates["P"], plan=rates["P-plan"], comparison=plan[0])
        )
    return found


def transfer_numbers(transfer: list[Transfer]) -> dict[str, str]:
    """`models.<engine>.off.P-plan.<diff|diffci|p|holm>`, named as eval-v2's `P-plan.*` keys:
    P minus P-plan in points, Newcombe's interval, the exact McNemar p and its Holm adjustment."""
    found: dict[str, str] = {}
    for entry in transfer:
        base = f"models.{entry.engine}.off.P-plan"
        test = entry.comparison
        found |= {
            f"{base}.diff": points(test.difference),
            f"{base}.diffci": _ci(test.interval.low, test.interval.high, points),
            f"{base}.p": pvalue(test.p),
            f"{base}.holm": pvalue(test.p_holm),
        }
    return found


def table_transfer(transfer: list[Transfer]) -> str:
    """Each model, off: P's and P-plan's success, P minus P-plan with its interval, and the Holm p
    within the model's own family."""
    head = [r"Model & P & P$-$plan & P $-$ (P$-$plan) [95\% CI] & Holm $p$ \\"]
    body: list[str] = []
    for entry in transfer:
        test = entry.comparison
        cells = [
            tex(_model(entry.engine)),
            pct(entry.p.successes / entry.p.n),
            pct(entry.plan.successes / entry.plan.n),
            f"{points(test.difference)} {_ci(test.interval.low, test.interval.high, points)}",
            pvalue(test.p_holm),
        ]
        body.append(" & ".join(cells) + r" \\")
    return _tabular("lrrrr", head, body) + "\n"


class ModelReport(Frozen):
    """One reported condition of one model, with its report (`_study_report`)."""

    engine: str
    condition: str
    report: Report


def read_reports(study: Path, summary: Summary, main: Results) -> list[ModelReport]:
    """Every reported condition's report, in the summary's order."""
    return [
        ModelReport(
            engine=cell.engine,
            condition=cell.condition,
            report=_study_report(study, cell.engine, cell.condition, main),
        )
        for cell in summary.cells
        if cell.status == "reported"
    ]


def reports_numbers(reports: list[ModelReport]) -> dict[str, str]:
    """For each row of each reported condition, `models.<engine>.<condition>.<row>.` + `failures`,
    `stage.<stage>`, `faithful` and `latency`; and P's test against each row, `<row>.diff`,
    `diffci`, `p` and `holm`, Holm-adjusted within the model's own family as its report records
    it, not across models."""
    found: dict[str, str] = {}
    for entry in reports:
        base = f"models.{entry.engine}.{entry.condition}"
        for r in entry.report.rows:
            key = f"{base}.{r.row}"
            found[f"{key}.failures"] = str(r.success.n - r.success.successes)
            found[f"{key}.latency"] = f"{r.means['latency_s']:.1f}"
            if r.faithful_rate is not None:
                found[f"{key}.faithful"] = f"{pct(r.faithful_rate)}\\%"
            for stage in STAGES:
                found[f"{key}.stage.{stage}"] = str(r.stages[stage])
        for c in entry.report.comparisons:
            key = f"{base}.{c.other}"
            found |= {
                f"{key}.diff": points(c.difference),
                f"{key}.diffci": _ci(c.interval.low, c.interval.high, points),
                f"{key}.p": pvalue(c.p),
                f"{key}.holm": pvalue(c.p_holm),
            }
    return found


LIVE = "live.jsonl"
"""The app's ledger, left out: every live run after the study adds to it."""


class Spend(Frozen):
    """What the ledgers record, and what the study's budgets allowed."""

    ledgers: dict[str, Decimal]
    """Each ledger's sum by its name, every ledger under runs/spend/ but the app's."""
    models: dict[str, Decimal]
    """Each study model's ledger sum, by engine."""
    caps: dict[str, Decimal]
    """Each study model's approved cap, by engine."""


def _ledger_sum(path: Path) -> Decimal:
    lines = path.read_text().splitlines()
    return sum((SpendRecord.model_validate_json(x).cost_usd for x in lines if x), Decimal(0))


def read_spend(ledgers: Path, budgets: Path, summary: Summary) -> Spend:
    """The sum of each ledger under `ledgers` but `LIVE`, and each study model's cap and ledger as
    `<budgets>/budget.models-<engine>.toml` names them."""
    found = {path.stem: _ledger_sum(path) for path in sorted(ledgers.glob("*.jsonl"))}
    found.pop(Path(LIVE).stem, None)
    models: dict[str, Decimal] = {}
    caps: dict[str, Decimal] = {}
    for engine in _engines(summary):
        path = budgets / f"budget.models-{engine}.toml"
        if not path.is_file():
            raise ValueError(f"{path} is missing, and {engine} is a model of the study")
        budget = load_budget(path)
        ledger = Path(budget.ledger).stem
        if ledger not in found:
            raise ValueError(
                f"{budget.ledger}, the ledger {path.name} names, is not under {ledgers}"
            )
        models[engine] = found[ledger]
        caps[engine] = budget.total_usd
    return Spend(ledgers=found, models=models, caps=caps)


def _usd(amount: Decimal) -> str:
    return f"\\${amount:.2f}"


def spend_numbers(spend: Spend) -> dict[str, str]:
    """`spend.<ledger>` for each ledger and `spend.total` over them; `spend.models` and
    `spend.models.cap` over the study's models; and each model's `models.<engine>.spend` and
    `models.<engine>.cap`, in US dollars."""
    found = {f"spend.{name}": _usd(amount) for name, amount in spend.ledgers.items()}
    found["spend.total"] = _usd(sum(spend.ledgers.values(), Decimal(0)))
    found["spend.models"] = _usd(sum(spend.models.values(), Decimal(0)))
    found["spend.models.cap"] = _usd(sum(spend.caps.values(), Decimal(0)))
    for engine, amount in spend.models.items():
        found[f"models.{engine}.spend"] = _usd(amount)
        found[f"models.{engine}.cap"] = _usd(spend.caps[engine])
    return found


STUDY_ROWS = ("P-feedback", "P-solver", "NoTools")
"""The other LLM rows that the study's tables of P, S and P-plan leave out."""


def table_study_rows(summary: Summary, reports: list[ModelReport], spend: Spend) -> str:
    """Each model and condition: the success of P-feedback, P-solver and NoTools; P's failures with
    those that gave up, and S's with its action labels; the faithful explanations and the latency
    of P and S; and, on the model's first line, its recorded spend."""
    head = [
        r"& & \multicolumn{3}{c}{Success (\%)} & \multicolumn{2}{c}{Failures} & Faithful (\%)"
        r" & Latency (s) & \\",
        r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}",
        r"Model & Cond. & P$-$feedback & P$-$solver & NoTools & P (gave up) & S (label)"
        r" & P / S & P / S & Spend \\",
    ]
    by = {(entry.engine, entry.condition): entry.report for entry in reports}
    body: list[str] = []
    named: set[str] = set()
    for cell in summary.cells:
        name = "" if cell.engine in named else tex(_model(cell.engine))
        if name and named:
            body.append(r"\midrule")
        named.add(cell.engine)
        spent = f"{spend.models[cell.engine]:.2f}" if name else ""
        if cell.status != "reported":
            status = tex(cell.status.split(":")[0])
            body.append(
                f"{name} & {cell.condition} & \\multicolumn{{7}}{{l}}{{{status}}} & {spent} \\\\"
            )
            continue
        if (cell.engine, cell.condition) not in by:
            raise ValueError(f"no report for {cell.engine}'s {cell.condition} condition")
        rows = {r.row: r for r in by[(cell.engine, cell.condition)].rows}
        p, s = rows["P"], rows["S"]
        faithful = [pct(r.faithful_rate) if r.faithful_rate is not None else "--" for r in (p, s)]
        cells = [
            name,
            cell.condition,
            *(_rate(cell.rows[row]).split(" ")[0] for row in STUDY_ROWS),
            f"{p.success.n - p.success.successes} ({p.stages['gave_up']})",
            f"{s.success.n - s.success.successes} ({s.stages['action_label']})",
            " / ".join(faithful),
            f"{p.means['latency_s']:.1f} / {s.means['latency_s']:.1f}",
            spent,
        ]
        body.append(" & ".join(cells) + r" \\")
    return _tabular("llrrrrrrrr", head, body) + "\n"


def table_engines(engines: dict[str, EngineConfig], summary: Summary) -> str:
    """Each model of the study as engines.toml configures it: its model ID, which names it, and
    its price in US dollars per million input and output tokens."""
    head = [r"Model ID & In / out \\"]
    body: list[str] = []
    for engine in _engines(summary):
        if engine not in engines:
            raise ValueError(f"{engine}, a model of the study, is not in engines.toml")
        config = engines[engine]
        price = f"{config.price_in_per_mtok} / {config.price_out_per_mtok}"
        _model(engine)
        body.append(f"\\texttt{{{tex(config.model_id)}}} & {price} \\\\")
    return _tabular("lr", head, body) + "\n"


def generate_models(
    summary: Summary,
    loops: list[Improvement],
    costs: list[Cost],
    transfer: list[Transfer],
    reports: list[ModelReport] | None = None,
    spend: Spend | None = None,
    engines: dict[str, EngineConfig] | None = None,
) -> dict[str, str]:
    """The study's files of paper/generated/, by name. The table of the other rows needs `reports`
    and `spend`, and the table of the models `engines`; each is written only when given."""
    header = (
        "% Generated by `medivade paper` from summary.json, the loop logs, each model's reports,"
        " the ledgers and engines.toml. Do not edit.\n"
    )
    numbers = (
        models_numbers(summary)
        | loops_numbers(loops)
        | posthoc_numbers(loops)
        | costs_numbers(costs)
        | reports_numbers(reports or [])
        | transfer_numbers(transfer)
        | (spend_numbers(spend) if spend is not None else {})
    )
    files = {
        "numbers-models.tex": numbers_models_tex(numbers),
        "table-models.tex": table_models(summary),
        "table-tests.tex": table_tests(summary),
        "table-loops.tex": table_loops(summary, loops),
        "table-transfer.tex": table_transfer(transfer),
    }
    if reports is not None and spend is not None:
        files["table-study-rows.tex"] = table_study_rows(summary, reports, spend)
    if engines is not None:
        files["table-engines.tex"] = table_engines(engines, summary)
    return {name: header + text for name, text in files.items()}


def write(results: Results, out: Path, study: dict[str, str] | None = None) -> list[Path]:
    """eval-v2's files, and the study's (`generate_models`) when they are given."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in (generate(results) | (study or {})).items():
        path = out / name
        path.write_text(text)
        written.append(path)
    return written
