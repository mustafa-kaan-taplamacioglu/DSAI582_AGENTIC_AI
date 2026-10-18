"""The difficulty pilot's tasks (plan/difficulty-pilot.md): each kind is what its definition
says, checked through the real solver, plan builder and simulated patient, not through the
generator's own helpers."""

from pathlib import Path

import pytest

from medivade.catalog import build_bundle, quote
from medivade.credit import assess
from medivade.domain import CarePathway
from medivade.groundtruth import Task, load_tasks
from medivade.groundtruth.oracle import SETTINGS
from medivade.groundtruth.simulator import NOT_YET_TR, ask, judge
from medivade.groundtruth.task import Truth
from medivade.plans import offer_of, to_plan
from medivade.products import eligible
from medivade.solver import Preferences, Solution, solve
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"
WORLD = load_world(DATA)
PILOT = load_tasks(DATA / "tasks" / "pilot.jsonl")
COMPOUND = [t for t in PILOT if t.kind == "compound"]
NEGOTIATION = [t for t in PILOT if t.kind == "negotiation"]


def _cheapest(task: Task, preferences: Preferences) -> tuple[Solution, CarePathway]:
    templates = [WORLD.catalog.by_id[t] for t in task.truth.template_ids]
    care = build_bundle(templates, set(task.truth.health_flags), task.truth.choices)
    assert isinstance(care, CarePathway)
    pathway = quote(care, WORLD.catalog.prices).pathway
    envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
    found = solve(
        pathway,
        eligible(envelope, WORLD.rules, pathway),
        max_monthly_kurus=envelope.monthly_cap_kurus,
        preferences=preferences,
        settings=SETTINGS,
    )
    assert isinstance(found, Solution), task.case.task_id
    return found, care


def test_the_pilot_holds_each_template_once_per_kind() -> None:
    assert len(COMPOUND) == len(NEGOTIATION) == 10
    assert {t.phrasing for t in PILOT} == {"seen"} and {t.difficulty for t in PILOT} == {"hard"}
    for kind in (COMPOUND, NEGOTIATION):
        assert len({t.truth.template_ids[0] for t in kind}) == 10
    assert {t.expected.action for t in COMPOUND} == {"counter_offer"}
    assert {t.expected.action for t in NEGOTIATION} == {"offer"}


def test_a_compound_task_stacks_a_bundle_a_modifier_a_conflict_and_a_question() -> None:
    for task in COMPOUND:
        ids = task.truth.template_ids
        templates = [WORLD.catalog.by_id[t] for t in ids]
        assert len(ids) == 2 and len({t.vertical for t in templates}) == 1, task.case.task_id
        reds = {f for t in templates for f in t.red_flags}
        modifiers = {f for t in templates for f in t.modifiers} - reds
        assert len(task.truth.health_flags) == (1 if modifiers else 0)
        assert set(task.truth.health_flags) <= modifiers
        assert "monthly_budget_kurus" in task.expected.core
        p = task.truth.preferences
        left_out = [
            name
            for name in ("down_budget_kurus", "avoid_product")
            if getattr(p, name) is not None and name not in task.truth.stated
        ]
        assert len(left_out) == 1, task.case.task_id
        # It binds once the budget conflict is set aside: the cheapest plan without it breaks it.
        loose = p.model_copy(update={"monthly_budget_kurus": None, left_out[0]: None})
        plan, _ = _cheapest(task, loose)
        if left_out[0] == "down_budget_kurus":
            assert p.down_budget_kurus is not None
            assert sum(s.down_payment_kurus for s in plan.segments) > p.down_budget_kurus
        else:
            assert p.avoid_product in {s.product for s in plan.segments if s.principal_kurus}


@pytest.mark.parametrize("task", NEGOTIATION, ids=lambda t: t.case.task_id)
def test_a_negotiation_takes_two_counters_for_an_agent_that_never_asks(task: Task) -> None:
    truth = task.truth
    assert len(truth.reactive) == 2
    known = truth.preferences.model_copy(update=dict.fromkeys(truth.reactive))
    revealed: list[str] = []
    for _ in range(4):
        found, care = _cheapest(task, known)
        priced = quote(care, WORLD.catalog.prices).pathway
        envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
        plan = to_plan(
            found.phase_starts,
            found.segments,
            priced,
            eligible(envelope, WORLD.rules, priced),
            due_day_of_month=truth.due_day_of_month,
            provenance="test",
        )
        verdict = judge(
            offer_of(plan, priced, truth.template_ids, truth.choices), truth, task.expected
        )
        if verdict.decision == "accept":
            break
        assert verdict.decision == "counter" and verdict.broken[0] in truth.reactive
        name = verdict.broken[0]
        told = Truth.model_validate(truth.model_dump() | {"reactive": ()})
        assert verdict.text_tr.endswith(ask(name, told).text_tr), verdict.text_tr
        revealed.append(name)
        known = known.model_copy(update={name: getattr(truth.preferences, name)})
    assert verdict.decision == "accept" and sorted(revealed) == sorted(truth.reactive)


def test_a_reactive_preference_is_not_told_when_asked_but_is_in_the_counter() -> None:
    task = NEGOTIATION[0]
    truth = task.truth
    for slot in truth.reactive:
        assert ask(slot, truth).text_tr == NOT_YET_TR
    priorities = ask("priority", truth).text_tr
    told = Truth.model_validate(truth.model_dump() | {"reactive": ()})
    for slot in truth.reactive:
        assert ask(slot, told).text_tr != NOT_YET_TR
    hidden_words = {"monthly_budget_kurus": "aylık", "down_budget_kurus": "peşinat"}
    for slot in truth.reactive:
        if slot in hidden_words:
            assert hidden_words[slot] not in priorities
