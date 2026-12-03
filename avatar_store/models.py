"""What an avatar is.

An avatar is a stance, not a job title: how it sees a problem, how it speaks,
what it cares about, what it deliberately ignores, and how far it may reshape
an answer (influence).
"""

from typing import Annotated, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Influence = Literal["light", "balanced", "full"]
Origin = Literal["seed", "user", "agent"]

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"

Slug = Annotated[str, StringConstraints(pattern=SLUG_PATTERN, max_length=40)]
# A closed roster of pretend users: no sign-up, no password. `checker` is the reviewer (and the agent's
# default); alice and bob are there to show that each user has a separate library.
Username = Literal["checker", "alice", "bob"]
USERNAMES: tuple[str, ...] = get_args(Username)
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Emoji = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8)]
WhenToUse = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Stance = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]
Voice = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
Point = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
CaresAbout = Annotated[list[Point], Field(min_length=1, max_length=8)]
Ignores = Annotated[list[Point], Field(max_length=8)]
ExampleOpening = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]

# Notes one user can keep on one avatar. Past this, fold them into the avatar or forget some.
MAX_MEMORIES = 12


class AvatarFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    emoji: Emoji = "🎭"
    when_to_use: WhenToUse = Field(description="One line: the routing signal the agent matches requests against.")
    stance: Stance = Field(description="How it sees the problem: its worldview and the first question it asks.")
    voice: Voice = Field(description="How it speaks: tone, length, format.")
    cares_about: CaresAbout = Field(description="What it always checks or emphasizes.")
    ignores: Ignores = Field(default_factory=list, description="What it deliberately leaves out.")
    influence: Influence = Field(
        default="balanced",
        description="How far it may reshape the answer: light, balanced or full.",
    )
    example_opening: ExampleOpening = Field(default="", description="A sample first line, to anchor the voice.")


class AvatarCreate(AvatarFields):
    slug: Slug | None = Field(default=None, description="Derived from the name when omitted.")


class AvatarUpdate(BaseModel):
    """Partial update. The slug is the avatar's identity and cannot change."""

    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    emoji: Emoji | None = None
    when_to_use: WhenToUse | None = None
    stance: Stance | None = None
    voice: Voice | None = None
    cares_about: CaresAbout | None = None
    ignores: Ignores | None = None
    influence: Influence | None = None
    example_opening: ExampleOpening | None = None


class Avatar(AvatarFields):
    model_config = ConfigDict(extra="ignore")

    slug: Slug
    origin: Origin
    owner: str | None = Field(default=None, description="The user it belongs to; None for a shared starter.")
    archived_at: str | None = Field(default=None, description="When it was archived; None while active.")
    created_at: str
    updated_at: str


class User(BaseModel):
    """A pretend user: just a name, no password."""

    username: Username
    created_at: str


class Memory(BaseModel):
    """A note one user's feedback left on one avatar. It refines the avatar for that user only."""

    id: int
    slug: Slug
    note: Note
    created_at: str
