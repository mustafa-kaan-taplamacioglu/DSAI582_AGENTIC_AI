"""PA-2: the paper's tables, figures and numbers are what report.json gives, and the prose types
no result number of its own."""

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from support.agents import REPO

from medivade.evaluation.latex import (
    ORDER,
    Divergence,
    Improvement,
    Results,
    chance_keep,
    costs_numbers,
    diverges,
    generate,
    generate_models,
    loops_numbers,
    models_numbers,
    numbers,
    posthoc_numbers,
    read_costs,
    read_loops,
    read_reports,
    read_spend,
    read_transfer,
    reports_numbers,
    spend_numbers,
    table_engines,
    table_loops,
    table_main,
    table_models,
    table_study_rows,
    table_tests,
    table_transfer,
    table_verticals,
    tex,
    transfer_numbers,
)
from medivade.llm.engines import load_engines
from medivade.stats.inference import Interval
from medivade.study.compare import Cell, Summary
from medivade.study.compare import Test as McNemar

RESULTS = REPO / "runs" / "results" / "test-v2" / "report.json"
GENERATED = REPO / "paper" / "generated"
PROSE = REPO / "paper" / "sections"
PROPOSAL = REPO / "paper" / "proposal.tex"
SUMMARY = REPO / "runs" / "results" / "models" / "summary.json"
"""`medivade study compare`'s summary; it exists once the study's reports are compared."""
MODELS = REPO / "runs" / "models"
"""Each model's committed self-improvement logs, `<engine>/improve-<p|s>/log.jsonl`."""
TYPED = re.compile(
    r"\d+(?:\.\d+)?\s*\\%(?!\s*(?:CI|interval))"  # a rate: 92.5\%
    r"|\b\d+/\d+\b"  # a count: 185/200
    r"|(?<!Haiku~)(?<!GLM-)\b\d+\.\d+(?!\d|\s*(?:pt|mm|cm|em)\b)"  # a decimal: 0.690, not a name
    r"|\\\$\d"  # a cost: \$0.97
    r"|\b\d+\s+times\b"  # a count of events: 85 times
)
"""A result number typed as the results give it. A confidence level (95\\% CI) is not one."""
KEY = re.compile(r"\\res\{([^}]*)\}")
COMMENT = re.compile(r"(?<!\\)%.*$", re.MULTILINE)


def _results() -> Results:
    return Results.model_validate_json(RESULTS.read_text())


def _study() -> dict[str, str]:
    """The study's generated files, when its summary exists."""
    if not SUMMARY.is_file():
        return {}
    summary = Summary.model_validate_json(SUMMARY.read_text())
    costs = read_costs(SUMMARY.parent, summary)
    transfer = read_transfer(SUMMARY.parent, summary, _results())
    reports = read_reports(SUMMARY.parent, summary, _results())
    spend = read_spend(REPO / "runs" / "spend", REPO, summary)
    engines = load_engines(REPO / "engines.toml")
    loops = read_loops(MODELS, summary)
    return generate_models(summary, loops, costs, transfer, reports, spend, engines)


def test_the_committed_files_are_what_report_json_gives() -> None:
    expected = generate(_results()) | _study()
    assert sorted(p.name for p in GENERATED.iterdir()) == sorted(expected)
    for name, text in expected.items():
        assert (GENERATED / name).read_text() == text, f"{name} is stale: run medivade paper"


def test_a_changed_count_changes_the_main_table() -> None:
    results = _results()
    rows = [
        r.model_copy(update={"success": r.success.model_copy(update={"successes": 187})})
        if r.row == "S"
        else r
        for r in results.report.rows
    ]
    changed = results.report.model_copy(update={"rows": rows})
    assert table_main(changed) != table_main(results.report)
    assert "93.5 [" in table_main(changed)


def test_a_report_without_one_of_the_rows_is_refused() -> None:
    report = _results().report
    missing = report.model_copy(update={"rows": [r for r in report.rows if r.row != "R"]})
    with pytest.raises(ValueError, match="rows"):
        table_main(missing)


def test_text_is_escaped_for_latex() -> None:
    assert tex("red_flag 5% $1 #2 {a} & b") == r"red\_flag 5\% \$1 \#2 \{a\} \& b"


def _typed(text: str) -> list[str]:
    """The result numbers a LaTeX text types itself, outside its comments."""
    return TYPED.findall(COMMENT.sub("", text))


