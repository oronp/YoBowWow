"""Server-side avatar selection: which avatar should answer this message?

A local decision model (Kev, over HTTP) scores the message, with the conversation's previous
user messages, against every avatar's when_to_use, plus a "none fits" option. Thresholds in
code then decide whether to keep the current avatar, switch, or report that none fits. With
no model available the result is "fallback". selector.session keeps that state per conversation.
"""

from selector.config import Settings, load_settings
from selector.decider import Decider, DeciderUnavailable, KevDecider
from selector.graph import build_graph
from selector.models import Resolution, UnknownAvatarError

_DEFAULT = object()

__all__ = [
    "Decider",
    "DeciderUnavailable",
    "KevDecider",
    "Resolution",
    "Settings",
    "UnknownAvatarError",
    "build_graph",
    "load_settings",
    "resolve",
]


def resolve(
    message: str,
    current_slug: str | None = None,
    pinned: bool = False,
    *,
    user: str | None = None,
    history: list[str] | None = None,
    decider: Decider | None | object = _DEFAULT,
    settings: Settings | None = None,
) -> Resolution:
    """Pick the avatar for one user message, from the avatars this user sees.

    Raises UnknownAvatarError for a current_slug the user can't see.
    """
    settings = settings or load_settings()
    if decider is _DEFAULT:
        decider = KevDecider(settings.decider_url, settings.timeout) if settings.decider_url else None
    graph = build_graph(decider, settings)
    state = graph.invoke(
        {
            "message": message,
            "history": list(history or []),
            "current_slug": current_slug or None,
            "pinned": pinned,
            "user": user,
        }
    )
    return state["result"]
