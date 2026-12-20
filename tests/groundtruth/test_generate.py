"""EV-1: the committed task sets have the planned shape, regenerate byte for byte from their
seeds, carry oracle labels that match their kind, and keep health information out of the
request."""

import hashlib
import re
import subprocess
from collections import Counter
from pathlib import Path

import pytest
from support.platform import REFERENCE_ONLY

from medivade.finance import format_tl
from medivade.groundtruth import Task, load_tasks
from medivade.groundtruth.amounts import ordinal, words
from medivade.groundtruth.generate import ACTION_OF, HARD_KINDS, PhraseSet, load_phrases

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
            assert " Also, " in task.case.request
            assert task.expected.solution is not None
            assert {pid.split(".")[0] for pid in task.expected.solution.phase_starts} == {
                i.split(".")[1] for i in ids
            }


@REFERENCE_ONLY
def test_the_cli_regenerates_the_committed_files(tmp_path: Path) -> None:
    subprocess.run(
        ["medivade", "tasks", "generate", "--data", str(DATA), "--out", str(tmp_path)],
        check=True,
        capture_output=True,
    )
    for split in ("dev", "test", "pilot", "healthblind", "train", "heldout"):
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
        forms.add(f"{lira / 1000:g}k TL")
    if not rest and 0 < lira < 1_000_000:
        forms.add(f"{words(lira)} lira")
    return forms


def test_no_request_states_the_patients_priorities() -> None:
    assert all("priority" not in t.truth.stated for t in DEV + TEST)
    assert all("matters most" not in t.case.request for t in DEV + TEST)


def test_amounts_and_distractors_vary_the_language() -> None:
    requests = [t.case.request for t in TEST]
    distractors = [*PHRASES.distractors.seen, *PHRASES.distractors.unseen]
    assert 0.4 < sum(any(d in r for d in distractors) for r in requests) / len(requests) < 0.8
    assert any(" thousand " in r and "lira" in r for r in requests)
    assert any("k TL" in r for r in requests)


def test_stated_slots_are_in_the_request_and_the_rest_are_left_to_ask_or_negotiate() -> None:
    for task in DEV + TEST:
        request = task.case.request
        for name, value in _amounts(task).items():
            if name in task.truth.stated:
                assert any(form in request for form in _forms(value)), (task.case.task_id, name)
        if "due_day_of_month" in task.truth.stated:
            assert f"the {ordinal(task.truth.due_day_of_month)} of" in request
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
        assert not any(p in task.case.request for p in phrases)
        assert bool(task.case.health_note) == bool(task.truth.health_flags)


def test_unseen_phrasings_appear_in_test_only() -> None:
    unseen = [p for s in PHRASES.treatments.values() for p in s.unseen]
    assert not any(p in task.case.request for task in DEV for p in unseen)
    in_test = [t for t in TEST if t.phrasing == "unseen"]
    assert all(any(p in t.case.request for p in unseen) for t in in_test)


EVAL_V2_SHA256 = {
    "dev": "efb0ea39f1d41edc5042288cc52d5902dbbef9a1bf24fd972debcd82adcba2c2",
    "test": "a36a51076bada5abcf9b77f0ffa2f27f3b609e494abfb716429569dadbd17616",
    "pilot": "66e549c4508e7206086e8a0657781e7d0ac3757ec8bb7b94bd04735dc37a3e27",
    "healthblind": "cd2022532da147493cb09fa7d4f473da4b8fe8518e5527c96670de2f1e922da5",
}
"""TK-2: the four task files of eval-v2, as `prereg-models.md` records them."""


@pytest.mark.parametrize("split", sorted(EVAL_V2_SHA256))
def test_the_eval_v2_task_files_are_unchanged(split: str) -> None:
    data = (DATA / "tasks" / f"{split}.jsonl").read_bytes()
    assert hashlib.sha256(data).hexdigest() == EVAL_V2_SHA256[split]


@pytest.mark.parametrize("split", ["train", "heldout"])
def test_the_study_splits_have_the_planned_shape(split: str) -> None:
    """TK-1: 50 tasks each, seen phrasings only, 10 easy, 20 medium and 20 hard, every hard
    kind, every template five times."""
    tasks = load_tasks(DATA / "tasks" / f"{split}.jsonl")
    assert [t.case.task_id for t in tasks] == [f"{split}-{i:03d}" for i in range(50)]
    assert {t.split for t in tasks} == {split} and {t.phrasing for t in tasks} == {"seen"}
    assert Counter(t.difficulty for t in tasks) == {"easy": 10, "medium": 20, "hard": 20}
    assert {t.kind for t in tasks if t.difficulty == "hard"} == set(HARD_KINDS)
    assert set(Counter(t.truth.template_ids[0] for t in tasks).values()) == {5}


# TK-3: the model study's sets share nothing with the tuned or tested sets.

STUDY = {s: load_tasks(DATA / "tasks" / f"{s}.jsonl") for s in ("train", "heldout")}
OTHERS = [
    t
    for s in ("dev", "test", "pilot", "healthblind")
    for t in load_tasks(DATA / "tasks" / f"{s}.jsonl")
]


def _phrase_sets(seen: bool) -> list[str]:
    def pick(found: PhraseSet) -> list[str]:
        return list(found.seen if seen else found.unseen)

    found = pick(PHRASES.openers) + pick(PHRASES.distractors)
    for section in (PHRASES.treatments, PHRASES.slots, PHRASES.avoid, PHRASES.options):
        found += [p for s in section.values() for p in pick(s)]
    found += [p for s in PHRASES.health.values() for p in pick(s)]
    return found


def _pattern(phrase: str) -> re.Pattern[str]:
    """A phrase with its placeholders ({amount}, {span}, {day}) matching any text."""
    return re.compile(re.sub(r"\\\{[a-z_]+\\\}", ".+?", re.escape(phrase)))


UNSEEN = [_pattern(p) for p in _phrase_sets(seen=False)]


def unseen_in(text: str) -> list[str]:
    return [p.pattern for p in UNSEEN if p.search(text)]


def test_the_check_finds_an_unseen_phrase_and_passes_seen_ones() -> None:
    assert unseen_in("Hello. My monthly budget is limited to 4,000 TL. Thanks.")
    assert not any(unseen_in(p) for p in _phrase_sets(seen=True))


@pytest.mark.parametrize("split", ["train", "heldout"])
def test_no_study_task_uses_an_unseen_phrase(split: str) -> None:
    for task in STUDY[split]:
        assert not unseen_in(task.case.request), task.case.task_id
        assert not unseen_in(task.case.health_note or ""), task.case.task_id


def test_the_study_sets_share_no_request_with_each_other_or_eval_v2() -> None:
    train = {t.case.request for t in STUDY["train"]}
    heldout = {t.case.request for t in STUDY["heldout"]}
    others = {t.case.request for t in OTHERS}
    assert len(train) == len(heldout) == 50
    assert not train & heldout and not train & others and not heldout & others
