"""Guardrail settings, from the environment and the repo's .env file (the environment wins)."""

from dataclasses import dataclass

from avatar_store.settings import setting

DEFAULT_MODEL = "claude-haiku-5-5"
_OFF = {"off", "0", "false", "no"}


@dataclass(frozen=True)
class Settings:
    enabled: bool  # False skips the model review. A home-assignment switch, not a product setting.
    model: str  # the Claude model that reviews avatars
    timeout: float  # seconds for one review


def load_settings() -> Settings:
    try:
        timeout = float(setting("AVATARS_GUARD_TIMEOUT", "30"))
    except ValueError:
        timeout = 30.0
    return Settings(
        enabled=setting("AVATARS_GUARDRAILS", "on").strip().lower() not in _OFF,
        model=setting("AVATARS_GUARD_MODEL").strip() or DEFAULT_MODEL,
        timeout=timeout,
    )
