"""Financing options offered to one person, as the solver sees them.

`products.eligible` (W2) derives the options from the rules file and the credit envelope: which
terms are allowed, the effective monthly rate, the limit, the amount bands, and which phases
each product may pay for.
"""

from decimal import Decimal
from enum import StrEnum

from pydantic import Field, model_validator

from medivade.domain.base import Frozen


class ProductType(StrEnum):
    IN_HOUSE = "in_house"
    """Clinic instalment sale (6502 Arts. 17-19)."""
    LINKED_LOAN = "linked_loan"
    """Partner-lender loan linked to the service (6502 Art. 30)."""
    CARD = "card"
    """Credit-card instalments."""
    ZERO_PCT = "zero_pct"
    """0% plan subsidised by the clinic; an option only, never advertised."""


class TermBand(Frozen):
    """Amount band: a principal up to `max_principal_kurus` may run up to `max_term_months`."""

    max_principal_kurus: int | None = Field(default=None, ge=0)
    """None means no upper amount."""
    max_term_months: int = Field(ge=1)


class FinancingOption(Frozen):
    product: ProductType
    terms_months: tuple[int, ...] = Field(min_length=1)
    monthly_rate_bp: int = Field(ge=0)
    """Effective monthly rate in basis points: 349 is 3.49% a month."""
    limit_kurus: int = Field(ge=0)
    term_bands: tuple[TermBand, ...] = ()
    phase_ids: tuple[str, ...] = Field(min_length=1)
    taxes_on_interest: tuple[Decimal, ...] = ()
    """Taxes charged on each month's interest (KKDF, BSMV on a linked loan); they are part of
    the instalment, so the solver prices them in."""

    @model_validator(mode="after")
    def _terms_sorted_and_positive(self) -> "FinancingOption":
        if list(self.terms_months) != sorted(set(self.terms_months)) or self.terms_months[0] < 1:
            raise ValueError(f"{self.product}: terms must be distinct, ascending and >= 1")
        return self

    def max_principal_for_term(self, term_months: int) -> int | None:
        """The largest principal the amount bands allow at this term (None: no band limit).

        Raises ValueError when no band allows the term at all.
        """
        if not self.term_bands:
            return None
        allowing = [b for b in self.term_bands if b.max_term_months >= term_months]
        if not allowing:
            raise ValueError(f"{self.product}: no amount band allows {term_months} months")
        if any(b.max_principal_kurus is None for b in allowing):
            return None
        return max(b.max_principal_kurus for b in allowing if b.max_principal_kurus is not None)
