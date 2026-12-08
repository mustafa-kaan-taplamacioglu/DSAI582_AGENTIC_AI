"""IN-2: every LLM row reads its prompts from the prompt set it is given, never from a constant.

Each file of a copied set gets a unique marker at its end, so the scripts, which route on the
first 40 characters, still answer. Every request must carry exactly one marker (none falls back
to the built-in text), and each row must reach exactly the files it is meant to read.
"""

import shutil
from pathlib import Path

import pytest
from support.agents import (
    WORLD,
    RoleScript,
    Turn,
    _clinical,
    _explain,
    _intake,
    _solve,
    _task,
)
from support.outcomes import proposal_of

from medivade.agents.orchestrator import ORCHESTRATOR, orchestrate
from medivade.agents.system import (
    ASK,
    CLINICAL,
    EXPLAINER,
    INTAKE,
    PLANNER,
    PLANNER_PROPOSE,
    PLANNER_SINGLE,
    MultiAgent,
)
from medivade.baselines.react import ReactAgent
from medivade.instructions import EVAL_V2, P_FILES, S_FILES, PInstructions, load_p, load_s
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse
from medivade.runner import SimulatedPatient, run_task
from medivade.session import Session
from medivade.tools.toolbox import CaseFile, Toolbox

LEAN: JsonObject = {
    "reason": "no health note: the pathway comes from the treatment alone",
    "steps": [
        {"id": "intake", "type": "intake"},
        {"id": "credit", "type": "credit", "after": ["intake"]},
        {"id": "decline", "type": "decline", "after": ["credit"], "unless": "credit_eligible"},
        {"id": "plan", "type": "plan", "after": ["decline"]},
        {"id": "comply", "type": "comply", "after": ["plan"]},
        {"id": "explain", "type": "explain", "after": ["comply"]},
    ],
}


def marker(name: str) -> str:
    return f"\n<<marker {name}>>"


def marked(system: str, names: tuple[str, ...], tmp_path: Path) -> Path:
    folder = tmp_path / system
    shutil.copytree(EVAL_V2 / system, folder)
    for name in names:
        path = folder / name
        path.write_bytes(path.read_bytes() + marker(name).encode("utf-8"))
    return folder


def reached(requests: list[LLMRequest], names: tuple[str, ...]) -> set[str]:
    for request in requests:
        found = [name for name in names if marker(name) in request.system]
        assert len(found) == 1, request.system[:60]
    return {name for name in names for r in requests if marker(name) in r.system}


@pytest.fixture
def p_set(tmp_path: Path) -> PInstructions:
    return load_p(marked("p", P_FILES, tmp_path))


def test_p_plan_reads_intake_ask_clinical_planner_and_explainer(p_set: PInstructions) -> None:
    task = _task("plain")
    intake = _intake(task)
    reported = intake[1][0][1]
    missing: Turn = [("report_intake", reported | {"missing": ["due_day_of_month"]})]
    llm = RoleScript(
        {
            INTAKE: [intake[0], missing],
            ASK: [[("report_intake", reported)]],
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    run_task(MultiAgent(instructions=p_set), task, WORLD, llm)
    assert reached(llm.requests, P_FILES) == {
        "intake.md",
        "ask.md",
        "clinical.md",
        "planner.md",
        "explainer.md",
    }


def test_p_reads_the_orchestrator_from_its_set(p_set: PInstructions) -> None:
    task = _task("plain")
    llm = RoleScript(
        {
            ORCHESTRATOR: [[("emit_graph", LEAN)]],
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    run_task(MultiAgent(row="P", graph=orchestrate, instructions=p_set), task, WORLD, llm)
    assert {"orchestrator.md", "intake.md", "planner.md", "explainer.md"} <= reached(
        llm.requests, P_FILES
    )


def test_p_feedback_reads_the_single_pass_planner(p_set: PInstructions) -> None:
    task = _task("conflict")
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER_SINGLE: _solve(task, "plan-3", down_budget_tl=None),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    run_task(MultiAgent(feedback=False, instructions=p_set), task, WORLD, llm)
    found = reached(llm.requests, P_FILES)
    assert "planner-single.md" in found and "planner.md" not in found


def test_p_solver_reads_the_proposing_planner(p_set: PInstructions) -> None:
    task = _task("plain")
    planner: list[Turn] = [
        [
            ("price_quote", {"pathway_id": "pathway-1"}),
            ("plan_propose", proposal_of(task, "quote-2")),
        ],
        [("report_plan", {"plan_id": "plan-3"})],
    ]
    llm = RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER_PROPOSE: planner,
            EXPLAINER: _explain("Your plan is ready."),
        }
    )
    run_task(MultiAgent(row="P-solver", solver=False, instructions=p_set), task, WORLD, llm)
    found = reached(llm.requests, P_FILES)
    assert "planner-propose.md" in found and "planner.md" not in found


class StopProbe(Exception):
    """Raised by the probe after it has seen S's first request."""


class Probe:
    def __init__(self) -> None:
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        raise StopProbe


def test_s_reads_its_prompt_from_its_set(tmp_path: Path) -> None:
    task = _task("plain")
    probe = Probe()
    box = Toolbox(
        WORLD,
        CaseFile(is_adult=task.case.is_adult, profile=task.case.profile),
        SimulatedPatient(task),
    )
    with pytest.raises(StopProbe):
        ReactAgent(load_s(marked("s", S_FILES, tmp_path))).run(task.case, Session(box, probe))
    assert reached(probe.requests, S_FILES) == {"react.md"}


def test_the_defaults_are_the_eval_v2_sets() -> None:
    assert MultiAgent().instructions == load_p()
    assert ReactAgent().instructions == load_s()
    assert CLINICAL == load_p().clinical
