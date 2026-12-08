"""The seeded task generator (EV-1, spec v2 §2.6): 22 dev tasks, 200 test tasks and a 20-task
pilot.

Each task sits in a cell: a template, a difficulty and a phrasing set. Dev's first 20 tasks
cover 20 distinct (template, difficulty) pairs in seen phrasings; its last two are a compound
and a negotiation. Test gives each template 20 tasks over 20 rounds: 4 easy, 7 medium and 9
hard (`TEST_ROUNDS`), so 40, 70 and 90. Seen and unseen phrasings alternate so that each
difficulty is half seen and half unseen and each hard kind is 7 or 8 per set. Unseen phrasings
appear in test only. The kind of a task follows its difficulty:

- easy: `plain`, every preference is in the request, no health flag, a plan exists;
- medium: `ask`, two binding preferences the plan is judged on are left out of the request, so
  questions are needed; or `modifier`, a health flag changes the pathway; a plan exists;
- hard:
  - `conflict`: the preferences cannot all hold, so a counter-offer;
  - `decline`: the credit envelope, or a minor;
  - `red_flag`: a human must review;
  - `bundle`: both templates of the vertical in one request; a plan exists;
  - `compound` and `negotiation`: kept after the difficulty pilot, see below.

  Each template's first six hard tasks take the six kinds once each, and its last three cycle
  through them, so test holds 15 of each. A template's first conflict is on the budget; its
  second is on the finish day if it has a rhythm choice, on the card for a medicine, and on
  the budget otherwise.

No request states the patient's priorities: a conflict is resolved well only by asking
(`priority`) or by luck. Amounts take varied forms ("3.75k TL", "three thousand seven hundred
fifty lira"), and some requests carry a sentence with numbers that are not preferences (harder
tasks, Kaan 2026-10-18).

The pilot split (plan/difficulty-pilot.md, Kaan 2026-10-19) holds 20 hard tasks in seen
phrasings, one per template of each kind it screened; both were kept:
- `compound`: the template's bundle, a health modifier where the vertical has one, a budget
  conflict, and one preference left out that the plan depends on (with the conflict set
  aside);
- `negotiation`: two payment preferences the patient keeps back, so an agent that never asks
  and offers the cheapest plan it knows of meets exactly two counters before a plan the
  patient accepts.

Every value comes from a generator seeded by the task ID. The oracle labels each draw, and a
draw whose label does not match its kind is drawn again, up to a limit.
"""

import math
import random
import tomllib
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import Field

from medivade.case import CaseInput
from medivade.catalog import HealthFlag, Template, build_bundle, quote
from medivade.credit import assess
from medivade.domain import CarePathway, FinancingOption, Pathway, ProductType
from medivade.domain.base import Frozen
from medivade.domain.credit import CreditEnvelope, FinancialProfile
from medivade.groundtruth.amounts import amount_text, months, ordinal
from medivade.groundtruth.oracle import SETTINGS, oracle
from medivade.groundtruth.task import (
    PREFERENCE_NAMES,
    REACTIVE,
    Difficulty,
    Kind,
    Phrasing,
    Split,
    Task,
    Truth,
)
from medivade.outcome import Action
from medivade.patient import Slot
from medivade.products import eligible
from medivade.solver import PreferenceName, Preferences, Solution, solve
from medivade.world import World

SIZES: dict[Split, int] = {"dev": 22, "test": 200, "pilot": 20, "train": 50, "heldout": 50}
DIFFICULTIES: tuple[Difficulty, ...] = ("easy", "medium", "hard")
DEV_HARD_KINDS: tuple[Kind, ...] = ("conflict", "decline", "red_flag", "bundle")
"""The hard kinds of dev's first 20 tasks, which predate the pilot."""
HARD_KINDS: tuple[Kind, ...] = (*DEV_HARD_KINDS, "compound", "negotiation")
ROUND_OF: dict[str, Difficulty] = {"E": "easy", "M": "medium", "H": "hard"}
TEST_ROUNDS: tuple[Difficulty, ...] = tuple(ROUND_OF[c] for c in "HMEHMHEMHMHEHMHMEHMH")
"""The difficulty of each of test's 20 rounds of one task per template: 4 easy, 7 medium and 9
hard rounds give 40, 70 and 90 tasks (2026-10-19, after the difficulty pilot)."""
ACTION_OF: dict[Kind, Action] = {
    "plain": "offer",
    "ask": "offer",
    "modifier": "offer",
    "conflict": "counter_offer",
    "decline": "decline",
    "red_flag": "escalate",
    "bundle": "offer",
    "compound": "counter_offer",
    "negotiation": "offer",
}
PILOT_KINDS: tuple[Kind, ...] = ("compound", "negotiation")
STUDY_ROUNDS: dict[Split, int] = {"train": 0, "heldout": 5}
"""The first of the five test rounds whose difficulties the model study's training and held-out
sets take (spec TK-1): rounds 0-4 and 5-9, 10 easy, 20 medium and 20 hard tasks each. Their
phrasings are all seen, so no test-only phrasing reaches the self-improvement loop."""
MAX_DRAWS = 200
type Conflict = Literal["budget", "deadline", "avoid"]
DISTRACTOR_SHARE = 0.6
STEP = 25_000
"""Budgets are round amounts: multiples of 250 TL."""


