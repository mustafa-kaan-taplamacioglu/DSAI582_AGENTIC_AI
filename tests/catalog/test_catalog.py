"""The treatment catalog: 5 verticals x 2 templates, `pathway.build` and `price.quote`."""

import copy
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError

from medivade.catalog import (
    VERTICALS,
    Catalog,
    Escalation,
    HealthFlag,
    build_bundle,
    build_pathway,
    load_catalog,
    quote,
)
from medivade.domain import CarePathway

DATA = Path(__file__).resolve().parents[2] / "data" / "catalog"
CATALOG = load_catalog(DATA)
TEMPLATES = CATALOG.by_id


def _build(template_id: str, *flags: HealthFlag, **choices: str) -> CarePathway:
    care = build_pathway(TEMPLATES[template_id], set(flags), choices)
    assert isinstance(care, CarePathway)
    return care


def _phase(care: CarePathway, phase_id: str) -> dict[str, object]:
    return next(p for p in care.phases if p.id == phase_id).model_dump()


def test_the_catalog_has_two_templates_in_each_vertical() -> None:
    assert len(CATALOG.templates) == 10
    assert sorted(t.vertical for t in CATALOG.templates) == sorted(VERTICALS * 2)


def test_every_option_and_modifier_builds_and_prices() -> None:
    for template in CATALOG.templates:
        variants: list[tuple[set[HealthFlag], dict[str, str]]] = [(set(template.modifiers), {})]
        variants += [
            (set(), {name: option})
            for name, choice in template.choices.items()
            for option in choice.options
        ]
        for flags, choices in variants:
            care = build_pathway(template, flags, choices)
            assert isinstance(care, CarePathway), (template.id, flags, choices)
            priced = quote(care, CATALOG.prices)
            assert priced.pathway.total_cost_kurus == sum(line.total_kurus for line in priced.lines)


def test_a_red_flag_escalates_instead_of_building() -> None:
    for template in CATALOG.templates:
        for flag in template.red_flags:
            result = build_pathway(template, {flag, *template.modifiers}, {})
            assert result == Escalation(template_id=template.id, red_flags=(flag,))


def test_an_added_phase_sits_between_its_dependency_and_the_waiting_phase() -> None:
    care = _build("dental.implant_single", "low_bone_volume")
    assert [p.id for p in care.phases] == ["consult", "graft", "surgery", "prosthetic"]
    surgery = _phase(care, "surgery")
    assert (surgery["depends_on"], surgery["min_gap_days"], surgery["max_gap_days"]) == (
        ("graft",),
        120,
        240,
    )
    plain = quote(_build("dental.implant_single"), CATALOG.prices).pathway.total_cost_kurus
    grafted = quote(care, CATALOG.prices).pathway.total_cost_kurus
    assert grafted - plain == 1_595_000 + 800_000


def test_gap_extensions_add_up() -> None:
    care = _build("dental.implant_single", "smoker", "diabetes_controlled")
    prosthetic = _phase(care, "prosthetic")
    assert (prosthetic["min_gap_days"], prosthetic["max_gap_days"]) == (150, 240)


def test_a_gap_extension_applies_on_top_of_an_added_phase() -> None:
    # Hematology sets the surgery gap to 7..14 days; stopping smoking adds 28 to both.
    surgery = _phase(_build("aesthetic.rhinoplasty", "smoker", "anticoagulant"), "surgery")
    assert (surgery["depends_on"], surgery["min_gap_days"], surgery["max_gap_days"]) == (
        ("hematology",),
        35,
        42,
    )


def test_choices_change_items_and_durations() -> None:
    default = _phase(_build("dental.root_canal_crown"), "crown")
    assert default["items"] == {"tdb-4-34": 1, "tdb-4-22": 1}
    zirconia = _phase(_build("dental.root_canal_crown", crown_material="zirconia"), "crown")
    assert zirconia["items"] == {"tdb-4-34": 1, "tdb-4-51": 1}
    slow = _build("physiotherapy.acl_rehab", rhythm="two_per_week")
    assert [p.duration_days for p in slow.phases] == [1, 42, 42, 28]


