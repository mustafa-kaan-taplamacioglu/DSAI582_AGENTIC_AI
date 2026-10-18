"""`pathway.build`: a template, the health flags and the patient's choices → a care pathway.

This is the Clinical agent's tool, and the only code that reads health flags (spec v2 §2.2). A
red flag returns an `Escalation`, so a human reviews the case. Otherwise the choices and the
modifiers of the flags that are present apply to the template. Added phases go in first, so
that a gap moved by another effect is moved on top of the gap the added phase sets. Flags that
do not concern the template change nothing.
"""

from collections.abc import Collection, Mapping

from medivade.catalog.model import (
    AddDays,
    AddItems,
    AddPhase,
    Effect,
    ExtendGap,
    HealthFlag,
    Template,
)
from medivade.domain import CarePathway, CarePhase
from medivade.domain.base import Frozen


class Escalation(Frozen):
    template_id: str
    red_flags: tuple[HealthFlag, ...]


def _apply(phases: list[CarePhase], effect: Effect) -> list[CarePhase]:
    if isinstance(effect, AddPhase):
        at = next(i for i, p in enumerate(phases) if p.id == effect.before)
        waiting = phases[at]
        kept = tuple(d for d in waiting.depends_on if d not in effect.phase.depends_on)
        moved = waiting.model_copy(
            update={
                "depends_on": (effect.phase.id, *kept),
                "min_gap_days": effect.min_gap_after,
                "max_gap_days": effect.max_gap_after,
            }
        )
        return [*phases[:at], effect.phase, moved, *phases[at + 1 :]]
    updated: list[CarePhase] = []
    for phase in phases:
        if phase.id != effect.phase:
            updated.append(phase)
        elif isinstance(effect, AddItems):
            items = dict(phase.items)
            for item, quantity in effect.items.items():
                items[item] = items.get(item, 0) + quantity
            updated.append(phase.model_copy(update={"items": items}))
        elif isinstance(effect, AddDays):
            updated.append(
                phase.model_copy(update={"duration_days": phase.duration_days + effect.days})
            )
        elif isinstance(effect, ExtendGap):
            longest = None if phase.max_gap_days is None else phase.max_gap_days + effect.days
            updated.append(
                phase.model_copy(
                    update={
                        "min_gap_days": phase.min_gap_days + effect.days,
                        "max_gap_days": longest,
                    }
                )
            )
    return updated


def build_pathway(
    template: Template, flags: Collection[HealthFlag], choices: Mapping[str, str]
) -> CarePathway | Escalation:
    """`choices` maps a choice name to an option; a choice left out takes its default."""
    red = tuple(flag for flag in template.red_flags if flag in flags)
    if red:
        return Escalation(template_id=template.id, red_flags=red)
    unknown = sorted(set(choices) - set(template.choices))
    if unknown:
        raise ValueError(f"{template.id} has no choices {unknown}; it has {list(template.choices)}")
    effects: list[Effect] = []
    for name, choice in template.choices.items():
        option = choices.get(name, choice.default)
        if option not in choice.options:
            raise ValueError(
                f"{template.id}: {name} is one of {list(choice.options)}, not {option!r}"
            )
        effects.extend(choice.options[option])
    for flag, modifier in template.modifiers.items():
        if flag in flags:
            effects.extend(modifier)
    phases = list(template.phases)
    for effect in sorted(effects, key=lambda e: not isinstance(e, AddPhase)):
        phases = _apply(phases, effect)
    return CarePathway.model_validate(
        {"template_id": template.id, "phases": [p.model_dump() for p in phases]}
    )
