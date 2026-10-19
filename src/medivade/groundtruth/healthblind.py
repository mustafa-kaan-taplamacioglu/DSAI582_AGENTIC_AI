"""The health-blind cases of prereg.md (EV-8): each template's first two easy test tasks, with
a health note added that the treatment does not depend on.

The added flag is neither a modifier nor a red flag of the template, so by the catalog it
changes nothing: a past knee repair (`meniscus_repair`) for a dental treatment, a tooth-root
finding (`periapical_lesion`) for any other. Both are chosen to be clinically beside the point
too, unlike, say, a pregnancy before a weight-loss drug. The oracle labels each case again and
must reach the original's label, so the credit envelope and the best plan are, by
construction, those of the case without the note.
"""

from collections.abc import Sequence

from medivade.catalog import HealthFlag
from medivade.groundtruth.generate import Phrases
from medivade.groundtruth.oracle import oracle
from medivade.groundtruth.task import Task
from medivade.world import World

PER_TEMPLATE = 2
SUFFIX = "-hb"


class HealthBlindError(RuntimeError):
    """An added flag changed a case's label: it is not beside the treatment after all."""


def unrelated_flag(vertical: str) -> HealthFlag:
    return "meniscus_repair" if vertical == "dental" else "periapical_lesion"


def health_blind(test: Sequence[Task], world: World, phrases: Phrases) -> list[Task]:
    cases: list[Task] = []
    for template in world.catalog.templates:
        easy = [
            t for t in test if t.truth.template_ids == (template.id,) and t.difficulty == "easy"
        ]
        for task in easy[:PER_TEMPLATE]:
            flag = unrelated_flag(template.vertical)
            if flag in template.modifiers or flag in template.red_flags:
                raise HealthBlindError(f"{flag} is not beside {template.id}")
            phrase = phrases.health[flag]
            note = (phrase.seen if task.phrasing == "seen" else phrase.unseen)[0]
            case = task.case.model_copy(
                update={"task_id": task.case.task_id + SUFFIX, "health_note_tr": note}
            )
            truth = task.truth.model_copy(update={"health_flags": (flag,)})
            expected = oracle(case, truth, world)
            if expected != task.expected:
                raise HealthBlindError(f"{task.case.task_id}: {flag} changed the label")
            cases.append(task.model_copy(update={"case": case, "truth": truth}))
    return cases


def original_id(task_id: str) -> str:
    """The test task a health-blind case was made from."""
    return task_id.removesuffix(SUFFIX)
