#!/usr/bin/env python3
"""Prompt hook: puts the avatar index in the agent's context ahead of every user message.

Claude Code (UserPromptSubmit): plain text on stdout is added to the context.
Cursor (beforeSubmitPrompt): stdout must be JSON; the index goes in "additional_context".

The hook must never block a prompt: on any error it exits 0 with nothing to add.
"""

import argparse
import json
import os
import sys

REMINDER = (
    "Apply the avatar rules: before answering, call resolve_avatar(message, current_slug, pinned) and follow "
    "its status (use / none_fits / fallback); an avatar the user named stays pinned; announce the avatar only "
    "on first use or on a switch; if none fits, use the create-avatar skill (offer once, with a draft)."
)


def detect_format(payload: dict) -> str:
    if payload.get("hook_event_name") == "beforeSubmitPrompt" or "conversation_id" in payload:
        return "cursor"
    if os.environ.get("CURSOR_VERSION"):
        return "cursor"
    return "claude"


def build_context() -> str:
    from avatar_store import list_avatars
    from avatar_store.identity import agent_user
    from avatar_store.render import render_index

    user = agent_user()
    return (
        '<avatar-index source="avatars library, refreshed every message">\n'
        f"Avatars for {user} (slug · name: when to use):\n"
        f"{render_index(list_avatars(user))}\n\n"
        f"{REMINDER}\n"
        "</avatar-index>"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=["auto", "claude", "cursor"], default="auto")
    args = parser.parse_args()

    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        payload = json.loads(raw) if raw.strip() else {}
    except (OSError, ValueError):
        payload = {}
    fmt = detect_format(payload) if args.format == "auto" else args.format

    try:
        context = build_context()
    except Exception as exc:  # never block the user's prompt
        print(f"avatar hook: skipped ({exc})", file=sys.stderr)
        context = ""

    if fmt == "cursor":
        out = {"continue": True}
        if context:
            out["additional_context"] = context
        print(json.dumps(out, ensure_ascii=False))
    elif context:
        print(context)
    return 0


if __name__ == "__main__":
    sys.exit(main())
