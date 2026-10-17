"""Per-request input ceiling (SYS-4, D5).

Tokens are estimated before sending, conservatively at one token per three characters of the
serialised request, and the estimate is stored next to the provider's reported count so the two
can be reconciled. A request over the ceiling is refused, never truncated.
"""

import json
import math

from medivade.llm.errors import RequestTooLarge
from medivade.llm.types import LLMRequest

CHARS_PER_TOKEN = 3


def estimate_input_tokens(request: LLMRequest) -> int:
    serialised = json.dumps(
        request.model_dump(mode="json", include={"system", "messages", "tools"}),
        ensure_ascii=False,
    )
    return math.ceil(len(serialised) / CHARS_PER_TOKEN)


def check_ceiling(request: LLMRequest, ceiling: int) -> int:
    """Return the estimate, or raise RequestTooLarge when it exceeds `ceiling`."""
    estimate = estimate_input_tokens(request)
    if estimate > ceiling:
        raise RequestTooLarge(estimate, ceiling)
    return estimate
