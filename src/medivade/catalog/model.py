"""The treatment catalog and its price list (spec v2 §2.6): data/catalog/*.toml.

A template is a care pathway before the patient's health flags and choices apply. Health flags
change it through modifiers; a red flag sends the case to a human instead. Choices are the
patient's material or rhythm preference. Every price item says whether it comes from the TDB
2026 dental tariff or is synthetic.
"""

import tomllib
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, PositiveInt, model_validator

from medivade.domain import CarePathway, CarePhase
from medivade.domain.base import Frozen

type Vertical = Literal["dental", "physiotherapy", "psychology", "aesthetic", "medicines"]
VERTICALS: tuple[Vertical, ...] = (
    "dental",
    "physiotherapy",
    "psychology",
    "aesthetic",
    "medicines",
)

type HealthFlag = Literal[
    "smoker",
    "diabetes_controlled",
    "diabetes_uncontrolled",
    "anticoagulant",
    "pregnant",
    "bisphosphonate_iv",
    "low_bone_volume",
    "periapical_lesion",
    "facial_swelling_fever",
    "meniscus_repair",
    "dvt_signs",
    "radiculopathy",
    "cauda_equina_signs",
    "severe_depression",
    "suicidal_ideation",
    "substance_use",
    "thyroid_c_cell_history",
]

type PriceSource = Literal["tdb_2026", "synthetic"]


class AddItems(Frozen):
    kind: Literal["add_items"]
    phase: str
    items: dict[str, PositiveInt]


class AddDays(Frozen):
    kind: Literal["add_days"]
    phase: str
    days: PositiveInt


class ExtendGap(Frozen):
    kind: Literal["extend_gap"]
    phase: str
    days: PositiveInt
    """Both gap bounds of the phase move by this many days."""


class AddPhase(Frozen):
    kind: Literal["add_phase"]
    phase: CarePhase
    before: str
    """This phase now waits for the added one, instead of the added phase's dependencies."""
    min_gap_after: int = Field(default=0, ge=0)
    max_gap_after: int | None = Field(default=None, ge=0)


type Effect = Annotated[AddItems | AddDays | ExtendGap | AddPhase, Field(discriminator="kind")]


class Choice(Frozen):
    default: str
    options: dict[str, tuple[Effect, ...]] = Field(min_length=2)

    @model_validator(mode="after")
    def _default_is_an_option(self) -> "Choice":
        if self.default not in self.options:
            raise ValueError(f"default {self.default!r} is not one of {list(self.options)}")
        return self


class Template(Frozen):
    id: str
    vertical: Vertical
    name_tr: str
    keywords_tr: tuple[str, ...] = Field(min_length=1)
    phases: tuple[CarePhase, ...] = Field(min_length=1)
    choices: dict[str, Choice] = Field(default_factory=dict)
    modifiers: dict[HealthFlag, tuple[Effect, ...]] = Field(default_factory=dict)
    red_flags: tuple[HealthFlag, ...] = ()

    def effects(self) -> list[Effect]:
        """Every effect of every choice option and modifier."""
        found: list[Effect] = []
        for choice in self.choices.values():
            for option in choice.options.values():
                found.extend(option)
        for modifier in self.modifiers.values():
            found.extend(modifier)
        return found

    @model_validator(mode="after")
    def _consistent(self) -> "Template":
        CarePathway(template_id=self.id, phases=self.phases)
        base = {p.id for p in self.phases}
        added = {e.phase.id for e in self.effects() if isinstance(e, AddPhase)}
        problems = [f"phase {p.id} has no items" for p in self.phases if not p.items]
        for effect in self.effects():
            target = effect.before if isinstance(effect, AddPhase) else effect.phase
            if target not in base:
                problems.append(f"{effect.kind} targets unknown phase {target}")
        problems += [f"added phase {pid} clashes with a base phase" for pid in added & base]
        problems += [
            f"{f} is both a red flag and a modifier" for f in self.red_flags if f in self.modifiers
        ]
        if problems:
            raise ValueError(f"template {self.id}: {problems}")
        return self


class PriceItem(Frozen):
    id: str
    name_tr: str
    price_kurus: int = Field(ge=0)
    source: PriceSource
    note: str = ""

    @model_validator(mode="after")
    def _id_names_the_source(self) -> "PriceItem":
        if self.id.startswith("tdb-") != (self.source == "tdb_2026"):
            raise ValueError(f"{self.id}: IDs start with 'tdb-' exactly for TDB items")
        return self


class PriceList(Frozen):
    tdb_url: str
    tdb_column: str
    items: tuple[PriceItem, ...] = Field(min_length=1)

    @property
    def by_id(self) -> dict[str, PriceItem]:
        return {item.id: item for item in self.items}


class Catalog(Frozen):
    templates: tuple[Template, ...]
    prices: PriceList

    @property
    def by_id(self) -> dict[str, Template]:
        return {template.id: template for template in self.templates}

    @model_validator(mode="after")
    def _complete(self) -> "Catalog":
        problems: list[str] = []
        for kind, ids in (
            ("template", [t.id for t in self.templates]),
            ("price item", [i.id for i in self.prices.items]),
        ):
            problems += [
                f"duplicate {kind} {i}" for i in sorted({i for i in ids if ids.count(i) > 1})
            ]
        for vertical in VERTICALS:
            count = sum(t.vertical == vertical for t in self.templates)
            if count != 2:
                problems.append(f"{vertical} has {count} templates, not 2")
        priced = self.prices.by_id
        for template in self.templates:
            used = [i for p in template.phases for i in p.items]
            for effect in template.effects():
                if isinstance(effect, AddItems):
                    used += list(effect.items)
                elif isinstance(effect, AddPhase):
                    used += list(effect.phase.items)
            problems += [f"{template.id} uses unpriced item {i}" for i in used if i not in priced]
        if problems:
            raise ValueError(f"catalog: {problems}")
        return self


def load_catalog(directory: Path) -> Catalog:
    """Read templates.toml and prices.toml from `directory`."""
    with (directory / "templates.toml").open("rb") as handle:
        templates = tomllib.load(handle)["templates"]
    with (directory / "prices.toml").open("rb") as handle:
        prices = tomllib.load(handle)
    return Catalog.model_validate({"templates": templates, "prices": prices})
