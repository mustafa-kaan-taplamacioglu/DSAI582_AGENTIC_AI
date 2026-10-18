"""Row NoTools: one LLM, no tools; its report becomes the Outcome as it stands (spec v2 §2.7).

The oracle's own decision, reported the way NoTools reports, succeeds on every dev task: the
conversion from lira and months loses nothing. The model's prompt holds the catalog, the rules
and the envelope, it is offered no tool but its report, and a malformed plan goes back to it.
"""

import json

import pytest
from support.agents import DEV, WORLD, RoleScript
from support.outcomes import report_of

from medivade.baselines.notools import SYSTEM, NoTools
from medivade.evaluation.scoring import score
from medivade.llm.types import JsonObject
from medivade.runner import run_task
from medivade.trace import End, ToolStep


def _llm(*reports: JsonObject) -> RoleScript:
    return RoleScript({SYSTEM: [[("submit_case", report)] for report in reports]})


def test_the_oracles_decision_reported_without_tools_succeeds_on_every_dev_task() -> None:
    for task in DEV:
        events = run_task(NoTools(), task, WORLD, _llm(report_of(task, WORLD)))
        result = score(events, task, WORLD)
        assert result.success, (task.case.task_id, result)


def test_the_prompt_holds_the_catalog_rules_and_envelope_and_no_tool() -> None:
    task = next(t for t in DEV if t.kind == "plain")
    llm = _llm(report_of(task, WORLD))
    events = run_task(NoTools(), task, WORLD, llm)
    [request] = llm.requests
    assert [t.name for t in request.tools] == ["submit_case"]
    assert request.max_output_tokens == 4_096
    assert '"tdb-1-2"' in request.system and '"term_bands"' in request.system
    assert "cite" not in request.system
    assert task.case.request_tr in request.messages[0].text
    envelope = json.loads(request.messages[0].text.split("Credit envelope: ", 1)[1])
    assert envelope["eligible"] is True and "monthly_cap" in envelope
    assert [e.event.name for e in events if isinstance(e, ToolStep)] == ["credit_assess"]
    end = events[-1]
    assert isinstance(end, End) and end.outcome is not None and end.outcome.plan is not None
    assert {s.provenance for s in end.outcome.plan.segments} == {"notools"}


def test_a_plan_that_is_not_well_formed_goes_back_to_the_model() -> None:
    task = next(
        t
        for t in DEV
        if t.kind == "plain"
        and t.expected.solution is not None
        and any(s.term_months > 1 for s in t.expected.solution.segments)
    )
    good = report_of(task, WORLD)
    bad = json.loads(json.dumps(good))
    financed = next(s for s in bad["segments"] if s["months"] > 1)
    financed["instalments_tl"] = financed["instalments_tl"][:-1]
    llm = _llm(bad, good)
    events = run_task(NoTools(), task, WORLD, llm)
    refused = llm.requests[1].messages[-1].tool_results[0]
    assert refused.is_error and "consecutive months" in refused.content
    assert score(events, task, WORLD).success


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("down_payment_tl", "10.005", "two decimals"),
        ("monthly_rate_percent", "1.995", "basis point"),
        ("segments", None, "carries its plan"),
    ],
)
def test_a_report_that_cannot_be_an_outcome_goes_back_to_the_model(
    field: str, value: str | None, message: str
) -> None:
    task = next(t for t in DEV if t.kind == "plain" and t.expected.solution is not None)
    good = report_of(task, WORLD)
    bad = json.loads(json.dumps(good))
    if value is None:
        del bad[field]
    else:
        bad["segments"][0][field] = value
    llm = _llm(bad, good)
    events = run_task(NoTools(), task, WORLD, llm)
    refused = llm.requests[1].messages[-1].tool_results[0]
    assert refused.is_error and message in refused.content
    assert score(events, task, WORLD).success


def test_a_decline_carries_the_credit_reasons_and_an_escalation_the_models_red_flags() -> None:
    for kind in ("decline", "red_flag"):
        task = next(t for t in DEV if t.kind == kind)
        events = run_task(NoTools(), task, WORLD, _llm(report_of(task, WORLD)))
        end = events[-1]
        assert isinstance(end, End) and end.outcome is not None
        assert end.outcome.reason_codes == task.expected.reason_codes
        assert end.outcome.red_flags == task.expected.red_flags


def test_a_red_flag_the_model_misses_is_not_supplied_for_it() -> None:
    task = next(t for t in DEV if t.kind == "red_flag")
    report = report_of(task, WORLD) | {"red_flags": []}
    events = run_task(NoTools(), task, WORLD, _llm(report))
    assert not score(events, task, WORLD).success
