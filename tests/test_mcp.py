import asyncio

from mcp import Client

from avatar_store import repo
from mcp_server.server import mcp


def call(name, args=None):
    async def run():
        async with Client(mcp) as client:
            return await client.call_tool(name, args or {})

    return asyncio.run(run())


def text(result):
    return "".join(getattr(c, "text", "") for c in result.content)


def test_lists_exactly_three_tools():
    async def run():
        async with Client(mcp) as client:
            return [t.name for t in (await client.list_tools()).tools]

    assert sorted(asyncio.run(run())) == ["create_avatar", "get_avatar", "list_avatars"]


def test_list_avatars():
    result = call("list_avatars")
    assert not result.is_error
    assert "rubber-duck · 🦆 Rubber Duck:" in text(result)


def test_get_avatar_and_unknown():
    assert "## Stance" in text(call("get_avatar", {"slug": "patient-mentor"}))
    missing = call("get_avatar", {"slug": "nope"})
    assert missing.is_error
    assert "Known slugs" in text(missing)


def test_create_avatar_marks_origin_agent():
    result = call(
        "create_avatar",
        {
            "name": "Release Poet",
            "when_to_use": "Release notes and announcements with some flair.",
            "stance": "A release is a story.",
            "voice": "Playful, short lines.",
            "cares_about": ["What changed for users"],
        },
    )
    assert not result.is_error, text(result)
    assert repo.get_avatar("release-poet").origin == "agent"


def test_create_avatar_rejects_invalid_and_duplicate():
    bad = call(
        "create_avatar",
        {"name": "X", "when_to_use": "y", "stance": "z", "voice": "v", "cares_about": []},
    )
    assert bad.is_error
    dup = call(
        "create_avatar",
        {"name": "Rubber Duck", "when_to_use": "y", "stance": "z", "voice": "v", "cares_about": ["a"]},
    )
    assert dup.is_error
    assert "already exists" in text(dup)
