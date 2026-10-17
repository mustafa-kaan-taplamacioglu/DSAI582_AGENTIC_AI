"""API keys: read from the environment only, shown only as their last 4 characters (GRD-4)."""

import os
import re
from collections.abc import Mapping

from medivade.llm.errors import MissingCredential

KEY_PATTERN = re.compile(r"sk-[A-Za-z0-9_\-]{20,}")
"""Anthropic (sk-ant-…), OpenAI (sk-proj-…) and OpenRouter (sk-or-v1-…) keys all match."""


def api_key(env_var: str, environ: Mapping[str, str] = os.environ) -> str:
    value = environ.get(env_var, "")
    if not value:
        raise MissingCredential(env_var)
    return value


def mask(secret: str) -> str:
    return f"…{secret[-4:]}"


def find_key_like(text: str) -> list[str]:
    """Masked forms of every substring that looks like a provider API key."""
    return [mask(match.group()) for match in KEY_PATTERN.finditer(text)]
