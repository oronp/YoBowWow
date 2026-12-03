"""The decision model behind the selector: Kev, or any server with the System One API, over HTTP."""

from typing import Protocol

import httpx

QUESTION = "Which assistant persona should answer this message sent to a coding assistant?"

# The first question for every message: does it need an avatar decision at all?
KIND_QUESTION = "What kind of message is this, given the conversation so far?"
KIND_OPTIONS = {
    "continue": (
        "Continues the previous messages: a follow-up, a reaction or a question about what was just said "
        "('explain more', 'why?', 'and the tests?')"
    ),
    "small_talk": "Small talk with no request: hi, how are you, thanks, bye",
    "new_request": "A new request that makes sense on its own, even if it is about the same code",
}


class DeciderUnavailable(RuntimeError):
    """The decider could not answer (not running, timed out, or returned something unexpected)."""


class Decider(Protocol):
    def choose(self, state: str | dict, criteria: dict[str, str], instructions: str = QUESTION) -> dict[str, float]:
        """Return a probability for every option in criteria ({option: description}).

        state is the message, or {"message": ..., "previous_messages": [...]} for the KIND_QUESTION.
        """
        ...


class KevDecider:
    """Asks a local Kev server (`POST /v1/systemone`) one choice question per call."""

    def __init__(self, url: str, timeout: float = 5.0, client: httpx.Client | None = None):
        self.endpoint = url.rstrip("/") + "/v1/systemone"
        self.timeout = timeout
        self._client = client or httpx.Client()  # kept open: calls reuse one connection to Kev

    def choose(self, state: str | dict, criteria: dict[str, str], instructions: str = QUESTION) -> dict[str, float]:
        body = {
            "state": state,  # Kev renders an object as labelled text
            "questions": {"q": {"type": "choice", "instructions": instructions, "criteria": criteria}},
        }
        try:
            response = self._client.post(self.endpoint, json=body, timeout=self.timeout)
            response.raise_for_status()
            probabilities = response.json()["answers"]["q"]["probabilities"]
            return {option: float(probabilities[option]) for option in criteria}
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise DeciderUnavailable(f"{type(exc).__name__}: {exc}") from exc