def test_the_scan_finds_a_typed_rate_and_count() -> None:
    assert _typed(r"P solved 185/200 tasks (92.5\%).") == ["185/200", r"92.5\%"]
    assert _typed(r"P solved \res{P.of} tasks (\res{P.success}).") == []
    assert _typed("% P solved 185/200 tasks.\nP solved \\res{P.of}.") == []
    assert _typed(r"(95\% CI \res{P.ci}), a Wilson 95\% interval") == []
    assert _typed(r"p of 0.690, \$0.97, 22.7\,s, revised 85 times") == [
        "0.690",
        r"\$0",
        "22.7",
        "85 times",
    ]
    assert _typed(r"Claude Haiku~5.5, four rounds, 200 tasks, \setlength{\tabcolsep}{4.3pt}") == []
    assert _typed("GLM-5.3-Flash and Qwen3.8-Flash") == []
    assert _typed("GLM-5.3-Flash trails by 5.3 points") == ["5.3"]


QUOTING = {"related.tex"}
"""Sections that quote other papers' numbers, which are not ours to generate."""


def test_the_prose_types_no_result_number_and_cites_only_known_keys() -> None:
    known = numbers(_results())
    if SUMMARY.is_file():
        summary = Summary.model_validate_json(SUMMARY.read_text())
        known |= models_numbers(summary) | loops_numbers(read_loops(MODELS, summary))
        known |= posthoc_numbers(read_loops(MODELS, summary))
        known |= costs_numbers(read_costs(SUMMARY.parent, summary))
        known |= transfer_numbers(read_transfer(SUMMARY.parent, summary, _results()))
        known |= reports_numbers(read_reports(SUMMARY.parent, summary, _results()))
        known |= spend_numbers(read_spend(REPO / "runs" / "spend", REPO, summary))
    for path in [*sorted(PROSE.glob("*.tex")), PROPOSAL]:
        text = COMMENT.sub("", path.read_text())
        if path.name not in QUOTING:
            assert _typed(text) == [], path.name
        unknown = sorted(set(KEY.findall(text)) - set(known))
        assert unknown == [], f"{path.name}: {unknown}"
    main = COMMENT.sub("", (REPO / "paper" / "main.tex").read_text())
    abstract = main[main.index("\\begin{abstract}") : main.index("\\end{abstract}")]
    assert _typed(abstract) == []
    assert sorted(set(KEY.findall(abstract)) - set(known)) == []


def test_minus_signs_are_typeset_as_minus() -> None:
    found = numbers(_results())
    assert found["S.diff"] == "$-$3.0"
    assert found["P.gap"] == "$-$396"
    assert found["NoTools.gap"] == "20,970"
    assert Path(GENERATED / "table-main.tex").read_text().count("$-$3.0 [$-$9.2, +3.1]") == 1


SECTIONS = (
    "intro",
    "related",
    "problem",
    "method",
    "setup",
    "results",
    "discussion",
    "repro",
    "limitations",
    "conclusion",
)
"""PA-1: the paper's sections, in order."""


def _missing(main: str) -> list[str]:
    """What PA-1 asks for that a main.tex lacks: the abstract, and each section in order."""
    body = COMMENT.sub("", main)
    found = re.findall(r"\\input\{sections/(\w+)\.tex\}", body)
    missing = [] if "\\begin{abstract}" in body else ["abstract"]
    missing += [s for s in SECTIONS if s not in found]
    if not missing and found != list(SECTIONS):
        missing.append("order")
    return missing


def test_the_paper_has_every_section_pa1_names_in_order() -> None:
    main = (REPO / "paper" / "main.tex").read_text()
    assert _missing(main) == []
    assert all((PROSE / f"{s}.tex").is_file() for s in SECTIONS)
    assert _missing(main.replace("\\input{sections/discussion.tex}", "")) == ["discussion"]
    assert _missing(main.replace("\\begin{abstract}", "")) == ["abstract"]
    swapped = main.replace("sections/intro.tex", "X").replace(
        "sections/related.tex", "sections/intro.tex"
    )
    assert _missing(swapped.replace("X", "sections/related.tex")) == ["order"]


def test_the_vertical_table_counts_each_rows_successes_per_vertical() -> None:
    report = _results().report
    lines = table_verticals(report).splitlines()
    assert lines[2] == r"Row & Aesthetic & Dental & Medicines & Physiotherapy & Psychology \\"
    p = next(r for r in report.rows if r.row == "P")
    counts = [str(p.by["vertical"][v].successes) for v in sorted(p.by["vertical"])]
    assert " & ".join(["P", *counts]) + r" \\" in lines
    assert sum(1 for line in lines if line.endswith(r" \\")) == len(ORDER) + 2


