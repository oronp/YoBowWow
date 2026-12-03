# Working on this repo

Avatars: a library of assistant "stances" (UI + API), served to coding agents through an MCP server and a prompt hook. See README.md for the product and design.

## Requirements
macOS or Linux (Windows: WSL), git, make, uv (it fetches Python ≥ 3.11), Node 20.19+ or 22.12+ (Vite 8). Claude Code, logged in, only for the guardrail review and the live-Claude tests. The README's Quick start is the contract with whoever installs this project: keep it true (see "Documentation" below).

## Commands
- `make setup`: `uv sync`, then `npm install` and build the UI in `web/`
- `make run`: API and built UI on http://localhost:8000. The agent's prompt hook calls its `POST /api/resolve` on every message, so keep it running while using the agent.
- `make up`: `make run` and `make decider` together in one terminal (Ctrl+C stops both).
- `make dev`: API with reload on :8000; also run `cd web && npm run dev` for the UI on :5173 (proxies `/api`)
- `make test`: pytest, plus the UI type-check, build and lint. Run it before committing.
- CI (`.github/workflows/ci.yml`, GitHub Actions) runs the same checks on every pull request and push to `main`. Tests that call a model (`test_selector_kev.py`, `test_guardrails_claude.py`) skip themselves when `CI` is set; keep it that way for new ones.
- `make reset-db`: back to the 5 starter avatars (`data/avatars.db` is local and gitignored)
- `make decider-setup` (once), then `make decider`: the Kev-0.8B server on :8008 that `/api/resolve` asks (without it, no avatar is picked). It lives in `.kev/` (gitignored). `tests/test_selector_kev.py` runs only while it is up.
- `AVATARS_GUARD_LIVE=1 uv run pytest tests/test_guardrails_claude.py -s`: the guardrail review against real Claude (needs Claude Code logged in).

## Documentation
- `README.md`: the Quick start (install, run, verify, troubleshoot) is what a person's coding agent follows to install this project, so every command and expected output in it must work on a fresh clone. The rest is the product and design reference. `demo/README.md` and `web/README.md` are short pointers into it. `docs/home-assignment.md` is the original brief: don't edit it.
- When a change touches how the project is installed or run (a Makefile target, a port, a setting in `.env.example`, a tool or user, the Node or Python requirement, a prompt in the agent's first run), update the Quick start, the Troubleshooting table and this file in the same change.
- Check install docs in a fresh clone, not in your working tree (`git clone . "$SCRATCH/fresh"`, then `make setup`, `make test`, `make run`, the curl checks, and `make decider-setup` if routing changed). Your tree has a `.venv`, a `data/avatars.db`, a `.kev/` and probably a server on :8000 that hide missing steps.
- Counts in the docs (tests passing and skipped, the 7 MCP tools, the 5 starters) go stale: say "about" for test counts, and re-check the exact ones above when you add a tool or a starter.
- Internal links are `#anchors` made from heading text: renaming a heading breaks them. Check after editing headings.

## Layout
- `avatar_store/`: the only code that touches SQLite. Models (pydantic), CRUD (`repo.py`, including the per-user feedback notes, `memories`), agent sessions (`sessions.py`), seed data, `render.py` (avatar → prompt text).
- `app/` (FastAPI) and `mcp_server/` (MCP, stdio) both import `avatar_store` and never call each other. `hooks/avatar_context.py` is a thin HTTP client: it sends each user message, as submitted, to the API's `POST /api/resolve` and prints the answer.
- `selector/`: the routing behind `/api/resolve`: `session.py` (per-conversation state, pins, the text the hook adds) and `graph.py` (a LangGraph graph: a first Kev call asks whether the message needs an avatar decision at all, a second picks the avatar). Its only HTTP call is to the Kev server; any failure there must return `fallback`, never an error (the API turns `fallback` into a 503).
- `guardrails/`: checks run before every avatar save (API `POST`/`PATCH`, MCP `create_avatar` and `update_avatar`) and every feedback note (MCP `remember_feedback`). The opposite of the selector: if the Claude review can't run, the save is refused. `AVATARS_GUARDRAILS=off` skips the review (a home-assignment switch only).
- `web/`: React + Vite + TypeScript, plain CSS, hash routing, no state library.
- `bin/`: self-locating launchers (`avatars-mcp`, `avatar-hook`) that the agent configs call.
- `demo/`: the workspace opened in Cursor / Claude Code to *use* avatars. Its `CLAUDE.md` and `.cursor/rules` hold the avatar behaviour rules for that workspace, not instructions for developing this repo.

## Conventions
- `demo/.cursor/rules/avatars.mdc` must have exactly the same body as `demo/AVATAR_RULES.md`. Edit both; `tests/test_demo_wiring.py` enforces it.
- An avatar's slug is its identity: it is set once and never changes. `origin` (`seed` / `user` / `agent`) and `owner` are set by the server, never by clients.
- Users are pretend: a closed roster (`checker`, `alice`, `bob`; `Username` in `avatar_store/models.py`), seeded into the DB, no sign-up and no password. `checker` is the reviewer and the agent's default. A user sees the shared starters (`owner` NULL) plus their own avatars. That rule lives only in `avatar_store/repo.py`; everything else passes the user along (API: the `X-Avatar-User` header, which the hook sends too; MCP server and hook: `AVATARS_USER`, via `avatar_store/identity.py`).
- Avatar lists are cached per user in each process (`avatar_store/cache.py`, used by `repo.list_avatars` and `get_avatar`). Writes must go through `repo.py`: they empty the cache at once, and a write from another process is noticed through the `avatars_version` table (triggers bump it) within `AVATARS_CACHE_TTL` seconds. `db.connect()` prepares a DB file once, stamped in `PRAGMA user_version`; raise `SCHEMA_VERSION` when the schema changes. Cached `Avatar` objects are shared: never mutate them.
- Adding an avatar field takes changes in five places: `models.py`, the schema in `db.py`, `render.py`, `web/src/api.ts` and `AvatarForm.tsx`, plus the seed JSON.
- The prompt hook must never block a prompt. When the server gives no avatar (not running, Kev down, any error), it says why on stderr and exits 1 with no stdout (Claude Code: a non-blocking error), or prints `{"continue": true}` and exits 0 (Cursor, whose hook stdout must be JSON).
- Python ≥ 3.11 with uv; tests use a temporary DB via the `AVATARS_DB` env var, `AVATARS_DECIDER_URL` is emptied so unit tests never reach a real Kev, `AVATARS_GUARDRAILS=off` so they never call Claude, and `AVATARS_USER=checker` (see `tests/conftest.py`).
- Settings come from the environment, then `.env` (see `.env.example`), through `avatar_store/settings.py`. It reads `.env` on every call and never copies it into `os.environ`, so the MCP server picks up an edit without a restart. Changing a threshold default means re-running `tests/test_selector_kev.py` against a live Kev.
