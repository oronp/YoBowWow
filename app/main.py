"""HTTP API for the avatar UI. Also serves the built React app (web/dist) when present."""

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

import guardrails
from avatar_store import Avatar, AvatarCreate, AvatarExistsError, AvatarUpdate, User, repo
from avatar_store.db import REPO_ROOT
from avatar_store.identity import agent_user
from avatar_store.models import Username
from avatar_store.render import render_profile
from guardrails import GuardrailError
from selector import Resolution
from selector.session import render_context, resolve_turn

app = FastAPI(title="Avatars", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)


# duplicate: like a slug that already exists. unsafe: valid fields, refused content. unavailable: the reviewer is down.
_GUARD_STATUS = {"duplicate": 409, "unsafe": 422, "unavailable": 503}


def _guard_error(exc: GuardrailError) -> HTTPException:
    return HTTPException(status_code=_GUARD_STATUS[exc.kind], detail=str(exc))


# Pretend users: the UI sends the signed-in name in a header. It identifies, it doesn't authenticate.
OptionalUser = Annotated[Username | None, Header(alias="X-Avatar-User")]


def _required_user(user: OptionalUser = None) -> str:
    if user is None:
        raise HTTPException(status_code=401, detail="Pick a user first (X-Avatar-User header).")
    return user


RequiredUser = Annotated[str, Depends(_required_user)]


class SignUp(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username


def _get_or_404(slug: str, user: str | None) -> Avatar:
    avatar = repo.get_avatar(slug, user)
    if avatar is None:
        raise HTTPException(status_code=404, detail=f"No avatar with slug '{slug}'")
    return avatar


@app.get("/api/users", response_model=list[User])
def list_users() -> list[User]:
    return repo.list_users()


@app.post("/api/users", response_model=User)
def sign_up(data: SignUp) -> User:
    """Sign up or sign in (no password): returns the user, creating it the first time."""
    return repo.ensure_user(data.username)


@app.get("/api/agent")
def get_agent_user() -> dict[str, str | None]:
    """Who the agent on this machine works as (AVATARS_USER), so the UI can say so."""
    try:
        return {"user": agent_user(), "error": None}
    except ValueError as exc:
        return {"user": None, "error": str(exc)}


@app.get("/api/avatars", response_model=list[Avatar])
def list_avatars(user: OptionalUser = None) -> list[Avatar]:
    return repo.list_avatars(user)


@app.get("/api/avatars/{slug}", response_model=Avatar)
def get_avatar(slug: str, user: OptionalUser = None) -> Avatar:
    return _get_or_404(slug, user)


@app.get("/api/avatars/{slug}/prompt")
def get_avatar_prompt(slug: str, user: OptionalUser = None) -> dict[str, str]:
    """Exactly what the agent receives from get_avatar, so the UI can show it."""
    return {"prompt": render_profile(_get_or_404(slug, user))}


@app.post("/api/avatars", response_model=Avatar, status_code=201)
def create_avatar(data: AvatarCreate, user: RequiredUser) -> Avatar:
    try:
        guardrails.check_new(data, user=user)
    except GuardrailError as exc:
        raise _guard_error(exc) from exc
    try:
        return repo.create_avatar(data, origin="user", owner=user)
    except AvatarExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.patch("/api/avatars/{slug}", response_model=Avatar)
def update_avatar(slug: str, patch: AvatarUpdate, user: RequiredUser) -> Avatar:
    try:
        guardrails.check_update(slug, patch, user=user)
    except GuardrailError as exc:
        raise _guard_error(exc) from exc
    avatar = repo.update_avatar(slug, patch, user)
    if avatar is None:
        raise HTTPException(status_code=404, detail=f"No avatar with slug '{slug}'")
    return avatar


class ResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, description="The user's message, exactly as submitted.")
    session_id: str | None = Field(default=None, description="The agent's conversation id; none: stateless.")


class ResolveResponse(Resolution):
    context: str = Field(description="The text the prompt hook adds to the agent's context.")


@app.post("/api/resolve", response_model=ResolveResponse)
def resolve_message(data: ResolveRequest, user: RequiredUser) -> ResolveResponse:
    """Which avatar answers this message (called by the prompt hook). 503 when the router can't answer."""
    result = resolve_turn(data.message, data.session_id, user)
    if result.status == "fallback":
        raise HTTPException(status_code=503, detail=result.reason)
    return ResolveResponse(**result.model_dump(), context=render_context(result))


_DIST = REPO_ROOT / "web" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
