"""P's shared working memory, with what each agent may read and write (AS-2, spec v2 §2.2).

The memory is the only channel between agents. Each agent sees a view of the fields it may read,
which is how health data stays with Clinical and money stays away from it (context
management). A write outside an agent's fields fails loudly. The Planner's revision log keeps
every round's trigger, plan and outcome, so a revision can avoid repeating an offer.
"""

from typing import Literal

from pydantic import JsonValue

from medivade.domain.base import Frozen
from medivade.llm.types import JsonObject

type Agent = Literal[
    "orchestrator",
    "intake",
    "clinical",
    "credit",
    "planner",
    "compliance",
    "explainer",
    "dispatcher",
]
type FieldName = Literal[
    "request_tr",
    "has_health_note",
    "health_note_tr",
    "slots",
    "pathway",
    "escalation",
    "envelope",
    "quote",
    "plan",
    "violations",
    "verdict",
    "revisions",
    "explanation",
]

READS: dict[Agent, frozenset[FieldName]] = {
    "orchestrator": frozenset(
        {
            "request_tr",
            "has_health_note",
            "slots",
            "escalation",
            "envelope",
            "violations",
            "verdict",
            "revisions",
        }
    ),
    "intake": frozenset({"request_tr", "slots"}),
    "clinical": frozenset({"health_note_tr", "slots"}),
    "credit": frozenset(),
    "planner": frozenset(
        {"slots", "pathway", "envelope", "quote", "plan", "violations", "verdict", "revisions"}
    ),
    "compliance": frozenset({"plan"}),
    "explainer": frozenset({"slots", "escalation", "envelope", "quote", "plan", "verdict"}),
    "dispatcher": frozenset(
        {
            "request_tr",
            "has_health_note",
            "health_note_tr",
            "slots",
            "pathway",
            "escalation",
            "envelope",
            "quote",
            "plan",
            "violations",
            "verdict",
            "revisions",
            "explanation",
        }
    ),
}
"""The dispatcher is code: it reads every field to evaluate conditions and route the steps."""
WRITES: dict[Agent, frozenset[FieldName]] = {
    "orchestrator": frozenset(),
    "intake": frozenset({"slots"}),
    "clinical": frozenset({"pathway", "escalation"}),
    "credit": frozenset({"envelope"}),
    "planner": frozenset({"quote", "plan", "revisions"}),
    "compliance": frozenset({"violations"}),
    "explainer": frozenset({"explanation"}),
    "dispatcher": frozenset(
        {"request_tr", "has_health_note", "health_note_tr", "verdict", "violations", "revisions"}
    ),
}
"""Credit reads nothing from memory: its tool reads the applicant's form, which has no health
field (EV-8)."""


class AccessDenied(Exception):
    """An agent touched a field outside its rules."""


class Revision(Frozen):
    round: int
    trigger: Literal["violations", "infeasible", "rejected"]
    detail: str
    plan_id: str | None = None


class Memory:
    def __init__(self) -> None:
        self._fields: dict[FieldName, JsonValue] = {}
        self.revisions: list[Revision] = []

    def write(self, agent: Agent, name: FieldName, value: JsonValue) -> None:
        if name not in WRITES[agent]:
            raise AccessDenied(f"{agent} may not write {name}")
        self._fields[name] = value

    def get(self, agent: Agent, name: FieldName) -> JsonValue:
        if name not in READS[agent] and name not in WRITES[agent]:
            raise AccessDenied(f"{agent} may not read {name}")
        return self._fields.get(name)

    def view(self, agent: Agent) -> JsonObject:
        """The fields this agent may read, for its prompt."""
        found: JsonObject = {
            name: self._fields[name] for name in sorted(READS[agent]) if name in self._fields
        }
        if "revisions" in READS[agent] and self.revisions:
            found["revisions"] = [r.model_dump() for r in self.revisions]
        return found

    def log(self, agent: Agent, revision: Revision) -> None:
        if "revisions" not in WRITES[agent]:
            raise AccessDenied(f"{agent} may not write revisions")
        self.revisions.append(revision)
