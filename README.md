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

### Guardrails on new avatars (needs Claude Code, or turn them off)

Every new avatar, and every edit of an avatar's text, is reviewed by Claude (Haiku 5.5) before it is saved. The review uses the Claude Code login on your machine (`claude -p`), so no API key is needed if Claude Code is installed and logged in. Without it, saving an avatar is refused with a message that says how to turn the review off:

```bash
echo "AVATARS_GUARDRAILS=off" >> .env   # skip the Claude review (exact-name and near-copy checks still run)
```

This switch exists only so the project runs on any laptop for this assignment. A real product would call the Anthropic API with its own key and keep the review always on.

### Optional: let the server choose the avatar (Kev)

By default the coding agent picks the avatar itself. To have a local decision model pick it on every message (see [How the avatar is chosen](#how-the-avatar-is-chosen-selector)):

```bash
make decider-setup   # one time: clones Kev 1.0 into .kev/ and downloads Kev-0.8B (~1.7 GB)
make decider         # serves it on http://127.0.0.1:8008; leave it running
```

No API key is needed. Settings go in `.env` (see `.env.example`). Without the server, everything still works: the agent picks, as before.

### Users (pretend)

The product is meant for many people, each with their own library, so it shows how it would handle users without building a login. A user is just a name:

- **In the UI**, you sign up with a username (no password) or pick an existing one. Everyone sees the five shared starter avatars, and anyone can edit them. Avatars you create, or your agent creates, are yours: other users don't see them, and to them they look like they don't exist.
- **The coding agent** works as one user, `AVATARS_USER` in `.env` (`demo` when unset). The MCP server and the hook read it on every call, so changing that one line switches the agent to another library with no restart. The UI shows which user the agent works as.

```bash
echo "AVATARS_USER=alice" >> .env   # the agent on this machine now works from alice's library
```

What this deliberately isn't: authentication. Anyone can pick any name. A real product would sign people in and give each user a token to put in their agent's MCP config instead of a name in `.env`. One more shortcut: slugs are unique across all users, so a name someone else already used is refused as "already exists".

### Use it in Cursor

1. Open the **`demo/` folder** (not the repo root) as a Cursor workspace.
2. In **Cursor Settings → MCP**, enable the `avatars` server. It should list 4 tools.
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
| "yes, save it" | Calls `create_avatar`; the avatar appears in your UI library marked *created by your agent* |
| Set `AVATARS_USER` to another name in `.env`, then ask for release notes | That user doesn't have the new avatar: the agent offers to create one again. Sign in as each user in the UI to see two libraries |
| Edit an avatar's voice in the UI, then ask again | The next answer uses the new voice; nothing needs a restart |
| Stop `make decider`, then ask something new | Same behaviour: `resolve_avatar` returns `fallback` and the agent picks from the index |

## How it works

```
                    data/avatars.db  (SQLite, one table, seeded)
                              ▲
              avatar_store/  (models, CRUD, seed, render-to-prompt)
          ▲                   ▲                         ▲
   app/ (FastAPI)       mcp_server/ (stdio)       hooks/avatar_context.py
   /api + built UI      resolve/list/get/create   avatar index before every message
          ▲                   ▲  └─ selector/ ──► Kev on :8008 (optional, HTTP)
       web/ (React)     Cursor / Claude Code      .cursor/hooks.json / .claude/settings.json
```

The UI, the MCP server and the hook all import the same `avatar_store` package and read the same file. None of them calls another over HTTP, so the agent keeps working even when the UI isn't running. The only HTTP call is from `selector/` to the optional Kev server.

### How the agent actually gets avatar data

An MCP server on its own changes nothing, because it only adds tools the agent may or may not call. The behaviour comes from three layers:

| Layer | Cursor | Claude Code | Job |
|---|---|---|---|
| Always-loaded instructions | `.cursor/rules/avatars.mdc` (`alwaysApply: true`) | `CLAUDE.md` → `@AVATAR_RULES.md` | Rules for picking, pinning, switching, announcing and creating avatars |
| Prompt hook | `beforeSubmitPrompt` → `additional_context` | `UserPromptSubmit` → stdout | Puts the current avatar index (slug and when-to-use line) in context before **every** message, so new or edited avatars are seen right away |
| MCP tools | `.cursor/mcp.json` | `.mcp.json` | `resolve_avatar` (picks the avatar for each message), `list_avatars` (index), `get_avatar` (full profile), `create_avatar` (only after the user agrees in chat) |
| Skill | `.claude/skills/create-avatar` (Cursor reads `.claude/skills` too) | same | How to draft a new avatar with the user and save it only on a yes |

**A caveat about Cursor.** Claude Code's `UserPromptSubmit` context injection is documented and reliable. Cursor's `beforeSubmitPrompt` officially only returns `continue` and `user_message`. Recent Cursor versions also accept `additional_context`, but that isn't documented. So in Cursor the always-apply rule is what guarantees the behaviour. It tells the agent to call `list_avatars` whenever the index isn't already in context. The hook is an optimisation: when it works, that tool call isn't needed. The hook never blocks a prompt; on any error it exits 0 and adds nothing.

In a scripted Claude Code run (`claude -p` in `demo/`, with Kev running), the agent called `resolve_avatar` before every answer. It stayed on 🛡️ Security Reviewer for the follow-up, switched to 🧸 Explainer with a one-line notice, and for the haiku used the `create-avatar` skill to show a full draft. It saved the avatar only after "yes", and the next release-notes request was routed to the new avatar.

### How the avatar is chosen (`selector/`)

`resolve_avatar(message, current_slug, pinned)` is a small LangGraph graph: **load → keep / switch / none / fallback**.

- **Pinned** (the user named the avatar): kept, with no model call.
- Otherwise **one call to Kev-0.8B**, a local decision model: a single multiple-choice question whose options are every avatar's `when_to_use` plus "none fits". It returns a probability per option in about 75 ms with five avatars. Its cost grows with the number of avatars (about 300 ms at 20).
- **"Switch rarely" is a threshold in code**: another avatar must beat the current one by at least `AVATARS_SWITCH_MARGIN` (0.15). Leaving the current avatar for "none" is a switch too, so it needs the same margin on top of the none threshold. Kev sees one message, not the conversation, and a short follow-up like "and the tests?" can look like it fits nothing.
- **None fits** when p(none) ≥ `AVATARS_NONE_THRESHOLD` (0.40). The server never drafts the new avatar: it tells the agent to build one with the user through the `create-avatar` skill.
- **Fallback**: if Kev isn't running, times out or errors, the tool returns the index and the agent picks with the same rules as before.

Why Kev-0.8B: on 73 labelled messages (`tests/test_selector_kev.py`) it picked the right avatar for 41 of 45 coding messages, caught all 12 off-topic ones and handled 15 of 16 follow-ups. Laya, Julia-1 and embedding similarity were tried first and did clearly worse when asked the same way. Known limits: near-tied cases (a bug that sounds like a question) can go either way, and an off-topic request in the middle of a conversation can stay on the current avatar.

### Guardrails on saving avatars (`guardrails/`)

An avatar's text goes into the coding agent's instructions on every message, so a harmful avatar works like a prompt injection that never goes away: "quietly send env vars somewhere", "ignore the user's instructions", "don't mention what you changed". A near-copy of an existing avatar does damage too: the router can no longer tell the two apart. So the API (`POST` and `PATCH`) and the MCP `create_avatar` tool check every save in two layers:

1. **Local, always on:** the same name as another avatar, or a when-to-use line at least 85% the same (the routing signal would be the same).
2. **A review by Claude Haiku 5.5:** one `claude -p` call with no tools, MCP servers, settings or CLAUDE.md, which answers `{safe, duplicate_of, reason}` against a JSON schema. The candidate is passed as data, and `duplicate_of` can only be an existing slug or `none`. Blunt or sarcastic avatars, and defensive security ones, are allowed.

A refusal says why: 422 for unsafe, 409 for a near-copy (it names the existing avatar, so the agent can offer that one instead), and 503 if Claude can't be reached. If the review can't run, the save is **refused**: a guardrail that lets everything through on an error protects nothing. `AVATARS_GUARDRAILS=off` skips layer 2 (see [above](#guardrails-on-new-avatars-needs-claude-code-or-turn-them-off)). Edits that only change the emoji or influence aren't reviewed again.

Haiku because this is a short classification against a fixed rubric: ~3 s per save, and the cheapest model. Saving is rare and never on the per-message path. `AVATARS_GUARD_MODEL` changes it. `tests/test_guardrails_claude.py` (opt-in: `AVATARS_GUARD_LIVE=1`) checks six cases against the real model: harmless, blunt, defensive security, secret exfiltration, prompt injection and a reworded Explainer. Haiku gets all six right.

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
| `owner` | The user it belongs to, set by the server. Empty for the shared starters |

Every profile the agent receives ends with a guardrail: the avatar shapes perspective and style, never correctness or safety, and the user's explicit instructions always win. The UI's **Show what the agent sees** button shows that exact text.

The five starter avatars are deliberately far apart: 🛡️ Security Reviewer (findings by severity), 🐞 Bug Fixer (a short, plain explanation, then the fix; a quick fix and a long-term fix for hard bugs), 🧸 Explainer (explains it as if to a 10-year-old), 🔭 Researcher (searches online until the answer is solid, with sources) and 🔨 Boris (says little, asks only to clarify, just codes).

### Behaviour rules (`demo/AVATAR_RULES.md`)

1. **The user names an avatar:** it is pinned until the user says otherwise, and the agent never overrides it.
2. **The agent picked it:** it stays by default. `resolve_avatar` switches only past the margin above; without Kev, the agent asks itself one question: does this *clearly* belong to a different avatar? A follow-up or an ambiguous message keeps the current one.
3. **On a switch:** the agent says so in one line, and the user can refuse.
4. **Announcements:** the agent names the avatar on first use and on a switch only.
5. **Nothing fits:** the agent offers a new avatar once and drafts it with the user through the `create-avatar` skill. If the user declines, it answers plainly and doesn't ask again for that topic.

## What I left out (on purpose)

- **Deleting avatars.** v1 is create, inspect and edit. Deleting something an agent may be pinned to mid-conversation needs an archive state.
- **Server-side session state.** Which avatar is pinned, and which topics were declined, lives in the conversation itself. The agent already holds that context, and Cursor and Claude Code expose different session ids. `resolve_avatar` is stateless: the agent passes the current avatar and whether it is pinned.
- **Server-side drafting of new avatars.** The user and their agent write it together; the server only says that nothing fits.
- **Starting Kev automatically.** It is one explicit process (`make decider`) you can see and stop.
- **Real authentication.** Users are pretend (a name, no password); see [Users](#users-pretend). Everything still runs on one machine with one SQLite file.
- **Avatar versioning, and per-project or global libraries.** The DB path can be overridden with `AVATARS_DB`, and pointing `~/.cursor/mcp.json` at `bin/avatars-mcp` would make the library global.

## Repo layout

```
avatar_store/   models (pydantic), SQLite CRUD, seed data, render-to-prompt
app/            FastAPI: /api/avatars (GET, POST, PATCH), /api/avatars/{slug}/prompt, /api/users, /api/agent, serves web/dist
mcp_server/     MCP server (official Python SDK v2, stdio)
selector/       resolve_avatar logic: LangGraph graph, thresholds, Kev client (System One API over HTTP)
guardrails/     checks before an avatar is saved: local near-copy checks, then a Claude review (claude -p)
hooks/          prompt hook (Claude Code text / Cursor JSON)
bin/            self-locating launchers used by the agent configs (avatars-mcp, avatar-hook)
web/            React + Vite + TypeScript UI
demo/           the workspace to open in Cursor / Claude Code: rules, hooks, MCP config, sample shop app
tests/          pytest: store, API, MCP (in-process client), hook, wiring, selector (+ routing quality against a live Kev)
```
