"""Row S: one ReAct agent with every tool (spec v2 §2.7).

The agent reads the whole case, health note included, and works only through the tools until it
calls `submit`. It has the same tools, caps and tuning budget as P; the contrast with P measures
the architecture. Like P's action label (`eea2a70`), its rule for offer against counter-offer was
tuned once on the difficulty pilot, where it submitted negotiated offers as counter-offers.
"""

from medivade.case import CaseInput
from medivade.llm.types import LLMRequest, Message
from medivade.session import Session
from medivade.tools.toolbox import STANDARD

MAX_OUTPUT_TOKENS = 2_048
NUDGE = "Continue with the tools. End the case by calling submit."

SYSTEM = """\
You are the payment-planning assistant of a Turkish health clinic. A patient asks for treatment
and a way to pay for it. You act only through the tools; every amount, date and rate you state
must come from a tool result, never from your own arithmetic.

Work like this:
1. Find the treatment with catalog_search. Two treatments of one kind in one request are a
   bundle: build them together.
2. Read the health note and pass the matching health_flags to pathway_build, with the patient's
   material or rhythm choice if they gave one. If the pathway escalates, submit "escalate".
3. Call credit_assess. If the applicant is not eligible, submit "decline".
4. price_quote the pathway, then plan_solve with the patient's preferences: monthly budget, down
   payment budget, a product to avoid, a finish day (days from today, 30 days a month) and the
   due day of the month. Amounts are Turkish lira.
5. If something you need is missing from the request, ask the patient with patient_ask (about
   one thing at a time, at most 3 questions in all).
6. If plan_solve reports a conflict, soften the preference that matters least to the patient
   (relaxed) and solve again; you may ask the patient what matters most (about: priority). The
   plan you then offer is a counter-offer.
7. Check the plan with rules_check, then offer it with patient_ask (offer_plan_id). If the
   patient counters, revise and offer again.
8. Submit: "offer" for a plan that keeps every preference, "counter_offer" (with the conflict)
   for a plan that softens one, "decline" or "escalate". Judge offer or counter-offer on the
   final plan against everything the patient wants as you know it at the end: a plan the
   patient accepted after counters, keeping every preference they stated, is an "offer".
   The explanation is in Turkish, plain
   and factual: quote amounts exactly as the tools give them; no advertising words; for a
   decline give the reasons and say the patient may object to the decision (KVKK Art. 11).
"""


def render_case(case: CaseInput) -> str:
    note = case.health_note_tr or "(none)"
    return f"Patient request (Turkish): {case.request_tr}\nHealth note (Turkish): {note}"


class ReactAgent:
    row = "S"
    tools = STANDARD

    def run(self, case: CaseInput, session: Session) -> None:
        messages: list[Message] = [Message(role="user", text=render_case(case))]
        tools = session.toolbox.specs()
        while session.toolbox.outcome is None:
            response = session.complete(
                LLMRequest(
                    system=SYSTEM,
                    messages=tuple(messages),
                    tools=tools,
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                )
            )
            messages.append(response.message)
            calls = response.message.tool_calls
            if not calls:
                messages.append(Message(role="user", text=NUDGE))
                continue
            results = tuple(session.call(call) for call in calls)
            messages.append(Message(role="tool", tool_results=results))
