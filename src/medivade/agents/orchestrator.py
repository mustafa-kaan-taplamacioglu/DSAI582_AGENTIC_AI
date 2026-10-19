"""P's orchestrator (AS-1): an LLM that emits the task graph for one case.

It sees the request and whether a health note exists, never the note itself. Its graph is
checked against the schema outside its own loop: an invalid graph gets one retry that carries
the error, and a second invalid graph ends the run (spec v2 §2.3).
"""

import json

from pydantic import Field, JsonValue, ValidationError

from medivade.agents.graph import TaskGraph
from medivade.agents.system import AgentGaveUp, CaseRun, run_agent
from medivade.domain.base import Frozen

ORCHESTRATOR = """\
You are the Orchestrator of the payment planner of a clinic in Turkey. Plan the work for this
case as a task graph and emit it with emit_graph. Steps run in order once the steps they come after
have finished (run or skipped); a step with `when` runs only if its condition holds, with
`unless` only if it does not.

Step types:
- intake: read the request (always first);
- ask: ask the patient what the request leaves out (use when: slots_missing);
- clinical: read the health note and build the pathway (needed when a health note exists;
  without one the pathway is built from the treatment alone and clinical can be left out);
- credit: assess the applicant (runs in parallel with clinical);
- escalate (when: red_flag) and decline (unless: credit_eligible) end the case early;
- plan, then comply: find the plan and check it, revising until the patient accepts;
- explain: the explanation to the patient (always last).
Conditions: credit_eligible, red_flag, slots_missing, violations, infeasible, rejected.
Keep the graph as small as the case allows, and say in `reason` why it fits this case."""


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
            system=ORCHESTRATOR,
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
