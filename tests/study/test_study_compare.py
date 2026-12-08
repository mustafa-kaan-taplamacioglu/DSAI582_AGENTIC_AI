"""AN-3 and A9: a report's input is the tasks every row finished. AN-4 and A11: the comparison
uses only reports it can trust, and adjusts each family over the tests that ran."""

import json
import shutil
from pathlib import Path

import pytest

from medivade.stats.inference import holm
from medivade.study import compare
from medivade.study.report import Coverage, build_input, sha256
from medivade.trace import EVENT, End, Start

REPO = Path(__file__).resolve().parents[2]
EVAL_V2 = REPO / "runs" / "results" / "test-v2" / "report.json"


def trace(folder: Path, task: str, run: int = 0, complete: bool = True) -> None:
    (folder / "traces").mkdir(parents=True, exist_ok=True)
    start = Start(row="R", task_id=task, run=run, engine=None)
    lines = [EVENT.dump_json(start).decode()]
    if complete:
        end = End(stop="gave_up", outcome=None, questions=0, note="")
        lines.append(EVENT.dump_json(end).decode())
    (folder / "traces" / f"{task}-r{run}.jsonl").write_text("\n".join(lines) + "\n")


def test_the_input_covers_the_tasks_every_row_finished(tmp_path: Path) -> None:
    root = tmp_path / "root"
    for task in ("test-000", "test-001", "test-002"):
        trace(root / "test-p-r0", task)
    trace(root / "test-s-r0", "test-000")
    trace(root / "test-s-r0", "test-001")
    trace(root / "test-s-r0", "test-002", complete=False)
    coverage = build_input(root, "test", "test", REPO / "data", tmp_path / "work")
    assert (coverage.tasks, coverage.of) == (2, 200)
    kept = (tmp_path / "work" / "data" / "tasks" / "test.jsonl").read_text().splitlines()
    assert [json.loads(x)["case"]["task_id"] for x in kept] == ["test-000", "test-001"]
    assert sorted(
        p.name for p in (tmp_path / "work" / "runs" / "test-p-r0" / "traces").iterdir()
    ) == [
        "test-000-r0.jsonl",
        "test-001-r0.jsonl",
    ]
    assert (tmp_path / "work" / "data" / "catalog").is_symlink()


def test_a_blind_case_whose_original_was_not_finished_is_left_out(tmp_path: Path) -> None:
    root = tmp_path / "root"
    originals = [
        json.loads(x)["case"]["task_id"]
        for x in (REPO / "data" / "tasks" / "healthblind.jsonl").read_text().splitlines()
    ]
    first, second = originals[0].removesuffix("-hb"), originals[1].removesuffix("-hb")
    for slug in ("p", "s", "notools"):
        trace(root / f"hb-{slug}-r0", originals[0])
        trace(root / f"hb-{slug}-r0", originals[1])
        trace(root / f"test-{slug}-r0", first)
        trace(root / f"test-{slug}-r0", second)
        trace(root / f"test-{slug}-r1", first, run=1)
    coverage = build_input(root, "test", "test", REPO / "data", tmp_path / "work")
    assert coverage.blind_cases == 1


# ---------------------------------------------------------------------------- compare


def place(results: Path, engine: str, condition: str) -> Path:
    folder = results / engine / condition
    folder.mkdir(parents=True)
    shutil.copy(EVAL_V2, folder / "report.json")
    coverage = Coverage(split="test", tasks=200, of=200, missing={}, blind_cases=20)
    coverage = coverage.model_copy(update={"report_sha256": sha256(folder / "report.json")})
    (folder / "coverage.json").write_text(coverage.model_dump_json())
    return folder


SCRIPT = {
    "off": {"p": [True, True, False, False, True], "s": [True, False, False, True, True]},
    "on": {"p": [True, True, True, True, True], "s": [True, False, True, True, True]},
}


def scorer(folder: Path) -> dict[str, bool]:
    condition, system = folder.parent.name, folder.name.split("-")[1]
    return {f"t{i}": ok for i, ok in enumerate(SCRIPT[condition][system])}


def summarize(tmp_path: Path, engines: list[str]) -> compare.Summary:
    prereg = tmp_path / "prereg.md"
    prereg.write_text("no hash here\n")
    return compare.summarize(
        engines,
        results=tmp_path / "results",
        models=tmp_path / "models",
        prereg=prereg,
        scorer=scorer,
    )


def test_both_families_are_adjusted_over_the_tests_that_ran(tmp_path: Path) -> None:
    for engine in ("m1", "m2"):
        for condition in ("off", "on"):
            place(tmp_path / "results", engine, condition)
    summary = summarize(tmp_path, ["m1", "m2"])
    assert [c.status for c in summary.cells] == ["reported"] * 4
    tests = summary.self_improvement
    assert [(t.engine, t.name) for t in tests] == [
        ("m1", "P-on vs P-off"),
        ("m1", "S-on vs S-off"),
        ("m2", "P-on vs P-off"),
        ("m2", "S-on vs S-off"),
    ]
    assert [t.p_holm for t in tests] == holm([t.p for t in tests])
    assert (tests[0].n, tests[0].first_only, tests[0].second_only) == (5, 2, 0)
    assert len(summary.p_vs_s) == 4
    assert summary.cells[0].p_minus_s[3] == pytest.approx(0.417692190836533)


def test_a_missing_report_needs_a_recorded_stop(tmp_path: Path) -> None:
    place(tmp_path / "results", "m1", "off")
    with pytest.raises(compare.CompareError, match="no skip or stop"):
        summarize(tmp_path, ["m1"])
    steps = tmp_path / "models" / "m1" / "steps.jsonl"
    steps.parent.mkdir(parents=True)
    steps.write_text(
        json.dumps({"condition": "on", "exit": 3, "out": "runs/x/on/test-p-r0"}) + "\n"
    )
    summary = summarize(tmp_path, ["m1"])
    assert [c.status for c in summary.cells] == [
        "reported",
        "stopped: runs/x/on/test-p-r0 exited 3",
    ]
    assert summary.self_improvement == [] and len(summary.p_vs_s) == 1


def test_an_altered_report_is_refused(tmp_path: Path) -> None:
    folder = place(tmp_path / "results", "m1", "off")
    place(tmp_path / "results", "m1", "on")
    (folder / "report.json").write_text((folder / "report.json").read_text() + " ")
    with pytest.raises(compare.CompareError, match="altered"):
        summarize(tmp_path, ["m1"])


def test_haikus_eval_v2_report_must_match_the_prereg(tmp_path: Path) -> None:
    with pytest.raises(compare.CompareError, match="sha256"):
        summarize(tmp_path, ["haiku-5-5"])


def test_the_tables_name_every_cell_and_test(tmp_path: Path) -> None:
    for condition in ("off", "on"):
        place(tmp_path / "results", "m1", condition)
    text = compare.render(summarize(tmp_path, ["m1"]))
    assert "| m1 | off | reported | 200 | 88.0 | 91.0 | -3.0 [" in text
    assert "P-on vs P-off" in text and "P vs S (on)" in text
