"""Row S: one ReAct agent with every tool (spec v2 §2.7).

The agent reads the whole case, health note included, and works only through the tools until it
calls `submit`. It has the same tools, caps and tuning budget as P; the contrast with P measures
the architecture. Like P's action label (`eea2a70`), its rule for offer against counter-offer was
tuned once on the difficulty pilot, where it submitted negotiated offers as counter-offers.
"""

from medivade.case import CaseInput
from medivade.instructions import SInstructions, load_s
from medivade.llm.types import LLMRequest, Message
from medivade.session import Session
from medivade.tools.toolbox import STANDARD

MAX_OUTPUT_TOKENS = 2_048
NUDGE = "Continue with the tools. End the case by calling submit."

EVAL_V2_S = load_s()
"""The eval-v2 prompt of S, read from `instructions/eval-v2/s` (spec IN-1)."""
SYSTEM = EVAL_V2_S.react
"""An alias for tests; `ReactAgent` reads its prompt from its own instructions."""


def render_case(case: CaseInput) -> str:
    note = case.health_note or "(none)"
    return f"Patient request: {case.request}\nHealth note: {note}"


class ReactAgent:
    row = "S"
    tools = STANDARD

    def __init__(self, instructions: SInstructions = EVAL_V2_S) -> None:
        self.instructions = instructions

    def run(self, case: CaseInput, session: Session) -> None:
        messages: list[Message] = [Message(role="user", text=render_case(case))]
        tools = session.toolbox.specs()
        while session.toolbox.outcome is None:
            response = session.complete(
                LLMRequest(
                    system=self.instructions.react,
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