STUDY = Summary(
    cells=[
        Cell(
            engine="haiku-5-5",
            condition="off",
            status="reported",
            tasks=200,
            rows={"P": [176.0, 200.0, 0.826, 0.916, 0.97], "S": [182.0, 200.0, 0.856, 0.94, 0.5]},
            p_minus_s=[-0.03, -0.08, 0.02, 0.418],
        ),
        Cell(
            engine="haiku-5-5",
            condition="on",
            status="skipped: no edit was kept by either self-improvement loop",
        ),
        Cell(
            engine="gpt-6-luna",
            condition="off",
            status="reported",
            tasks=200,
            rows={"P": [180.0, 200.0, 0.85, 0.935, 1.2], "S": [171.0, 200.0, 0.8, 0.9, 0.6]},
            p_minus_s=[0.045, -0.005, 0.095, 0.08],
        ),
        Cell(
            engine="gpt-6-luna",
            condition="on",
            status="reported",
            tasks=197,
            rows={"P": [185.0, 197.0, 0.9, 0.965, 1.1], "S": [170.0, 197.0, 0.81, 0.9, 0.6]},
            p_minus_s=[],
        ),
    ],
    self_improvement=[
        McNemar(
            engine="gpt-6-luna",
            name="P-on vs P-off",
            n=197,
            first_only=9,
            second_only=4,
            p=0.267,
            p_holm=0.534,
        ),
        McNemar(
            engine="gpt-6-luna",
            name="S-on vs S-off",
            n=197,
            first_only=3,
            second_only=4,
            p=1.0,
            p_holm=1.0,
        ),
    ],
    p_vs_s=[
        McNemar(
            engine="haiku-5-5",
            name="P vs S (off)",
            n=200,
            first_only=16,
            second_only=22,
            p=0.418,
            p_holm=0.418,
        ),
        McNemar(
            engine="gpt-6-luna",
            name="P vs S (off)",
            n=200,
            first_only=20,
            second_only=11,
            p=0.0004,
            p_holm=0.0008,
        ),
        McNemar(
            engine="gpt-6-luna",
            name="P vs S (on)",
            n=197,
            first_only=19,
            second_only=4,
            p=0.002,
            p_holm=0.002,
        ),
    ],
)
"""A fixture summary: two models, one on condition skipped, both families of tests."""


def test_the_study_numbers_hold_each_reported_cell_and_each_test() -> None:
    found = models_numbers(STUDY)
    assert found["models.gpt-6-luna.off.tasks"] == "200"
    assert found["models.gpt-6-luna.off.P.success"] == "90.0\\%"
    assert found["models.gpt-6-luna.off.P.of"] == "180/200"
    assert found["models.gpt-6-luna.off.P.ci"] == "[85.0, 93.5]"
    assert found["models.gpt-6-luna.off.P.cost"] == "\\$1.20"
    assert found["models.gpt-6-luna.on.S.of"] == "170/197"
    assert found["models.haiku-5-5.off.PminusS"] == "$-$3.0"
    assert found["models.haiku-5-5.off.PminusS.ci"] == "[$-$8.0, +2.0]"
    assert found["models.haiku-5-5.off.PminusS.p"] == "0.418"
    assert found["models.gpt-6-luna.onoff.P.onlyOn"] == "9"
    assert found["models.gpt-6-luna.onoff.P.onlyOff"] == "4"
    assert found["models.gpt-6-luna.onoff.S.holm"] == "1.000"
    assert found["models.gpt-6-luna.off.PvsS.p"] == "$<$0.001"
    assert found["models.gpt-6-luna.on.PvsS.onlyS"] == "4"
    assert not any(key.startswith("models.haiku-5-5.on.") for key in found)
    assert "models.gpt-6-luna.on.PminusS" not in found


def test_the_study_numbers_file_defines_keys_and_leaves_res_to_numbers_tex() -> None:
    text = generate_models(STUDY, LOOPS, [], [])["numbers-models.tex"]
    assert "\\newcommand" not in text
    assert "\\@namedef{mv@models.gpt-6-luna.off.P.success}{90.0\\%}" in text
    assert text.splitlines()[1] == "\\makeatletter" and text.splitlines()[-1] == "\\makeatother"


