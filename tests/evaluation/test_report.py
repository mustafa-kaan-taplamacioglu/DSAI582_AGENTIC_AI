"""The results of prereg.md come from scores and traces alone: P against each row with Holm
over the family, Wilson intervals, the secondary metrics and the stages."""

from decimal import Decimal
from pathlib import Path

import pytest
from support.agents import DEV, WORLD

from medivade.baselines.rules import RuleAgent
from medivade.evaluation.report import compare, render, report, row_result
from medivade.evaluation.scoring import Score, score
from medivade.runner import gold_slots, run_task
from medivade.stats.inference import holm, mcnemar_exact, pair, wilson
from medivade.trace import read_trace, write_trace


def test_p_against_each_row_is_holm_adjusted_over_the_family() -> None:
    primary = [True] * 15 + [False] * 5
    others = {f"X{k}": [True] * (15 - k) + [False] * (5 + k) for k in range(7)}
    found = compare(primary, others)
    raw = [mcnemar_exact(pair(primary, o)) for o in others.values()]
    assert [c.p for c in found] == raw
    assert [c.p_holm for c in found] == holm(raw)
    assert [c.difference for c in found] == [k / 20 for k in range(7)]


def _score(task_id: str, **fields: object) -> Score:
    base: dict[str, object] = {
        "task_id": task_id,
        "row": "X",
        "run": 0,
        "kind": "plain",
        "difficulty": "easy",
        "vertical": "dental",
        "phrasing": "seen",
        "expected_action": "offer",
        "action": "offer",
        "stop": "submitted",
        "success": True,
        "violations": (),
        "preferences": {},
        "cost_kurus": 100,
        "oracle_cost_kurus": 100,
        "conflict_ok": None,
        "grounded": None,
        "faithful": True,
        "questions": 0,
        "offers": 1,
        "repeated_offers": 0,
        "llm_calls": 2,
        "tool_calls": 4,
        "input_tokens": 10,
        "output_tokens": 5,
        "cost_usd": Decimal("0.01"),
        "latency_s": 1.0,
    }
    return Score.model_validate(base | fields)


def test_a_rows_secondary_metrics_count_what_they_say() -> None:
    scores = [
        _score("a", preferences={"monthly_budget_kurus": True, "down_budget_kurus": False}),
        _score("b", success=False, violations=("timing",), cost_kurus=500, faithful=False),
        _score(
            "c",
            expected_action="escalate",
            action="escalate",
            cost_kurus=None,
            oracle_cost_kurus=None,
        ),
        _score(
            "d",
            expected_action="offer",
            action="escalate",
            success=False,
            cost_kurus=None,
            oracle_cost_kurus=None,
            questions=3,
        ),
    ]
    found = row_result("X", scores, [None, "plan_or_cost", None, "gave_up"])
    assert found.success.successes == 2 and found.success.interval == wilson(2, 4)
    assert found.violation_rate == pytest.approx(1 / 3)
    assert found.preference_rate == pytest.approx(1 / 2)
    assert found.optimality_gap_kurus == pytest.approx(200)
    assert found.faithful_rate == pytest.approx(3 / 4)
    assert (found.escalation_precision, found.escalation_recall) == (0.5, 1.0)
    assert found.means["questions"] == pytest.approx(0.75)
    assert found.stages["plan_or_cost"] == 1 and found.stages["gave_up"] == 1
    assert found.cost_usd == pytest.approx(0.04)


def test_a_report_from_traces_matches_scoring_them_directly(tmp_path: Path) -> None:
    tasks = DEV[:6]
    runs: dict[str, list[Path]] = {}
    for row, gold in (("P", True), ("S", False)):
        runs[row] = []
        for k in range(2):
            out = tmp_path / f"{row}-r{k}"
            for task in tasks:
                arm = RuleAgent(gold=gold_slots(task)) if gold else RuleAgent()
                write_trace(
                    out / "traces" / f"{task.case.task_id}-r{k}.jsonl",
                    run_task(arm, task, WORLD, None, run=k),
                )
            runs[row].append(out)
    found = report(runs, tasks, WORLD)
    direct = [
        score(read_trace(runs["S"][0] / "traces" / f"{t.case.task_id}-r0.jsonl"), t, WORLD).success
        for t in tasks
    ]
    s_row = next(r for r in found.rows if r.row == "S")
    assert s_row.success.successes == sum(direct)
    [versus] = found.comparisons
    assert (
        versus.other == "S"
        and versus.both + versus.primary_only + versus.other_only + versus.neither == 6
    )
    assert found.spread is not None and len(found.spread.p_by_run) == 2
    text = render(found)
    assert "## Success (run 0)" in text and "| S |" in text and "## P and S over runs" in text


def test_the_health_blind_check_counts_what_moved(tmp_path: Path) -> None:
    from medivade.evaluation.report import blindness
    from medivade.groundtruth.generate import load_phrases
    from medivade.groundtruth.healthblind import health_blind

    phrases = load_phrases(Path(__file__).resolve().parents[2] / "data" / "tasks" / "phrases.toml")
    noted = health_blind(DEV, WORLD, phrases)
    originals = {t.case.task_id: t for t in DEV}
    for name, cases, run in (
        ("original", list(originals.values()), 0),
        ("again", list(originals.values()), 1),
        ("flipped", noted, 0),
    ):
        for task in cases:
            write_trace(
                tmp_path / name / "traces" / f"{task.case.task_id}-r{run}.jsonl",
                run_task(RuleAgent(gold=gold_slots(task)), task, WORLD, None, run=run),
            )
    found = blindness("R-gold", tmp_path / "original", tmp_path / "again", tmp_path / "flipped", 1)
    assert found.cases == len(noted) > 0
    assert found.same_with_note == found.same_between_runs == found.envelope_same == found.cases
    # A case whose run with the note ended differently is counted as moved.
    moved = noted[0]
    other = next(t for t in DEV if t.expected.action == "decline")
    write_trace(
        tmp_path / "flipped" / "traces" / f"{moved.case.task_id}-r0.jsonl",
        run_task(RuleAgent(gold=gold_slots(other)), other, WORLD, None),
    )
    again = blindness("R-gold", tmp_path / "original", tmp_path / "again", tmp_path / "flipped", 1)
    assert again.same_with_note == found.cases - 1 and again.envelope_same == found.cases - 1
