import sqlite3

import pytest
from pydantic import ValidationError

from avatar_store import (
    AvatarCreate,
    AvatarExistsError,
    AvatarUpdate,
    MemoryFullError,
    NotArchivedError,
    SharedAvatarError,
    repo,
)
from avatar_store.models import MAX_MEMORIES
from avatar_store.db import SCHEMA, connect
from avatar_store.identity import agent_user
from avatar_store.render import render_index, render_profile
from avatar_store.seed import load_seed
from avatar_store.sessions import Session, get_session, save_session

NEW = dict(
    name="Performance Hawk",
    when_to_use="Latency, memory and throughput questions.",
    stance="Measure first.",
    voice="Numbers, not adjectives.",
    cares_about=["p99 latency"],
)


def test_first_use_seeds_the_library():
    slugs = [a.slug for a in repo.list_avatars()]
    assert slugs == [a.slug for a in load_seed()]
    assert len(slugs) == 5
    assert all(a.origin == "seed" for a in repo.list_avatars())


def test_seeding_is_idempotent():
    for _ in range(3):
        with connect():
            pass
    assert len(repo.list_avatars()) == 5


def test_create_derives_slug_and_sets_origin():
    avatar = repo.create_avatar(AvatarCreate(**NEW), origin="agent")
    assert avatar.slug == "performance-hawk"
    assert avatar.origin == "agent"
    assert avatar.influence == "balanced"
    assert repo.get_avatar("performance-hawk") == avatar


def test_slug_is_unique():
    repo.create_avatar(AvatarCreate(**NEW))
    with pytest.raises(AvatarExistsError):
        repo.create_avatar(AvatarCreate(**NEW))


def test_update_is_partial_and_keeps_identity():
    before = repo.get_avatar("boris")
    after = repo.update_avatar("boris", AvatarUpdate(voice="Only questions.", ignores=[]))
    assert after.voice == "Only questions."
    assert after.ignores == []
    assert after.stance == before.stance
    assert after.slug == before.slug and after.origin == "seed"
    assert after.updated_at >= before.updated_at


def test_update_unknown_returns_none():
    assert repo.update_avatar("nope", AvatarUpdate(name="x")) is None


@pytest.mark.parametrize(
    "override",
    [{"name": ""}, {"cares_about": []}, {"influence": "extreme"}, {"slug": "Bad Slug"}, {"unknown": 1}],
)
def test_validation(override):
    with pytest.raises(ValidationError):
        AvatarCreate(**{**NEW, **override})


def test_db_rejects_bad_influence_even_without_pydantic(isolated_db):
    with connect() as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE avatars SET influence = 'extreme'")


def test_users_see_starters_plus_their_own():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    assert repo.get_avatar("performance-hawk", "alice").owner == "alice"
    assert repo.get_avatar("performance-hawk", "bob") is None
    assert repo.get_avatar("performance-hawk") is None
    assert len(repo.list_avatars("alice")) == 6
    assert len(repo.list_avatars("bob")) == len(repo.list_avatars()) == 5
    assert all(a.owner is None for a in repo.list_avatars())


def test_only_the_owner_can_update_and_starters_are_shared():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    assert repo.update_avatar("performance-hawk", AvatarUpdate(voice="Bob was here."), "bob") is None
    assert repo.get_avatar("performance-hawk", "alice").voice == NEW["voice"]
    assert repo.update_avatar("boris", AvatarUpdate(voice="Bob was here."), "bob").voice == "Bob was here."
    assert repo.get_avatar("boris", "alice").voice == "Bob was here."


def test_the_user_roster_is_fixed_and_seeded():
    assert [u.username for u in repo.list_users()] == ["checker", "alice", "bob"]


def test_users_from_before_the_roster_are_not_listed(isolated_db):
    repo.list_users()  # prepares the DB
    with sqlite3.connect(isolated_db) as conn:
        conn.execute("INSERT INTO users (username, created_at) VALUES ('oron', '2026-01-01T00:00:00+00:00')")
    assert [u.username for u in repo.list_users()] == ["checker", "alice", "bob"]


