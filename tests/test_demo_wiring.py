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
