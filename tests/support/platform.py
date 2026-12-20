"""The reference platform (the paper's Section VII, Platform): the task files and the oracle's
plans were made on macOS on Apple silicon. Elsewhere CP-SAT may pick another optimal plan, of the
same objective, with other segments: on CI on 2026-12-20 it did for 50 of the 362 tasks on Linux
x86_64 and 51 on Windows x64 (plan/onboarding-platforms.md). A test of the exact plan therefore
runs only here; `tests/test_oracle_platform.py` checks everything else on every platform."""

import platform
import sys

import pytest

REFERENCE = sys.platform == "darwin" and platform.machine() == "arm64"
REFERENCE_ONLY = pytest.mark.skipif(
    not REFERENCE,
    reason="checks the exact optimal plan CP-SAT picks on macOS on Apple silicon, where the task "
    "files were made; elsewhere it may pick another of the same objective",
)
