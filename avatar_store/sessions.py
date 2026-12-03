"""Per-conversation routing state, kept by the server for the prompt hook.

A session is one agent conversation (Claude Code session_id, Cursor conversation_id) of one user:
the avatar it answers as, whether the user pinned it, and its last user messages.
"""

import json
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from avatar_store.db import connect


class Session(BaseModel):
    current_slug: str | None = None
    pinned: bool = False
    recent_messages: list[str] = Field(default_factory=list)  # oldest first


def get_session(user: str, session_id: str) -> Session:
    """The saved state, or an empty session the first time."""
    with connect() as conn:
        row = conn.execute(
            "SELECT current_slug, pinned, recent_messages FROM sessions WHERE username = ? AND session_id = ?",
            (user, session_id),
        ).fetchone()
    if row is None:
        return Session()
    return Session(
        current_slug=row["current_slug"], pinned=bool(row["pinned"]), recent_messages=json.loads(row["recent_messages"])
    )


def save_session(user: str, session_id: str, session: Session) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO sessions (username, session_id, current_slug, pinned, recent_messages, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (username, session_id) DO UPDATE SET current_slug = excluded.current_slug, "
            "pinned = excluded.pinned, recent_messages = excluded.recent_messages, updated_at = excluded.updated_at",
            (
                user,
                session_id,
                session.current_slug,
                int(session.pinned),
                json.dumps(session.recent_messages, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
