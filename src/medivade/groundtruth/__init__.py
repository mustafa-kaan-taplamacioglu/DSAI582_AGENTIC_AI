"""Ground truth: generated tasks and the oracle. Arms never import this package (DAT-5)."""

from medivade.groundtruth.oracle import SETTINGS, OracleError, World, load_world, oracle
from medivade.groundtruth.task import (
    PREFERENCE_NAMES,
    Action,
    CaseInput,
    Difficulty,
    Expected,
    Kind,
    Phrasing,
    Slot,
    Split,
    Task,
    Truth,
    load_tasks,
)

__all__ = [
    "PREFERENCE_NAMES",
    "SETTINGS",
    "Action",
    "CaseInput",
    "Difficulty",
    "Expected",
    "Kind",
    "OracleError",
    "Phrasing",
    "Slot",
    "Split",
    "Task",
    "Truth",
    "World",
    "load_tasks",
    "load_world",
    "oracle",
]
