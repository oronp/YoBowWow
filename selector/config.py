"""Selector settings, from the environment and the repo's .env file (the environment wins)."""

from dataclasses import dataclass

from avatar_store.settings import setting

DEFAULT_DECIDER_URL = "http://127.0.0.1:8008"


@dataclass(frozen=True)
class Settings:
    decider_url: str  # empty: no router, every unpinned message is "fallback" (503)
    timeout: float  # seconds for one decider call
    none_threshold: float  # p(none) at or above this -> none_fits (plus switch_margin when there is a current avatar)
    switch_margin: float  # another avatar must beat the current one by this much to switch
    stay_threshold: float = 0.60  # p(continue) + p(small_talk) at or above this -> no new avatar decision


def _float(name: str, default: float) -> float:
    try:
        return float(setting(name, str(default)))
    except ValueError:
        return default


def load_settings() -> Settings:
    return Settings(
        decider_url=setting("AVATARS_DECIDER_URL", DEFAULT_DECIDER_URL).strip(),
        timeout=_float("AVATARS_DECIDER_TIMEOUT", 5.0),
        none_threshold=_float("AVATARS_NONE_THRESHOLD", 0.40),
        switch_margin=_float("AVATARS_SWITCH_MARGIN", 0.15),
        stay_threshold=_float("AVATARS_STAY_THRESHOLD", 0.60),
    )
