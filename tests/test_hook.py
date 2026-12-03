import json
import os
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "avatar_context.py"


def run_hook(*args, stdin="", env=None):
    full_env = {k: v for k, v in os.environ.items() if k != "CURSOR_VERSION"}  # don't inherit auto-detection
    full_env.update(env or {})
    return subprocess.run(
        [sys.executable, str(HOOK), *args], input=stdin, capture_output=True, text=True, env=full_env, timeout=20
    )


def test_claude_format_is_plain_text():
    res = run_hook("--format", "claude", stdin=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "hi"}))
    assert res.returncode == 0
    assert res.stdout.startswith("<avatar-index")
    assert "security-reviewer · 🛡️ Security Reviewer:" in res.stdout


def test_cursor_format_is_json_with_additional_context():
    res = run_hook("--format", "cursor")
    out = json.loads(res.stdout)
    assert out["continue"] is True
    assert "boris" in out["additional_context"]


def test_auto_detects_cursor_payload():
    payload = {"hook_event_name": "beforeSubmitPrompt", "conversation_id": "c1", "prompt": "hi"}
    out = json.loads(run_hook(stdin=json.dumps(payload)).stdout)
    assert "additional_context" in out


def test_auto_defaults_to_claude():
    res = run_hook(stdin=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "hi"}))
    assert res.stdout.startswith("<avatar-index")


def test_index_is_the_configured_users_library():
    from avatar_store import AvatarCreate, repo

    repo.create_avatar(
        AvatarCreate(name="Alice Bard", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]),
        owner="alice",
    )
    alice = run_hook("--format", "claude", env={"AVATARS_USER": "alice"}).stdout
    bob = run_hook("--format", "claude", env={"AVATARS_USER": "bob"}).stdout
    assert "Avatars for alice" in alice and "alice-bard · " in alice
    assert "Avatars for bob" in bob and "alice-bard" not in bob


def test_broken_db_never_blocks(tmp_path):
    bad = tmp_path / "a-directory.db"
    bad.mkdir()
    env = {"AVATARS_DB": str(bad)}
    claude = run_hook("--format", "claude", env=env)
    assert claude.returncode == 0 and claude.stdout == ""
    cursor = run_hook("--format", "cursor", env=env)
    assert cursor.returncode == 0 and json.loads(cursor.stdout) == {"continue": True}
