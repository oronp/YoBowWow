import sqlite3

import pytest
from pydantic import ValidationError

from avatar_store import AvatarCreate, AvatarExistsError, AvatarUpdate, repo
from avatar_store.db import connect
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
    assert len(slugs) == 4
    assert all(a.origin == "seed" for a in repo.list_avatars())


def test_seeding_is_idempotent():
    for _ in range(3):
        with connect():
            pass
    assert len(repo.list_avatars()) == 4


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
    before = repo.get_avatar("rubber-duck")
    after = repo.update_avatar("rubber-duck", AvatarUpdate(voice="Only questions.", ignores=[]))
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


def test_render():
    avatars = repo.list_avatars()
    assert "security-reviewer · 🛡️ Security Reviewer:" in render_index(avatars)
    profile = render_profile(repo.get_avatar("security-reviewer"))
    for part in ("## Stance", "## Voice", "## Cares about", "## Deliberately ignores", "## Influence: full", "## Guardrail"):
        assert part in profile
