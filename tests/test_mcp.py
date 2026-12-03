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


def test_lists_exactly_seven_tools():
    async def run():
        async with Client(mcp) as client:
            return [t.name for t in (await client.list_tools()).tools]

    assert sorted(asyncio.run(run())) == [
        "archive_avatar",
        "create_avatar",
        "forget_feedback",
        "get_avatar",
        "list_avatars",
        "remember_feedback",
        "update_avatar",
    ]


def test_list_avatars():
    result = call("list_avatars")
    assert not result.is_error
    assert "boris · 🔨 Boris:" in text(result)


def test_get_avatar_and_unknown():
    assert "## Stance" in text(call("get_avatar", {"slug": "explainer"}))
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
    avatar = repo.get_avatar("release-poet", "checker")
    assert avatar.origin == "agent" and avatar.owner == "checker"
    assert "to checker's library" in text(result)


def test_agent_sees_only_its_users_library(monkeypatch):
    repo.create_avatar(
        AvatarCreate(name="Alice Bard", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]),
        owner="alice",
    )
    monkeypatch.setenv("AVATARS_USER", "alice")
    assert "alice-bard · " in text(call("list_avatars"))
    monkeypatch.setenv("AVATARS_USER", "bob")
    assert "alice-bard" not in text(call("list_avatars"))
    assert call("get_avatar", {"slug": "alice-bard"}).is_error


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


def test_archive_avatar_takes_it_out_of_the_library():
    repo.create_avatar(
        AvatarCreate(name="Release Poet", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]),
        origin="agent",
        owner="checker",
    )
    result = call("archive_avatar", {"slug": "release-poet"})
    assert not result.is_error, text(result)
    assert "Archived 'release-poet'" in text(result)
    assert repo.get_avatar("release-poet", "checker").archived_at is not None
    assert "release-poet" not in text(call("list_avatars"))
    archived = call("get_avatar", {"slug": "release-poet"})
    assert archived.is_error and "archived" in text(archived)
    again = call("archive_avatar", {"slug": "release-poet"})
    assert again.is_error and "already archived" in text(again)


def test_archive_avatar_refuses_starters_and_unknown_slugs():
    starter = call("archive_avatar", {"slug": "boris"})
    assert starter.is_error and "starter" in text(starter)
    assert repo.get_avatar("boris", "checker").archived_at is None
    missing = call("archive_avatar", {"slug": "nope"})
    assert missing.is_error and "Known slugs" in text(missing)


# --- learning from feedback ---


def test_remember_feedback_joins_the_profile_for_this_user_only(monkeypatch):
    result = call("remember_feedback", {"slug": "boris", "note": "Skip the closing summary."})
    assert not result.is_error, text(result)
    assert "for checker only" in text(result)
    (memory,) = repo.list_memories("boris", "checker")
    assert f"[#{memory.id}] Skip the closing summary." in text(call("get_avatar", {"slug": "boris"}))
    monkeypatch.setenv("AVATARS_USER", "bob")
    assert "Skip the closing summary." not in text(call("get_avatar", {"slug": "boris"}))


def test_remember_feedback_refuses_unknown_archived_and_invalid():
    assert call("remember_feedback", {"slug": "nope", "note": "Be brief."}).is_error
    repo.create_avatar(AvatarCreate(name="Old Bard", when_to_use="Old", stance="s", voice="v", cares_about=["c"]), owner="checker")
    repo.set_archived("old-bard", "checker", archived=True)
    archived = call("remember_feedback", {"slug": "old-bard", "note": "Be brief."})
    assert archived.is_error and "archived" in text(archived)
    assert call("remember_feedback", {"slug": "boris", "note": "x" * 201}).is_error
    assert repo.list_memories("boris", "checker") == []


def test_forget_feedback(monkeypatch):
    memory = repo.add_memory("boris", "checker", "Skip the closing summary.")
    monkeypatch.setenv("AVATARS_USER", "bob")
    assert call("forget_feedback", {"memory_id": memory.id}).is_error
    monkeypatch.setenv("AVATARS_USER", "checker")
    result = call("forget_feedback", {"memory_id": memory.id})
    assert not result.is_error and "Skip the closing summary." in text(result)
    assert repo.list_memories("boris", "checker") == []


def test_update_avatar_changes_the_users_own_avatar():
    repo.create_avatar(AvatarCreate(name="Release Poet", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]), owner="checker")
    result = call("update_avatar", {"slug": "release-poet", "voice": "Formal, full sentences.", "ignores": ["Emoji"]})
    assert not result.is_error, text(result)
    avatar = repo.get_avatar("release-poet", "checker")
    assert avatar.voice == "Formal, full sentences." and avatar.ignores == ["Emoji"]
    assert avatar.stance == "s" and avatar.origin == "user" and avatar.owner == "checker"


def test_update_avatar_refuses_a_starter_and_points_to_remember_feedback():
    before = repo.get_avatar("boris").voice
    result = call("update_avatar", {"slug": "boris", "voice": "Formal."})
    assert result.is_error and "remember_feedback" in text(result)
    assert repo.get_avatar("boris").voice == before


def test_update_avatar_needs_a_change():
    repo.create_avatar(AvatarCreate(name="Release Poet", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]), owner="checker")
    result = call("update_avatar", {"slug": "release-poet"})
    assert result.is_error and "Nothing to change" in text(result)
