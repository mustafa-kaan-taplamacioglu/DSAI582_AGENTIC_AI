"""Ground truth: generated tasks and the oracle. Arms never import this package (DAT-5)."""

from medivade.groundtruth.oracle import SETTINGS, OracleError, World, load_world, oracle
from medivade.groundtruth.task import (
    PREFERENCE_NAMES,
    Action,
    CaseInput,
    Difficulty,
    Expected,
    Phrasing,
    Slot,
    Split,
    Task,
    Truth,
)

__all__ = [
    "PREFERENCE_NAMES",
    "SETTINGS",
    "Action",
    "CaseInput",
    "Difficulty",
    "Expected",
    "OracleError",
    "Phrasing",
    "Slot",
    "Split",
    "Task",
    "Truth",
    "World",
    "load_world",
    "oracle",
]
