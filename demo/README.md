# Demo workspace

Open **this folder** (`demo/`) in Cursor or Claude Code. It is a tiny shop app, wired to the avatar library. Not the repo root: only this folder has the rules, hook and MCP config.

**Before you start**, from the repo root: `make setup` (once), then `make decider-setup` (once, ~1.7 GB) and `make up`, and leave it running. It is the avatar server and router that the hook asks on every message. The full steps, and what to do when something doesn't work, are in the [main README](../README.md#quick-start-install-and-run-it).

**Then:**

- **Claude Code:** `cd demo && claude`. Accept the folder-trust prompt and approve the project's `avatars` MCP server the first time. `/mcp` should show it connected with 7 tools.
- **Cursor:** open this folder as the workspace and enable the `avatars` server in **Cursor Settings → MCP**.

Keep the repo intact around this folder: the configs point at `../bin/avatars-mcp` and `../bin/avatar-hook`, so moving or copying `demo/` elsewhere breaks them.

Send "Is the login in shop/auth.py safe?" to check it: the answer should announce 🛡️ Security Reviewer. More prompts to try are in the main README ([Things to try](../README.md#things-to-try)).

| File | What it does |
|---|---|
| `.cursor/rules/avatars.mdc` | Always-apply rule: how to pick, keep, switch and create avatars (same text as `AVATAR_RULES.md`) |
| `.cursor/mcp.json` | Registers the `avatars` MCP server (`list_avatars`, `get_avatar`, `create_avatar`, `update_avatar`, `archive_avatar`, `remember_feedback`, `forget_feedback`) |
| `.cursor/hooks.json` | `beforeSubmitPrompt`: sends each message to the avatar server and adds the chosen avatar to context (best-effort in Cursor) |
| `CLAUDE.md`, `.mcp.json`, `.claude/settings.json` | The same for Claude Code (`UserPromptSubmit` hook) |
| `.claude/skills/create-avatar/` | The skill for drafting a new avatar with the user (Claude Code and Cursor both load it) |
| `shop/` | Sample code to talk about: `auth.py` (login) and `cart.py` (a discount bug) |
