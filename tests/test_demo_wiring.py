"""Guards the agent wiring in demo/: rules stay in sync, configs parse, commands resolve."""

import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEMO = REPO / "demo"


def test_cursor_rule_matches_shared_rules():
    mdc = (DEMO / ".cursor" / "rules" / "avatars.mdc").read_text(encoding="utf-8")
    _, frontmatter, body = mdc.split("---\n", 2)
    assert "alwaysApply: true" in frontmatter
    assert body == (DEMO / "AVATAR_RULES.md").read_text(encoding="utf-8")


def test_rules_follow_the_hooks_avatar_block_and_the_skill():
    rules = (DEMO / "AVATAR_RULES.md").read_text(encoding="utf-8")
    assert "<avatar>" in rules and "<avatar-none>" in rules and "<no-avatar>" in rules
    assert "resolve_avatar" not in rules  # the hook routes every message; there is no such tool
    assert "create-avatar" in rules


def test_create_avatar_skill_is_discoverable():
    # Claude Code loads demo/.claude/skills; Cursor also reads .claude/skills.
    skill = (DEMO / ".claude" / "skills" / "create-avatar" / "SKILL.md").read_text(encoding="utf-8")
    _, frontmatter, body = skill.split("---\n", 2)
    assert "name: create-avatar" in frontmatter
    assert "description:" in frontmatter
    assert "create_avatar" in body


def test_claude_md_imports_shared_rules():
    assert "@AVATAR_RULES.md" in (DEMO / "CLAUDE.md").read_text(encoding="utf-8")


def test_cursor_mcp_command_resolves():
    config = json.loads((DEMO / ".cursor" / "mcp.json").read_text())
    command = config["mcpServers"]["avatars"]["command"].replace("${workspaceFolder}", str(DEMO))
    assert os.access(Path(command).resolve(), os.X_OK)


def test_claude_mcp_command_resolves():
    config = json.loads((DEMO / ".mcp.json").read_text())
    assert os.access((DEMO / config["mcpServers"]["avatars"]["command"]).resolve(), os.X_OK)


def test_cursor_hook_is_registered_for_prompt_submit():
    config = json.loads((DEMO / ".cursor" / "hooks.json").read_text())
    assert config["version"] == 1
    (entry,) = config["hooks"]["beforeSubmitPrompt"]
    script, *args = entry["command"].split()
    assert os.access((DEMO / script).resolve(), os.X_OK)
    assert args == ["--format", "cursor"]


def test_claude_hook_is_registered_for_prompt_submit():
    config = json.loads((DEMO / ".claude" / "settings.json").read_text())
    (group,) = config["hooks"]["UserPromptSubmit"]
    (hook,) = group["hooks"]
    assert hook["command"].endswith("/../bin/avatar-hook --format claude")
    assert config["enabledMcpjsonServers"] == ["avatars"]
