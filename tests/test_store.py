import sqlite3

import pytest
from pydantic import ValidationError

from avatar_store import AvatarCreate, AvatarExistsError, AvatarUpdate, repo
from avatar_store.db import SCHEMA, connect
from avatar_store.identity import agent_user
from avatar_store.render import render_index, render_profile
from avatar_store.seed import load_seed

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


def test_creating_an_owned_avatar_signs_the_owner_up():
    assert repo.list_users() == []
    repo.create_avatar(AvatarCreate(**NEW), origin="agent", owner="bob")
    assert [u.username for u in repo.list_users()] == ["bob"]


def test_ensure_user_is_idempotent():
    first = repo.ensure_user("alice")
    assert repo.ensure_user("alice") == first
    repo.ensure_user("bob")
    assert [u.username for u in repo.list_users()] == ["alice", "bob"]


def test_db_from_before_users_gets_an_owner_column(isolated_db):
    with sqlite3.connect(isolated_db) as conn:
        conn.execute(SCHEMA.replace(",\n    owner           TEXT REFERENCES users(username)  -- NULL: a starter, shared by every user", ""))
        conn.execute(
            "INSERT INTO avatars VALUES ('old', 'Old', '🎭', 'w', 's', 'v', '[\"c\"]', '[]', 'balanced', '', 'user', 't', 't')"
        )
    avatars = repo.list_avatars("anyone")
    assert [a.slug for a in avatars] == ["old"] and avatars[0].owner is None


def test_agent_user(monkeypatch, tmp_path):
    assert agent_user() == "tester"
    monkeypatch.delenv("AVATARS_USER")
    monkeypatch.setattr("avatar_store.settings.REPO_ROOT", tmp_path)  # no .env there
    assert agent_user() == "demo"
    monkeypatch.setenv("AVATARS_USER", "Bad Name")
    with pytest.raises(ValueError, match="AVATARS_USER"):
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
