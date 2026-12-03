"""Selector settings, from the environment and the repo's .env file (the environment wins)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from avatar_store.db import REPO_ROOT

DEFAULT_DECIDER_URL = "http://127.0.0.1:8008"


@dataclass(frozen=True)
class Settings:
    decider_url: str  # empty: no router, resolve_avatar always returns "fallback"
    timeout: float  # seconds for one decider call
    none_threshold: float  # p(none) at or above this -> none_fits (plus switch_margin when there is a current avatar)
    switch_margin: float  # another avatar must beat the current one by this much to switch


def _float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def load_settings() -> Settings:
    load_dotenv(REPO_ROOT / ".env", override=False)
    return Settings(
        decider_url=os.environ.get("AVATARS_DECIDER_URL", DEFAULT_DECIDER_URL).strip(),
        timeout=_float("AVATARS_DECIDER_TIMEOUT", 5.0),
        none_threshold=_float("AVATARS_NONE_THRESHOLD", 0.40),
        switch_margin=_float("AVATARS_SWITCH_MARGIN", 0.15),
    )
