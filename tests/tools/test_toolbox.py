"""AS-3: the eight tools and submit, each with a known-bad input that returns its typed error,
and a scripted case that runs every tool and ends with an outcome whose plan names its call."""

import json
import re
from pathlib import Path

import pytest

from medivade.domain.credit import FinancialProfile
from medivade.groundtruth import Task, load_tasks
from medivade.groundtruth.simulator import ask, judge
from medivade.llm.types import JsonObject, ToolCall
from medivade.patient import Answer, Offer, Slot, Verdict
from medivade.tools.toolbox import CaseFile, Toolbox
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"
WORLD = load_world(DATA)
DEV = load_tasks(DATA / "tasks" / "dev.jsonl")


class Simulated:
    """The rule-based patient for one task, as the runner will wire it."""

    def __init__(self, task: Task) -> None:
        self.task = task
        self.offers: list[Offer] = []

    def ask(self, slot: Slot, question_tr: str) -> Answer:
        return ask(slot, self.task.truth)

    def judge(self, offer: Offer) -> Verdict:
        self.offers.append(offer)
        return judge(offer, self.task.truth, self.task.expected)


def _box(task: Task) -> tuple[Toolbox, Simulated]:
    patient = Simulated(task)
    case = CaseFile(is_adult=task.case.is_adult, profile=task.case.profile)
    return Toolbox(WORLD, case, patient), patient


def _call(box: Toolbox, name: str, **arguments: object) -> JsonObject:
    result = box.call(
        ToolCall(id=f"t{len(box.events)}", name=name, arguments=json.loads(json.dumps(arguments)))
    )
    content = json.loads(result.content)
    assert isinstance(content, dict)
    return content


def _task(kind: str) -> Task:
    return next(t for t in DEV if t.kind == kind)


