"""Turkish smoke-test scorer (EVL-8): deterministic checks, no model in the loop.

Two item types:
- intake: the model reads a Turkish request and returns a JSON object of slots; each slot must
  equal the expected value;
- explanation: the model writes Turkish sentences about a plan; every fact must appear verbatim,
  no forbidden promotional word may appear (GRD-6; the list lives in the rules file,
  `advertising.forbidden_words_tr`), and the text must be Turkish.

Used in W1 on 3-5 hand-written items per engine (thrown away afterwards) and, after the freeze,
on the 20-item dev set. Results are reported, never used to drop an engine.
"""

import json
import re
from typing import Literal

from pydantic import Field, JsonValue, ValidationError

from medivade.domain.base import Frozen

_TURKISH_LETTERS = frozenset("çğıöşüÇĞİÖŞÜ")
_FENCED = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def tr_lower(text: str) -> str:
    """Lower-case with Turkish rules: I → ı and İ → i, which str.lower() gets wrong."""
    return text.replace("I", "ı").replace("İ", "i").lower()


class IntakeItem(Frozen):
    kind: Literal["intake"] = "intake"
    id: str
    request_tr: str
    expected: dict[str, JsonValue] = Field(min_length=1)


class ExplanationItem(Frozen):
    kind: Literal["explanation"] = "explanation"
    id: str
    facts_tr: tuple[str, ...] = Field(min_length=1)
    """Strings that must appear verbatim, e.g. "888,49 TL" or "12 ay"."""


class ItemScore(Frozen):
    item_id: str
    passed: bool
    failures: tuple[str, ...]


def _json_object(output: str) -> dict[str, JsonValue] | None:
    fenced = _FENCED.search(output)
    candidate = fenced.group(1) if fenced else output.strip()
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def score_intake(item: IntakeItem, output: str) -> ItemScore:
    slots = _json_object(output)
    if slots is None:
        return ItemScore(item_id=item.id, passed=False, failures=("output is not a JSON object",))
    failures = tuple(
        f"{name}: expected {expected!r}, got {slots.get(name)!r}"
        for name, expected in item.expected.items()
        if _normalise(slots.get(name)) != _normalise(expected)
    )
    return ItemScore(item_id=item.id, passed=not failures, failures=failures)


def _normalise(value: JsonValue) -> JsonValue:
    if isinstance(value, str):
        return tr_lower(value.strip())
    if isinstance(value, list):
        keys: list[JsonValue] = [
            *sorted(json.dumps(_normalise(v), ensure_ascii=False) for v in value)
        ]
        return keys
    return value


def score_explanation(
    item: ExplanationItem, output: str, forbidden_words: tuple[str, ...]
) -> ItemScore:
    failures: list[str] = [f"missing fact {fact!r}" for fact in item.facts_tr if fact not in output]
    lowered = tr_lower(output)
    failures.extend(
        f"promotional word {word!r}" for word in forbidden_words if tr_lower(word) in lowered
    )
    if not _TURKISH_LETTERS.intersection(output):
        failures.append("no Turkish letters: the text is probably not Turkish")
    return ItemScore(item_id=item.id, passed=not failures, failures=tuple(failures))


def parse_item(raw: dict[str, JsonValue]) -> IntakeItem | ExplanationItem:
    try:
        if raw.get("kind") == "intake":
            return IntakeItem.model_validate(raw)
        return ExplanationItem.model_validate(raw)
    except ValidationError as error:
        raise ValueError(f"malformed smoke item {raw.get('id')!r}: {error}") from error
