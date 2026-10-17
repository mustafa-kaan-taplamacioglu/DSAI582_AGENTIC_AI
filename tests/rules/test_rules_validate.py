"""DAT-3 and SA-4: every rule value is cited; values from law cite law; strict mode demands
the primary text was read. Known-bad variants are built from the real file."""

import subprocess
import tomllib
from pathlib import Path

import pytest
from pydantic import JsonValue, ValidationError

from medivade.rules import LEGAL_PARAMETERS, FinancingRules, citations, load_rules, problems

RULES_FILE = Path(__file__).resolve().parents[2] / "data" / "rules" / "financing.toml"


def _raw() -> dict[str, JsonValue]:
    with RULES_FILE.open("rb") as handle:
        document: dict[str, JsonValue] = tomllib.load(handle)
    return document


def _table(raw: dict[str, JsonValue], *path: str) -> dict[str, JsonValue]:
    node: JsonValue = raw
    for key in path:
        assert isinstance(node, dict)
        node = node[key]
    assert isinstance(node, dict)
    return node


def test_the_real_rules_file_loads_and_has_no_problems() -> None:
    rules = load_rules(RULES_FILE)
    assert problems(rules, strict=False) == []
    assert LEGAL_PARAMETERS <= set(citations(rules))


def test_bddk_bands_and_card_caps_match_the_fact_check() -> None:
    rules = load_rules(RULES_FILE)
    bands = [(b.max_principal_kurus, b.max_term_months) for b in rules.linked_loan.term_bands.value]
    assert bands == [(12_500_000, 36), (25_000_000, 24), (None, 12)]
    assert rules.card.health_max_term_months.value == 9
    assert rules.in_house.max_term_months.value == 12


def test_a_value_without_a_citation_is_rejected() -> None:
    raw = _raw()
    del _table(raw, "in_house", "withdrawal_days")["cite"]
    with pytest.raises(ValidationError):
        FinancingRules.model_validate(raw)


def test_a_legal_citation_without_a_url_is_rejected() -> None:
    raw = _raw()
    del _table(raw, "linked_loan", "term_bands", "cite")["url"]
    with pytest.raises(ValidationError, match="url"):
        FinancingRules.model_validate(raw)


def test_a_design_citation_on_a_parameter_from_law_is_a_problem() -> None:
    raw = _raw()
    _table(raw, "card", "health_max_term_months")["cite"] = {
        "kind": "design",
        "rationale": "we like 12",
        "decided_by": "nobody",
        "decided_on": "2026-10-18",
    }
    found = problems(FinancingRules.model_validate(raw), strict=False)
    assert found == ["card.health_max_term_months: comes from law but has a design citation"]


def test_strict_mode_rejects_legal_citations_not_read_in_the_primary_text() -> None:
    rules = load_rules(RULES_FILE)
    unchecked = [
        p for p, c in citations(rules).items() if c.kind == "legal" and not c.primary_checked
    ]
    assert unchecked, "the fixture needs at least one unchecked legal citation"
    strict = problems(rules, strict=True)
    assert strict == [
        f"{p}: legal citation not checked against the primary text" for p in sorted(unchecked)
    ]


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("in_house", "terms_months"), [3, 6, 24], "exceeds in_house.max_term_months"),
        (("card", "terms_months"), [3, 12], "exceeds card.health_max_term_months"),
        (("linked_loan", "terms_months"), [12, 48], "exceeds every amount band"),
        (("zero_pct", "terms_months"), [6, 3], "distinct, ascending"),
    ],
)
def test_terms_outside_the_caps_are_problems(
    path: tuple[str, str], value: list[int], message: str
) -> None:
    raw = _raw()
    terms: list[JsonValue] = [*value]
    _table(raw, *path)["value"] = terms
    found = problems(FinancingRules.model_validate(raw), strict=False)
    assert any(message in p for p in found), found


def test_tiers_out_of_pd_order_are_a_problem() -> None:
    raw = _raw()
    tiers = _table(raw, "envelope", "tiers")["value"]
    assert isinstance(tiers, list)
    tiers.reverse()
    assert problems(FinancingRules.model_validate(raw), strict=False) == [
        "envelope.tiers: max_pd must strictly increase"
    ]


def test_cli_reports_ok_and_strict_failure() -> None:
    ok = subprocess.run(["medivade", "rules", "validate"], capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "ok" in ok.stdout
    strict = subprocess.run(
        ["medivade", "rules", "validate", "--strict"], capture_output=True, text=True
    )
    assert strict.returncode == 1
    assert "not checked against the primary text" in strict.stdout
