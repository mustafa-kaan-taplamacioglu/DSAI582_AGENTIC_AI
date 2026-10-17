"""The financing rules file (DAT-3, SA-4): every value carries its citation.

A citation is either `legal` (law, article, URL, accessed date, and whether the primary text
was read) or `design` (rationale, date, who decided). Parameters that come from law must carry
a `legal` citation. Evidence for each value is in data/rules/FACTCHECK.md.
"""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from medivade.domain.base import Frozen
from medivade.domain.financing import TermBand


class Citation(Frozen):
    kind: Literal["legal", "design"]
    law: str | None = None
    article: str | None = None
    url: str | None = None
    accessed: date | None = None
    primary_checked: bool = False
    """True only when the primary text was read; strict validation demands it."""
    rationale: str | None = None
    decided_by: str | None = None
    decided_on: date | None = None

    @model_validator(mode="after")
    def _complete(self) -> "Citation":
        if self.kind == "legal":
            missing = [
                name
                for name, value in (
                    ("law", self.law),
                    ("article", self.article),
                    ("url", self.url),
                    ("accessed", self.accessed),
                )
                if not value
            ]
        else:
            missing = [
                name
                for name, value in (
                    ("rationale", self.rationale),
                    ("decided_by", self.decided_by),
                    ("decided_on", self.decided_on),
                )
                if not value
            ]
            if self.primary_checked:
                missing.append("primary_checked must be false on a design citation")
        if missing:
            raise ValueError(f"{self.kind} citation is missing {missing}")
        return self


class CitedInt(Frozen):
    value: int
    cite: Citation


class CitedDecimal(Frozen):
    value: Decimal
    cite: Citation


class CitedTerms(Frozen):
    value: tuple[int, ...] = Field(min_length=1)
    cite: Citation


class CitedBands(Frozen):
    value: tuple[TermBand, ...] = Field(min_length=1)
    cite: Citation


class CitedWords(Frozen):
    value: tuple[str, ...] = Field(min_length=1)
    cite: Citation


class CitedFlag(Frozen):
    value: bool
    cite: Citation


class InHouse(Frozen):
    terms_months: CitedTerms
    max_term_months: CitedInt
    withdrawal_days: CitedInt
    withdrawal_lost_when_service_starts: CitedFlag
    written_contract_required: CitedFlag
    acceleration_min_consecutive_missed: CitedInt
    acceleration_min_share_of_price: CitedDecimal
    acceleration_single_missed_min_share: CitedDecimal
    acceleration_notice_days: CitedInt
    notes_registered_one_per_instalment: CitedFlag
    taxes_on_interest: CitedFlag


class LinkedLoan(Frozen):
    terms_months: CitedTerms
    term_bands: CitedBands
    kkdf_rate: CitedDecimal
    bsmv_rate: CitedDecimal


class Card(Frozen):
    terms_months: CitedTerms
    general_max_term_months: CitedInt
    health_max_term_months: CitedInt
    medicines_count_as_health_products: CitedFlag


class ZeroPct(Frozen):
    terms_months: CitedTerms
    max_subsidy_kurus: CitedInt
    may_be_advertised: CitedFlag


class Tier(Frozen):
    name: str
    max_pd: Decimal = Field(gt=0, le=1)
    monthly_cap_income_share: Decimal = Field(gt=0, le=1)
    in_house_rate_bp: int = Field(ge=0)
    linked_loan_rate_bp: int = Field(ge=0)
    card_rate_bp: int = Field(ge=0)
    in_house_limit_income_multiple: Decimal = Field(ge=0)
    linked_loan_limit_income_multiple: Decimal = Field(ge=0)
    card_limit_income_multiple: Decimal = Field(ge=0)


class CitedTiers(Frozen):
    value: tuple[Tier, ...] = Field(min_length=1)
    cite: Citation


class Envelope(Frozen):
    tiers: CitedTiers
    """Ordered by max_pd; a PD above the last tier's max_pd is declined."""


class Ymo(Frozen):
    months_per_year: CitedInt
    min_decimals: CitedInt
    fees_and_taxes_included: CitedFlag


class Advertising(Frozen):
    forbidden_words_tr: CitedWords


class FinancingRules(Frozen):
    effective_date: date
    in_house: InHouse
    linked_loan: LinkedLoan
    card: Card
    zero_pct: ZeroPct
    envelope: Envelope
    ymo: Ymo
    advertising: Advertising