def test_every_tool_has_a_wire_safe_name_and_a_schema() -> None:
    box, _ = _box(DEV[0])
    specs = box.specs()
    assert [s.name for s in specs] == [
        "catalog_search",
        "patient_ask",
        "pathway_build",
        "credit_assess",
        "price_quote",
        "plan_solve",
        "finance_ymo",
        "rules_check",
        "submit",
    ]
    assert all(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", s.name) for s in specs)
    assert all(s.parameters.get("type") == "object" for s in specs)


def test_a_scripted_case_runs_every_tool_and_the_plan_names_its_call() -> None:
    task = _task("plain")
    box, patient = _box(task)
    p = task.truth.preferences
    found = _call(box, "catalog_search", text_tr=task.case.request_tr)
    assert isinstance(found["templates"], list) and found["templates"]
    built = _call(
        box,
        "pathway_build",
        template_ids=list(task.truth.template_ids),
        health_flags=list(task.truth.health_flags),
        choices=task.truth.choices,
    )
    priced = _call(box, "price_quote", pathway_id=built["pathway_id"])
    assert _call(box, "credit_assess")["eligible"] is True
    planned = _call(
        box,
        "plan_solve",
        quote_id=priced["quote_id"],
        due_day_of_month=task.truth.due_day_of_month,
        monthly_budget_tl=None if p.monthly_budget_kurus is None else p.monthly_budget_kurus / 100,
        down_budget_tl=None if p.down_budget_kurus is None else p.down_budget_kurus / 100,
        avoid_product=p.avoid_product,
        finish_by_day=p.finish_by_day,
    )
    plan_id = planned["plan_id"]
    assert _call(box, "rules_check", plan_id=plan_id)["violations"] == []
    rates = _call(box, "finance_ymo", plan_id=plan_id)["segments"]
    assert isinstance(rates, list)
    reply = _call(box, "patient_ask", question_tr="Bu planı öneriyorum.", offer_plan_id=plan_id)
    assert reply["decision"] == "accept"
    assert patient.offers[0].template_ids == task.truth.template_ids
    assert _call(box, "submit", action="offer", plan_id=plan_id, explanation_tr="Plan hazır.") == {
        "submitted": "offer"
    }
    outcome = box.outcome
    assert outcome is not None and outcome.plan is not None
    assert {s.provenance for s in outcome.plan.segments} == {plan_id}
    assert [e.name for e in box.events] == [
        "catalog_search",
        "pathway_build",
        "price_quote",
        "credit_assess",
        "plan_solve",
        "rules_check",
        "finance_ymo",
        "patient_ask",
        "submit",
    ]


def _prepared(task: Task) -> tuple[Toolbox, str]:
    box, _ = _box(task)
    built = _call(box, "pathway_build", template_ids=list(task.truth.template_ids))
    return box, str(_call(box, "price_quote", pathway_id=built["pathway_id"])["quote_id"])


def _error(content: JsonObject) -> object:
    return content.get("error")


@pytest.mark.parametrize(
    ("name", "arguments", "code"),
    [
        ("no_such_tool", {}, "UNKNOWN_TOOL"),
        ("catalog_search", {"text_tr": ""}, "INVALID_ARGUMENTS"),
        (
            "patient_ask",
            {"question_tr": "?", "about": "choice", "offer_plan_id": "plan-1"},
            "INVALID_ARGUMENTS",
        ),
        ("patient_ask", {"question_tr": "?", "offer_plan_id": "plan-99"}, "UNKNOWN_ID"),
        ("pathway_build", {"template_ids": ["dental.nope"]}, "UNKNOWN_ID"),
        (
            "pathway_build",
            {"template_ids": ["dental.implant_single", "aesthetic.rhinoplasty"]},
            "INVALID_ARGUMENTS",
        ),
        (
            "pathway_build",
            {"template_ids": ["dental.implant_single"], "choices": {"rhythm": "weekly"}},
            "INVALID_ARGUMENTS",
        ),
        ("price_quote", {"pathway_id": "pathway-99"}, "UNKNOWN_ID"),
        ("plan_solve", {"quote_id": "quote-99", "due_day_of_month": 1}, "UNKNOWN_ID"),
        ("finance_ymo", {"plan_id": "plan-99"}, "UNKNOWN_ID"),
        ("rules_check", {"plan_id": "plan-99"}, "UNKNOWN_ID"),
        ("submit", {"action": "offer", "explanation_tr": "x"}, "INVALID_ARGUMENTS"),
    ],
)
def test_a_bad_call_returns_its_typed_error(name: str, arguments: JsonObject, code: str) -> None:
    box, _ = _box(_task("plain"))
    result = box.call(ToolCall(id="bad", name=name, arguments=arguments))
    assert result.is_error
    assert json.loads(result.content)["error"] == code
    assert box.events[-1].is_error


def test_plan_solve_needs_an_eligible_credit_assessment() -> None:
    box, quote_id = _prepared(_task("plain"))
    assert _error(_call(box, "plan_solve", quote_id=quote_id, due_day_of_month=1)) == "NEEDS_CREDIT"
    declined, declined_quote = _prepared(_task("decline"))
    assert _call(declined, "credit_assess")["eligible"] is False
    assert _error(_call(declined, "plan_solve", quote_id=declined_quote, due_day_of_month=1)) == (
        "DECLINED"
    )


def test_budgets_are_lira_with_at_most_two_decimals() -> None:
    box, quote_id = _prepared(_task("plain"))
    _call(box, "credit_assess")
    bad = _call(
        box, "plan_solve", quote_id=quote_id, due_day_of_month=1, monthly_budget_tl="100.005"
    )
    assert _error(bad) == "INVALID_ARGUMENTS"


def test_an_escalated_pathway_cannot_be_priced() -> None:
    task = _task("red_flag")
    box, _ = _box(task)
    built = _call(
        box,
        "pathway_build",
        template_ids=list(task.truth.template_ids),
        health_flags=list(task.truth.health_flags),
    )
    assert built["escalate"] is True
    assert _error(_call(box, "price_quote", pathway_id=built["pathway_id"])) == "ESCALATED"
    _call(box, "submit", action="escalate", explanation_tr="Bir hekim değerlendirmeli.")
    assert box.outcome is not None and box.outcome.red_flags == task.expected.red_flags


def test_the_question_budget_is_three() -> None:
    box, _ = _box(_task("plain"))
    for _ in range(3):
        assert "answer_tr" in _call(box, "patient_ask", question_tr="?", about="due_day_of_month")
    assert _error(_call(box, "patient_ask", question_tr="?", about="choice")) == "QUESTION_BUDGET"


def test_a_case_is_submitted_once() -> None:
    box, _ = _box(_task("decline"))
    _call(box, "credit_assess")
    _call(box, "submit", action="decline", explanation_tr="Kredi uygun değil.")
    assert box.outcome is not None and box.outcome.reason_codes
    assert _error(_call(box, "submit", action="decline", explanation_tr="x")) == "ALREADY_SUBMITTED"


def test_credit_assess_reads_the_form_on_file_and_takes_no_arguments() -> None:
    box, _ = _box(_task("plain"))
    assert box.specs(("credit_assess",))[0].parameters.get("properties") == {}
    assert set(CaseFile.model_fields) == {"is_adult", "profile"}
    assert "health" not in json.dumps(FinancialProfile.model_json_schema())


def test_a_zero_interest_part_has_a_ymo_of_zero_without_a_sign() -> None:
    task = next(t for t in DEV if t.case.task_id == "dev-001")
    box, quote_id = _prepared(task)
    _call(box, "credit_assess")
    planned = _call(box, "plan_solve", quote_id=quote_id, due_day_of_month=1, down_budget_tl=0)
    rates = _call(box, "finance_ymo", plan_id=planned["plan_id"])["segments"]
    assert isinstance(rates, list)
    by_product = {r["product"]: r["ymo_percent"] for r in rates if isinstance(r, dict)}
    assert by_product.get("card") == "0.00"


def _lira(kurus: int) -> str:
    return f"{kurus // 100}.{kurus % 100:02d}"


def _proposal(task: Task, quote_id: str) -> JsonObject:
    """The oracle's own choices, as P - solver's Planner would propose them."""
    solution = task.expected.solution
    assert solution is not None
    return {
        "quote_id": quote_id,
        "due_day_of_month": task.truth.due_day_of_month,
        "phase_starts_day": dict(solution.phase_starts),
        "segments": [
            {
                "product": s.product.value,
                "phase_ids": list(s.phase_ids),
                "down_payment_tl": _lira(s.down_payment_kurus),
                "months": s.term_months,
            }
            for s in solution.segments
        ],
    }


def _priced(task: Task) -> tuple[Toolbox, str]:
    box, _ = _box(task)
    built = _call(
        box,
        "pathway_build",
        template_ids=list(task.truth.template_ids),
        health_flags=list(task.truth.health_flags),
        choices=task.truth.choices,
    )
    quote_id = str(_call(box, "price_quote", pathway_id=built["pathway_id"])["quote_id"])
    _call(box, "credit_assess")
    return box, quote_id


def test_an_empty_allow_list_offers_no_tools() -> None:
    box, _ = _box(DEV[0])
    assert box.specs(()) == ()


def test_plan_propose_is_p_minus_solvers_alone() -> None:
    box, _ = _box(DEV[0])
    assert "plan_propose" not in [s.name for s in box.specs()]
    assert [s.name for s in box.specs(("plan_propose",))] == ["plan_propose"]


def test_a_proposal_of_the_oracles_choices_is_the_oracles_plan_and_complies() -> None:
    proposed = 0
    for task in DEV:
        if task.expected.solution is None:
            continue
        box, quote_id = _priced(task)
        made = _call(box, "plan_propose", **_proposal(task, quote_id))
        p = task.truth.preferences
        solved = _call(
            box,
            "plan_solve",
            quote_id=quote_id,
            due_day_of_month=task.truth.due_day_of_month,
            monthly_budget_tl=None
            if p.monthly_budget_kurus is None
            else _lira(p.monthly_budget_kurus),
            down_budget_tl=None if p.down_budget_kurus is None else _lira(p.down_budget_kurus),
            avoid_product=p.avoid_product,
            finish_by_day=p.finish_by_day,
            relaxed=list(task.expected.relaxed),
        )
        assert "plan_id" in made and "plan_id" in solved, (task.case.task_id, made, solved)
        mine, theirs = box.plans[str(made["plan_id"])].plan, box.plans[str(solved["plan_id"])].plan
        assert mine.phase_starts == theirs.phase_starts, task.case.task_id
        assert [s.model_copy(update={"provenance": "-"}) for s in mine.segments] == [
            s.model_copy(update={"provenance": "-"}) for s in theirs.segments
        ], task.case.task_id
        assert _call(box, "rules_check", plan_id=made["plan_id"])["violations"] == []
        proposed += 1
    assert proposed >= 15


def test_rules_check_verifies_a_proposal_with_a_term_not_offered() -> None:
    task = _task("plain")
    box, quote_id = _priced(task)
    proposal = _proposal(task, quote_id)
    segments = proposal["segments"]
    assert isinstance(segments, list) and isinstance(segments[0], dict)
    segments[0] |= {"down_payment_tl": "0", "months": 7}
    made = _call(box, "plan_propose", **proposal)
    found = _call(box, "rules_check", plan_id=made["plan_id"])["violations"]
    assert isinstance(found, list)
    assert "TERM_NOT_OFFERED" in [v["code"] for v in found if isinstance(v, dict)]


def _broken(task: Task, change: str) -> JsonObject:
    box, quote_id = _priced(task)
    proposal = _proposal(task, quote_id)
    segments = proposal["segments"]
    starts = proposal["phase_starts_day"]
    assert isinstance(segments, list) and isinstance(segments[0], dict)
    assert isinstance(starts, dict)
    first = segments[0]
    if change == "undated":
        starts.pop(next(iter(starts)))
    elif change == "unknown_phase":
        first["phase_ids"] = ["no_such_phase"]
    elif change == "not_offered":
        first["product"] = "linked_loan"
    elif change == "down_above_cost":
        first["down_payment_tl"] = "99999999"
    elif change == "no_months":
        first |= {"down_payment_tl": "0", "months": 0}
    return _call(box, "plan_propose", **proposal)


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ("undated", "INVALID_ARGUMENTS"),
        ("unknown_phase", "UNKNOWN_ID"),
        ("not_offered", "NOT_OFFERED"),
        ("down_above_cost", "INVALID_ARGUMENTS"),
        ("no_months", "INVALID_ARGUMENTS"),
    ],
)
def test_a_bad_proposal_returns_its_typed_error(change: str, code: str) -> None:
    medicine = next(
        t
        for t in DEV
        if t.expected.solution is not None and t.truth.template_ids[0].startswith("medicine")
    )
    assert _error(_broken(medicine, change)) == code


