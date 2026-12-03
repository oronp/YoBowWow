"""Guardrail settings, from the environment and the repo's .env file (the environment wins)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from avatar_store.db import REPO_ROOT

DEFAULT_MODEL = "claude-haiku-5-5"
_OFF = {"off", "0", "false", "no"}


@dataclass(frozen=True)
class Settings:
    enabled: bool  # False skips the model review. A home-assignment switch, not a product setting.
    model: str  # the Claude model that reviews avatars
    timeout: float  # seconds for one review


def load_settings() -> Settings:
    load_dotenv(REPO_ROOT / ".env", override=False)
    try:
        timeout = float(os.environ.get("AVATARS_GUARD_TIMEOUT", 30))
    except ValueError:
        timeout = 30.0
    return Settings(
        enabled=os.environ.get("AVATARS_GUARDRAILS", "on").strip().lower() not in _OFF,
        model=os.environ.get("AVATARS_GUARD_MODEL", "").strip() or DEFAULT_MODEL,
        timeout=timeout,
    )
