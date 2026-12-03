# Avatar UI

React + Vite + TypeScript, plain CSS, hash routing, no state library. It talks to the FastAPI backend at `/api`. Needs Node 20.19+ or 22.12+ (Vite 8).

You normally don't run anything here by hand: `make setup` (from the repo root) installs and builds it, and FastAPI serves the build on http://localhost:8000 (`make run`). For UI work:

```bash
make dev             # repo root: the API with reload on :8000
cd web && npm run dev   # the UI on :5173, proxying /api to :8000
npm run build        # type-check (tsc) and build to web/dist/
npm run lint         # oxlint
```

See the main [README](../README.md) for the product and the Quick start.
