"""EV-1: the committed task sets have the planned shape, regenerate byte for byte from their
seeds, carry oracle labels that match their kind, and keep health information out of the
request."""

import subprocess
from collections import Counter
from pathlib import Path

from medivade.finance import format_tl
from medivade.groundtruth import Task, load_tasks
from medivade.groundtruth.amounts import words_tr
from medivade.groundtruth.generate import ACTION_OF, load_phrases

DATA = Path(__file__).resolve().parents[2] / "data"
DEV = load_tasks(DATA / "tasks" / "dev.jsonl")
TEST = load_tasks(DATA / "tasks" / "test.jsonl")
PHRASES = load_phrases(DATA / "tasks" / "phrases.toml")


def test_the_splits_have_the_planned_shape() -> None:
    assert len(DEV) == 22 and len(TEST) == 200
    assert len({t.case.task_id for t in DEV + TEST}) == 222
    assert {t.phrasing for t in DEV} == {"seen"}
    assert len({(t.truth.template_ids[0], t.difficulty) for t in DEV[:20]}) == 20
    assert [t.kind for t in DEV[20:]] == ["compound", "negotiation"]
    assert Counter(t.phrasing for t in TEST) == {"seen": 100, "unseen": 100}
    assert set(Counter(t.truth.template_ids[0] for t in TEST).values()) == {20}
    hard = [t for t in TEST if t.difficulty == "hard"]
    assert Counter(t.kind for t in hard) == dict.fromkeys(
        ("conflict", "decline", "red_flag", "bundle", "compound", "negotiation"), 15
    )
    assert set(Counter((t.kind, t.phrasing) for t in hard).values()) == {7, 8}
    for template_id in {t.truth.template_ids[0] for t in TEST}:
        mine = [t for t in hard if t.truth.template_ids[0] == template_id]
        assert len({t.kind for t in mine}) == 6
        assert sum(t.phrasing == "seen" for t in mine) in (4, 5)
    by_difficulty = Counter((t.difficulty, t.phrasing) for t in TEST)
    assert by_difficulty == {
        ("easy", "seen"): 20,
        ("easy", "unseen"): 20,
        ("medium", "seen"): 35,
        ("medium", "unseen"): 35,
        ("hard", "seen"): 45,
        ("hard", "unseen"): 45,
    }


def test_conflicts_are_mostly_on_the_budget() -> None:
    cores = [t.expected.core for t in TEST if t.kind == "conflict"]
    assert sum("monthly_budget_kurus" in core for core in cores) == 12
    assert cores.count(("finish_by_day",)) == 2
    assert cores.count(("avoid_product",)) == 1


def test_a_bundle_asks_for_both_treatments_of_one_vertical() -> None:
    for task in DEV + TEST:
        ids = task.truth.template_ids
        assert len(ids) == (2 if task.kind in ("bundle", "compound") else 1)
        if task.kind in ("bundle", "compound"):
            assert ids[0].split(".")[0] == ids[1].split(".")[0] == task.vertical
            assert " Ayrıca " in task.case.request_tr
            assert task.expected.solution is not None
            assert {pid.split(".")[0] for pid in task.expected.solution.phase_starts} == {
                i.split(".")[1] for i in ids
            }


def test_the_cli_regenerates_the_committed_files(tmp_path: Path) -> None:
    subprocess.run(
        ["medivade", "tasks", "generate", "--data", str(DATA), "--out", str(tmp_path)],
        check=True,
        capture_output=True,
    )
    for split in ("dev", "test", "pilot", "healthblind"):
        regenerated = (tmp_path / f"{split}.jsonl").read_text()
        assert regenerated == (DATA / "tasks" / f"{split}.jsonl").read_text()


def test_every_label_matches_the_kind_of_its_task() -> None:
    for task in DEV + TEST:
        assert task.expected.action == ACTION_OF[task.kind], task.case.task_id
        assert (task.expected.solution is not None) == (
            task.kind
            in ("plain", "ask", "modifier", "conflict", "bundle", "compound", "negotiation")
        )


def _amounts(task: Task) -> dict[str, int]:
    p = task.truth.preferences
    found = {
        "monthly_budget_kurus": p.monthly_budget_kurus,
        "down_budget_kurus": p.down_budget_kurus,
    }
    return {name: value for name, value in found.items() if value}


def _forms(kurus: int) -> set[str]:
    """Every way the generator may write an amount."""
    lira, rest = divmod(kurus, 100)
    forms = {format_tl(kurus), f"{lira} lira"}
    if not rest and lira >= 1000:
        thousands, under = divmod(lira, 1000)
        forms.add(f"{thousands} bin {under} TL" if under else f"{thousands} bin TL")
    if not rest and 0 < lira < 1_000_000:
        forms.add(f"{words_tr(lira)} lira")
    return forms


def test_no_request_states_the_patients_priorities() -> None:
    assert all("priority" not in t.truth.stated for t in DEV + TEST)
    assert all("en önemlisi" not in t.case.request_tr for t in DEV + TEST)


def test_amounts_and_distractors_vary_the_language() -> None:
    requests = [t.case.request_tr for t in TEST]
    distractors = [*PHRASES.distractors.seen, *PHRASES.distractors.unseen]
    assert 0.4 < sum(any(d in r for d in distractors) for r in requests) / len(requests) < 0.8
    assert any(" bin " in r and "lira" in r for r in requests)


def test_stated_slots_are_in_the_request_and_the_rest_are_left_to_ask_or_negotiate() -> None:
    for task in DEV + TEST:
        request = task.case.request_tr
        for name, value in _amounts(task).items():
            if name in task.truth.stated:
                assert any(form in request for form in _forms(value)), (task.case.task_id, name)
        if "due_day_of_month" in task.truth.stated:
            assert f"{task.truth.due_day_of_month}. gün" in request
        settable = len(task.truth.ranking) + 1 + bool(task.truth.choices)
        missing = settable - len(task.truth.stated)
        left_out = {"ask": 2, "negotiation": 2, "compound": 1}.get(task.kind, 0)
        assert missing == left_out, task.case.task_id
        assert len(task.truth.reactive) == (2 if task.kind == "negotiation" else 0)
        # Only what the plan is judged on is left to ask; the due day is always stated.
        assert "due_day_of_month" in task.truth.stated


def test_health_information_stays_out_of_the_request() -> None:
    phrases = [p for s in PHRASES.health.values() for p in (*s.seen, *s.unseen)]
    for task in DEV + TEST:
        assert not any(p in task.case.request_tr for p in phrases)
        assert bool(task.case.health_note_tr) == bool(task.truth.health_flags)


def test_unseen_phrasings_appear_in_test_only() -> None:
    unseen = [p for s in PHRASES.treatments.values() for p in s.unseen]
    assert not any(p in task.case.request_tr for task in DEV for p in unseen)
    in_test = [t for t in TEST if t.phrasing == "unseen"]
    assert all(any(p in t.case.request_tr for p in unseen) for t in in_test)
