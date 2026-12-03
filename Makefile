.PHONY: setup run dev test reset-db

setup:  ## install Python + web dependencies and build the UI
	uv sync
	cd web && npm install && npm run build

run:  ## API + built UI on http://localhost:8000
	uv run uvicorn app.main:app --port 8000

dev:  ## API with reload on :8000; run `cd web && npm run dev` for the UI on :5173
	uv run uvicorn app.main:app --port 8000 --reload

test:
	uv run pytest -q
	cd web && npm run build && npm run lint

reset-db:  ## back to the 5 starter avatars
	rm -f data/avatars.db data/avatars.db-wal data/avatars.db-shm
