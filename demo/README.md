# Demo workspace

Open **this folder** (`demo/`) in Cursor or Claude Code. It is a tiny shop app, wired to the avatar library:

| File | What it does |
|---|---|
| `.cursor/rules/avatars.mdc` | Always-apply rule: how to pick, keep, switch and create avatars (same text as `AVATAR_RULES.md`) |
| `.cursor/mcp.json` | Registers the `avatars` MCP server (`list_avatars`, `get_avatar`, `create_avatar`, `update_avatar`, `archive_avatar`, `remember_feedback`, `forget_feedback`) |
| `.cursor/hooks.json` | `beforeSubmitPrompt`: sends each message to the avatar server and adds the chosen avatar to context (best-effort in Cursor) |
| `CLAUDE.md`, `.mcp.json`, `.claude/settings.json` | The same for Claude Code (`UserPromptSubmit` hook) |
| `.claude/skills/create-avatar/` | The skill for drafting a new avatar with the user (Claude Code and Cursor both load it) |
| `shop/` | Sample code to talk about: `auth.py` (login) and `cart.py` (a discount bug) |

Things to try are in the main README.
