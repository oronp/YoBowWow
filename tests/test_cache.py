"""The avatar cache and the per-message DB savings: what is cached, and when it must not be."""

import sqlite3

import pytest

from avatar_store import AvatarCreate, AvatarUpdate, db, repo
from avatar_store.cache import AvatarCache
from selector import _kev
from selector.decider import KIND_QUESTION, QUESTION
from selector.session import resolve_turn

NEW = dict(name="Release Poet", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"])


@pytest.fixture(autouse=True)
def long_ttl(monkeypatch):
    """A cached list is trusted for a minute unless a test says otherwise."""
    monkeypatch.setenv("AVATARS_CACHE_TTL", "60")
    monkeypatch.setattr(repo, "_cache", AvatarCache())


@pytest.fixture
def opens(monkeypatch):
    """Every DB connection repo.py opens, counted."""
    count = []
    real = repo.connect

    def counting():
        count.append(1)
        return real()

    monkeypatch.setattr(repo, "connect", counting)
    return count


def _other_process_inserts(path, slug="outside"):
    """A write that does not go through repo.py, like the MCP server's."""
    with sqlite3.connect(path) as conn:
        conn.execute(
            "INSERT INTO avatars (slug, name, emoji, when_to_use, stance, voice, cares_about, ignores, influence, "
            "origin, created_at, updated_at) VALUES (?, 'Outside', 'x', 'w', 's', 'v', '[\"c\"]', '[]', 'light', "
            "'agent', 't', 't')",
            (slug,),
        )


def test_second_list_does_not_touch_the_db(opens):
    first = repo.list_avatars("alice")
    assert len(opens) == 1
    assert repo.list_avatars("alice") == first and repo.get_avatar("boris", "alice") is not None
    assert len(opens) == 1


def test_callers_get_their_own_list(opens):
    repo.list_avatars("alice").clear()
    assert len(repo.list_avatars("alice")) == 5


def test_a_write_in_this_process_shows_at_once():
    assert "release-poet" not in [a.slug for a in repo.list_avatars("alice")]
    repo.create_avatar(AvatarCreate(**NEW), origin="user", owner="alice")
    assert "release-poet" in [a.slug for a in repo.list_avatars("alice")]
    repo.update_avatar("release-poet", AvatarUpdate(name="Poet"), "alice")
    assert repo.get_avatar("release-poet", "alice").name == "Poet"


def test_users_are_cached_apart():
    repo.create_avatar(AvatarCreate(**NEW), origin="user", owner="alice")
    assert "release-poet" in [a.slug for a in repo.list_avatars("alice")]
    assert "release-poet" not in [a.slug for a in repo.list_avatars("bob")]
    assert "release-poet" not in [a.slug for a in repo.list_avatars(None)]
    assert repo.get_avatar("release-poet", "bob") is None


def test_another_process_is_seen_after_the_ttl(monkeypatch, isolated_db):
    now = [100.0]
    monkeypatch.setattr(repo, "_cache", AvatarCache(clock=lambda: now[0]))
    monkeypatch.setenv("AVATARS_CACHE_TTL", "5")
    assert len(repo.list_avatars("alice")) == 5
    _other_process_inserts(isolated_db)
    now[0] += 4
    assert len(repo.list_avatars("alice")) == 5  # still trusted
    now[0] += 2
    assert "outside" in [a.slug for a in repo.list_avatars("alice")]


def test_ttl_zero_checks_every_time_but_reuses_an_unchanged_list(monkeypatch, isolated_db, opens):
    monkeypatch.setenv("AVATARS_CACHE_TTL", "0")
    first = repo.list_avatars("alice")
    assert repo.list_avatars("alice")[0] is first[0]  # same object: the rows were not read again
    assert len(opens) == 2  # but the DB was asked each time
    _other_process_inserts(isolated_db)
    assert "outside" in [a.slug for a in repo.list_avatars("alice")]


def test_a_replaced_db_file_is_not_served_from_the_old_cache(monkeypatch, isolated_db):
    monkeypatch.setenv("AVATARS_CACHE_TTL", "0")
    repo.create_avatar(AvatarCreate(**NEW), origin="user", owner="alice")
    assert "release-poet" in [a.slug for a in repo.list_avatars("alice")]
    for suffix in ("", "-wal", "-shm"):  # make reset-db
        isolated_db.with_name(isolated_db.name + suffix).unlink(missing_ok=True)
    assert [a.slug for a in repo.list_avatars("alice")] == ["security-reviewer", "bug-fixer", "explainer", "researcher", "boris"]


def test_least_recently_used_user_is_dropped():
    cache = AvatarCache(max_users=2)
    for user in ("a", "b"):
        cache.put("db", user, (), ("e", 0), 0, 60)
    cache.get("db", "a")  # a is now newer than b
    cache.put("db", "c", (), ("e", 0), 0, 60)
    assert [cache.get("db", u).avatars is not None for u in ("a", "b", "c")] == [True, False, True]


def test_a_read_that_raced_a_local_write_is_not_kept():
    cache = AvatarCache()
    generation = cache.get("db", "a").generation
    cache.invalidate("db")  # a write lands while the reader is still reading
    cache.put("db", "a", (), ("e", 0), generation, 60)
    assert cache.get("db", "a").avatars is None


def test_every_avatar_write_changes_the_version(isolated_db):
    repo.list_avatars()

    def version():
        with sqlite3.connect(isolated_db) as conn:
            return conn.execute("SELECT epoch, version FROM avatars_version").fetchone()

    before = version()
    _other_process_inserts(isolated_db)
    inserted = version()
    with sqlite3.connect(isolated_db) as conn:
        conn.execute("UPDATE avatars SET name = 'Other' WHERE slug = 'outside'")
    updated = version()
    with sqlite3.connect(isolated_db) as conn:
        conn.execute("DELETE FROM avatars WHERE slug = 'outside'")
    deleted = version()
    assert before[0] == deleted[0] and [before[1], inserted[1], updated[1], deleted[1]] == sorted({before[1], inserted[1], updated[1], deleted[1]})
    assert len({before, inserted, updated, deleted}) == 4


def test_bad_ttl_is_refused(monkeypatch):
    monkeypatch.setenv("AVATARS_CACHE_TTL", "soon")
    with pytest.raises(ValueError, match="AVATARS_CACHE_TTL"):
        repo.list_avatars()
    monkeypatch.setenv("AVATARS_CACHE_TTL", "-1")
    with pytest.raises(ValueError, match="AVATARS_CACHE_TTL"):
        repo.list_avatars()


def test_db_is_prepared_once_per_file(monkeypatch, isolated_db):
    prepared = []
    real = db._prepare
    monkeypatch.setattr(db, "_prepare", lambda conn: (prepared.append(1), real(conn)))
    for _ in range(3):
        repo.list_users()
        repo.ensure_user("alice")
    assert len(prepared) == 1
    with sqlite3.connect(isolated_db) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION


class _StayDecider:
    def choose(self, state, criteria, instructions=QUESTION):
        if instructions == KIND_QUESTION:
            return {"continue": 0.0, "small_talk": 0.0, "new_request": 1.0}
        return {option: (1.0 if option == "boris" else 0.0) for option in criteria}


def test_a_turn_loads_the_avatars_once(monkeypatch):
    loads = []
    real = repo.list_avatars
    monkeypatch.setattr(repo, "list_avatars", lambda user=None: (loads.append(user), real(user))[1])
    result = resolve_turn("hello there", "s1", "alice", decider=_StayDecider())
    assert result.slug == "boris" and loads == ["alice"]


def test_one_kev_client_per_server():
    assert _kev("http://kev.local", 5.0) is _kev("http://kev.local", 5.0)
    assert _kev("http://kev.local", 5.0) is not _kev("http://kev.local", 9.0)
