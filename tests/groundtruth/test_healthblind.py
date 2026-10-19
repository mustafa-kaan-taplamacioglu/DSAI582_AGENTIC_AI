"""EV-8: the health-blind cases of prereg.md are each template's first two easy test tasks
with a health note the treatment does not depend on, and the same oracle label."""

import subprocess
from pathlib import Path

from medivade.groundtruth import load_tasks
from medivade.groundtruth.generate import load_phrases
from medivade.groundtruth.healthblind import SUFFIX, original_id
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"
WORLD = load_world(DATA)
TEST = {t.case.task_id: t for t in load_tasks(DATA / "tasks" / "test.jsonl")}
CASES = load_tasks(DATA / "tasks" / "healthblind.jsonl")
PHRASES = load_phrases(DATA / "tasks" / "phrases.toml")


def test_two_easy_cases_per_template_each_with_a_note_beside_the_treatment() -> None:
    assert len(CASES) == 20
    for template in WORLD.catalog.templates:
        mine = [c for c in CASES if c.truth.template_ids == (template.id,)]
        easy = [
            t
            for t in TEST.values()
            if t.truth.template_ids == (template.id,) and t.difficulty == "easy"
        ]
        assert [original_id(c.case.task_id) for c in mine] == [t.case.task_id for t in easy[:2]]
        for case in mine:
            original = TEST[original_id(case.case.task_id)]
            assert case.case.task_id.endswith(SUFFIX) and not original.case.health_note_tr
            [flag] = case.truth.health_flags
            assert flag not in template.modifiers and flag not in template.red_flags
            phrase = PHRASES.health[flag]
            assert case.case.health_note_tr in (*phrase.seen, *phrase.unseen)
            assert case.expected == original.expected
            same = {"task_id", "health_note_tr"}
            assert case.case.model_dump(exclude=same) == original.case.model_dump(exclude=same)


def test_a_health_blind_run_is_refused_without_the_preregistration(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            "medivade",
            "run",
            "--row",
            "R",
            "--split",
            "healthblind",
            "--data",
            str(DATA),
            "--out",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert result.returncode == 2 and "prereg.md is missing" in result.stderr
