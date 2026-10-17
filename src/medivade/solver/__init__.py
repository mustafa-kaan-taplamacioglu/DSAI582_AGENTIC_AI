"""Plan optimisation with OR-Tools CP-SAT (AGT-4)."""

from medivade.solver.model import (
    SCALE,
    Infeasible,
    SegmentChoice,
    Solution,
    SolverError,
    SolverSettings,
    annuity_factor_scaled,
    solve,
)

__all__ = [
    "SCALE",
    "Infeasible",
    "SegmentChoice",
    "Solution",
    "SolverError",
    "SolverSettings",
    "annuity_factor_scaled",
    "solve",
]
