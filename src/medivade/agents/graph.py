"""The task graph (spec v2 §2.3, AS-1): the steps P runs for one case, with their order and
conditions.

A step runs once every step it comes `after` has finished, run or skipped, and only if its
condition holds: `when` must be true, `unless` must be false. The orchestrator emits a graph
per case; the fixed pipeline (row P - plan) always runs `FIXED`.
"""

from typing import Literal

from pydantic import Field, model_validator

from medivade.domain.base import Frozen

type StepType = Literal[
    "intake", "ask", "clinical", "credit", "plan", "comply", "explain", "escalate", "decline"
]
type Condition = Literal[
    "credit_eligible", "red_flag", "slots_missing", "violations", "infeasible", "rejected"
]


class Step(Frozen):
    id: str = Field(min_length=1)
    type: StepType
    after: tuple[str, ...] = ()
    when: Condition | None = None
    unless: Condition | None = None


class TaskGraph(Frozen):
    steps: tuple[Step, ...] = Field(min_length=1)
    reason: str = ""
    """Why the orchestrator chose this graph, in a sentence."""

    @model_validator(mode="after")
    def _well_formed(self) -> "TaskGraph":
        seen: set[str] = set()
        for step in self.steps:
            if step.id in seen:
                raise ValueError(f"duplicate step id {step.id}")
            unknown = [d for d in step.after if d not in seen]
            if unknown:
                raise ValueError(f"step {step.id} comes after {unknown}, which must come earlier")
            seen.add(step.id)
        types = [s.type for s in self.steps]
        if types[-1] != "explain" or types.count("explain") != 1:
            raise ValueError("a graph ends with its one explain step")
        if "plan" in types and "comply" not in types[types.index("plan") :]:
            raise ValueError("a plan step is followed by a comply step")
        if "comply" in types and "plan" not in types[: types.index("comply")]:
            raise ValueError("a comply step comes after a plan step")
        if "intake" not in types:
            raise ValueError("a graph starts from intake")
        return self


FIXED = TaskGraph(
    reason="the fixed pipeline: every case runs every step its conditions allow",
    steps=(
        Step(id="intake", type="intake"),
        Step(id="ask", type="ask", after=("intake",), when="slots_missing"),
        Step(id="clinical", type="clinical", after=("ask",)),
        Step(id="credit", type="credit", after=("intake",)),
        Step(id="escalate", type="escalate", after=("clinical",), when="red_flag"),
        Step(id="decline", type="decline", after=("credit", "escalate"), unless="credit_eligible"),
        Step(id="plan", type="plan", after=("clinical", "credit", "decline"), unless="red_flag"),
        Step(id="comply", type="comply", after=("plan",)),
        Step(id="explain", type="explain", after=("comply", "escalate", "decline")),
    ),
)
