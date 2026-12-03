.PHONY: setup run dev test reset-db decider-setup decider up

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

KEV_DIR := .kev
KEV_MODEL := jaredpalmer/kev-0.8b@v1.0

decider-setup:  ## one time: clone Kev (tag kev-1.0) into .kev/ and download Kev-0.8B (~1.7 GB)
	test -d $(KEV_DIR) || git clone --quiet --depth 1 --branch kev-1.0 https://github.com/jaredpalmer/kev.git $(KEV_DIR)
	cd $(KEV_DIR) && uv sync --extra serve
	cd $(KEV_DIR) && uv run python -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen3.5-0.8B-Base'); s('jaredpalmer/kev-0.8b', revision='v1.0')"

decider:  ## serve Kev-0.8B on http://127.0.0.1:8008 for /api/resolve (Ctrl+C stops it)
	cd $(KEV_DIR) && uv run --extra serve python -m kev.serve --run $(KEV_MODEL) --port 8008

up:  ## API + UI on :8000 and Kev on :8008 together (Ctrl+C stops both)
	$(MAKE) -j2 run decider