def test_a_modifier_adds_sessions_and_days() -> None:
    root_canal = _phase(_build("dental.root_canal_crown", "periapical_lesion"), "root_canal")
    assert root_canal["items"] == {"tdb-2-29": 1, "tdb-2-6": 1, "tdb-2-36": 2}
    assert root_canal["duration_days"] == 21
    early = _phase(_build("physiotherapy.acl_rehab", "meniscus_repair"), "early")
    assert (early["items"], early["duration_days"]) == ({"syn-physio-session": 16}, 42)


def test_flags_that_do_not_concern_a_template_change_nothing() -> None:
    assert _build("psychology.cbt_course", "smoker", "low_bone_volume") == _build(
        "psychology.cbt_course"
    )


@pytest.mark.parametrize(
    "choices",
    [{"material": "zirconia"}, {"crown_material": "gold"}],
)
def test_an_unknown_choice_or_option_is_refused(choices: dict[str, str]) -> None:
    with pytest.raises(ValueError, match="crown_material"):
        build_pathway(TEMPLATES["dental.root_canal_crown"], set(), choices)


def test_a_quote_multiplies_quantity_by_unit_price() -> None:
    # One psychiatry exam (4,500 TL) and three controls (3,000 TL each).
    priced = quote(_build("psychology.psychiatry_followup"), CATALOG.prices)
    assert [p.cost_kurus for p in priced.pathway.phases] == [450_000, 900_000]


def test_every_quoted_line_names_its_source() -> None:
    priced = quote(_build("dental.implant_single", crown_material="zirconia"), CATALOG.prices)
    sources = {line.item_id: line.source for line in priced.lines}
    assert sources == {
        "tdb-1-2": "tdb_2026",
        "tdb-1-24": "tdb_2026",
        "tdb-5-34": "tdb_2026",
        "syn-implant-fixture": "synthetic",
        "syn-abutment": "synthetic",
        "tdb-4-51": "tdb_2026",
    }


def test_an_unpriced_item_is_refused_when_quoting() -> None:
    care = _build("medicines.cgrp_migraine")
    broken = CarePathway.model_validate(
        care.model_dump() | {"phases": [care.phases[0].model_dump() | {"items": {"nope": 1}}]}
    )
    with pytest.raises(ValueError, match="nope"):
        quote(broken, CATALOG.prices)


type Document = dict[str, list[dict[str, object]] | dict[str, object]]


def _raw() -> Document:
    with (DATA / "templates.toml").open("rb") as handle:
        templates = tomllib.load(handle)["templates"]
    with (DATA / "prices.toml").open("rb") as handle:
        prices = tomllib.load(handle)
    return {"templates": templates, "prices": prices}


def _templates(raw: Document) -> list[dict[str, object]]:
    templates = raw["templates"]
    assert isinstance(templates, list)
    return templates


def _price_items(raw: Document) -> list[dict[str, object]]:
    prices = raw["prices"]
    assert isinstance(prices, dict)
    items = prices["items"]
    assert isinstance(items, list)
    return items


def _drop_template(raw: Document) -> None:
    _templates(raw).pop()


def _unpriced_item(raw: Document) -> None:
    phases = _templates(raw)[0]["phases"]
    assert isinstance(phases, list)
    phases[0]["items"] = {"tdb-9-99": 1}


def _mislabelled_source(raw: Document) -> None:
    _price_items(raw)[0]["source"] = "synthetic"


def _unknown_target(raw: Document) -> None:
    _templates(raw)[0]["modifiers"] = {"smoker": [{"kind": "add_days", "phase": "x", "days": 1}]}


def _duplicate_price_item(raw: Document) -> None:
    items = _price_items(raw)
    items.append(dict(items[-1]))


