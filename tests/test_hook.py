import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "hooks"))
import avatar_context  # noqa: E402

HOOK = REPO / "hooks" / "avatar_context.py"
NOBODY = "http://127.0.0.1:9"  # nothing listens on the discard port


def run_hook(*args, stdin="", env=None):
    full_env = {k: v for k, v in os.environ.items() if k != "CURSOR_VERSION"}  # don't inherit auto-detection
    full_env.update({"AVATARS_SERVER_URL": NOBODY, **(env or {})})
    return subprocess.run(
        [sys.executable, str(HOOK), *args], input=stdin, capture_output=True, text=True, env=full_env, timeout=20
    )


@pytest.fixture
def server():
    """Every request the hook makes, sent to the in-process API instead of the network."""
    client = TestClient(app)
    requests = []

    def post(url, **kwargs):
        requests.append((url, kwargs))
        return client.post("/api/resolve", **{k: v for k, v in kwargs.items() if k != "timeout"})

    post.requests = requests
    return post


def test_sends_the_prompt_verbatim_with_the_session_and_user(server):
    payload = {"hook_event_name": "UserPromptSubmit", "session_id": "abc", "prompt": "Use Boris:  add X\n"}
    context = avatar_context.fetch_context(payload, post=server)
    assert context.startswith('<avatar slug="boris"')
    ((url, kwargs),) = server.requests
    assert url.endswith("/api/resolve")
    assert kwargs["json"] == {"message": "Use Boris:  add X\n", "session_id": "abc"}
    assert kwargs["headers"] == {"X-Avatar-User": "checker"}


def test_cursor_conversation_id_is_the_session(server):
    payload = {"hook_event_name": "beforeSubmitPrompt", "conversation_id": "c1", "prompt": "use boris"}
    avatar_context.fetch_context(payload, post=server)
    assert server.requests[0][1]["json"]["session_id"] == "c1"


def test_router_down_is_an_error_naming_the_cause(server):
    with pytest.raises(avatar_context.HookError, match="503.*make decider"):
        avatar_context.fetch_context({"prompt": "add a button", "session_id": "s"}, post=server)


def test_no_prompt_is_an_error():
    with pytest.raises(avatar_context.HookError, match="no prompt"):
        avatar_context.fetch_context({"hook_event_name": "UserPromptSubmit"})


def test_claude_server_down_fails_visibly_but_never_blocks():
    res = run_hook("--format", "claude", stdin=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "hi"}))
    assert res.returncode == 1  # non-blocking error: Claude Code shows it, the prompt goes on
    assert res.stdout == ""
    assert "avatar server" in res.stderr and "make run" in res.stderr


def test_cursor_server_down_still_continues():
    payload = {"hook_event_name": "beforeSubmitPrompt", "conversation_id": "c1", "prompt": "hi"}
    res = run_hook(stdin=json.dumps(payload))
    assert res.returncode == 0
    assert json.loads(res.stdout) == {"continue": True}
    assert "make run" in res.stderr


def test_auto_detects_the_format():
    assert avatar_context.detect_format({"hook_event_name": "beforeSubmitPrompt"}) == "cursor"
    assert avatar_context.detect_format({"conversation_id": "c1"}) == "cursor"
    assert avatar_context.detect_format({"hook_event_name": "UserPromptSubmit"}) == "claude"


def test_invalid_agent_user_never_blocks():
    res = run_hook("--format", "claude", stdin=json.dumps({"prompt": "hi"}), env={"AVATARS_USER": "Not Valid"})
    assert res.returncode == 1 and "AVATARS_USER" in res.stderr