def test_db_from_before_users_gets_an_owner_column(isolated_db):
    with sqlite3.connect(isolated_db) as conn:
        conn.execute(SCHEMA.split(",\n    owner")[0] + "\n)")
        conn.execute(
            "INSERT INTO avatars VALUES ('old', 'Old', '🎭', 'w', 's', 'v', '[\"c\"]', '[]', 'balanced', '', 'user', 't', 't')"
        )
    avatars = repo.list_avatars("anyone")
    assert [a.slug for a in avatars] == ["old"] and avatars[0].owner is None


def test_db_from_before_archiving_gets_an_archived_at_column(isolated_db):
    with sqlite3.connect(isolated_db) as conn:
        conn.execute(SCHEMA.replace("users(username),", "users(username)").split("\n    archived_at")[0] + "\n)")
        conn.execute(
            "INSERT INTO avatars VALUES ('old', 'Old', '🎭', 'w', 's', 'v', '[\"c\"]', '[]', 'balanced', '', 'user', 't', 't', NULL)"
        )
    avatars = repo.list_avatars("anyone")
    assert [a.slug for a in avatars] == ["old"] and avatars[0].archived_at is None


# --- archiving and deleting ---


def test_archive_hides_from_the_list_but_get_still_finds_it():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    archived = repo.set_archived("performance-hawk", "alice", archived=True)
    assert archived.archived_at is not None
    assert "performance-hawk" not in [a.slug for a in repo.list_avatars("alice")]
    assert [a.slug for a in repo.list_avatars("alice", archived=True)] == ["performance-hawk"]
    assert repo.get_avatar("performance-hawk", "alice").archived_at == archived.archived_at
    assert repo.set_archived("performance-hawk", "alice", archived=True).archived_at == archived.archived_at  # twice: no-op
    restored = repo.set_archived("performance-hawk", "alice", archived=False)
    assert restored.archived_at is None
    assert "performance-hawk" in [a.slug for a in repo.list_avatars("alice")]


def test_only_the_owner_can_archive_and_starters_never():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    assert repo.set_archived("performance-hawk", "bob", archived=True) is None
    assert repo.set_archived("nope", "alice", archived=True) is None
    with pytest.raises(SharedAvatarError):
        repo.set_archived("boris", "alice", archived=True)
    assert repo.list_avatars(archived=True) == []


def test_delete_needs_an_archived_own_avatar():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    with pytest.raises(NotArchivedError):
        repo.delete_avatar("performance-hawk", "alice")
    with pytest.raises(SharedAvatarError):
        repo.delete_avatar("boris", "alice")
    repo.set_archived("performance-hawk", "alice", archived=True)
    assert repo.delete_avatar("performance-hawk", "bob") is False
    assert repo.delete_avatar("performance-hawk", "alice") is True
    assert repo.get_avatar("performance-hawk", "alice") is None
    assert repo.delete_avatar("performance-hawk", "alice") is False


def test_delete_clears_sessions_pointing_at_it():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    save_session("alice", "s1", Session(current_slug="performance-hawk", pinned=True))
    save_session("alice", "s2", Session(current_slug="boris", pinned=True))
    repo.set_archived("performance-hawk", "alice", archived=True)
    repo.delete_avatar("performance-hawk", "alice")
    assert get_session("alice", "s1") == Session()
    assert get_session("alice", "s2").current_slug == "boris"


def test_agent_user(monkeypatch, tmp_path):
    assert agent_user() == "checker"
    monkeypatch.delenv("AVATARS_USER")
    monkeypatch.setattr("avatar_store.settings.REPO_ROOT", tmp_path)  # no .env there
    assert agent_user() == "checker"
    for name in ("Bad Name", "carol"):
        monkeypatch.setenv("AVATARS_USER", name)
        with pytest.raises(ValueError, match="AVATARS_USER .* not one of the users: checker, alice, bob"):
            agent_user()