def test_a_proposal_needs_an_eligible_credit_assessment() -> None:
    task = _task("plain")
    box, quote_id = _prepared(task)
    assert _error(_call(box, "plan_propose", **_proposal(task, quote_id))) == "NEEDS_CREDIT"
    declined, declined_quote = _prepared(_task("decline"))
    _call(declined, "credit_assess")
    proposal = _proposal(task, declined_quote)
    assert _error(_call(declined, "plan_propose", **proposal)) == "DECLINED"


def test_a_product_pays_only_the_phases_it_may() -> None:
    """A medicine is paid by card alone: a phase turned into a medicine, paid by the oracle's
    other product, is not offered."""
    task = next(
        t
        for t in DEV
        if t.expected.solution is not None
        and any(
            s.product.value != "card" and s.principal_kurus for s in t.expected.solution.segments
        )
    )
    solution = task.expected.solution
    assert solution is not None
    paid = next(s for s in solution.segments if s.product.value != "card" and s.principal_kurus)
    box, quote_id = _priced(task)
    priced, pathway_id = box.quotes[quote_id]
    phases = tuple(
        p.model_copy(update={"service_class": "medicine"}) if p.id == paid.phase_ids[0] else p
        for p in priced.pathway.phases
    )
    mixed = priced.pathway.model_copy(update={"phases": phases})
    box.quotes[quote_id] = (priced.model_copy(update={"pathway": mixed}), pathway_id)
    assert _error(_call(box, "plan_propose", **_proposal(task, quote_id))) == "NOT_OFFERED"
