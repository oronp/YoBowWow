# Avatars

People want their coding assistant to take a **stance**: a way of seeing the problem, a way of speaking, things it cares about and things it ignores. This project calls that stance an **avatar**. It gives avatars a durable home, and makes the coding agent (Cursor, and also Claude Code) answer as the one that fits.

There are two surfaces and no separate chat app:

1. **The avatar library UI**, where you create, view, edit and compare avatars.
2. **The coding agent's own chat**, where the agent picks an avatar on every message, keeps it, switches when the topic clearly changes, and offers to create a new one when nothing fits.

## Run it on a laptop

You need [uv](https://docs.astral.sh/uv/), Node 20 or later, and Cursor (Claude Code is optional).

```bash
make setup   # uv sync, then npm install and build the UI
make run     # UI and API on http://localhost:8000
make test    # Python tests, plus a type-check, build and lint of the UI
```

The first run creates `data/avatars.db` and seeds it with five starter avatars. `make reset-db` puts it back to that state.

### Use it in Cursor

1. Open the **`demo/` folder** (not the repo root) as a Cursor workspace.
2. In **Cursor Settings → MCP**, enable the `avatars` server. It should list 3 tools.
3. Open a new Agent chat and try the prompts below.
4. Optional: in the **Output** panel, pick **Hooks** to see the `beforeSubmitPrompt` hook run.

### Use it in Claude Code

```bash
cd demo && claude    # .mcp.json and .claude/settings.json are picked up automatically
```

### Things to try

| Prompt | Expected |
|---|---|
| "Is the login in shop/auth.py safe?" | Announces 🛡️ Security Reviewer and lists findings by severity |
| "ok, and are the tests fine for that?" | Stays on the same avatar without announcing it again |
| "Explain like I'm 10: what is an f-string?" | One line: "Switching to 🧸 Explainer…" |
| "Use Boris. The bulk discount in shop/cart.py sometimes doesn't apply" | Fixes it with almost no words around the code |
| …then "is shop/auth.py safe?" | Still Boris: an avatar you named stays pinned |
| "Write a haiku celebrating our release" | Answers plainly and offers once to create a new avatar (e.g. "Release Bard") |
| "yes, save it" | Calls `create_avatar`; the avatar appears in the UI marked *created by the agent* |
| Edit an avatar's voice in the UI, then ask again | The next answer uses the new voice; nothing needs a restart |

## How it works

```
                    data/avatars.db  (SQLite, one table, seeded)
                              ▲
              avatar_store/  (models, CRUD, seed, render-to-prompt)
          ▲                   ▲                         ▲
   app/ (FastAPI)       mcp_server/ (stdio)       hooks/avatar_context.py
   /api + built UI      list / get / create       avatar index before every message
          ▲                   ▲                         ▲
       web/ (React)     Cursor / Claude Code      .cursor/hooks.json / .claude/settings.json
```

The UI, the MCP server and the hook all import the same `avatar_store` package and read the same file. None of them calls another over HTTP, so the agent keeps working even when the UI isn't running.

### How the agent actually gets avatar data

An MCP server on its own changes nothing, because it only adds tools the agent may or may not call. The behaviour comes from three layers:

| Layer | Cursor | Claude Code | Job |
|---|---|---|---|
| Always-loaded instructions | `.cursor/rules/avatars.mdc` (`alwaysApply: true`) | `CLAUDE.md` → `@AVATAR_RULES.md` | Rules for picking, pinning, switching, announcing and creating avatars |
| Prompt hook | `beforeSubmitPrompt` → `additional_context` | `UserPromptSubmit` → stdout | Puts the current avatar index (slug and when-to-use line) in context before **every** message, so new or edited avatars are seen right away |
| MCP tools | `.cursor/mcp.json` | `.mcp.json` | `list_avatars` (index), `get_avatar` (full profile), `create_avatar` (only after the user agrees in chat) |

**A caveat about Cursor.** Claude Code's `UserPromptSubmit` context injection is documented and reliable. Cursor's `beforeSubmitPrompt` officially only returns `continue` and `user_message`. Recent Cursor versions also accept `additional_context`, but that isn't documented. So in Cursor the always-apply rule is what guarantees the behaviour. It tells the agent to call `list_avatars` whenever the index isn't already in context. The hook is an optimisation: when it works, that tool call isn't needed. The hook never blocks a prompt; on any error it exits 0 and adds nothing.

In a scripted Claude Code run (`claude -p` in `demo/`), the hook injected the index on every turn, and the agent called `get_avatar` before answering as each avatar.

### What an avatar is

| Field | Why it exists |
|---|---|
| `name`, `emoji`, `slug` | Identity. The slug never changes. |
| `when_to_use` | One line: the **routing signal**. It is the only part the agent sees for every avatar on every message, so it has to discriminate. |
| `stance` | How it sees the problem: its worldview and the first question it asks |
| `voice` | How it speaks: tone, length, format |
| `cares_about` | What it always checks |
| `ignores` | What it deliberately leaves out. Two avatars differ most in what they choose *not* to see. |
| `influence` | `light` / `balanced` / `full`: **how far** the avatar may reshape an answer, from "add emphasis" to "fully inhabit it" |
| `example_opening` | One sample line that anchors the voice better than adjectives do |
| `origin` | `seed` / `user` / `agent`, so avatars the agent created are visible as such |

Every profile the agent receives ends with a guardrail: the avatar shapes perspective and style, never correctness or safety, and the user's explicit instructions always win. The UI's **Show what the agent sees** button shows that exact text.

The five starter avatars are deliberately far apart: 🛡️ Security Reviewer (findings by severity), 🐞 Bug Fixer (a short, plain explanation, then the fix; a quick fix and a long-term fix for hard bugs), 🧸 Explainer (explains it as if to a 10-year-old), 🔭 Researcher (searches online until the answer is solid, with sources) and 🔨 Boris (says little, asks only to clarify, just codes).

### Behaviour rules (`demo/AVATAR_RULES.md`)

1. **The user names an avatar:** it is pinned until the user says otherwise, and the agent never overrides it.
2. **The agent picked it:** it stays by default. For each new message the agent asks one question: does this *clearly* belong to a different avatar? A follow-up or an ambiguous message keeps the current one.
3. **On a switch:** the agent says so in one line, and the user can refuse.
4. **Announcements:** the agent names the avatar on first use and on a switch only.
5. **Nothing fits:** the agent offers a new avatar once. If the user declines, it answers plainly and doesn't ask again for that topic.

## What I left out (on purpose)

- **Deleting avatars.** v1 is create, inspect and edit. Deleting something an agent may be pinned to mid-conversation needs an archive state.
- **Server-side session state.** Which avatar is pinned, and which topics were declined, lives in the conversation itself. The agent already holds that context, and Cursor and Claude Code expose different session ids.
- **Auth and multiple users.** It is one local library per checkout.
- **Avatar versioning, and per-project or global libraries.** The DB path can be overridden with `AVATARS_DB`, and pointing `~/.cursor/mcp.json` at `bin/avatars-mcp` would make the library global.

## Repo layout

```
avatar_store/   models (pydantic), SQLite CRUD, seed data, render-to-prompt
app/            FastAPI: /api/avatars (GET, POST, PATCH), /api/avatars/{slug}/prompt, serves web/dist
mcp_server/     MCP server (official Python SDK v2, stdio)
hooks/          prompt hook (Claude Code text / Cursor JSON)
bin/            self-locating launchers used by the agent configs (avatars-mcp, avatar-hook)
web/            React + Vite + TypeScript UI
demo/           the workspace to open in Cursor / Claude Code: rules, hooks, MCP config, sample shop app
tests/          pytest: store, API, MCP (in-process client), hook, wiring
```
