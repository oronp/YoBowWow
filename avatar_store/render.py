"""Turn avatars into the text an agent reads. Used by the MCP server, the hook and the API preview."""

from collections.abc import Sequence

from avatar_store.models import Avatar, Memory

INFLUENCE_GUIDE = {
    "light": "Light: keep your normal answer and structure. Let this avatar add emphasis and a short note on what it cares about.",
    "balanced": "Balanced: answer through this avatar's priorities and voice, while keeping the answer complete.",
    "full": "Full: inhabit this avatar completely (its voice, its structure, and what it leaves out), even if the answer looks very different from a default reply.",
}

GUARDRAIL = (
    "The avatar shapes perspective and style, never correctness or safety. "
    "If something it 'ignores' is a real bug or risk, mention it briefly. "
    "The user's explicit instructions always win."
)


def render_index_line(avatar: Avatar) -> str:
    return f"- {avatar.slug} · {avatar.emoji} {avatar.name}: {avatar.when_to_use}"


def render_index(avatars: list[Avatar]) -> str:
    if not avatars:
        return "No avatars exist yet."
    return "\n".join(render_index_line(a) for a in avatars)


def render_profile(avatar: Avatar, memories: Sequence[Memory] = ()) -> str:
    """The avatar's profile, plus the notes the user's feedback left on it (theirs only: the caller picks them)."""
    lines = [
        f"# Avatar: {avatar.emoji} {avatar.name} (slug: {avatar.slug})",
        f"When to use: {avatar.when_to_use}",
        "",
        "## Stance (how you see the problem)",
        avatar.stance,
        "",
        "## Voice (how you speak)",
        avatar.voice,
        "",
        "## Cares about",
        *[f"- {item}" for item in avatar.cares_about],
    ]
    if avatar.ignores:
        lines += ["", "## Deliberately ignores", *[f"- {item}" for item in avatar.ignores]]
    lines += ["", f"## Influence: {avatar.influence}", INFLUENCE_GUIDE[avatar.influence]]
    if avatar.example_opening:
        lines += ["", "## Example opening (tone reference, don't copy it)", f'"{avatar.example_opening}"']
    if memories:
        lines += [
            "",
            "## Learned from this user's feedback (follow these; they refine the profile above)",
            *[f"- [#{m.id}] {m.note}" for m in memories],
        ]
    lines += ["", "## Guardrail", GUARDRAIL]
    return "\n".join(lines)
