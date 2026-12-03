import asyncio

from mcp import Client

from avatar_store import AvatarCreate, repo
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

    assert sorted(asyncio.run(run())) == ["create_avatar", "get_avatar", "list_avatars", "resolve_avatar"]


def test_list_avatars():
    result = call("list_avatars")
    assert not result.is_error
    assert "boris · 🔨 Boris:" in text(result)


def test_get_avatar_and_unknown():
    assert "## Stance" in text(call("get_avatar", {"slug": "explainer"}))
    missing = call("get_avatar", {"slug": "nope"})
    assert missing.is_error
    assert "Known slugs" in text(missing)


def test_resolve_avatar_falls_back_without_a_router():
    result = call("resolve_avatar", {"message": "Is shop/auth.py safe?"})
    assert not result.is_error, text(result)
    assert result.structured_content["status"] == "fallback"
    assert "security-reviewer · " in result.structured_content["index"]


def test_resolve_avatar_pinned_returns_the_profile():
    result = call("resolve_avatar", {"message": "hi", "current_slug": "boris", "pinned": True})
    data = result.structured_content
    assert data["status"] == "use" and data["slug"] == "boris" and data["switched"] is False
    assert "## Stance" in data["profile"]


def test_resolve_avatar_unknown_slug_is_a_tool_error():
    result = call("resolve_avatar", {"message": "hi", "current_slug": "nope"})
    assert result.is_error
    assert "Known slugs" in text(result)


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
    avatar = repo.get_avatar("release-poet", "tester")
    assert avatar.origin == "agent" and avatar.owner == "tester"
    assert "to tester's library" in text(result)


def test_agent_sees_only_its_users_library(monkeypatch):
    repo.create_avatar(
        AvatarCreate(name="Alice Bard", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]),
        owner="alice",
    )
    monkeypatch.setenv("AVATARS_USER", "alice")
    assert "alice-bard · " in text(call("list_avatars"))
    assert "alice-bard · " in call("resolve_avatar", {"message": "hi"}).structured_content["index"]
    monkeypatch.setenv("AVATARS_USER", "bob")
    assert "alice-bard" not in text(call("list_avatars"))
    assert call("get_avatar", {"slug": "alice-bard"}).is_error
    assert call("resolve_avatar", {"message": "hi", "current_slug": "alice-bard"}).is_error


def test_invalid_agent_user_is_a_tool_error(monkeypatch):
    monkeypatch.setenv("AVATARS_USER", "Not Valid")
    result = call("list_avatars")
    assert result.is_error and "AVATARS_USER" in text(result)


def test_create_avatar_rejects_invalid_and_duplicate():
    bad = call(
        "create_avatar",
        {"name": "X", "when_to_use": "y", "stance": "z", "voice": "v", "cares_about": []},
    )
    assert bad.is_error
    dup = call(
        "create_avatar",
        {"name": "Boris", "when_to_use": "y", "stance": "z", "voice": "v", "cares_about": ["a"]},
    )
    assert dup.is_error
    assert "already exists" in text(dup)
