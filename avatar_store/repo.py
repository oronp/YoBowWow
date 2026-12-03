"""CRUD over the avatars and users tables. Every function opens its own short-lived connection.

Visibility: a user sees the shared starters (owner NULL) and their own avatars, nobody else's.
user=None sees only the starters. This file is the only place that rule lives.
"""

import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone

from avatar_store.cache import DEFAULT_TTL, AvatarCache
from avatar_store.db import connect, db_path
from avatar_store.models import Avatar, AvatarCreate, AvatarUpdate, Origin, User
from avatar_store.settings import setting

_LIST_FIELDS = ("cares_about", "ignores")
_VISIBLE = "(owner IS NULL OR owner = :user)"

_cache = AvatarCache()  # what list_avatars returns; every write in this file empties it (see cache.py)


class AvatarExistsError(ValueError):
    def __init__(self, slug: str):
        super().__init__(f"An avatar with slug '{slug}' already exists.")
        self.slug = slug


def slugify(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:40].strip("-") or "avatar"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _row_to_avatar(row: sqlite3.Row) -> Avatar:
    data = dict(row)
    for field in _LIST_FIELDS:
        data[field] = json.loads(data[field])
    return Avatar(**data)


def _cache_ttl() -> float:
    """AVATARS_CACHE_TTL: seconds a process trusts its cached avatars before checking the DB again (0: always check)."""
    raw = setting("AVATARS_CACHE_TTL", str(DEFAULT_TTL))
    try:
        ttl = float(raw)
    except ValueError:
        ttl = -1.0
    if ttl < 0:
        raise ValueError(f"AVATARS_CACHE_TTL must be a number of seconds, 0 or more (got '{raw}').")
    return ttl


def list_avatars(user: str | None = None) -> list[Avatar]:
    path = str(db_path())
    hit = _cache.get(path, user)
    if hit.avatars is not None and hit.fresh:
        return list(hit.avatars)
    ttl = _cache_ttl()
    with connect() as conn:
        epoch, version = conn.execute("SELECT epoch, version FROM avatars_version").fetchone()
        token = (epoch, version)
        if hit.avatars is not None and (current := _cache.revalidate(path, user, token, ttl)) is not None:
            return list(current)  # nothing changed since it was cached: one row read, not the whole query
        rows = conn.execute(f"SELECT * FROM avatars WHERE {_VISIBLE} ORDER BY created_at, rowid", {"user": user}).fetchall()
    avatars = tuple(_row_to_avatar(r) for r in rows)
    _cache.put(path, user, avatars, token, hit.generation, ttl)
    return list(avatars)


def get_avatar(slug: str, user: str | None = None) -> Avatar | None:
    return next((a for a in list_avatars(user) if a.slug == slug), None)


def _visible_row(conn: sqlite3.Connection, slug: str, user: str | None) -> sqlite3.Row | None:
    return conn.execute(f"SELECT * FROM avatars WHERE slug = :slug AND {_VISIBLE}", {"slug": slug, "user": user}).fetchone()


def insert_avatar(conn: sqlite3.Connection, data: AvatarCreate, origin: Origin, owner: str | None = None) -> Avatar:
    """Insert on an open connection (used by create_avatar and the seeder)."""
    values = data.model_dump()
    values["slug"] = data.slug or slugify(data.name)
    for field in _LIST_FIELDS:
        values[field] = json.dumps(values[field], ensure_ascii=False)
    values["origin"] = origin
    values["owner"] = owner
    values["created_at"] = values["updated_at"] = _now()
    columns = ", ".join(values)
    placeholders = ", ".join(f":{k}" for k in values)
    try:
        conn.execute(f"INSERT INTO avatars ({columns}) VALUES ({placeholders})", values)
    except sqlite3.IntegrityError as exc:
        raise AvatarExistsError(values["slug"]) from exc
    row = conn.execute("SELECT * FROM avatars WHERE slug = ?", (values["slug"],)).fetchone()
    return _row_to_avatar(row)


def create_avatar(data: AvatarCreate, origin: Origin = "user", owner: str | None = None) -> Avatar:
    """Save a new avatar. With an owner, only that user sees it; without one, it is shared like a starter."""
    with connect() as conn:
        if owner is not None:
            _insert_user(conn, owner)
        avatar = insert_avatar(conn, data, origin, owner)
    _cache.invalidate(str(db_path()))
    return avatar


def update_avatar(slug: str, patch: AvatarUpdate, user: str | None = None) -> Avatar | None:
    """None when the slug doesn't exist or belongs to another user (so it looks the same as missing)."""
    changes = patch.model_dump(exclude_unset=True, exclude_none=True)
    with connect() as conn:
        if _visible_row(conn, slug, user) is None:
            return None
        if changes:
            for field in _LIST_FIELDS:
                if field in changes:
                    changes[field] = json.dumps(changes[field], ensure_ascii=False)
            changes["updated_at"] = _now()
            assignments = ", ".join(f"{k} = :{k}" for k in changes)
            conn.execute(f"UPDATE avatars SET {assignments} WHERE slug = :slug", {**changes, "slug": slug})
        row = conn.execute("SELECT * FROM avatars WHERE slug = ?", (slug,)).fetchone()
    _cache.invalidate(str(db_path()))
    return _row_to_avatar(row)


def list_users() -> list[User]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at, rowid").fetchall()
    return [User(**dict(r)) for r in rows]


def ensure_user(username: str) -> User:
    """Sign up or sign in: there is no password, so both are the same call."""
    with connect() as conn:
        return _insert_user(conn, username)


def _insert_user(conn: sqlite3.Connection, username: str) -> User:
    conn.execute("INSERT OR IGNORE INTO users (username, created_at) VALUES (?, ?)", (username, _now()))
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    return User(**dict(row))
