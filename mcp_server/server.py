"""MCP server: lets the coding agent read avatars, create new ones and archive them (stdio transport)."""

from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

import guardrails
from avatar_store import AvatarCreate, AvatarExistsError, SharedAvatarError, repo
from avatar_store.identity import agent_user
from avatar_store.render import render_index, render_profile
from guardrails import GuardrailError

INSTRUCTIONS = """\
Avatar library of the user this agent works as: the shared starter avatars plus that user's own.
An avatar is a stance: how to see a problem, how to speak, what to care about and what to ignore.
The prompt hook picks the avatar for every message and puts it in your context (<avatar> or
<avatar-none>); answer as that avatar.
- list_avatars: slug + one-line 'when to use' for every avatar.
- get_avatar: the full profile of one avatar.
- create_avatar: only after the user explicitly agreed in chat to save a new avatar.
- archive_avatar: only after the user explicitly agreed in chat to archive that avatar (their own, not a starter).
  The user restores or deletes archived avatars in the avatar UI."""

mcp = MCPServer("avatars", instructions=INSTRUCTIONS)

# What the agent should do after create_avatar is refused by the guardrails.
REFUSED_NEXT = {
    "duplicate": "Not saved. Offer the user that existing avatar instead (or editing it in the avatar UI).",
    "unsafe": "Not saved. Tell the user why in one line, and don't reword the draft to get past the check.",
    "unavailable": "Not saved. Tell the user why in one line.",
}


def _user() -> str:
    """AVATARS_USER, read on every call, so editing .env switches users without a restart."""
    try:
        return agent_user()
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(structured_output=False)
def list_avatars() -> str:
    """List every avatar as 'slug · name: when to use'.

    Call this to choose the avatar that fits the user's message, unless an avatar index
    is already in your context for this message.
    """
    user = _user()
    return f"Avatars for {user} (slug · name: when to use):\n" + render_index(repo.list_avatars(user))


@mcp.tool(structured_output=False)
def get_avatar(slug: str) -> str:
    """Return one avatar's full profile (stance, voice, cares about, ignores, influence).

    Follow the profile when answering as this avatar.
    """
    user = _user()
    avatar = repo.get_avatar(slug, user)
    if avatar is None:
        raise ToolError(f"No avatar with slug '{slug}'. Known slugs: {_known_slugs(user)}")
    if avatar.archived_at is not None:
        raise ToolError(f"'{slug}' is archived. The user can restore it in the avatar UI.")
    return render_profile(avatar)


def _known_slugs(user: str) -> str:
    return ", ".join(a.slug for a in repo.list_avatars(user))


@mcp.tool(structured_output=False)
def create_avatar(
    name: str,
    when_to_use: str,
    stance: str,
    voice: str,
    cares_about: list[str],
    ignores: list[str] | None = None,
    influence: Literal["light", "balanced", "full"] = "balanced",
    emoji: str = "🎭",
    example_opening: str = "",
) -> str:
    """Save a new avatar to the user's library and return its profile.

    ONLY call this after the user explicitly agreed in the chat to create this avatar
    (after you proposed it because no existing avatar fit). Never call it on your own.
    The server refuses avatars that are unsafe or nearly the same as an existing one; the error says why.

    Args:
        name: Short display name, e.g. "Performance Hawk".
        when_to_use: One line describing the requests this avatar is for (used for routing).
        stance: How it sees the problem: its worldview and the first question it asks.
        voice: How it speaks: tone, length, format.
        cares_about: 1-8 short items it always checks or emphasizes.
        ignores: 0-8 short items it deliberately leaves out.
        influence: How far it may reshape answers: light, balanced or full.
        emoji: One emoji shown next to the name.
        example_opening: Optional sample first line, to anchor the voice.
    """
    user = _user()
    try:
        data = AvatarCreate(
            name=name,
            when_to_use=when_to_use,
            stance=stance,
            voice=voice,
            cares_about=cares_about,
            ignores=ignores or [],
            influence=influence,
            emoji=emoji,
            example_opening=example_opening,
        )
        guardrails.check_new(data, user=user)
        avatar = repo.create_avatar(data, origin="agent", owner=user)
    except ValidationError as exc:
        raise ToolError(f"Invalid avatar: {exc}") from exc
    except GuardrailError as exc:
        raise ToolError(f"{exc} {REFUSED_NEXT[exc.kind]}") from exc
    except AvatarExistsError as exc:
        raise ToolError(f"{exc} Use get_avatar('{exc.slug}') or pick another name.") from exc
    return f"Saved avatar '{avatar.slug}' to {user}'s library. It is now visible in the avatar UI.\n\n" + render_profile(avatar)


@mcp.tool(structured_output=False)
def archive_avatar(slug: str) -> str:
    """Archive one of the user's own avatars: it stops being picked for messages, but isn't deleted.

    ONLY call this after the user explicitly agreed in the chat to archive this avatar. Never call it
    on your own. Shared starter avatars can't be archived. The user can restore it, or delete it for good,
    in the avatar UI; there is no tool for either.

    Args:
        slug: The avatar's slug, as list_avatars shows it.
    """
    user = _user()
    avatar = repo.get_avatar(slug, user)
    if avatar is None:
        raise ToolError(f"No avatar with slug '{slug}'. Known slugs: {_known_slugs(user)}")
    if avatar.archived_at is not None:
        raise ToolError(f"'{slug}' is already archived. The user can restore or delete it in the avatar UI.")
    try:
        repo.set_archived(slug, user, archived=True)
    except SharedAvatarError as exc:
        raise ToolError(f"{exc} Tell the user only their own avatars can be archived.") from exc
    return (
        f"Archived '{slug}'. It is no longer picked for messages. "
        "The user can restore it or delete it for good in the avatar UI."
    )


def main() -> None:
    mcp.run()  # stdio
