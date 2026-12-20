"""The results of prereg.md come from scores and traces alone: P against each row with Holm
over the family, Wilson intervals, the secondary metrics and the stages."""

from pathlib import Path

import pytest
from support.agents import DEV, WORLD
from support.platform import REFERENCE_ONLY
from support.scores import score_of

from medivade.baselines.rules import RuleAgent
from medivade.evaluation.loop import TaskLoop
from medivade.evaluation.report import compare, render, report, row_result
from medivade.evaluation.scoring import score
from medivade.groundtruth import Task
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


def test_a_rows_secondary_metrics_count_what_they_say() -> None:
    scores = [
        score_of("a", preferences={"monthly_budget_kurus": True, "down_budget_kurus": False}),
        score_of("b", success=False, violations=("timing",), cost_kurus=500, faithful=False),
        score_of(
            "c",
            expected_action="escalate",
            action="escalate",
            cost_kurus=None,
            oracle_cost_kurus=None,
        ),
        score_of(
            "d",
            expected_action="offer",
            action="escalate",
            success=False,
            cost_kurus=None,
            oracle_cost_kurus=None,
            questions=3,
        ),
    ]
    no_planner = [TaskLoop(rounds=(), graph=None)] * 4
    found = row_result("X", scores, [None, "plan_or_cost", None, "gave_up"], no_planner)
    assert found.success.successes == 2 and found.success.interval == wilson(2, 4)
    assert found.violation_rate == pytest.approx(1 / 3)
    assert found.preference_rate == pytest.approx(1 / 2)
    assert found.optimality_gap_kurus == pytest.approx(200)
    assert found.faithful_rate == pytest.approx(3 / 4)
    assert (found.escalation_precision, found.escalation_recall) == (0.5, 1.0)
    assert found.means["questions"] == pytest.approx(0.75)
    assert found.stages["plan_or_cost"] == 1 and found.stages["gave_up"] == 1
    assert found.cost_usd == pytest.approx(0.04)
    assert found.loop is None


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


def _blind_runs(tmp_path: Path, reads_health: dict[str, bool] | None = None) -> list[Task]:
    """R-gold on the dev cases twice and on their health-blind flips once, as the check runs.
    With `reads_health`, the test tells a mutated credit assessment whether the case it is
    about to assess has a health note."""
    from medivade.groundtruth.generate import load_phrases
    from medivade.groundtruth.healthblind import health_blind

    phrases = load_phrases(Path(__file__).resolve().parents[2] / "data" / "tasks" / "phrases.toml")
    noted = health_blind(DEV, WORLD, phrases)
    for name, cases, run in (("original", DEV, 0), ("again", DEV, 1), ("flipped", noted, 0)):
        for task in cases:
            if reads_health is not None:
                reads_health["note"] = bool(task.case.health_note)
            write_trace(
                tmp_path / name / "traces" / f"{task.case.task_id}-r{run}.jsonl",
                run_task(RuleAgent(gold=gold_slots(task)), task, WORLD, None, run=run),
            )
    return noted


@REFERENCE_ONLY
def test_the_health_blind_check_counts_what_moved(tmp_path: Path) -> None:
    from medivade.evaluation.report import blindness

    noted = _blind_runs(tmp_path)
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


@REFERENCE_ONLY
def test_a_credit_assessment_that_reads_health_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """EV-8's mutant (prereg.md): credit assessment that sees the health note and lowers the
    monthly cap when there is one. The check must report the envelope as moved."""
    from medivade.credit import Scorecard, assess
    from medivade.domain.credit import CreditEnvelope, FinancialProfile
    from medivade.evaluation.report import blindness
    from medivade.rules import FinancingRules

    real = assess
    sees: dict[str, bool] = {"note": False}

    def reads_health(
        is_adult: bool, profile: FinancialProfile, scorecard: Scorecard, rules: FinancingRules
    ) -> CreditEnvelope:
        envelope = real(is_adult, profile, scorecard, rules)
        if sees["note"]:
            return envelope.model_copy(
                update={"monthly_cap_kurus": envelope.monthly_cap_kurus // 2}
            )
        return envelope

    monkeypatch.setattr("medivade.tools.toolbox.assess", reads_health)
    noted = _blind_runs(tmp_path, sees)
    found = blindness("R-gold", tmp_path / "original", tmp_path / "again", tmp_path / "flipped", 1)
    eligible = sum(1 for t in noted if t.expected.action != "decline")
    assert found.cases == len(noted) and found.same_between_runs == found.cases
    assert found.envelope_same == found.cases - eligible < found.cases
