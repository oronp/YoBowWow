"""Seed avatars, inserted when the DB is empty (first run)."""

import json
import sqlite3
from pathlib import Path

from avatar_store.models import AvatarCreate

SEED_FILE = Path(__file__).with_name("seed_avatars.json")


def load_seed() -> list[AvatarCreate]:
    return [AvatarCreate(**item) for item in json.loads(SEED_FILE.read_text(encoding="utf-8"))]


def insert_seed_avatars(conn: sqlite3.Connection) -> None:
    from avatar_store.repo import insert_avatar

    for avatar in load_seed():
        exists = conn.execute("SELECT 1 FROM avatars WHERE slug = ?", (avatar.slug,)).fetchone()
        if not exists:
            insert_avatar(conn, avatar, origin="seed")