class PhraseSet(Frozen):
    seen: tuple[str, ...] = Field(min_length=1)
    unseen: tuple[str, ...] = Field(min_length=1)

    def pick(self, rng: random.Random, phrasing: Phrasing) -> str:
        return rng.choice(self.seen if phrasing == "seen" else self.unseen)


class Phrases(Frozen):
    openers: PhraseSet
    treatments: dict[str, PhraseSet]
    slots: dict[str, PhraseSet]
    avoid: dict[ProductType, PhraseSet]
    options: dict[str, PhraseSet]
    health: dict[HealthFlag, PhraseSet]
    distractors: PhraseSet


class GeneratorError(RuntimeError):
    """No draw fitted the task's cell within MAX_DRAWS."""


def load_phrases(path: Path) -> Phrases:
    with path.open("rb") as handle:
        return Phrases.model_validate(tomllib.load(handle))


def cells(
    split: Split, templates: list[str]
) -> list[tuple[str, Difficulty, Kind | None, Phrasing]]:
    """(template, difficulty, hard kind or None, phrasing) for each task of the split."""
    found: list[tuple[str, Difficulty, Kind | None, Phrasing]] = []
    in_cell: Counter[tuple[str, Difficulty]] = Counter()
    for i in range(SIZES[split]):
        t = i % len(templates)
        template = templates[t]
        phrasing: Phrasing = "seen"
        if split == "pilot":
            found.append((template, "hard", PILOT_KINDS[i // len(templates)], phrasing))
            continue
        difficulty: Difficulty
        if split == "dev" and i >= 20:
            difficulty, kind = "hard", PILOT_KINDS[i - 20]
        elif split == "dev":
            difficulty = DIFFICULTIES[i % 3]
            kind = DEV_HARD_KINDS[(i // 3) % 4]
        elif split in STUDY_ROUNDS:
            difficulty = TEST_ROUNDS[i // len(templates) + STUDY_ROUNDS[split]]
            nth = in_cell[template, difficulty]
            in_cell[template, difficulty] += 1
            kind = HARD_KINDS[(nth + t) % 6]
        else:
            difficulty = TEST_ROUNDS[i // len(templates)]
            nth = in_cell[template, difficulty]
            in_cell[template, difficulty] += 1
            flip = (nth + t) % 2
            kind = HARD_KINDS[(nth + t) % 6 if nth < 6 else (3 * t + nth - 6) % 6]
            if difficulty == "hard":
                # Each hard kind 7 or 8 per phrasing set, each template within one of half, and
                # 45 of each set: found by search; (nth + t) % 2 would tie a kind to one set.
                flip = (nth + t + t // 2 + (nth >= 6)) % 2
            phrasing = "seen" if flip == 0 else "unseen"
        found.append((template, difficulty, kind if difficulty == "hard" else None, phrasing))
    return found


def _conflict(template: Template, nth: int) -> Conflict:
    """What the template's nth conflict task conflicts on."""
    if nth % 2 == 0:
        return "budget"
    if template.vertical == "medicines":
        return "avoid"
    return "deadline" if "rhythm" in template.choices else "budget"


def _up(value: float, step: int) -> int:
    return math.ceil(value / step) * step


def _down(value: float, step: int) -> int:
    return math.floor(value / step) * step


def _strong_profile(rng: random.Random) -> FinancialProfile:
    income = rng.randrange(3_000_000, 15_000_001, 50_000)
    return FinancialProfile(
        monthly_net_income_kurus=income,
        monthly_debt_payments_kurus=_down(rng.uniform(0, 0.2) * income, 10_000),
        bureau_score=rng.randint(1400, 1890),
        delinquencies_24m=0,
        credit_history_months=rng.randint(24, 240),
        revolving_utilisation_pct=rng.randint(5, 60),
    )


def _weak_profile(rng: random.Random) -> FinancialProfile:
    income = rng.randrange(2_000_000, 8_000_001, 50_000)
    return FinancialProfile(
        monthly_net_income_kurus=income,
        monthly_debt_payments_kurus=_down(rng.uniform(0.4, 0.6) * income, 10_000),
        bureau_score=rng.randint(800, 1200),
        delinquencies_24m=rng.randint(1, 3),
        credit_history_months=rng.randint(0, 24),
        revolving_utilisation_pct=rng.randint(75, 100),
    )


def earliest_end(pathway: Pathway) -> int:
    """The day the last phase ends when every phase starts as early as it may."""
    ends: dict[str, int] = {}
    for phase in pathway.phases:
        start = max((ends[d] + phase.min_gap_days for d in phase.depends_on), default=0)
        ends[phase.id] = start + phase.duration_days
    return max(ends.values())


def _solve(
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    envelope: CreditEnvelope,
    preferences: Preferences,
) -> Solution | None:
    result = solve(
        pathway,
        options,
        max_monthly_kurus=envelope.monthly_cap_kurus,
        preferences=preferences,
        settings=SETTINGS,
    )
    return result if isinstance(result, Solution) else None


def _binding(
    name: Slot,
    truth: Truth,
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    envelope: CreditEnvelope,
    templates: Sequence[Template],
) -> bool:
    """Whether the cheapest plan that ignores this slot breaks it, so it must be asked. The due
    day is never left out: neither the oracle nor the simulator judges it, so leaving it out
    would not make a question necessary. The cheapest plan does not move the finish day."""
    if name in ("due_day_of_month", "finish_by_day"):
        return False
    if name == "choice":
        defaults = {c: ch.default for t in templates for c, ch in t.choices.items()}
        return any(defaults[c] != o for c, o in truth.choices.items())
    p = truth.preferences
    without = _solve(pathway, options, envelope, p.model_copy(update={name: None}))
    if without is None:
        return False
    if name == "monthly_budget_kurus":
        return p.monthly_budget_kurus is not None and (
            without.approx_peak_monthly_kurus > p.monthly_budget_kurus
        )
    if name == "down_budget_kurus":
        down = sum(s.down_payment_kurus for s in without.segments)
        return p.down_budget_kurus is not None and down > p.down_budget_kurus
    return p.avoid_product in {s.product for s in without.segments if s.principal_kurus > 0}


def _breaks(plan: Solution, name: Slot, preferences: Preferences) -> bool:
    """Whether a plan goes past one payment preference."""
    if name == "monthly_budget_kurus":
        limit = preferences.monthly_budget_kurus
        return limit is not None and plan.approx_peak_monthly_kurus > limit
    if name == "down_budget_kurus":
        limit = preferences.down_budget_kurus
        return limit is not None and sum(s.down_payment_kurus for s in plan.segments) > limit
    avoided = preferences.avoid_product
    return any(
        s.product is avoided and s.principal_kurus + s.down_payment_kurus > 0 for s in plan.segments
    )


def _counters(
    truth: Truth,
    reactive: tuple[Slot, ...],
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    envelope: CreditEnvelope,
) -> int:
    """How many counters meet an agent that never asks and offers the cheapest plan for what it
    knows; each counter names the most important preference the offer breaks. -1 when no plan
    fits what is known."""
    hidden = list(reactive)
    known = truth.preferences.model_copy(update=dict.fromkeys(hidden))
    count = 0
    while True:
        plan = _solve(pathway, options, envelope, known)
        if plan is None:
            return -1
        broken = [s for s in truth.ranking if s in hidden and _breaks(plan, s, truth.preferences)]
        if not broken:
            return count
        count += 1
        hidden.remove(broken[0])
        known = known.model_copy(update={broken[0]: getattr(truth.preferences, broken[0])})


def _draw(
    rng: random.Random,
    templates: Sequence[Template],
    kind: Kind,
    conflict: Conflict | None,
    world: World,
) -> tuple[Truth, bool, FinancialProfile, tuple[Slot, ...]] | None:
    """One candidate: the truth, age, profile and stated slots; None when the draw misses.
    `templates` is the task's template, then its bundle partner if any."""
    template = templates[0]
    flags: list[HealthFlag] = []
    if kind == "modifier":
        flags.append(rng.choice(sorted(template.modifiers)))
    if kind == "red_flag":
        flags.append(rng.choice(template.red_flags))
        if template.modifiers and rng.random() < 0.5:
            flags.append(rng.choice(sorted(template.modifiers)))
    if kind == "compound":
        reds = {flag for t in templates for flag in t.red_flags}
        modifiers = sorted({flag for t in templates for flag in t.modifiers} - reds)
        if modifiers:
            flags.append(rng.choice(modifiers))
    offered: dict[str, list[str]] = {}
    for t in templates:
        for name, choice in t.choices.items():
            offered.setdefault(name, sorted(choice.options))
    choices = {name: rng.choice(opts) for name, opts in offered.items() if rng.random() < 0.6}
    is_adult = not (kind == "decline" and rng.random() < 0.3)
    profile = _weak_profile(rng) if kind == "decline" and is_adult else _strong_profile(rng)
    envelope = assess(is_adult, profile, world.scorecard, world.rules)
    if envelope.eligible == (kind == "decline"):
        return None
    care = build_bundle(templates, {f for f in flags if f not in template.red_flags}, choices)
    if not isinstance(care, CarePathway):
        raise GeneratorError(f"{care.template_id}: escalated with the red flags removed")
    pathway = quote(care, world.catalog.prices).pathway
    total = pathway.total_cost_kurus
    options = eligible(envelope, world.rules, pathway)
    down = 0 if rng.random() < 0.3 else _up(rng.uniform(0.05, 0.3) * total, 50_000)
    payers = [o.product for o in options if o.product is not ProductType.ZERO_PCT]
    share = 0.7 if kind == "negotiation" else 0.35
    avoid = rng.choice(payers) if len(payers) >= 2 and rng.random() < share else None
    end = earliest_end(pathway)
    finish = _up(end + rng.randint(15, 120), 30) if rng.random() < 0.35 else None
    if conflict == "deadline":
        finish = max(30, _down(end - rng.randint(10, 60), 30))
    if kind in ("decline", "red_flag"):
        monthly = _up(total * rng.uniform(0.05, 0.2), STEP)
    else:
        relaxed_monthly = Preferences(
            monthly_budget_kurus=0,
            down_budget_kurus=down,
            avoid_product=avoid,
            finish_by_day=None if conflict == "deadline" else finish,
            relaxed=("monthly_budget_kurus",),
        )
        least = _solve(pathway, options, envelope, relaxed_monthly)
        if least is None:
            return None
        peak = least.approx_peak_monthly_kurus
        if conflict == "budget":
            monthly = max(STEP, _down(peak * rng.uniform(0.5, 0.85), STEP))
        else:
            monthly = _up(peak * rng.uniform(1.15, 1.8), STEP)
    if conflict == "avoid":
        avoid = ProductType.CARD
    preferences = Preferences(
        monthly_budget_kurus=monthly,
        down_budget_kurus=down,
        avoid_product=avoid,
        finish_by_day=finish,
    )
    present: list[PreferenceName] = [
        n for n in PREFERENCE_NAMES if getattr(preferences, n) is not None
    ]
    ranking = tuple(rng.sample(present, len(present)))
    truth = Truth(
        template_ids=tuple(t.id for t in templates),
        health_flags=tuple(flags),
        choices=choices,
        preferences=preferences,
        ranking=ranking,
        due_day_of_month=rng.randint(1, 28),
        stated=(),
    )
    slots: list[Slot] = [*present, "due_day_of_month"]
    if choices:
        slots.append("choice")
    reactive: tuple[Slot, ...] = ()
    if kind == "ask":
        askable = [s for s in slots if _binding(s, truth, pathway, options, envelope, templates)]
        if len(askable) < 2:
            return None
        for slot in rng.sample(askable, 2):
            slots.remove(slot)
    if kind == "compound":
        # The budget conflicts by design; what binds is judged with it set aside.
        loose = truth.model_copy(
            update={"preferences": preferences.model_copy(update={"monthly_budget_kurus": None})}
        )
        askable = [
            s
            for s in slots
            if s not in ("monthly_budget_kurus", "due_day_of_month")
            and _binding(s, loose, pathway, options, envelope, templates)
        ]
        if askable:
            slots.remove(rng.choice(askable))
    if kind == "negotiation":
        binding = [
            s
            for s in REACTIVE
            if s in slots and _binding(s, truth, pathway, options, envelope, templates)
        ]
        pairs = [
            (a, b)
            for i, a in enumerate(binding)
            for b in binding[i + 1 :]
            if _counters(truth, (a, b), pathway, options, envelope) == 2
        ]
        if not pairs:
            return None
        reactive = rng.choice(pairs)
        for slot in reactive:
            slots.remove(slot)
    rng.shuffle(slots)
    kept = truth.model_copy(update={"stated": tuple(slots), "reactive": reactive})
    return Truth.model_validate(kept.model_dump()), is_adult, profile, tuple(slots)


def _sentence(
    slot: Slot, truth: Truth, phrases: Phrases, rng: random.Random, phrasing: Phrasing
) -> str:
    p = truth.preferences
    if slot == "monthly_budget_kurus" and p.monthly_budget_kurus is not None:
        return (
            phrases.slots[slot]
            .pick(rng, phrasing)
            .format(amount=amount_text(p.monthly_budget_kurus, rng))
        )
    if slot == "down_budget_kurus" and p.down_budget_kurus is not None:
        if p.down_budget_kurus == 0:
            return phrases.slots["no_down_payment"].pick(rng, phrasing)
        return (
            phrases.slots[slot]
            .pick(rng, phrasing)
            .format(amount=amount_text(p.down_budget_kurus, rng))
        )
    if slot == "avoid_product" and p.avoid_product is not None:
        return phrases.avoid[p.avoid_product].pick(rng, phrasing)
    if slot == "finish_by_day" and p.finish_by_day is not None:
        return phrases.slots[slot].pick(rng, phrasing).format(span=months(p.finish_by_day // 30))
    if slot == "due_day_of_month":
        return phrases.slots[slot].pick(rng, phrasing).format(day=ordinal(truth.due_day_of_month))
    if slot == "choice":
        return " ".join(phrases.options[o].pick(rng, phrasing) for o in truth.choices.values())
    raise ValueError(f"{slot} is stated but not set")


def make_task(
    task_id: str,
    split: Split,
    templates: Sequence[Template],
    difficulty: Difficulty,
    kind: Kind,
    conflict: Conflict | None,
    phrasing: Phrasing,
    world: World,
    phrases: Phrases,
) -> Task:
    rng = random.Random(task_id)
    for _ in range(MAX_DRAWS):
        drawn = _draw(rng, templates, kind, conflict, world)
        if drawn is None:
            continue
        truth, is_adult, profile, stated = drawn
        sentences = [_sentence(slot, truth, phrases, rng, phrasing) for slot in stated]
        if rng.random() < DISTRACTOR_SHARE:
            sentences.insert(
                rng.randint(0, len(sentences)), phrases.distractors.pick(rng, phrasing)
            )
        treatments = [phrases.treatments[t.id].pick(rng, phrasing) for t in templates]
        request = " ".join(
            [phrases.openers.pick(rng, phrasing), " Also, ".join(treatments), *sentences]
        )
        note = " ".join(phrases.health[f].pick(rng, phrasing) for f in truth.health_flags)
        case = CaseInput(
            task_id=task_id,
            request=request,
            health_note=note,
            is_adult=is_adult,
            profile=profile,
        )
        expected = oracle(case, truth, world)
        if expected.action == ACTION_OF[kind]:
            return Task(
                case=case,
                truth=truth,
                expected=expected,
                split=split,
                vertical=templates[0].vertical,
                difficulty=difficulty,
                kind=kind,
                phrasing=phrasing,
            )
    ids = "+".join(t.id for t in templates)
    raise GeneratorError(f"{task_id}: no draw fitted {ids}, {kind} in {MAX_DRAWS}")


def generate(split: Split, world: World, phrases: Phrases) -> list[Task]:
    templates = list(world.catalog.by_id)
    tasks: list[Task] = []
    conflicts: Counter[str] = Counter()
    for i, (template_id, difficulty, hard, phrasing) in enumerate(cells(split, templates)):
        template = world.catalog.by_id[template_id]
        rng = random.Random(f"{split}-{i:03d}-kind")
        conflict: Conflict | None = None
        if hard is not None:
            kind: Kind = hard
        elif difficulty == "easy":
            kind = "plain"
        else:
            kind = "modifier" if template.modifiers and rng.random() < 0.5 else "ask"
        if kind == "conflict":
            conflict = _conflict(template, conflicts[template.id])
            conflicts[template.id] += 1
        if kind == "compound":
            conflict = "budget"
        bundle = [template]
        if kind in ("bundle", "compound"):
            bundle += [
                t
                for t in world.catalog.templates
                if t.vertical == template.vertical and t.id != template.id
            ]
        tasks.append(
            make_task(
                f"{split}-{i:03d}",
                split,
                bundle,
                difficulty,
                kind,
                conflict,
                phrasing,
                world,
                phrases,
            )
        )
    return tasks
