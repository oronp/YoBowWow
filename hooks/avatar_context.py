#!/usr/bin/env python3
"""Prompt hook: asks the avatar server which avatar answers this message, and puts its answer in context.

The hook sends the user's message exactly as submitted (`prompt` on stdin) and the conversation id to
POST /api/resolve. The server keeps the conversation's recent messages and current avatar, picks the
avatar and returns the text to add:
Claude Code (UserPromptSubmit): plain text on stdout is added to the context.
Cursor (beforeSubmitPrompt): stdout must be JSON; the text goes in "additional_context".

The hook never blocks a prompt. When the server can't answer (not running, or its Kev router is down),
it says why on stderr and exits 1, a non-blocking error in Claude Code: the prompt goes on with no avatar.
Cursor still gets {"continue": true} and exit 0, since what it does with a failing hook isn't documented.
"""

import argparse
import json
import os
import sys

DEFAULT_SERVER_URL = "http://127.0.0.1:8000"
TIMEOUT = 12.0  # seconds; the agent configs give the hook 15


class HookError(RuntimeError):
    """The server gave no avatar for this message."""


def detect_format(payload: dict) -> str:
    if payload.get("hook_event_name") == "beforeSubmitPrompt" or "conversation_id" in payload:
        return "cursor"
    if os.environ.get("CURSOR_VERSION"):
        return "cursor"
    return "claude"


def server_url() -> str:
    from avatar_store.settings import setting

    return setting("AVATARS_SERVER_URL", DEFAULT_SERVER_URL).strip().rstrip("/") or DEFAULT_SERVER_URL


def fetch_context(payload: dict, post=None) -> str:
    """Ask the server for this message's avatar; return the text to add. Raises HookError."""
    import httpx

    from avatar_store.identity import agent_user

    message = payload.get("prompt")
    if not isinstance(message, str) or not message.strip():
        raise HookError("the hook input has no prompt")
    try:
        user = agent_user()
    except ValueError as exc:
        raise HookError(str(exc)) from exc
    url = server_url() + "/api/resolve"
    body = {"message": message, "session_id": payload.get("session_id") or payload.get("conversation_id")}
    try:
        response = (post or httpx.post)(url, json=body, headers={"X-Avatar-User": user}, timeout=TIMEOUT)
    except httpx.HTTPError as exc:
        raise HookError(f"the avatar server at {url} did not answer ({type(exc).__name__}). Start it with `make run`.") from exc
    if response.status_code != 200:
        hint = " Is Kev running (`make decider`)?" if response.status_code == 503 else ""
        raise HookError(f"the avatar server answered {response.status_code}: {_detail(response)}{hint}")
    try:
        return response.json()["context"]
    except (ValueError, KeyError, TypeError) as exc:
        raise HookError(f"unexpected answer from the avatar server ({type(exc).__name__}: {exc})") from exc


def _detail(response) -> str:
    try:
        return str(response.json()["detail"])
    except (ValueError, KeyError, TypeError):
        return response.text[:200]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=["auto", "claude", "cursor"], default="auto")
    args = parser.parse_args()

    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        payload = json.loads(raw) if raw.strip() else {}
    except (OSError, ValueError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    fmt = detect_format(payload) if args.format == "auto" else args.format

    try:
        context, error = fetch_context(payload), None
    except Exception as exc:  # never block the user's prompt
        context, error = "", str(exc)
    if error:
        print(f"avatar hook: no avatar for this message: {error}", file=sys.stderr)

    if fmt == "cursor":
        out = {"continue": True}
        if context:
            out["additional_context"] = context
        print(json.dumps(out, ensure_ascii=False))
        return 0
    if context:
        print(context)
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())
