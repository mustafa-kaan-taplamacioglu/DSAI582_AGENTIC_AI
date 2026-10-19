"""Faithfulness (AS-5): every number in an explanation appears in a tool result or the request.

The Explainer checks its own text with this before it submits, and the scorer measures it.
A number is read the English way (1,234.56) and must match a number in a source.
"""

import re
from decimal import Decimal, InvalidOperation

ALLOWED_NUMBERS = {Decimal(6698), Decimal(11)}
"""KVKK is Law 6698; Art. 11 gives the right to object, which a decline must mention."""
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _values(token: str) -> set[Decimal]:
    """The number a token means, read the English way: commas group thousands."""
    try:
        return {Decimal(token.replace(",", ""))}
    except InvalidOperation:
        return set()


def unsupported(explanation: str, sources: list[str]) -> list[str]:
    """The numbers in the explanation that no source holds."""
    known = set(ALLOWED_NUMBERS)
    for source in sources:
        for token in NUMBER.findall(source):
            known |= _values(token)
    return [token for token in NUMBER.findall(explanation) if not _values(token) & known]


def faithful(explanation: str, sources: list[str]) -> bool:
    return not unsupported(explanation, sources)
