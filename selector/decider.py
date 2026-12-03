"""The decision model behind the selector: Kev, or any server with the System One API, over HTTP."""

from typing import Protocol

import httpx

QUESTION = "Which assistant persona should answer this message sent to a coding assistant?"


class DeciderUnavailable(RuntimeError):
    """The decider could not answer (not running, timed out, or returned something unexpected)."""


class Decider(Protocol):
    def choose(self, message: str, criteria: dict[str, str]) -> dict[str, float]:
        """Return a probability for every option in criteria ({option: description})."""
        ...


class KevDecider:
    """Asks a local Kev server (`POST /v1/systemone`) one choice question."""

    def __init__(self, url: str, timeout: float = 5.0):
        self.endpoint = url.rstrip("/") + "/v1/systemone"
        self.timeout = timeout

    def choose(self, message: str, criteria: dict[str, str]) -> dict[str, float]:
        body = {
            "state": message,
            "questions": {"avatar": {"type": "choice", "instructions": QUESTION, "criteria": criteria}},
        }
        try:
            response = httpx.post(self.endpoint, json=body, timeout=self.timeout)
            response.raise_for_status()
            probabilities = response.json()["answers"]["avatar"]["probabilities"]
            return {option: float(probabilities[option]) for option in criteria}
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise DeciderUnavailable(f"{type(exc).__name__}: {exc}") from exc
