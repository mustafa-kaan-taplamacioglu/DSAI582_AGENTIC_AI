"""PA-2: the paper's tables, figures and numbers are what report.json gives, and the prose types
no result number of its own."""

import re
from pathlib import Path

import pytest
from support.agents import REPO

from medivade.evaluation.latex import (
    ORDER,
    Results,
    generate,
    generate_models,
    models_numbers,
    numbers,
    table_main,
    table_models,
    table_tests,
    table_verticals,
    tex,
)
from medivade.study.compare import Cell, Summary
from medivade.study.compare import Test as McNemar

RESULTS = REPO / "runs" / "results" / "test-v2" / "report.json"
GENERATED = REPO / "paper" / "generated"
PROSE = REPO / "paper" / "sections"
PROPOSAL = REPO / "paper" / "proposal.tex"
SUMMARY = REPO / "runs" / "results" / "models" / "summary.json"
"""`medivade study compare`'s summary; it exists once the study's reports are compared."""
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
    return (
        generate_models(Summary.model_validate_json(SUMMARY.read_text()))
        if SUMMARY.is_file()
        else {}
    )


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
        known |= models_numbers(Summary.model_validate_json(SUMMARY.read_text()))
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
    text = generate_models(STUDY)["numbers-models.tex"]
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
