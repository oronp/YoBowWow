"""HTTP API for the avatar UI. Also serves the built React app (web/dist) when present."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from avatar_store import Avatar, AvatarCreate, AvatarExistsError, AvatarUpdate, repo
from avatar_store.db import REPO_ROOT
from avatar_store.render import render_profile

app = FastAPI(title="Avatars", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_or_404(slug: str) -> Avatar:
    avatar = repo.get_avatar(slug)
    if avatar is None:
        raise HTTPException(status_code=404, detail=f"No avatar with slug '{slug}'")
    return avatar


@app.get("/api/avatars", response_model=list[Avatar])
def list_avatars() -> list[Avatar]:
    return repo.list_avatars()


@app.get("/api/avatars/{slug}", response_model=Avatar)
def get_avatar(slug: str) -> Avatar:
    return _get_or_404(slug)


@app.get("/api/avatars/{slug}/prompt")
def get_avatar_prompt(slug: str) -> dict[str, str]:
    """Exactly what the agent receives from get_avatar, so the UI can show it."""
    return {"prompt": render_profile(_get_or_404(slug))}


@app.post("/api/avatars", response_model=Avatar, status_code=201)
def create_avatar(data: AvatarCreate) -> Avatar:
    try:
        return repo.create_avatar(data, origin="user")
    except AvatarExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.patch("/api/avatars/{slug}", response_model=Avatar)
def update_avatar(slug: str, patch: AvatarUpdate) -> Avatar:
    avatar = repo.update_avatar(slug, patch)
    if avatar is None:
        raise HTTPException(status_code=404, detail=f"No avatar with slug '{slug}'")
    return avatar


_DIST = REPO_ROOT / "web" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
