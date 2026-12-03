"""MCP server: lets the coding agent read avatars, create, edit and archive them, and keep the user's feedback on them (stdio transport)."""

from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import TypeAdapter, ValidationError

import guardrails
from avatar_store import (
    Avatar,
    AvatarCreate,
    AvatarExistsError,
    AvatarUpdate,
    MemoryFullError,
    SharedAvatarError,
    repo,
)
from avatar_store.models import MAX_MEMORIES, Note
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
  The user restores or deletes archived avatars in the avatar UI.
- remember_feedback: right away when the user says how the avatar answering them should behave from now on
  ("too long", "stop adding a summary"). The note joins that avatar's profile for this user only.
- forget_feedback: when the user takes a note back ("forget that"), or before saving one that replaces it.
- update_avatar: when the user explicitly asks to change one of their own avatars (not a starter)."""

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
    return render_profile(avatar, repo.list_memories(slug, user))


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


def _active(slug: str, user: str) -> Avatar:
    """The avatar the agent may change: one this user sees, not archived."""
    avatar = repo.get_avatar(slug, user)
    if avatar is None:
        raise ToolError(f"No avatar with slug '{slug}'. Known slugs: {_known_slugs(user)}")
    if avatar.archived_at is not None:
        raise ToolError(f"'{slug}' is archived. The user can restore it in the avatar UI.")
    return avatar


def _notes(slug: str, user: str) -> str:
    notes = repo.list_memories(slug, user)
    return "\n".join(f"- [#{m.id}] {m.note}" for m in notes) or "(none)"


@mcp.tool(structured_output=False)
def remember_feedback(slug: str, note: str) -> str:
    """Save a lasting note on how an avatar should behave, from the user's feedback.

    Call this right away when the user comments on how the avatar answering them behaves and means it to
    last ("too long", "stop ending with a summary", "always show the failing test first"). Not for a
    one-off request about the current answer. Then tell the user in one line what you noted. The note
    applies only to this user, and is part of the avatar's profile from the next message on.

    Args:
        slug: The avatar the feedback is about (the slug in the <avatar> block).
        note: One short instruction to the avatar (at most 200 characters), e.g. "Skip the closing summary."
    """
    user = _user()
    avatar = _active(slug, user)
    try:
        note = TypeAdapter(Note).validate_python(note)  # the cheap checks before the review call
        if len(repo.list_memories(slug, user)) >= MAX_MEMORIES:
            raise MemoryFullError(slug)
        guardrails.check_memory(avatar, note)
        memory = repo.add_memory(slug, user, note)
    except ValidationError as exc:
        raise ToolError(f"Invalid note (1-200 characters): {exc}") from exc
    except GuardrailError as exc:
        raise ToolError(f"{exc} Not saved. Tell the user why in one line, and don't reword the note to get past the check.") from exc
    except MemoryFullError as exc:
        raise ToolError(f"{exc} Not saved. Ask the user which note to forget, or offer to fold them into the avatar.") from exc
    if memory is None:
        raise ToolError(f"No avatar with slug '{slug}'. Known slugs: {_known_slugs(user)}")
    return f"Saved note #{memory.id} on '{slug}' for {user} only. Their notes on it now:\n{_notes(slug, user)}"


@mcp.tool(structured_output=False)
def forget_feedback(memory_id: int) -> str:
    """Delete one of the user's notes on an avatar (the [#id] shown in the profile).

    Call it when the user takes a note back ("forget that", "undo that"), or before saving a note that
    contradicts an older one.

    Args:
        memory_id: The note's number, without the '#'.
    """
    user = _user()
    memory = repo.forget_memory(memory_id, user)
    if memory is None:
        raise ToolError(f"No note #{memory_id} for {user}.")
    return f"Forgot note #{memory.id} on '{memory.slug}': {memory.note}\nNotes left on it:\n{_notes(memory.slug, user)}"


@mcp.tool(structured_output=False)
def update_avatar(
    slug: str,
    name: str | None = None,
    emoji: str | None = None,
    when_to_use: str | None = None,
    stance: str | None = None,
    voice: str | None = None,
    cares_about: list[str] | None = None,
    ignores: list[str] | None = None,
    influence: Literal["light", "balanced", "full"] | None = None,
    example_opening: str | None = None,
) -> str:
    """Change fields of one of the user's own avatars and return its new profile. Leave out what stays.

    Only when the user explicitly asks to change the avatar itself ("make its voice more formal",
    "add accessibility to what it cares about"); for feedback on how it behaves, use remember_feedback.
    Shared starter avatars can't be changed here: save the change with remember_feedback instead, which
    applies to this user only. Lists replace the whole list. Tell the user in one line what changed.
    The server refuses edits that are unsafe or make it nearly the same as another avatar.

    Args:
        slug: The avatar's slug; it never changes.
        name, emoji, when_to_use, stance, voice, cares_about, ignores, influence, example_opening:
            The new values, as in create_avatar.
    """
    user = _user()
    avatar = _active(slug, user)
    if avatar.owner is None:
        raise ToolError(
            f"'{slug}' is a shared starter: it can't be changed for everyone. "
            "Save the change with remember_feedback instead (it applies only to this user), and tell the user so."
        )
    fields = {
        "name": name,
        "emoji": emoji,
        "when_to_use": when_to_use,
        "stance": stance,
        "voice": voice,
        "cares_about": cares_about,
        "ignores": ignores,
        "influence": influence,
        "example_opening": example_opening,
    }
    try:
        patch = AvatarUpdate(**{k: v for k, v in fields.items() if v is not None})
        if not patch.model_fields_set:
            raise ToolError("Nothing to change: pass at least one field.")
        guardrails.check_update(slug, patch, user=user)
        updated = repo.update_avatar(slug, patch, user)
    except ValidationError as exc:
        raise ToolError(f"Invalid change: {exc}") from exc
    except GuardrailError as exc:
        raise ToolError(f"{exc} {REFUSED_NEXT[exc.kind]}") from exc
    if updated is None:
        raise ToolError(f"No avatar with slug '{slug}'. Known slugs: {_known_slugs(user)}")
    return f"Updated '{slug}'.\n\n" + render_profile(updated, repo.list_memories(slug, user))

def main() -> None:
    mcp.run()  # stdio