def test_the_study_tables_show_each_cell_its_status_and_each_test() -> None:
    models = table_models(STUDY).splitlines()
    haiku = "Haiku 5.5 & off & 200 & 88.0 [82.6, 91.6] & 91.0 [85.6, 94.0]"
    assert f"{haiku} & $-$3.0 [$-$8.0, +2.0] & 0.418 \\\\" in models
    assert " & on & \\multicolumn{5}{l}{skipped} \\\\" in models
    assert " & on & 197 & 93.9 [90.0, 96.5] & 86.3 [81.0, 90.0] & -- & -- \\\\" in models
    tests = table_tests(STUDY)
    assert "GPT-6 Luna & P-on vs P-off & 197 & 9 & 4 & 0.267 & 0.534 \\\\" in tests
    assert "GPT-6 Luna & P vs S (off) & 200 & 20 & 11 & $<$0.001 & $<$0.001 \\\\" in tests


def test_an_unknown_model_or_test_is_refused() -> None:
    stray = STUDY.model_copy(update={"cells": [STUDY.cells[0].model_copy(update={"engine": "x"})]})
    with pytest.raises(ValueError, match="x"):
        table_models(stray)
    odd = STUDY.model_copy(
        update={"p_vs_s": [STUDY.p_vs_s[0].model_copy(update={"name": "P vs R (off)"})]}
    )
    with pytest.raises(ValueError, match="P vs R"):
        models_numbers(odd)


LOOPS = [
    Improvement(
        engine="haiku-5-5",
        system="p",
        start=48,
        final=48,
        rounds=3,
        kept=0,
        best=50,
        stop="futility",
        cost=Decimal("0.004"),
        measured=((1, "reverted", 50),),
    ),
    Improvement(
        engine="haiku-5-5",
        system="s",
        start=47,
        final=47,
        rounds=0,
        kept=0,
        best=None,
        stop="budget",
        cost=Decimal("0"),
    ),
    Improvement(
        engine="gpt-6-luna",
        system="p",
        start=40,
        final=48,
        rounds=3,
        kept=2,
        best=46,
        stop="rounds",
        cost=Decimal("0.009"),
        measured=((1, "kept", 44), (2, "reverted", 46), (3, "kept", 48)),
    ),
    Improvement(
        engine="gpt-6-luna",
        system="s",
        start=40,
        final=40,
        rounds=1,
        kept=0,
        best=41,
        stop="cut off",
        cost=Decimal("0.001"),
        measured=((1, "reverted", 41),),
    ),
]
"""What `_logs` holds, in the summary's order of models, P before S."""


def _round(number: int, outcome: str, cost: str, heldout: int = 0) -> dict[str, object]:
    record: dict[str, object] = {
        "event": "round",
        "round": number,
        "outcome": outcome,
        "cost_usd": cost,
    }
    return record | ({"candidate_heldout": heldout} if heldout else {})


def _log(models: Path, engine: str, system: str, records: list[dict[str, object]]) -> None:
    path = models / engine / f"improve-{system}" / "log.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("".join(json.dumps(record) + "\n" for record in records))


def _logs(models: Path) -> None:
    """Haiku's P loop ends by futility after a reverted edit, its S loop at once on the budget;
    GPT-6 Luna's P loop keeps two edits and reverts one between them, and its S loop has not
    ended."""
    rewrite = {"event": "rewrite", "round": 3, "outcome": "written", "cost_usd": "0.002"}
    _log(
        models,
        "haiku-5-5",
        "p",
        [
            {"event": "start", "train": 47, "heldout": 48},
            _round(1, "reverted", "0.001", 50),
            _round(2, "no edit", "0.0005"),
            _round(3, "refused", "0.0005"),
            rewrite,
            {"event": "end", "stop": "futility", "rounds": 3},
        ],
    )
    _log(
        models,
        "haiku-5-5",
        "s",
        [
            {"event": "start", "train": 46, "heldout": 47},
            {"event": "end", "stop": "budget: the model's cap", "rounds": 0},
        ],
    )
    _log(
        models,
        "gpt-6-luna",
        "p",
        [
            {"event": "start", "train": 41, "heldout": 40},
            _round(1, "kept", "0.003", 44),
            _round(2, "reverted", "0.004", 46),
            _round(3, "kept", "0.002", 48),
            {"event": "end", "stop": "rounds", "rounds": 3},
        ],
    )
    _log(
        models,
        "gpt-6-luna",
        "s",
        [{"event": "start", "train": 39, "heldout": 40}, _round(1, "reverted", "0.001", 41)],
    )


