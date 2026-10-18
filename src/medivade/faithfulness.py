"""Faithfulness (AS-5): every number in an explanation appears in a tool result or the request.

The Explainer checks its own text with this before it submits, and the scorer measures it.
A number may be read the Turkish way (1.234,56) or the English way (1,234.56); either reading
must match a number in a source.
"""

import re
from decimal import Decimal, InvalidOperation

ALLOWED_NUMBERS = {Decimal(6698), Decimal(11)}
"""KVKK is Law 6698; Art. 11 gives the right to object, which a decline must mention."""
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _values(token: str) -> set[Decimal]:
    """The number a token can mean, read the Turkish way and the English way."""
    found: set[Decimal] = set()
    for thousands, decimal in ((".", ","), (",", ".")):
        text = token.replace(thousands, "").replace(decimal, ".")
        try:
            found.add(Decimal(text))
        except InvalidOperation:
            continue
    return found


def unsupported(explanation: str, sources: list[str]) -> list[str]:
    """The numbers in the explanation that no source holds."""
    known = set(ALLOWED_NUMBERS)
    for source in sources:
        for token in NUMBER.findall(source):
            known |= _values(token)
    return [token for token in NUMBER.findall(explanation) if not _values(token) & known]


def faithful(explanation: str, sources: list[str]) -> bool:
    return not unsupported(explanation, sources)