def test_agent_user_follows_env_file_edits_without_a_restart(monkeypatch, tmp_path):
    monkeypatch.delenv("AVATARS_USER")
    monkeypatch.setattr("avatar_store.settings.REPO_ROOT", tmp_path)
    (tmp_path / ".env").write_text("AVATARS_USER=alice\n")
    assert agent_user() == "alice"
    (tmp_path / ".env").write_text("AVATARS_USER=bob\n")
    assert agent_user() == "bob"


def test_render():
    avatars = repo.list_avatars()
    assert "security-reviewer · 🛡️ Security Reviewer:" in render_index(avatars)
    profile = render_profile(repo.get_avatar("security-reviewer"))
    for part in ("## Stance", "## Voice", "## Cares about", "## Deliberately ignores", "## Influence: full", "## Guardrail"):
        assert part in profile


# --- memories: notes a user's feedback leaves on an avatar ---


def test_memories_are_per_user_even_on_a_starter():
    memory = repo.add_memory("boris", "alice", "  Skip the closing summary. ")
    assert memory.note == "Skip the closing summary." and memory.slug == "boris"
    assert repo.list_memories("boris", "alice") == [memory]
    assert repo.list_memories("boris", "bob") == []
    assert repo.list_memories("boris", None) == []


def test_render_adds_the_notes_with_their_ids():
    boris = repo.get_avatar("boris")
    memory = repo.add_memory("boris", "alice", "Skip the closing summary.")
    profile = render_profile(boris, repo.list_memories("boris", "alice"))
    assert f"- [#{memory.id}] Skip the closing summary." in profile
    assert profile.index("Learned from this user's feedback") < profile.index("## Guardrail")
    assert "Learned from" not in render_profile(boris)


def test_memory_on_another_users_avatar_looks_missing():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    assert repo.add_memory("performance-hawk", "bob", "Be brief.") is None
    assert repo.add_memory("nope", "alice", "Be brief.") is None


@pytest.mark.parametrize("note", ["", "   ", "x" * 201])
def test_memory_note_is_validated(note):
    with pytest.raises(ValidationError):
        repo.add_memory("boris", "alice", note)


def test_memories_are_capped_per_user_and_avatar():
    for i in range(MAX_MEMORIES):
        repo.add_memory("boris", "alice", f"Note {i}")
    with pytest.raises(MemoryFullError):
        repo.add_memory("boris", "alice", "One more")
    assert repo.add_memory("boris", "bob", "Bob's own") is not None
    assert repo.add_memory("explainer", "alice", "Another avatar") is not None


def test_forget_memory_only_the_users_own():
    memory = repo.add_memory("boris", "alice", "Skip the closing summary.")
    assert repo.forget_memory(memory.id, "bob") is None
    assert repo.forget_memory(memory.id, "alice", slug="explainer") is None
    assert repo.forget_memory(memory.id, "alice", slug="boris") == memory
    assert repo.list_memories("boris", "alice") == []
    assert repo.forget_memory(memory.id, "alice") is None


def test_deleting_an_avatar_deletes_its_notes():
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    repo.add_memory("performance-hawk", "alice", "Show the p99 first.")
    repo.set_archived("performance-hawk", "alice", archived=True)
    assert repo.delete_avatar("performance-hawk", "alice")
    repo.create_avatar(AvatarCreate(**NEW), owner="alice")
    assert repo.list_memories("performance-hawk", "alice") == []


def test_db_from_before_memories_gets_the_table(isolated_db):
    repo.list_avatars()
    with sqlite3.connect(isolated_db) as conn:
        conn.execute("DROP TABLE memories")
        conn.execute("PRAGMA user_version = 2")
    assert repo.add_memory("boris", "alice", "Be brief.") is not None
