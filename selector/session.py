"""One conversation turn, end to end: what the prompt hook asks the server for every user message.

The server keeps, per conversation, the user's last messages, the avatar it answers as and whether the
user pinned it (avatar_store.sessions). Each turn: detect a pin, route the message together with the
previous ones, save the new state. The agent never passes any of this: the hook sends the message as
the user wrote it.
"""

import re

from avatar_store import Avatar, repo
from avatar_store.sessions import Session, get_session, save_session
from selector import Decider, Resolution, Settings, resolve

HISTORY = 2  # previous user messages sent to the router with the current one

UNPIN = re.compile(r"\bunpin\b|\bpick (?:one |an avatar |the avatar )?for me\b", re.IGNORECASE)

_DEFAULT = object()


def named_avatar(message: str, avatars: list[Avatar]) -> Avatar | None:
    """The one avatar the message names (name or slug, any case, whole words); None for zero or several."""
    text = message.lower()
    named = [
        a
        for a in avatars
        if any(re.search(rf"(?<![\w-]){re.escape(term)}(?![\w-])", text) for term in _terms(a))
    ]
    return named[0] if len(named) == 1 else None


def _terms(avatar: Avatar) -> set[str]:
    return {avatar.name.lower(), avatar.slug, avatar.slug.replace("-", " ")}


def resolve_turn(
    message: str,
    session_id: str | None,
    user: str,
    *,
    decider: Decider | None | object = _DEFAULT,
    settings: Settings | None = None,
) -> Resolution:
    """Pick the avatar for this message of this conversation, and remember the result.

    Without a session_id the turn is stateless: no history, no current avatar, nothing saved.
    """
    session = get_session(user, session_id) if session_id else Session()
    avatars = repo.list_avatars(user)
    visible = {a.slug for a in avatars}
    previous = session.current_slug if session.current_slug in visible else None  # deleted since: forget it
    current, pinned = previous, session.pinned and previous is not None

    if UNPIN.search(message):
        pinned = False
    elif (named := named_avatar(message, avatars)) is not None:
        current, pinned = named.slug, True

    extra = {} if decider is _DEFAULT else {"decider": decider}
    result = resolve(
        message,
        current,
        pinned,
        user=user,
        history=session.recent_messages[-HISTORY:],
        avatars=avatars,
        settings=settings,
        **extra,
    )
    if pinned and previous is not None and result.slug != previous:
        result = result.model_copy(update={"switched": True})

    if session_id:
        if result.status == "use":
            current = result.slug
        elif result.status in ("none_fits", "no_avatar"):
            current = None
        else:  # fallback: nothing was decided, keep what we had
            current, pinned = previous, session.pinned and previous is not None
        save_session(
            user,
            session_id,
            Session(
                current_slug=current,
                pinned=pinned and current is not None,
                recent_messages=[*session.recent_messages, message][-HISTORY:],
            ),
        )
    return result


def render_context(result: Resolution) -> str:
    """The text the prompt hook adds to the agent's context. Not for 'fallback' (the hook reports an error)."""
    if result.status == "use":
        return (
            f'<avatar slug="{result.slug}" switched="{str(result.switched).lower()}">\n'
            f"{result.reason}\n"
            "Answer as this avatar, following its profile. Announce it in one line only if switched is true "
            "or it is the first avatar of this conversation.\n\n"
            f"{result.profile}\n"
            "</avatar>"
        )
    if result.status == "no_avatar":
        return f"<no-avatar>\n{result.reason}\n{result.next}\n</no-avatar>"
    if result.status == "none_fits":
        return (
            "<avatar-none>\n"
            f"{result.reason}\n\n"
            "Avatars (slug · name: when to use):\n"
            f"{result.index}\n\n"
            f"{result.next}\n"
            "</avatar-none>"
        )
    raise ValueError(f"No context for status '{result.status}'.")