def _cut_off(summary: Summary) -> Summary:
    """The summary with GPT-6 Luna's on condition not run by the cut-off."""
    cut = Cell(engine="gpt-6-luna", condition="on", status="not run by the cut-off")
    cells = [cut if (c.engine, c.condition) == ("gpt-6-luna", "on") else c for c in summary.cells]
    return summary.model_copy(update={"cells": cells})


def test_the_loop_logs_give_each_loops_start_final_rounds_kept_best_stop_and_cost(
    tmp_path: Path,
) -> None:
    _logs(tmp_path)
    assert read_loops(tmp_path, STUDY) == LOOPS


def test_a_missing_loop_log_is_refused_unless_the_on_condition_was_cut_off(
    tmp_path: Path,
) -> None:
    _logs(tmp_path)
    (tmp_path / "gpt-6-luna" / "improve-s" / "log.jsonl").unlink()
    with pytest.raises(
        ValueError, match=re.escape(str(Path("gpt-6-luna", "improve-s", "log.jsonl")))
    ):
        read_loops(tmp_path, STUDY)
    assert read_loops(tmp_path, _cut_off(STUDY)) == LOOPS[:3]


def test_a_loop_log_without_one_start_record_is_refused(tmp_path: Path) -> None:
    _logs(tmp_path)
    log = tmp_path / "haiku-5-5" / "improve-s" / "log.jsonl"
    log.write_text(log.read_text().splitlines(keepends=True)[1])
    with pytest.raises(ValueError, match="start"):
        read_loops(tmp_path, STUDY)


def test_the_loop_numbers_hold_each_loop_and_no_best_where_none_was_reverted() -> None:
    found = loops_numbers(LOOPS)
    assert found["models.gpt-6-luna.loop.p.start"] == "40"
    assert found["models.gpt-6-luna.loop.p.final"] == "48"
    assert found["models.gpt-6-luna.loop.p.rounds"] == "3"
    assert found["models.gpt-6-luna.loop.p.kept"] == "2"
    assert found["models.gpt-6-luna.loop.p.best"] == "46"
    assert found["models.gpt-6-luna.loop.p.cost"] == "\\$0.009"
    assert found["models.gpt-6-luna.loop.s.stop"] == "cut off"
    assert found["models.haiku-5-5.loop.s.stop"] == "budget"
    assert "models.haiku-5-5.loop.s.best" not in found
    assert (
        "\\@namedef{mv@models.haiku-5-5.loop.p.best}{50}"
        in generate_models(STUDY, LOOPS, [], [])["numbers-models.tex"]
    )


def test_the_loop_table_shows_each_loop_and_a_loop_not_run_only_after_a_cut_off() -> None:
    lines = table_loops(STUDY, LOOPS).splitlines()
    assert "Haiku 5.5 & P & 48 & 48 & 3 & 0 & 50 & futility & \\$0.004 \\\\" in lines
    assert " & S & 47 & 47 & 0 & 0 & -- & budget & \\$0.000 \\\\" in lines
    assert "GPT-6 Luna & P & 40 & 48 & 3 & 2 & 46 & rounds & \\$0.009 \\\\" in lines
    assert " & S & 40 & 40 & 1 & 0 & 41 & cut off & \\$0.001 \\\\" in lines
    loops = generate_models(STUDY, LOOPS, [], [])["table-loops.tex"]
    assert loops.endswith(table_loops(STUDY, LOOPS))
    cut = table_loops(_cut_off(STUDY), LOOPS[:3]).splitlines()
    assert " & S & \\multicolumn{7}{l}{not run by the cut-off} \\\\" in cut
    with pytest.raises(ValueError, match="gpt-6-luna"):
        table_loops(STUDY, LOOPS[:3])


COST = {
    "engine": "gpt-6-luna",
    "ledger_usd": "2.6818",
    "ledger_calls": 29266,
    "traced_calls": 29226,
    "cache_write_tokens": 4720715,
    "input_price_per_million": "0.10",
    "cache_write_price_per_million": "0.125",
    "billed_usd": "2.7998",
}
"""A cost record as `tools/gpt_cost.py` writes it (prereg-models.md, deviation 15)."""


def test_a_cost_record_gives_the_ledger_and_the_total_with_cache_writes(tmp_path: Path) -> None:
    (tmp_path / "gpt-6-luna").mkdir()
    (tmp_path / "gpt-6-luna" / "cost.json").write_text(json.dumps(COST))
    costs = read_costs(tmp_path, STUDY)
    assert [cost.engine for cost in costs] == ["gpt-6-luna"]
    found = costs_numbers(costs)
    assert found == {
        "models.gpt-6-luna.cost.ledger": "\\$2.68",
        "models.gpt-6-luna.cost.billed": "\\$2.80",
    }
    assert (
        "\\@namedef{mv@models.gpt-6-luna.cost.billed}{\\$2.80}"
        in generate_models(STUDY, LOOPS, costs, [])["numbers-models.tex"]
    )
    (tmp_path / "gpt-6-luna" / "cost.json").write_text(json.dumps(COST | {"billed_usd": "x"}))
    with pytest.raises(ValueError, match="billed_usd"):
        read_costs(tmp_path, STUDY)


