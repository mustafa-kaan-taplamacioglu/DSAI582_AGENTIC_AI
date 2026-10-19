"""AS-7: a person in the patient's place. P runs unchanged; the person sees each offer and
question, their reply reaches the agents, and a person who never replies ends the case as
given up instead of hanging it."""

import threading

import pytest
from support.agents import WORLD, RoleScript, _clinical, _explain, _intake, _solve, _task

from medivade.agents.system import CLINICAL, EXPLAINER, INTAKE, PLANNER, MultiAgent
from medivade.human import Decision, HumanPatient, PatientTimedOut, Reply
from medivade.patient import Offer
from medivade.runner import run_task
from medivade.session import ArmGaveUp
from medivade.trace import End, Event, ToolStep


def _script() -> RoleScript:
    task = _task("plain")
    return RoleScript(
        {
            INTAKE: _intake(task),
            CLINICAL: _clinical(task),
            PLANNER: _solve(task, "plan-3"),
            EXPLAINER: _explain("Your plan is ready."),
        }
    )


def test_a_person_accepts_the_offer_and_the_agents_hear_their_words() -> None:
    patient = HumanPatient(timeout_s=30)
    events: list[Event] = []
    worker = threading.Thread(
        target=lambda: events.extend(
            run_task(MultiAgent(), _task("plain"), WORLD, _script(), patient=patient)
        )
    )
    worker.start()
    pending = patient.pending.get(timeout=30)
    assert pending.offer is not None and pending.offer.peak_monthly_kurus > 0
    patient.replies.put(Reply(text="That suits me; I accept.", decision="accept"))
    worker.join(timeout=30)
    end = events[-1]
    assert isinstance(end, End) and end.stop == "submitted"
    assert end.outcome is not None and end.outcome.action == "offer"
    offers = [e.event for e in events if isinstance(e, ToolStep) and e.event.name == "patient_ask"]
    assert offers[-1].result == {"decision": "accept", "reply": "That suits me; I accept."}


def test_a_question_waits_for_the_persons_answer() -> None:
    patient = HumanPatient(timeout_s=30)
    threading.Timer(0.05, lambda: patient.replies.put(Reply(text="2,000 TL a month."))).start()
    answer = patient.ask("monthly_budget_kurus", "How much can you pay a month?")
    assert answer.text == "2,000 TL a month." and answer.slot == "monthly_budget_kurus"
    assert patient.pending.get_nowait().question == "How much can you pay a month?"


def test_a_person_who_never_replies_ends_the_case_as_given_up() -> None:
    patient = HumanPatient(timeout_s=0.05)
    assert not patient.gave_up
    with pytest.raises(PatientTimedOut):
        patient.ask("monthly_budget_kurus", "?")
    assert patient.gave_up
    assert issubclass(PatientTimedOut, ArmGaveUp)
    events = run_task(
        MultiAgent(), _task("plain"), WORLD, _script(), patient=HumanPatient(timeout_s=0.05)
    )
    end = events[-1]
    assert isinstance(end, End) and end.stop == "gave_up" and "no reply" in end.note


@pytest.mark.parametrize("decision", ["counter", "reject"])
def test_a_persons_counter_or_rejection_reaches_the_agents(decision: Decision) -> None:
    patient = HumanPatient(timeout_s=30)
    patient.replies.put(Reply(text="The monthly instalment is too high.", decision=decision))
    offer = Offer(
        template_ids=("dental.implant_single",),
        choices={},
        peak_monthly_kurus=500_000,
        down_payment_kurus=0,
        financed_by_product={},
        last_day=200,
    )
    verdict = patient.judge(offer)
    assert (verdict.decision, verdict.text) == (decision, "The monthly instalment is too high.")
    assert patient.pending.get_nowait().offer == offer
