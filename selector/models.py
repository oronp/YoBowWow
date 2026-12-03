"""What resolve_avatar returns."""

from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["use", "none_fits", "fallback"]


class Resolution(BaseModel):
    status: Status = Field(description="use: answer as slug. none_fits: no avatar fits. fallback: the router is unavailable.")
    reason: str = Field(description="Why, in one line.")
    slug: str | None = Field(default=None, description="The avatar to answer as (status 'use').")
    profile: str | None = Field(default=None, description="Its full profile; follow it (status 'use').")
    confidence: float | None = Field(default=None, description="The router's probability for this avatar; none when pinned.")
    switched: bool = Field(default=False, description="True when this replaces a different current avatar: announce it.")
    index: str | None = Field(default=None, description="Every avatar as 'slug · name: when to use' (none_fits, fallback).")
    next: str | None = Field(default=None, description="What to do now (none_fits, fallback).")


class UnknownAvatarError(ValueError):
    def __init__(self, slug: str, known: list[str]):
        super().__init__(f"No avatar with slug '{slug}'. Known slugs: {', '.join(known)}")
        self.slug = slug