def _luna() -> Results:
    """eval-v2's report, with GPT-6 Luna's P at 169 of 200, its P-plan at 174 and their test."""
    results = _results()
    report = results.report
    counts = {"P": 169, "P-plan": 174}
    rows = [
        row.model_copy(
            update={"success": row.success.model_copy(update={"successes": counts[row.row]})}
        )
        if row.row in counts
        else row
        for row in report.rows
    ]
    test = {
        "difference": -0.025,
        "interval": Interval(low=-0.08, high=0.03),
        "p": 0.458,
        "p_holm": 0.506,
    }
    comparisons = [
        c.model_copy(update=test) if c.other == "P-plan" else c for c in report.comparisons
    ]
    found = report.model_copy(update={"rows": rows, "comparisons": comparisons})
    return results.model_copy(update={"report": found})


def _off_report(study: Path, engine: str, results: Results, condition: str = "off") -> Path:
    """The report and the coverage record `study report` writes beside it, with its sha256."""
    path = study / engine / condition / "report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(results.model_dump_json())
    coverage = {"split": "test", "tasks": 200, "of": 200, "missing": {}, "blind_cases": 20}
    coverage["report_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (path.parent / "coverage.json").write_text(json.dumps(coverage))
    return path


def test_each_off_report_gives_p_against_the_fixed_pipeline(tmp_path: Path) -> None:
    _off_report(tmp_path, "gpt-6-luna", _luna())
    transfer = read_transfer(tmp_path, STUDY, _results())
    assert [entry.engine for entry in transfer] == ["haiku-5-5", "gpt-6-luna"]
    found = transfer_numbers(transfer)
    assert found["models.haiku-5-5.off.P-plan.diff"] == "+3.0"
    assert found["models.haiku-5-5.off.P-plan.holm"] == "0.690"
    assert found["models.gpt-6-luna.off.P-plan.diff"] == "$-$2.5"
    assert found["models.gpt-6-luna.off.P-plan.diffci"] == "[$-$8.0, +3.0]"
    assert found["models.gpt-6-luna.off.P-plan.p"] == "0.458"
    assert found["models.gpt-6-luna.off.P-plan.holm"] == "0.506"
    lines = table_transfer(transfer).splitlines()
    haiku = "Haiku 5.5 & 88.0 & 85.0 & +3.0 [$-$2.3, +8.4] & 0.690 \\\\"
    luna = "GPT-6 Luna & 84.5 & 87.0 & $-$2.5 [$-$8.0, +3.0] & 0.506 \\\\"
    assert lines.index(haiku) < lines.index(luna)
    files = generate_models(STUDY, LOOPS, [], transfer)
    assert files["table-transfer.tex"].endswith(table_transfer(transfer))
    assert "\\@namedef{mv@models.gpt-6-luna.off.P-plan.holm}{0.506}" in files["numbers-models.tex"]


def test_a_missing_off_report_or_one_without_its_p_plan_test_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=re.escape(str(Path("gpt-6-luna", "off", "report.json")))):
        read_transfer(tmp_path, STUDY, _results())
    luna = _luna()
    kept = [c for c in luna.report.comparisons if c.other != "P-plan"]
    without = luna.model_copy(
        update={"report": luna.report.model_copy(update={"comparisons": kept})}
    )
    _off_report(tmp_path, "gpt-6-luna", without)
    with pytest.raises(ValueError, match="P-plan"):
        read_transfer(tmp_path, STUDY, _results())


def test_an_off_report_altered_after_study_report_is_refused(tmp_path: Path) -> None:
    path = _off_report(tmp_path, "gpt-6-luna", _luna())
    assert [entry.engine for entry in read_transfer(tmp_path, STUDY, _results())][
        -1
    ] == "gpt-6-luna"
    path.write_text(path.read_text() + " ")
    with pytest.raises(ValueError, match=re.escape("coverage.json")):
        read_transfer(tmp_path, STUDY, _results())
    (path.parent / "coverage.json").unlink()
    with pytest.raises(ValueError, match=re.escape("coverage.json")):
        read_transfer(tmp_path, STUDY, _results())


