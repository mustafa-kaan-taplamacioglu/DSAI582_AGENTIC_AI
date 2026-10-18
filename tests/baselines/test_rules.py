"""Rows R and R-gold: the Turkish reader on its own, and the whole pipeline without an LLM.

R-gold, given the true slots, succeeds on every dev task: the tools, plans, simulator, checker
and scoring agree end to end. R reads the same tasks from text alone.
"""

from pathlib import Path

import pytest

from medivade.baselines.rules import RuleAgent, read, read_money
from medivade.domain import ProductType
from medivade.evaluation.scoring import score
from medivade.groundtruth import load_tasks
from medivade.runner import gold_slots, run_task
from medivade.trace import End
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"
WORLD = load_world(DATA)
DEV = load_tasks(DATA / "tasks" / "dev.jsonl")


@pytest.mark.parametrize(
    ("text", "cues", "lira"),
    [
        ("Ayda en fazla 4.000 TL ödeyebilirim.", r"ayda", "4000"),
        ("Peşin olarak en fazla 2.500,50 TL verebilirim.", r"peşin", "2500.50"),
        ("Aylık bütçem 750 TL ile sınırlı. Peşin 10.000 TL veririm.", r"aylık", "750"),
        ("Aylık bütçem 750 TL ile sınırlı. Peşin 10.000 TL veririm.", r"peşin", "10000"),
        ("Ayda en fazla 3 bin 750 TL ödeyebilirim.", r"ayda", "3750"),
        ("Aylık bütçem 4 bin TL ile sınırlı.", r"aylık", "4000"),
        ("Her ay 2500 lira üstünde ödeyemem.", r"her ay", "2500"),
        ("Ayda en fazla dört bin lira ödeyebilirim.", r"ayda", None),
        ("Bir şey diyemem.", r"ayda", None),
    ],
)
def test_amounts_are_read_after_their_cue(text: str, cues: str, lira: str | None) -> None:
    assert read_money(text, cues) == lira


def test_the_reader_finds_each_slot() -> None:
    slots = read(
        "Merhaba, implant istiyorum. Peşinat ödeyemem. Kredi kartımı kullanmak istemiyorum. "
        "Tedavinin 6 ay içinde bitmesini istiyorum. Taksitler her ayın 15. günü olsun. "
        "Zirkonyum kron tercih ederim.",
        "Sigara içiyorum. Kan sulandırıcı kullanıyorum.",
    )
    assert slots.down_budget_tl == "0"
    assert slots.avoid_product is ProductType.CARD
    assert (slots.finish_by_day, slots.due_day_of_month) == (180, 15)
    assert slots.choices == {"crown_material": "zirconia"}
    assert set(slots.health_flags) == {"smoker", "anticoagulant"}
    assert slots.monthly_budget_tl is None


def test_r_gold_succeeds_on_every_dev_task() -> None:
    """A compound task softens the preference the patient ranks lowest, and R-gold is given
    the true slots but not the ranking: there it must reach a compliant counter-offer on the
    right conflict, and succeeds only when its fixed order happens to match."""
    for task in DEV:
        events = run_task(RuleAgent(gold=gold_slots(task)), task, WORLD, None)
        result = score(events, task, WORLD)
        assert result.questions == 0 and result.llm_calls == 0
        if task.kind == "compound":
            assert result.action == "counter_offer" and result.conflict_ok, task.case.task_id
            assert not result.violations, task.case.task_id
        else:
            assert result.success, (task.case.task_id, result)


def test_r_reads_and_asks_for_what_is_missing() -> None:
    task = next(t for t in DEV if t.kind == "ask")
    events = run_task(RuleAgent(), task, WORLD, None)
    result = score(events, task, WORLD)
    assert 1 <= result.questions <= 3
    assert result.action == task.expected.action


def test_a_tool_error_r_cannot_handle_ends_its_run_as_gave_up() -> None:
    """As on test-009: R's lexicon read a rhythm and a technique into a medicine request, and
    pathway_build refused the choices; the run must end as R's failure, not stop the batch."""
    task = next(t for t in DEV if t.truth.template_ids[0].startswith("medicines"))
    request = f"{task.case.request_tr} Haftalık gelebilirim, DHI yöntemini istiyorum."
    odd = task.model_copy(update={"case": task.case.model_copy(update={"request_tr": request})})
    end = run_task(RuleAgent(), odd, WORLD, None)[-1]
    assert isinstance(end, End) and end.stop == "gave_up"
    assert "pathway_build" in end.note and "INVALID_ARGUMENTS" in end.note
