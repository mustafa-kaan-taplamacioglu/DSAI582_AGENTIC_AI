"""RN-1: a model's malformed reply and an oversized request end their task as a failure, while
the cap, a rejected request and an unreachable provider still stop the batch. A4: such a task is
staged by eval-v2's rule like any other stop but `submitted`."""

import pytest
from support.agents import WORLD, RoleScript, _intake, _task

from medivade.agents.system import CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.baselines.react import ReactAgent
from medivade.evaluation.scoring import score
from medivade.evaluation.taxonomy import stage
from medivade.llm.errors import (
    BudgetExceeded,
    InfraUnavailable,
    LLMError,
    ModelOutputError,
    RequestRejected,
    RequestTooLarge,
)
from medivade.llm.types import LLMRequest, LLMResponse
from medivade.runner import run_task
from medivade.trace import End


class Raising:
    def __init__(self, error: LLMError) -> None:
        self.error = error

    def complete(self, request: LLMRequest) -> LLMResponse:
        raise self.error


def malformed() -> ModelOutputError:
    """As the chat adapter raises it: the parser's message, about the raw reply, is the cause."""
    error = ModelOutputError("m sent arguments for plan_solve that are not a JSON object")
    error.__cause__ = ValueError('Invalid JSON: expected value at line 1 column 1, input "{bad"')
    return error


@pytest.mark.parametrize(
    ("error", "stop", "in_note"),
    [
        (malformed(), "model_error", 'input "{bad"'),
        (RequestTooLarge(20_000, 12_384), "too_large", "12384"),
    ],
)
def test_a_malformed_reply_or_an_oversized_request_ends_the_task(
    error: LLMError, stop: str, in_note: str
) -> None:
    events = run_task(ReactAgent(), _task("plain"), WORLD, Raising(error))
    end = events[-1]
    assert isinstance(end, End) and end.stop == stop and end.outcome is None
    assert in_note in end.note.replace(",", "")


@pytest.mark.parametrize(
    "error", [BudgetExceeded("cap"), RequestRejected("HTTP 400"), InfraUnavailable("HTTP 503")]
)
def test_errors_that_stop_a_batch_still_propagate(error: LLMError) -> None:
    with pytest.raises(type(error)):
        run_task(ReactAgent(), _task("plain"), WORLD, Raising(error))


class ClinicalFails:
    """Answers every agent from its script but raises from Clinical, which runs in a thread."""

    def __init__(self, script: RoleScript) -> None:
        self.script = script

    def complete(self, request: LLMRequest) -> LLMResponse:
        if request.system.startswith(CLINICAL[:40]):
            raise malformed()
        return self.script.complete(request)


def test_a_malformed_reply_in_the_parallel_clinical_step_ends_the_task() -> None:
    task = _task("modifier")
    assert task.case.health_note
    script = RoleScript({INTAKE: _intake(task), CLINICAL: [], PLANNER: [], EXPLAINER: []})
    end = run_task(MultiAgent(), task, WORLD, ClinicalFails(script))[-1]
    assert isinstance(end, End) and end.stop == "model_error"


def test_a_task_ended_by_a_malformed_reply_gets_a_stage_by_eval_v2s_rule() -> None:
    task = _task("plain")
    events = run_task(ReactAgent(), task, WORLD, Raising(malformed()))
    found = score(events, task, WORLD)
    assert not found.success and found.stop == "model_error"
    assert stage(task, events, found) == "gave_up"
