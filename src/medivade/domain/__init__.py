"""Typed domain records shared by every module (DAT-1). Money: int kuruş. Time: int days."""

from medivade.domain.base import Frozen
from medivade.domain.financing import FinancingOption, ProductType, TermBand
from medivade.domain.pathway import (
    CarePathway,
    CarePhase,
    Pathway,
    PathwayPhase,
    ServiceClass,
)

__all__ = [
    "CarePathway",
    "CarePhase",
    "FinancingOption",
    "Frozen",
    "Pathway",
    "PathwayPhase",
    "ProductType",
    "ServiceClass",
    "TermBand",
]
