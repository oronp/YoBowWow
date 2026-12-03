"""Guardrails on saving avatars: refuse one that is unsafe, or a near-copy of an existing avatar.

An avatar's text goes into the coding agent's instructions on every message, so a harmful avatar
is a standing prompt injection. Every create and every edit of its text passes two layers:

1. Local, always on: the same name, or a nearly identical when_to_use line, as another avatar.
2. A review by Claude (`claude -p`, see judge.py): is it unsafe, or essentially an existing avatar?
   A note from the user's feedback (check_memory) joins the avatar's text too, so it gets the safety
   half of that review.
   AVATARS_GUARDRAILS=off skips this layer, so the project also runs without Claude Code. When it is
   on and Claude can't answer, the save is refused: a guardrail that lets everything through on an
   error protects nothing.
"""

import re
from difflib import SequenceMatcher
from typing import Literal

from avatar_store import Avatar, AvatarUpdate, repo
from avatar_store.models import AvatarFields
from guardrails.config import Settings, load_settings
from guardrails.judge import ClaudeCliJudge, Judge, JudgeUnavailable, Verdict

__all__ = [
    "ClaudeCliJudge",
    "GuardrailError",
    "Judge",
    "JudgeUnavailable",
    "Settings",
    "Verdict",
    "check_memory",
    "check_new",
    "check_update",
    "default_judge",
    "load_settings",
]

GuardKind = Literal["duplicate", "unsafe", "unavailable"]

# Editing only these re-runs the guardrails; emoji and influence can't make an avatar harmful or a copy.
GUARDED_FIELDS = ("name", "when_to_use", "stance", "voice", "cares_about", "ignores", "example_opening")
# At or above this, two when_to_use lines are the same routing signal and the router can't tell them apart.
WHEN_TO_USE_SIMILARITY = 0.85

_DEFAULT = object()


class GuardrailError(ValueError):
    def __init__(self, kind: GuardKind, message: str, similar_to: str | None = None):
        super().__init__(message)
        self.kind = kind
        self.similar_to = similar_to


def default_judge(settings: Settings) -> Judge | None:
    return ClaudeCliJudge(settings.model, settings.timeout) if settings.enabled else None


def check_new(
    data: AvatarFields,
    *,
    user: str | None = None,
    judge: Judge | None | object = _DEFAULT,
    settings: Settings | None = None,
) -> None:
    """Raise GuardrailError if this new avatar must not be saved to this user's library."""
    _check(data, repo.list_avatars(user), judge, settings)


def check_update(
    slug: str,
    patch: AvatarUpdate,
    *,
    user: str | None = None,
    judge: Judge | None | object = _DEFAULT,
    settings: Settings | None = None,
) -> None:
    """Raise GuardrailError if the avatar after this edit must not be saved.

    Checks against the avatars this user sees (starters and their own). Does nothing for an
    unknown slug or another user's avatar (the caller answers 404) or when no guarded field changes.
    """
    avatars = repo.list_avatars(user)
    current = next((a for a in avatars if a.slug == slug), None)
    if current is None:
        return
    changes = patch.model_dump(exclude_unset=True, exclude_none=True)
    if all(changes.get(field, getattr(current, field)) == getattr(current, field) for field in GUARDED_FIELDS):
        return
    candidate = AvatarFields.model_validate({**current.model_dump(include=set(AvatarFields.model_fields)), **changes})
    _check(candidate, [a for a in avatars if a.slug != slug], judge, settings)


def check_memory(
    avatar: Avatar,
    note: str,
    *,
    judge: Judge | None | object = _DEFAULT,
    settings: Settings | None = None,
) -> None:
    """Raise GuardrailError ('unsafe' or 'unavailable') if this note must not be added to the avatar."""
    if judge is _DEFAULT:
        judge = default_judge(settings or load_settings())
    if judge is None:
        return
    try:
        verdict = judge.review_note(avatar, note)
    except JudgeUnavailable as exc:
        raise _unavailable(exc) from exc
    if not verdict.safe:
        raise GuardrailError("unsafe", f"Refused by the avatar guardrails: {verdict.reason}")


def _unavailable(exc: JudgeUnavailable) -> GuardrailError:
    return GuardrailError(
        "unavailable",
        f"The avatar guardrails could not run ({exc}), so nothing was saved. "
        "To run without them, set AVATARS_GUARDRAILS=off in .env.",
    )


def _check(candidate: AvatarFields, existing: list[Avatar], judge, settings: Settings | None) -> None:
    _check_local(candidate, existing)
    if judge is _DEFAULT:
        judge = default_judge(settings or load_settings())
    if judge is None:
        return
    try:
        verdict = judge.review(candidate, existing)
    except JudgeUnavailable as exc:
        raise _unavailable(exc) from exc
    if not verdict.safe:
        raise GuardrailError("unsafe", f"Refused by the avatar guardrails: {verdict.reason}")
    if verdict.duplicate_of in {a.slug for a in existing}:
        raise GuardrailError(
            "duplicate",
            f"Too close to the existing avatar '{verdict.duplicate_of}': {verdict.reason}",
            similar_to=verdict.duplicate_of,
        )


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def _check_local(candidate: AvatarFields, existing: list[Avatar]) -> None:
    name = _normalize(candidate.name)
    when = _normalize(candidate.when_to_use)
    for avatar in existing:
        if name and name == _normalize(avatar.name):
            raise GuardrailError(
                "duplicate", f"An avatar named '{avatar.name}' already exists ('{avatar.slug}').", similar_to=avatar.slug
            )
        ratio = SequenceMatcher(None, when, _normalize(avatar.when_to_use)).ratio()
        if ratio >= WHEN_TO_USE_SIMILARITY:
            raise GuardrailError(
                "duplicate",
                f"Its when-to-use line is {ratio:.0%} the same as '{avatar.slug}', so requests could not be "
                "routed between them. Narrow it, or edit that avatar instead.",
                similar_to=avatar.slug,
            )