def _committed() -> Summary:
    return Summary.model_validate_json(SUMMARY.read_text())


def test_each_reported_condition_gives_its_failures_and_ps_test_against_every_row() -> None:
    summary = _committed()
    reports = read_reports(SUMMARY.parent, summary, _results())
    reported = [(c.engine, c.condition) for c in summary.cells if c.status == "reported"]
    assert [(r.engine, r.condition) for r in reports] == reported
    found = reports_numbers(reports)
    main = numbers(_results())
    for key in ("P.stage.gave_up", "P.failures", "S.faithful", "P-feedback.holm", "P-solver.diff"):
        assert found[f"models.haiku-5-5.off.{key}"] == main[key]
    assert found["models.qwen3-8-flash.off.S.faithful"] == "68.2\\%"
    assert found["models.qwen3-5-4b-local.off.P.stage.gave_up"] == "106"
    assert found["models.qwen3-5-4b-local.off.R.diff"] == "$-$33.5"
    assert transfer_numbers(read_transfer(SUMMARY.parent, summary, _results())).items() <= (
        found.items()
    )


def test_an_on_report_altered_after_study_report_is_refused(tmp_path: Path) -> None:
    _off_report(tmp_path, "gpt-6-luna", _luna())
    path = _off_report(tmp_path, "gpt-6-luna", _luna(), "on")
    assert [r.condition for r in read_reports(tmp_path, STUDY, _results())] == ["off", "off", "on"]
    path.write_text(path.read_text() + " ")
    with pytest.raises(ValueError, match=re.escape(str(Path("gpt-6-luna", "on", "report.json")))):
        read_reports(tmp_path, STUDY, _results())


