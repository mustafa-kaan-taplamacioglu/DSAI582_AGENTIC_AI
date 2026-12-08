"""P's orchestrator (AS-1): an LLM that emits the task graph for one case.

It sees the request and whether a health note exists, never the note itself. Its graph is
checked against the schema outside its own loop: an invalid graph gets one retry that carries
the error, and a second invalid graph ends the run (spec v2 §2.3).
"""

import json

from pydantic import Field, JsonValue, ValidationError

from medivade.agents.graph import TaskGraph
from medivade.agents.system import EVAL_V2_P, AgentGaveUp, CaseRun, run_agent
from medivade.domain.base import Frozen

ORCHESTRATOR = EVAL_V2_P.orchestrator
"""An alias for tests; `orchestrate` reads the prompt from `CaseRun.instructions`."""


STEP_TYPES: list[JsonValue] = [
    "intake",
    "ask",
    "clinical",
    "credit",
    "plan",
    "comply",
    "explain",
    "escalate",
    "decline",
]
CONDITIONS: list[JsonValue] = [
    "credit_eligible",
    "red_flag",
    "slots_missing",
    "violations",
    "infeasible",
    "rejected",
]


class StepDraft(Frozen):
    """A step as the model writes it. The allowed values show in the schema; they are checked
    by TaskGraph afterwards, so a wrong value costs the one retry (AS-1)."""

    id: str
    type: str = Field(json_schema_extra={"enum": STEP_TYPES})
    after: list[str] = Field(default_factory=list)
    when: str | None = Field(default=None, json_schema_extra={"enum": [*CONDITIONS, None]})
    unless: str | None = Field(default=None, json_schema_extra={"enum": [*CONDITIONS, None]})


class GraphDraft(Frozen):
    steps: list[StepDraft]
    reason: str = ""


def orchestrate(state: CaseRun) -> TaskGraph:
    view = json.dumps(state.memory.view("orchestrator"), ensure_ascii=False)
    error = ""
    for _ in range(2):
        user = view if not error else f"{view}\n\nYour last graph was invalid: {error}"
        draft = run_agent(
            state.session,
            system=state.instructions.orchestrator,
            user=user,
            tools=(),
            report=("emit_graph", "Emit the task graph for this case.", GraphDraft),
        )
        try:
            graph = TaskGraph.model_validate(draft.model_dump())
        except ValidationError as invalid:
            error = str(invalid)
            continue
        state.graphs.append(graph)
        return graph
    raise AgentGaveUp(f"the orchestrator gave two invalid graphs; last error: {error}")
