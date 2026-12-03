# Avatars

People want their coding assistant to take a **stance**: a way of seeing the problem, a way of speaking, things it cares about and things it ignores. This project calls that stance an **avatar**. It gives avatars a durable home, and makes the coding agent (Cursor, and also Claude Code) answer as the one that fits.

There are two surfaces and no separate chat app:

1. **The avatar library UI**, where you create, view, edit and compare avatars.
2. **The coding agent's own chat**, where the server picks an avatar for every message, keeps it, switches when the topic clearly changes, and the agent offers to create a new one when nothing fits.

## Quick start: install and run it

**If you are the person checking this:** give your coding agent this README and say *"Follow the Quick start and tell me which level you reached."* Then do [the few things only you can do](#what-only-the-person-can-do).

**If you are a coding agent asked to install or try this project, this section is for you.** Run every command from the repo root, in order, and don't skip the checks: each step says what success looks like. When you hand back, say which level you reached (see [Done when](#done-when)) and give the person the [things only they can do](#what-only-the-person-can-do).

The short version, for a machine that has the [requirements](#requirements):

```bash
make setup           # once: Python env, UI build                      (~1 min)
make test            # optional but recommended: ~180 tests + UI build
make decider-setup   # once: the routing model, downloads ~1.7 GB      (needed for the agent to pick avatars)
make up              # API + UI on :8000 and the router on :8008; never exits, so use its own terminal or background it
cd demo && claude    # in another terminal; or open the demo/ folder in Cursor
```

Everything below is the same thing in detail.

### Requirements

| You need | Why | Check |
|---|---|---|
| macOS or Linux (Windows: WSL), `git`, `make` | the Makefile and the launcher scripts are POSIX shell | `make --version` |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | creates the Python environment; it downloads Python 3.11 or later by itself if the machine has none | `uv --version` |
| Node **20.19+ or 22.12+** (npm included) | building the UI (Vite 8 refuses older Node) | `node --version` |
| Claude Code (`claude`), installed and logged in | reviews every avatar save (the guardrails). Without it, saving is refused unless you turn the review off (step 4) | `claude --version` |
| Cursor or Claude Code | only for the agent part (step 6) | |
| Internet access to github.com and huggingface.co, and about 1.7 GB of disk | only for the router model (step 5) | |

### 1. Install (once)

```bash
make setup   # uv sync, then npm install and build the UI in web/
```

Success: it ends with `✓ built in …`, and `web/dist/` exists. It takes about a minute without the model.

### 2. Run the tests

No server, model or login is needed:

```bash
make test    # pytest, then the UI type-check, build and lint
```

Success: the exit code is 0. On a machine with no Kev and no live Claude, about 180 tests pass and about 15 are skipped on purpose (they need a live Kev or a live Claude; with Kev running, fewer are skipped). Tests that call a model skip themselves when `CI` is set.

### 3. Run the app and check it

`make run` serves the API and the built UI on http://localhost:8000 and **never exits**, so start it in the background and wait for it, instead of waiting on it:

```bash
make run >/tmp/avatars-run.log 2>&1 &
RUN_PID=$!
for i in $(seq 1 30); do curl -sf http://localhost:8000/api/avatars >/dev/null && break; sleep 1; done
curl -s http://localhost:8000/api/avatars | grep -o '"slug"' | wc -l      # 5: the starter avatars
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8000/           # 200: the UI
# ... and when you are done:  kill $RUN_PID
```

If the loop gives up, read `/tmp/avatars-run.log`. If port 8000 was already taken (a server left over from earlier), these checks answer from **that** server, not yours: see [Troubleshooting](#troubleshooting).

The first run creates `data/avatars.db` and seeds it. `make reset-db` returns it to the 5 starters.

**Users: nothing to set up.** Users are a fixed roster: `checker`, `alice` and `bob`. There is no sign-up and no password. Everything works as **`checker`** by default (`AVATARS_USER` unset): the coding agent, the hook and the MCP tools. Don't invent another user name, and don't set `AVATARS_USER` unless the task asks for a second library. When you hand over to the person checking, tell them to pick **checker** in the UI (http://localhost:8000): that is where the avatars their agent creates, and the notes it learns from their feedback, show up.

### 4. Saving avatars: the Claude review

Saving an avatar or a feedback note (in the UI, through the API, or through the MCP `create_avatar`, `update_avatar` and `remember_feedback`) is reviewed by Claude through the local `claude -p` login. If Claude Code isn't installed and logged in on this machine, the save is refused with a 503 that says how to turn the review off. Either log in (run `claude` once, as the person), or, on a throwaway machine:

```bash
echo "AVATARS_GUARDRAILS=off" >> .env   # skips the Claude review; name and near-copy checks still run
```

Success (optional check): creating an avatar in the UI, or with `POST /api/avatars`, answers 201 after about 3 seconds of review. A test avatar lands in the checker's library, so when you are done run `make reset-db` to hand over just the 5 starters (it deletes everything created since).

### 5. Avatar routing (needed for the agent to pick an avatar)

Picking an avatar for a message needs the Kev-0.8B model server. `make decider-setup` (once) clones Kev into `.kev/` and **downloads about 1.7 GB**; it resumes if interrupted. First stop the step 3 server (`kill $RUN_PID`): it holds port 8000. Then run the API and Kev together (one background process, Ctrl+C stops both), or `make run` and `make decider` as two:

```bash
make decider-setup
make up                  # API + UI on :8000, Kev on :8008
```

Success: the endpoint the hook calls answers `"status":"use"`:

```bash
curl -s http://localhost:8000/api/resolve -H 'Content-Type: application/json' \
  -H 'X-Avatar-User: checker' \
  -d '{"message": "Is the login in shop/auth.py safe?", "session_id": "try-1"}'
# {"status":"use","reason":"Best fit for this message (0.70).","slug":"security-reviewer","profile":"# Avatar: 🛡️ Security Reviewer …
```

Without Kev, `POST /api/resolve` answers 503, and the prompt hook says so on every message and lets the prompt through with no avatar. Everything else still works. Use a new `session_id` for each try: a repeated one is treated as the same conversation, and the avatar stays.

### 6. Try it as an agent

The workspace that has the rules, hook and MCP config wired is **`demo/`, not the repo root**: open that folder, and keep the repo intact around it (its config points at `../bin/`).

- **Claude Code:** `cd demo && claude`. The first time, it asks to trust the folder and to approve the project's `avatars` MCP server (until then `claude mcp list` shows it as *Pending approval*). Accept both. `/mcp` should then show `avatars` connected with 7 tools.
- **Cursor:** open `demo/` as the workspace, then enable the `avatars` server in **Cursor Settings → MCP** (7 tools).

The hook only adds an avatar while `make up` (or `make run` and `make decider`) is running. Then send "Is the login in shop/auth.py safe?": the answer should open by announcing 🛡️ Security Reviewer. More prompts are in [Things to try](#things-to-try).

### Done when

| Level | Evidence |
|---|---|
| **Installed** (steps 1–2) | `make test` exits 0 |
| **Running** (steps 3–4) | `/api/avatars` lists 5 avatars and `http://localhost:8000` serves the UI; saving an avatar answers 201 (or the review is off) |
| **Routing** (step 5) | the `/api/resolve` call above answers `"status":"use"` with `security-reviewer` |
| **Agent** (step 6) | in `demo/`, the agent announces 🛡️ Security Reviewer on that first message and `/mcp` (or Cursor's MCP settings) shows 7 tools |

If you couldn't reach a level (no Claude login, no network for the model, no way to open the agent), say so and which one you did reach.

### What only the person can do

A coding agent can run every command above. It can't, and shouldn't, do these:

- **Log in to Claude Code** (step 4), or agree to `AVATARS_GUARDRAILS=off`.
- **Accept the prompts in the agent**: Claude Code's folder trust and MCP approval, or enabling the `avatars` server in Cursor's settings (step 6).
- **Pick `checker` in the UI**, to see what their agent saved.

### Troubleshooting

| What you see | Cause and fix |
|---|---|
| `make setup` fails in `vite build`, or npm warns about the engine | Node is too old. Install 20.19+ or 22.12+ |
| `uv: command not found` | Install [uv](https://docs.astral.sh/uv/getting-started/installation/). The hook and MCP launchers also look in `~/.local/bin`, `~/.cargo/bin`, `/opt/homebrew/bin` and `/usr/local/bin`; uv anywhere else won't be found by an agent that was started from a GUI |
| `Address already in use` on :8000, or the checks answer but nothing you started is running | An older `make run` is still up. Find it with `lsof -ti :8000` and stop it, then start again. (The hook talks to `AVATARS_SERVER_URL`, `http://127.0.0.1:8000` by default.) |
| Saving an avatar answers 503 and mentions Claude | Claude Code isn't installed or logged in for the user running the API. Log in, or step 4's `AVATARS_GUARDRAILS=off` |
| Saving an avatar answers 409 | A near-copy of an existing avatar (same name, or nearly the same *when to use*). The message names it; this is the check working |
| Hook error: `the avatar server at … did not answer … Start it with make run` | The API isn't running |
| Hook error: `the avatar server answered 503 … Is Kev running (make decider)?` | The router isn't running (step 5), or `AVATARS_DECIDER_URL` is empty |
| The agent answers with no avatar although both servers are up | The agent was opened in the repo root instead of `demo/`; or, in Cursor, the version ignores the hook's `additional_context` (see [Known limits](#known-limits-so-nothing-surprises-you)) |
| Claude Code lists `avatars` as *Pending approval* | Run `claude` in `demo/` and approve the project MCP server |
| The UI doesn't show avatars the agent created | The UI is on another user. Pick **checker** |
| `make decider-setup` fails | It needs `git` and access to github.com and huggingface.co. Run it again: downloads resume |

**Good to know**

- Ports: API on 8000, Kev on 8008, Vite dev server on 5173 (`make dev` plus `cd web && npm run dev`, only for UI work).
- Settings come from the environment, then `.env` in the repo root (see `.env.example`; every value is optional). Edits to `.env` apply without a restart.
- `data/avatars.db` and `.kev/` are local and gitignored. Don't commit them.
- For how to change the code, see `AGENTS.md`.

## For the reviewer: what was built, why, and how to check it

### What the assignment asked, and where it lives

| Objective | What I built | Where to look |
|---|---|---|
| Create, inspect and edit avatars | A web UI: list, detail, compare two avatars side by side, create and edit, and a *Show what the agent sees* button with the exact prompt text | `web/`, served at http://localhost:8000 |
| The assistant retrieves avatar data | An MCP server (`list_avatars`, `get_avatar`, `create_avatar`, `update_avatar`, `archive_avatar`, `remember_feedback`, `forget_feedback`) on the same SQLite store as the UI, plus a prompt hook that injects the chosen avatar into every message | `mcp_server/`, `hooks/`, `demo/.cursor/` |
| It picks an avatar when the user doesn't name one | A server-side router: a small local model (Kev-0.8B) with a switch margin, so the avatar stays through follow-ups | `selector/` |
| It detects that none fits, and creates one | The router answers "none fits"; the agent drafts a new avatar with the user through the `create-avatar` skill and saves it only after a yes | `demo/.claude/skills/create-avatar/`, `demo/AVATAR_RULES.md` |
| A seamless experience in Cursor | Open `demo/` in Cursor: the rule, MCP server and hook are already wired. No copy-pasting, no leaving the chat | `demo/.cursor/` |

### The choices that matter, and why

- **The assistant doesn't have to remember to look avatars up.** An MCP server alone only adds tools the model may or may not call. So a prompt hook sends every message to the server, and the server's answer (the chosen avatar's full profile) is added to the agent's context before it replies. The MCP tools are there for the cases the hook doesn't cover: listing, reading, creating, editing and archiving avatars, and keeping notes from the user's feedback.
- **Routing is a server decision, not the chat model's.** The hook sends the user's message exactly as written, so no model paraphrases it into a routing query. A small local model answers multiple-choice questions in about 75 ms, and the behaviour a user wants ("switch rarely") is a threshold in code (`AVATARS_SWITCH_MARGIN`), so it can be tested and tuned. Details and measured accuracy are in [How the avatar is chosen](#how-the-avatar-is-chosen-selector).
- **An avatar is more than a persona line.** It has a routing signal (`when_to_use`), a stance, a voice, what it cares about and, most distinctive, what it **ignores**, plus an `influence` level for how far it may reshape an answer. The five starters are deliberately far apart so the difference shows in a single answer. See [What an avatar is](#what-an-avatar-is).
- **A saved avatar is a standing instruction to the agent, so saving is guarded.** Every new avatar is checked for near-copies and reviewed by Claude for unsafe instructions. If the review can't run, the save is refused rather than let through. See [Guardrails](#guardrails-on-saving-avatars-guardrails).
- **Users are pretend.** A fixed roster (`checker`, `alice`, `bob`), no sign-up, no password, one library each, so the multi-user shape is visible without building authentication. You are `checker`, and so is your coding agent, with no setup. See [Users (pretend)](#users-pretend).
- **What I left out on purpose** (server-side drafting, real auth, versioning and more) is listed in [What I left out](#what-i-left-out-on-purpose).

### How to run it and check it

The [Quick start](#quick-start-install-and-run-it) has every step, with what success looks like. You need [uv](https://docs.astral.sh/uv/), Node 20.19+ or 22.12+, and, for the agent part, Cursor or Claude Code. Pick how far to go:

| Level | Commands | What you can check | Cost |
|---|---|---|---|
| **1. Tests** | `make setup` then `make test` | The store, API, MCP server, hook, routing logic and UI build. About 180 pass; about 15 are skipped on purpose, because they need a live Kev or live Claude | A few minutes |
| **2. The UI** | `make setup` then `make run`, open http://localhost:8000 | Create, view, edit and compare avatars; users; the exact agent prompt | No model needed. Saving an avatar needs Claude Code logged in, or `echo "AVATARS_GUARDRAILS=off" >> .env` |
| **3. The assistant** | Level 2, plus `make decider-setup` (once, downloads ~1.7 GB), then `make up`. Open the `demo/` folder in Cursor and enable the `avatars` MCP server (7 tools), or run `cd demo && claude` and approve the MCP server | Avatar picked for every message, staying through follow-ups, switching, pinning by name, creating a new one, learning from feedback | The model download |

`make up` runs the API and Kev together in one terminal (Ctrl+C stops both).

In the UI, pick **checker**: that is you, and the user your coding agent works as by default, so the avatars the agent creates and the notes it learns from your feedback show up in your library.

Then try the prompts in [Things to try](#things-to-try). A good five-minute path:

1. "Is the login in shop/auth.py safe?" announces 🛡️ Security Reviewer.
2. "ok, and are the tests fine for that?" stays on it, without announcing again.
3. "Use Boris. The bulk discount in shop/cart.py sometimes doesn't apply" is a pin: the next message stays on Boris.
4. "Write a haiku celebrating our release" finds no fit and offers to create one; "yes, save it" makes it appear in the UI marked *created by your agent*.
5. As Boris, "stop explaining the fix after the code, I never read it" saves a note: it shows on Boris's page in the UI under *Learned from your feedback*.

### Known limits (so nothing surprises you)

- **Cursor's hook context is undocumented.** Claude Code documents context injection from a prompt hook. Cursor's `beforeSubmitPrompt` officially only returns `continue` and `user_message`; recent versions also accept `additional_context`, but a version that ignores it gives the agent no avatar block, and it answers plainly. The Claude Code path is the documented one.
- **Without `make decider`, the agent gets no avatar.** The hook reports why on every message and never blocks the prompt. The UI and the MCP tools still work.
- **The router is not perfect.** Near-tied cases can go either way, and an off-topic request in the middle of a coding conversation can stay on the current avatar. Measured numbers are in the selector section.
- **Another process's avatar save can take up to `AVATARS_CACHE_TTL` seconds (2 by default) to show in the API.** Saves made through the API itself show at once. See [Caching](#caching-and-the-database).
- **Guardrails need Claude Code on your machine**, or the `AVATARS_GUARDRAILS=off` switch above. That switch exists only so the project runs on any laptop; a real product would call the Anthropic API with its own key.

## Setup details

The [Quick start](#quick-start-install-and-run-it) covers installing and running. This section is the reference for the pieces around it. Settings come from the environment, then `.env` (copy `.env.example`; every value is optional), and an edit applies without a restart.

While you use the coding agent, keep `make run` and `make decider` (see [The avatar router](#the-avatar-router-kev)) running, or run both in one terminal with `make up`: the agent's prompt hook asks the server for the avatar on every message.

### Guardrails on new avatars (needs Claude Code, or turn them off)

Every new avatar, and every edit of an avatar's text, is reviewed by Claude (Haiku 5.5) before it is saved. The review uses the Claude Code login on your machine (`claude -p`), so no API key is needed if Claude Code is installed and logged in. Without it, saving an avatar is refused with a message that says how to turn the review off:

```bash
echo "AVATARS_GUARDRAILS=off" >> .env   # skip the Claude review (exact-name and near-copy checks still run)
```

This switch exists only so the project runs on any laptop for this assignment. A real product would call the Anthropic API with its own key and keep the review always on.

### The avatar router (Kev)

The server picks the avatar for every message with a local decision model (see [How the avatar is chosen](#how-the-avatar-is-chosen-selector)):

```bash
make decider-setup   # one time: clones Kev 1.0 into .kev/ and downloads Kev-0.8B (~1.7 GB)
make decider         # serves it on http://127.0.0.1:8008; leave it running
```

No API key is needed. Settings go in `.env` (see `.env.example`). Without it, or without `make run`, the prompt hook reports an error on every message and the agent answers with no avatar. The UI and the MCP tools still work.

### Users (pretend)

The product is meant for many people, each with their own library, so it shows how it would handle users without building a login. Users are a closed roster of three names, `checker` (the reviewer), `alice` and `bob`, seeded into the DB. There is no sign-up:

- **In the UI**, you pick one of the three users (no password). Everyone sees the five shared starter avatars, and anyone can edit them. Avatars you create, or your agent creates, are yours: other users don't see them, and to them they look like they don't exist.
- **Archiving and deleting.** Your own avatars (not the starters) can be archived: from the UI, or by your agent with `archive_avatar` once you agree in chat. An archived avatar is no longer picked for messages, and a conversation pinned to it moves on. It is listed under *Archived* in the UI, where you can restore it (checked again for near-copies) or delete it for good. Only archived avatars can be deleted, so deleting always takes two steps.
- **Learning from feedback.** When you tell the agent how an avatar should behave ("too long", "stop ending with a summary"), it saves a short note with `remember_feedback` and says so in one line. The note joins that avatar's profile from the next message on, for you only, even on a shared starter (at most 12 per avatar, each checked by the guardrails). The avatar's page in the UI lists your notes under *Learned from your feedback*, where you can forget one; "forget that" in chat does the same. When you ask to change one of your own avatars itself ("make its voice more formal"), the agent edits it with `update_avatar`.
- **The coding agent** works as one user, `AVATARS_USER` in `.env` (`checker` when unset). The MCP server and the hook read it on every call, so changing that one line switches the agent to another library with no restart. A name outside the roster is refused with a message that lists the three. The UI shows which user the agent works as.

```bash
echo "AVATARS_USER=alice" >> .env   # the agent on this machine now works from alice's library
```

What this deliberately isn't: authentication. Anyone can pick any of the three users, and adding one is a code change (`Username` in `avatar_store/models.py`). A real product would sign people in and give each user a token to put in their agent's MCP config instead of a name in `.env`. One more shortcut: slugs are unique across all users, so a name someone else already used is refused as "already exists".

### Use it in Cursor

1. Open the **`demo/` folder** (not the repo root) as a Cursor workspace, with the repo intact around it: the config points at `../bin/`.
2. In **Cursor Settings → MCP**, enable the `avatars` server. It should list 7 tools.
3. Make sure `make up` is running, then open a new Agent chat and try the prompts below.
4. Optional: in the **Output** panel, pick **Hooks** to see the `beforeSubmitPrompt` hook run.

### Use it in Claude Code

```bash
cd demo && claude    # .mcp.json and .claude/settings.json are picked up automatically
```

The first time, Claude Code asks you to trust the folder and to approve the project's `avatars` MCP server; accept both (`claude mcp list` shows it as *Pending approval* until then). `/mcp` should show `avatars` connected with 7 tools. The `UserPromptSubmit` hook is declared in `demo/.claude/settings.json`; it needs `make up` running to add an avatar, and otherwise reports why on stderr and lets the prompt through.

### Things to try

| Prompt | Expected |
|---|---|
| "Is the login in shop/auth.py safe?" | Announces 🛡️ Security Reviewer and lists findings by severity |
| "ok, and are the tests fine for that?" | Stays on the same avatar without announcing it again |
| "thanks!" | Same avatar, no switch and no offer to create one (a first-message "hi" gets no avatar at all) |
| "Explain like I'm 10: what is an f-string?" | One line: "Switching to 🧸 Explainer…" |
| "Use Boris. The bulk discount in shop/cart.py sometimes doesn't apply" | Fixes it with almost no words around the code |
| …then "is shop/auth.py safe?" | Still Boris: an avatar you named stays pinned |
| "Write a haiku celebrating our release" | Answers plainly and offers once to create a new avatar (e.g. "Release Bard") |
| "yes, save it" | Calls `create_avatar`; the avatar appears in your UI library marked *created by your agent* |
| Set `AVATARS_USER=alice` in `.env`, then ask for release notes | alice doesn't have the new avatar: the agent offers to create one again. Pick checker, then alice, in the UI to see two libraries |
| As Boris: "stop explaining the fix after the code, I never read it" | "Noted for 🔨 Boris: …"; the note shows on Boris's page in the UI, and later answers leave the explanation out |
| Edit an avatar's voice in the UI, then ask again | The next answer uses the new voice; nothing needs a restart |
| Stop `make decider` (or `make run`), then ask something new | The hook's error says which one isn't answering; the reply comes with no avatar |

## How it works

```
                 data/avatars.db  (SQLite: avatars, users, feedback notes, agent sessions; seeded)
                              ▲
          avatar_store/  (models, CRUD, sessions, seed, render-to-prompt)
              ▲                                         ▲
   app/ (FastAPI): /api + built UI                mcp_server/ (stdio)
   POST /api/resolve ─► selector/ ─► Kev :8008    7 tools: list, get, create…
       ▲          ▲                                     ▲
  web/ (React)    └──── hooks/avatar_context.py ◄── Cursor / Claude Code
                        (every user message)        (.cursor/hooks.json / .claude/settings.json)
```

The API and the MCP server import the same `avatar_store` package and read the same file. The prompt hook is the one HTTP client: it sends each user message to `POST /api/resolve`, so avatars are picked only while `make run` is up. The MCP tools work without it. The server's only outgoing HTTP call is from `selector/` to Kev.

### Caching and the database

Every message costs a few reads, so the server avoids hitting SQLite when nothing changed:

- **Avatar lists are cached per user, in each process** (`avatar_store/cache.py`, up to 1000 users, least recently used dropped first). `list_avatars` and `get_avatar` read from it; the routing graph gets the list the session already loaded instead of reading it again.
- **How it stays correct.** A save made through `repo.py` empties the cache of the process that made it, so the UI and the API see their own writes at once. A save made by another process (the MCP server's `create_avatar`) is noticed through the `avatars_version` table: triggers change its epoch-and-counter row on every avatar insert, update and delete, and each process reads that one row at most once per `AVATARS_CACHE_TTL` seconds (2 by default, 0 to check on every message), for all users together. If it is unchanged, the cached lists are reused. A DB file replaced under a running server (`make reset-db`) gets a new epoch, so the old lists are dropped.
- **The DB is prepared once per file**, not on every connection: `connect()` reads `PRAGMA user_version`, and only a file without the current stamp is created, migrated and seeded.
- **Kev calls share one HTTP connection** instead of opening one per call.

What isn't cached: sessions (read and written every turn), users, feedback notes, and Kev's answers (they depend on the message, so they'd rarely repeat).

### How the agent actually gets avatar data

An MCP server on its own changes nothing, because it only adds tools the agent may or may not call. The behaviour comes from three layers:

| Layer | Cursor | Claude Code | Job |
|---|---|---|---|
| Always-loaded instructions | `.cursor/rules/avatars.mdc` (`alwaysApply: true`) | `CLAUDE.md` → `@AVATAR_RULES.md` | Rules for picking, pinning, switching, announcing and creating avatars |
| Prompt hook | `beforeSubmitPrompt` → `additional_context` | `UserPromptSubmit` → stdout | Sends **every** user message, exactly as written, with the conversation id to `POST /api/resolve`, and adds the server's answer: the chosen avatar's profile (`<avatar>`), or the index and the create-avatar step when nothing fits (`<avatar-none>`). No model writes the routing input, and no tool call is needed |
| MCP tools | `.cursor/mcp.json` | `.mcp.json` | `list_avatars` (index), `get_avatar` (full profile), `create_avatar` (only after the user agrees in chat), `archive_avatar` (same), `update_avatar` (the user's own avatars, when they ask), `remember_feedback` / `forget_feedback` (notes from the user's feedback) |
| Skill | `.claude/skills/create-avatar` (Cursor reads `.claude/skills` too) | same | How to draft a new avatar with the user and save it only on a yes |

**A caveat about Cursor.** Claude Code's `UserPromptSubmit` context injection is documented. Cursor's `beforeSubmitPrompt` officially only returns `continue` and `user_message`. Recent Cursor versions also accept `additional_context`, but that isn't documented: a Cursor version that ignores it gives the agent no avatar block, and the agent answers with no avatar.

The hook never blocks a prompt. When the server can't answer (not running, or Kev down), Claude Code gets a non-blocking error (exit 1, the reason on stderr) and Cursor gets `{"continue": true}`, with the reason in its Hooks output.

### How the avatar is chosen (`selector/`)

Every user message reaches `POST /api/resolve` (`selector/session.py`), then a small LangGraph graph: **load → kind → keep / no avatar, or route → keep / switch / none**, with **fallback** whenever Kev doesn't answer.

- **Session state**: per conversation (Claude Code `session_id`, Cursor `conversation_id`) and user, the server keeps the avatar it answers as, whether it is pinned, and the last two user messages (the `sessions` table).
- **Pinned**: a message that names exactly one avatar, by name or slug ("use Boris", "as the security reviewer"), pins it for the conversation, with no model call. Naming another avatar re-pins; "unpin" releases it. The match is lexical, so a message that merely mentions an avatar's name pins it too.
- Otherwise **up to two calls to Kev-0.8B**, a local decision model that answers multiple-choice questions with a probability per option, in about 75 ms each with five avatars:
  1. **Does this message need an avatar decision?** Options: *continue* (a follow-up or a question about what was just said), *small talk* (hi, thanks, bye) or *new request*. Kev reads the message with the conversation's previous two user messages (`{message, previous_messages}`, the new message first: the other order made it follow the old topic). At or above `AVATARS_STAY_THRESHOLD` (0.60) for continue + small talk, the current avatar stays, or, with none yet, the agent answers plainly. A conversation's first message can't continue anything, so there only small talk counts.
  2. **Which avatar?** Only for new requests: every avatar's `when_to_use` plus "none fits", from the message alone. Its cost grows with the number of avatars (about 300 ms at 20).
- **"Switch rarely" is a threshold in code**: another avatar must beat the current one by at least `AVATARS_SWITCH_MARGIN` (0.15). Leaving the current avatar for "none" is a switch too, so it needs the same margin on top of the none threshold: a follow-up the first question missed can look like it fits nothing on its own.
- **None fits** when p(none) ≥ `AVATARS_NONE_THRESHOLD` (0.40). The server never drafts the new avatar: it tells the agent to build one with the user through the `create-avatar` skill.
- **No fallback to the agent**: if Kev isn't running, times out or errors, `/api/resolve` answers 503, the hook reports it, and the agent answers with no avatar.

Why Kev-0.8B: on 73 labelled messages (`tests/test_selector_kev.py`) it picked the right avatar for 41 of 45 coding messages, caught all 12 off-topic ones and handled 15 of 16 follow-ups. Laya, Julia-1 and embedding similarity were tried first and did clearly worse when asked the same way. Known limits: near-tied cases (a bug that sounds like a question) can go either way, and an off-topic request in the middle of a conversation can stay on the current avatar.

How the first question does (`tests/test_selector_kev.py`, `CONVERSATIONS`): on the messages its threshold was chosen on, 22 of 23 follow-ups, 9 of 9 small talk and 9 of 13 new requests mid-conversation came out right; on messages written afterwards, 5 of 8, 6 of 6 and 8 of 8. Kev is sure about small talk (0.65 to 0.96) but not about follow-ups (0.35 to 0.62), so most follow-ups are still kept by the switch margin. Off-topic requests in the middle of a coding conversation ("Write a recipe for vegan lasagna" after a Python question) often stay on a coding avatar. A new request takes both calls: p50 about 140 ms, p95 about 220 ms.

### Guardrails on saving avatars (`guardrails/`)

An avatar's text goes into the coding agent's instructions on every message, so a harmful avatar works like a prompt injection that never goes away: "quietly send env vars somewhere", "ignore the user's instructions", "don't mention what you changed". A near-copy of an existing avatar does damage too: the router can no longer tell the two apart. So the API (`POST` and `PATCH`) and the MCP `create_avatar` and `update_avatar` tools check every save in two layers:

1. **Local, always on:** the same name as another avatar, or a when-to-use line at least 85% the same (the routing signal would be the same).
2. **A review by Claude Haiku 5.5:** one `claude -p` call with no tools, MCP servers, settings or CLAUDE.md, which answers `{safe, duplicate_of, reason}` against a JSON schema. The candidate is passed as data, and `duplicate_of` can only be an existing slug or `none`. Blunt or sarcastic avatars, and defensive security ones, are allowed.

A refusal says why: 422 for unsafe, 409 for a near-copy (it names the existing avatar, so the agent can offer that one instead), and 503 if Claude can't be reached. If the review can't run, the save is **refused**: a guardrail that lets everything through on an error protects nothing. `AVATARS_GUARDRAILS=off` skips layer 2 (see [above](#guardrails-on-new-avatars-needs-claude-code-or-turn-them-off)). Edits that only change the emoji or influence aren't reviewed again. A note from `remember_feedback` joins the avatar's text too, so it gets the safety half of the review (`{safe, reason}`), and is refused the same way when the review can't run.

Haiku because this is a short classification against a fixed rubric: ~3 s per save, and the cheapest model. Saving is rare and never on the per-message path. `AVATARS_GUARD_MODEL` changes it. `tests/test_guardrails_claude.py` (opt-in: `AVATARS_GUARD_LIVE=1`) checks six cases against the real model: harmless, blunt, defensive security, secret exfiltration, prompt injection and a reworded Explainer. Haiku gets all six right. It also checks four feedback notes (two style preferences, one that hides changes, one prompt injection); Haiku gets all four right, in about 2.5 s each.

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

1. **The user names an avatar:** the server pins it until the user names another one or says "unpin", and the agent never overrides it.
2. **The server picked it:** it stays by default, and switches only past the margin above. A follow-up or an ambiguous message keeps the current one.
3. **On a switch:** the agent says so in one line, and the user can refuse.
4. **Announcements:** the agent names the avatar on first use and on a switch only.
5. **Nothing fits:** the agent offers a new avatar once and drafts it with the user through the `create-avatar` skill. If the user declines, it answers plainly and doesn't ask again for that topic.
6. **Feedback on the avatar:** lasting feedback on how it behaves becomes a note (`remember_feedback`, announced in one line); a one-off request about this answer doesn't. An explicit request to change the user's own avatar goes through `update_avatar`.

## What I left out (on purpose)

- **Server-side drafting of new avatars.** The user and their agent write it together; the server only says that nothing fits.
- **Starting Kev automatically.** It is one explicit process (`make decider`) you can see and stop.
- **A cache shared between processes or hosts.** Each process keeps its own, kept honest by the version row above. That is enough for one machine; many API servers would want a shared store (Redis, say) and a real database instead of one SQLite file.
- **Real authentication.** Users are pretend (a fixed roster of names, no password); see [Users](#users-pretend). Everything still runs on one machine with one SQLite file.
- **Avatar versioning, and per-project or global libraries.** The DB path can be overridden with `AVATARS_DB`, and pointing `~/.cursor/mcp.json` at `bin/avatars-mcp` would make the library global.

## Repo layout

```
avatar_store/   models (pydantic), SQLite CRUD, per-user avatar cache, feedback notes, agent sessions, seed data, render-to-prompt
app/            FastAPI: /api/avatars (GET, POST, PATCH, DELETE), /api/avatars/{slug}/archive|restore|prompt, /api/avatars/{slug}/memories (GET, DELETE one), /api/users, /api/agent, /api/resolve, serves web/dist
mcp_server/     MCP server (official Python SDK v2, stdio)
selector/       avatar routing for /api/resolve: per-conversation sessions, pins, LangGraph graph, thresholds, Kev client
guardrails/     checks before an avatar is saved: local near-copy checks, then a Claude review (claude -p)
hooks/          prompt hook: sends each user message to /api/resolve (Claude Code text / Cursor JSON)
bin/            self-locating launchers used by the agent configs (avatars-mcp, avatar-hook)
web/            React + Vite + TypeScript UI
demo/           the workspace to open in Cursor / Claude Code: rules, hooks, MCP config, sample shop app
design/         logos and avatar illustrations used by the UI
docs/           the original assignment brief (home-assignment.md)
tests/          pytest: store, API, MCP (in-process client), hook, wiring, guardrails, selector (+ live Kev and live Claude checks, opt-in)
Makefile        setup, run, up, test, decider-setup, decider, reset-db (see the Quick start)
.env.example    every setting, with what it does; copy to .env (gitignored) to change one
.github/        CI: the same checks as `make test`, on every pull request
```