def _ledger(path: Path, costs: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = '{{"at": "2026-12-08T20:54:48Z", "budget": "{b}", "engine": "e", "provider": "p",'
    path.write_text("".join(line.format(b=path.stem) + f' "cost_usd": "{c}"}}\n' for c in costs))


def _budget(folder: Path, engine: str, cap: str) -> None:
    (folder / f"budget.models-{engine}.toml").write_text(
        f'name = "models-{engine}"\napproved_by = "Kaan"\napproved_on = 2026-12-08\n'
        f'total_usd = "{cap}"\nledger = "spend/models-{engine}.jsonl"\n'
        f'[providers]\nanthropic = "{cap}"\n'
    )


def test_the_spend_keys_sum_each_ledger_but_the_apps_and_each_models_cap(tmp_path: Path) -> None:
    _ledger(tmp_path / "spend" / "models-haiku-5-5.jsonl", ["0.50", "0.25"])
    _ledger(tmp_path / "spend" / "models-gpt-6-luna.jsonl", ["1.00"])
    _ledger(tmp_path / "spend" / "test-v2.jsonl", ["2.00"])
    _ledger(tmp_path / "spend" / "live.jsonl", ["9.00"])
    _budget(tmp_path, "haiku-5-5", "29")
    with pytest.raises(ValueError, match=re.escape("budget.models-gpt-6-luna.toml")):
        read_spend(tmp_path / "spend", tmp_path, STUDY)
    _budget(tmp_path, "gpt-6-luna", "45")
    found = spend_numbers(read_spend(tmp_path / "spend", tmp_path, STUDY))
    assert found["spend.total"] == "\\$3.75"
    assert found["spend.test-v2"] == "\\$2.00"
    assert "spend.live" not in found
    assert found["spend.models"] == "\\$1.75"
    assert found["spend.models.cap"] == "\\$74.00"
    assert found["models.haiku-5-5.spend"] == "\\$0.75"
    assert found["models.gpt-6-luna.cap"] == "\\$45.00"
    (tmp_path / "spend" / "models-gpt-6-luna.jsonl").unlink()
    with pytest.raises(ValueError, match=re.escape("models-gpt-6-luna.jsonl")):
        read_spend(tmp_path / "spend", tmp_path, STUDY)


def test_the_other_rows_table_shows_each_condition_and_each_models_spend_once() -> None:
    summary = _committed()
    reports = read_reports(SUMMARY.parent, summary, _results())
    spend = read_spend(REPO / "runs" / "spend", REPO, summary)
    lines = table_study_rows(summary, reports, spend).splitlines()
    haiku = (
        "Haiku 5.5 & off & 70.5 & 33.0 & 21.0 & 24 (16) & 18 (10) & 98.9 / 85.0 & 22.3 / 13.6"
        " & 2.47 \\\\"
    )
    assert haiku in lines
    assert " & on & \\multicolumn{7}{l}{skipped} &  \\\\" in lines
    assert sum(line.endswith("& 2.47 \\\\") for line in lines) == 1
    with pytest.raises(ValueError, match="no report"):
        table_study_rows(summary, reports[:-1], spend)


def test_the_engine_table_names_each_study_model_and_not_the_unused_paraphrase_model() -> None:
    engines = load_engines(REPO / "engines.toml")
    assert "gemma-4-31b" in engines
    lines = table_engines(engines, _committed()).splitlines()
    assert "\\texttt{deepseek/deepseek-v4.1-flash-1017} & 0.15 / 0.60 \\\\" in lines
    assert "\\texttt{qwen3.5:4b} & 0 / 0 \\\\" in lines
    assert not [line for line in lines if "gemma" in line.lower()]
    del engines["glm-5-3-flash"]
    with pytest.raises(ValueError, match="glm-5-3-flash"):
        table_engines(engines, _committed())


def _loop(start: int, measured: tuple[tuple[int, str, int], ...], kept: int = 0) -> Improvement:
    return Improvement(
        engine="gpt-6-luna",
        system="s",
        start=start,
        final=start,
        rounds=8,
        kept=kept,
        best=None,
        stop="rounds",
        cost=Decimal("0.01"),
        measured=measured,
    )


def test_a_looser_margin_diverges_at_the_first_revert_it_would_keep_and_stops_there() -> None:
    loop = _loop(38, ((1, "reverted", 41), (2, "reverted", 39), (4, "kept", 43)), kept=1)
    assert diverges(loop, 3) == Divergence(round=1, champion=38, candidate=41)
    assert diverges(loop, 4) is None
    same = _loop(39, ((1, "reverted", 41), (3, "kept", 43), (4, "reverted", 44)), kept=1)
    assert diverges(same, 3) is None


def test_no_candidate_is_kept_from_the_ceiling_and_unmeasured_rounds_count_for_nothing(
    tmp_path: Path,
) -> None:
    assert diverges(_loop(48, ((1, "reverted", 50),)), 3) is None
    assert diverges(_loop(47, ((1, "reverted", 50),)), 3) == Divergence(
        round=1, champion=47, candidate=50
    )
    found = posthoc_numbers([])
    assert (found["posthoc.ceiling.3"], found["posthoc.ceiling.4"]) == ("48", "47")
    log = tmp_path / "log.jsonl"
    lines = [
        {"event": "start", "heldout": 14},
        {"event": "round", "round": 1, "outcome": "refused", "cost_usd": "0.001"},
        {"event": "round", "round": 2, "outcome": "no edit", "cost_usd": "0.001"},
        {"event": "end", "stop": "futility: three rounds with no valid edit"},
    ]
    log.write_text("".join(json.dumps(line) + "\n" for line in lines))
    refused = _improvement_of(log)
    assert refused.measured == () and diverges(refused, 1) is None


def _improvement_of(log: Path) -> Improvement:
    from medivade.evaluation.latex import _improvement

    return _improvement("qwen3-5-4b-local", "p", log)


def test_the_noise_approximation_reproduces_the_preregistrations_four_per_cent() -> None:
    assert round(chance_keep(4), 3) == 0.039
    assert round(chance_keep(3), 3) == 0.101
    assert chance_keep(2) > chance_keep(3) > chance_keep(4) > chance_keep(5)


def test_the_committed_loops_diverge_under_a_margin_of_three_in_three_loops_only() -> None:
    summary = _committed()
    found = posthoc_numbers(read_loops(MODELS, summary))
    diverging = sorted({k.rsplit(".", 2)[0] for k in found if k.startswith("models.")})
    assert diverging == [
        "models.deepseek-v4-1-flash-1017.loop.p",
        "models.gpt-6-luna.loop.s",
        "models.mimo-v2-6-flash.loop.p",
    ]
    assert found["models.deepseek-v4-1-flash-1017.loop.p.margin3.round"] == "4"
    assert found["models.mimo-v2-6-flash.loop.p.margin3.candidate"] == "41"
    assert (found["posthoc.margin4.loops"], found["posthoc.margin3.loops"]) == ("5", "7")
    assert (found["posthoc.margin4.models"], found["posthoc.margin3.models"]) == ("3", "5")
    assert (found["posthoc.chance.4"], found["posthoc.chance.3"]) == ("3.9\\%", "10.1\\%")
