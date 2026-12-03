"""SQLite connection and schema. One file: avatars, the (pretend) users who own them, their notes on avatars, and agent sessions."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = REPO_ROOT / "data" / "avatars.db"

USERS_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username   TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
)
"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS avatars (
    slug            TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    emoji           TEXT NOT NULL,
    when_to_use     TEXT NOT NULL,
    stance          TEXT NOT NULL,
    voice           TEXT NOT NULL,
    cares_about     TEXT NOT NULL,  -- JSON array of strings
    ignores         TEXT NOT NULL,  -- JSON array of strings
    influence       TEXT NOT NULL CHECK (influence IN ('light', 'balanced', 'full')),
    example_opening TEXT NOT NULL DEFAULT '',
    origin          TEXT NOT NULL CHECK (origin IN ('seed', 'user', 'agent')),
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    owner           TEXT REFERENCES users(username),  -- NULL: a starter, shared by every user
    archived_at     TEXT  -- NULL: active; set: archived (hidden from routing, still in the UI)
)
"""

SESSIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    username        TEXT NOT NULL,
    session_id      TEXT NOT NULL,  -- Claude Code session_id / Cursor conversation_id
    current_slug    TEXT,           -- the avatar this conversation answers as; NULL: none yet
    pinned          INTEGER NOT NULL DEFAULT 0,
    recent_messages TEXT NOT NULL DEFAULT '[]',  -- JSON array: the last user messages, oldest first
    updated_at      TEXT NOT NULL,
    PRIMARY KEY (username, session_id)
)
"""

# What one user's feedback taught one avatar (see repo.add_memory). Per user: notes on a shared starter
# change it only for the user who left them. Not cached: notes don't touch the avatars table.
MEMORIES_SCHEMA = (
    """
CREATE TABLE IF NOT EXISTS memories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL,
    slug       TEXT NOT NULL,
    note       TEXT NOT NULL,
    created_at TEXT NOT NULL
)
""",
    "CREATE INDEX IF NOT EXISTS memories_user_slug ON memories (username, slug)",
)

# What readers use to notice that avatars changed, in any process (see avatar_store/cache.py). The epoch is
# random per DB file, so a file replaced under a running server (make reset-db) never matches the old one.
VERSION_SCHEMA = """
CREATE TABLE IF NOT EXISTS avatars_version (
    id      INTEGER PRIMARY KEY CHECK (id = 1),
    epoch   TEXT NOT NULL,
    version INTEGER NOT NULL
)
"""

VERSION_SEED = "INSERT OR IGNORE INTO avatars_version (id, epoch, version) VALUES (1, lower(hex(randomblob(8))), 0)"

VERSION_TRIGGERS = tuple(
    f"""
CREATE TRIGGER IF NOT EXISTS avatars_version_{event.lower()} AFTER {event} ON avatars
BEGIN UPDATE avatars_version SET version = version + 1; END
"""
    for event in ("INSERT", "UPDATE", "DELETE")
)

# Stamped in the file (PRAGMA user_version) once everything above exists, so connect() only reads it.
# Raise it when the schema changes: every DB then gets prepared again, once.
SCHEMA_VERSION = 4  # 2: archived_at, 3: memories, 4: the closed user roster


def db_path() -> Path:
    """The DB file every consumer uses. AVATARS_DB overrides it (tests, custom setups)."""
    return Path(os.environ.get("AVATARS_DB", DEFAULT_DB_PATH))


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open the DB, creating and seeding it on first use. Commits on success, always closes."""
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=5)
    try:
        conn.row_factory = sqlite3.Row
        if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            _prepare(conn)
        yield conn
        conn.commit()
    finally:
        conn.close()


def _prepare(conn: sqlite3.Connection) -> None:
    """Create and migrate everything, seed an empty DB, then stamp the file as done. Safe to repeat."""
    conn.execute("PRAGMA journal_mode=WAL")  # UI writes while MCP/hook read; stays set in the file
    conn.execute(USERS_SCHEMA)
    conn.execute(SCHEMA)
    conn.execute(SESSIONS_SCHEMA)
    for statement in MEMORIES_SCHEMA:
        conn.execute(statement)
    _add_owner_column(conn)
    _add_archived_column(conn)
    conn.execute(VERSION_SCHEMA)
    conn.execute(VERSION_SEED)
    for trigger in VERSION_TRIGGERS:
        conn.execute(trigger)
    _seed_users(conn)
    _seed_if_empty(conn)
    conn.commit()  # the stamp only after the seed is saved: a crash in between prepares again
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def _add_owner_column(conn: sqlite3.Connection) -> None:
    """A DB made before users existed has no owner column. Its avatars stay shared."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(avatars)")}
    if "owner" not in columns:
        conn.execute("ALTER TABLE avatars ADD COLUMN owner TEXT REFERENCES users(username)")


def _add_archived_column(conn: sqlite3.Connection) -> None:
    """A DB made before archiving existed has no archived_at column. Its avatars stay active."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(avatars)")}
    if "archived_at" not in columns:
        conn.execute("ALTER TABLE avatars ADD COLUMN archived_at TEXT")


def _seed_users(conn: sqlite3.Connection) -> None:
    """The roster is fixed (models.USERNAMES): every user exists from the start, and nobody signs up."""
    from datetime import datetime, timezone

    from avatar_store.models import USERNAMES

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.executemany(
        "INSERT OR IGNORE INTO users (username, created_at) VALUES (?, ?)", [(name, now) for name in USERNAMES]
    )


def _seed_if_empty(conn: sqlite3.Connection) -> None:
    (count,) = conn.execute("SELECT COUNT(*) FROM avatars").fetchone()
    if count == 0:
        from avatar_store.seed import insert_seed_avatars

        insert_seed_avatars(conn)
