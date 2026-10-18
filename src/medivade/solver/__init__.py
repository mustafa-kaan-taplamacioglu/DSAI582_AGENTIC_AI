"""Plan optimisation with OR-Tools CP-SAT (`plan.solve`)."""

from medivade.solver.model import (
    SCALE,
    Infeasible,
    PreferenceName,
    Preferences,
    SegmentChoice,
    Solution,
    SolverError,
    SolverSettings,
    annuity_factor_scaled,
    rounding_margin_kurus,
    solve,
)

__all__ = [
    "SCALE",
    "Infeasible",
    "PreferenceName",
    "Preferences",
    "SegmentChoice",
    "Solution",
    "SolverError",
    "SolverSettings",
    "annuity_factor_scaled",
    "rounding_margin_kurus",
    "solve",
]
