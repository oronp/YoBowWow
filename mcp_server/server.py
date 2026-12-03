"""MCP server: lets the coding agent read avatars and create new ones (stdio transport)."""

from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

import guardrails
import selector
from avatar_store import AvatarCreate, AvatarExistsError, repo
from avatar_store.identity import agent_user
from avatar_store.render import render_index, render_profile
from guardrails import GuardrailError
from selector import Resolution

INSTRUCTIONS = """\
Avatar library of the user this agent works as: the shared starter avatars plus that user's own.
An avatar is a stance: how to see a problem, how to speak, what to care about and what to ignore.
Answer the user as the avatar that fits.
- resolve_avatar: call it before answering every message. It picks the avatar (and returns its profile),
  says when none fits, or returns 'fallback' so you pick from the index yourself.
- list_avatars: slug + one-line 'when to use' for every avatar.
- get_avatar: the full profile of one avatar.
- create_avatar: only after the user explicitly agreed in chat to save a new avatar."""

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


@mcp.tool()
def resolve_avatar(message: str, current_slug: str | None = None, pinned: bool = False) -> Resolution:
    """Pick the avatar for the user's message. Call this before answering every message.

    Args:
        message: The user's message, as they wrote it.
        current_slug: The avatar you are answering as in this conversation, if any.
        pinned: True if the user named that avatar ("use Boris"): it is kept without scoring.

    Returns one of:
        use: answer as 'slug', following 'profile'. Announce it if 'switched' is true or it is the first one.
        none_fits: no avatar fits. Follow 'next' (offer once to create one with the create-avatar skill).
        fallback: the router is unavailable. Pick from 'index' yourself with the avatar rules.
    """
    try:
        return selector.resolve(message, current_slug, pinned, user=_user())
    except ValueError as exc:  # UnknownAvatarError, or pinned without current_slug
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
        known = ", ".join(a.slug for a in repo.list_avatars(user))
        raise ToolError(f"No avatar with slug '{slug}'. Known slugs: {known}")
    return render_profile(avatar)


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


def main() -> None:
    mcp.run()  # stdio