def _phase_without_items(raw: Document) -> None:
    phases = _templates(raw)[0]["phases"]
    assert isinstance(phases, list)
    phases[0]["items"] = {}


def _added_phase_clashes(raw: Document) -> None:
    graft = {"id": "surgery", "name_tr": "x", "duration_days": 1, "service_class": "medicine"}
    _templates(raw)[0]["modifiers"] = {
        "low_bone_volume": [{"kind": "add_phase", "before": "surgery", "phase": graft}]
    }


def _red_flag_also_modifier(raw: Document) -> None:
    _templates(raw)[0]["red_flags"] = ["smoker"]


def _default_not_an_option(raw: Document) -> None:
    _templates(raw)[0]["choices"] = {
        "crown_material": {"default": "gold", "options": {"a": [], "b": []}}
    }


@pytest.mark.parametrize(
    "corrupt",
    [
        _drop_template,
        _unpriced_item,
        _mislabelled_source,
        _unknown_target,
        _phase_without_items,
        _added_phase_clashes,
        _duplicate_price_item,
        _red_flag_also_modifier,
        _default_not_an_option,
    ],
)
def test_the_loader_refuses_a_broken_catalog(corrupt: Callable[[Document], None]) -> None:
    raw = copy.deepcopy(_raw())
    Catalog.model_validate(raw)
    corrupt(raw)
    with pytest.raises(ValidationError):
        Catalog.model_validate(raw)


DENTAL = [TEMPLATES["dental.implant_single"], TEMPLATES["dental.root_canal_crown"]]


def test_a_bundle_runs_both_pathways_side_by_side_with_a_shared_choice() -> None:
    bundle = build_bundle(DENTAL, set(), {"crown_material": "zirconia"})
    assert isinstance(bundle, CarePathway)
    assert bundle.template_id == "dental.implant_single+dental.root_canal_crown"
    ids = [p.id for p in bundle.phases]
    assert ids == [
        "implant_single.consult",
        "implant_single.surgery",
        "implant_single.prosthetic",
        "root_canal_crown.consult",
        "root_canal_crown.root_canal",
        "root_canal_crown.crown",
    ]
    assert bundle.phases[4].depends_on == ("root_canal_crown.consult",)
    crowns = [p.items for p in bundle.phases if p.id.endswith(("prosthetic", "crown"))]
    assert all("tdb-4-51" in items for items in crowns)
    alone = [
        quote(_build(t.id, crown_material="zirconia"), CATALOG.prices).pathway.total_cost_kurus
        for t in DENTAL
    ]
    assert quote(bundle, CATALOG.prices).pathway.total_cost_kurus == sum(alone)


def test_a_red_flag_in_either_treatment_escalates_the_bundle() -> None:
    result = build_bundle(DENTAL, {"facial_swelling_fever", "smoker"}, {})
    assert result == Escalation(
        template_id="dental.implant_single+dental.root_canal_crown",
        red_flags=("facial_swelling_fever",),
    )


def test_a_choice_applies_only_to_the_treatments_that_have_it() -> None:
    psychology = [TEMPLATES["psychology.cbt_course"], TEMPLATES["psychology.psychiatry_followup"]]
    bundle = build_bundle(psychology, set(), {"rhythm": "biweekly"})
    assert isinstance(bundle, CarePathway)
    assert next(p for p in bundle.phases if p.id == "cbt_course.therapy").duration_days == 168


def test_a_bundle_refuses_a_choice_no_treatment_has() -> None:
    with pytest.raises(ValueError, match="rhythm"):
        build_bundle(DENTAL, set(), {"rhythm": "weekly"})


def test_a_bundle_of_one_is_the_plain_pathway() -> None:
    template = TEMPLATES["aesthetic.hair_transplant"]
    assert build_bundle([template], {"smoker"}, {"technique": "dhi"}) == build_pathway(
        template, {"smoker"}, {"technique": "dhi"}
    )
