"""CRUD over the avatars table. Every function opens its own short-lived connection."""

import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone

from avatar_store.db import connect
from avatar_store.models import Avatar, AvatarCreate, AvatarUpdate, Origin

_LIST_FIELDS = ("cares_about", "ignores")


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


def list_avatars() -> list[Avatar]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM avatars ORDER BY created_at, rowid").fetchall()
    return [_row_to_avatar(r) for r in rows]


def get_avatar(slug: str) -> Avatar | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM avatars WHERE slug = ?", (slug,)).fetchone()
    return _row_to_avatar(row) if row else None


def insert_avatar(conn: sqlite3.Connection, data: AvatarCreate, origin: Origin) -> Avatar:
    """Insert on an open connection (used by create_avatar and the seeder)."""
    values = data.model_dump()
    values["slug"] = data.slug or slugify(data.name)
    for field in _LIST_FIELDS:
        values[field] = json.dumps(values[field], ensure_ascii=False)
    values["origin"] = origin
    values["created_at"] = values["updated_at"] = _now()
    columns = ", ".join(values)
    placeholders = ", ".join(f":{k}" for k in values)
    try:
        conn.execute(f"INSERT INTO avatars ({columns}) VALUES ({placeholders})", values)
    except sqlite3.IntegrityError as exc:
        raise AvatarExistsError(values["slug"]) from exc
    row = conn.execute("SELECT * FROM avatars WHERE slug = ?", (values["slug"],)).fetchone()
    return _row_to_avatar(row)


def create_avatar(data: AvatarCreate, origin: Origin = "user") -> Avatar:
    with connect() as conn:
        return insert_avatar(conn, data, origin)


def update_avatar(slug: str, patch: AvatarUpdate) -> Avatar | None:
    changes = patch.model_dump(exclude_unset=True, exclude_none=True)
    with connect() as conn:
        if changes:
            for field in _LIST_FIELDS:
                if field in changes:
                    changes[field] = json.dumps(changes[field], ensure_ascii=False)
            changes["updated_at"] = _now()
            assignments = ", ".join(f"{k} = :{k}" for k in changes)
            conn.execute(f"UPDATE avatars SET {assignments} WHERE slug = :slug", {**changes, "slug": slug})
        row = conn.execute("SELECT * FROM avatars WHERE slug = ?", (slug,)).fetchone()
    return _row_to_avatar(row) if row else None
