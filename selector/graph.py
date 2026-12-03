"""The selection graph.

    START -> load -> keep                      (pinned: no model call)
                  -> none                      (empty library)
                  -> fallback                  (no decider configured)
                  -> route -> keep | switch | none | fallback (decider failed)
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from avatar_store import Avatar, repo
from avatar_store.render import render_index, render_profile
from selector.config import Settings
from selector.decider import Decider, DeciderUnavailable
from selector.models import Resolution, UnknownAvatarError

# Not a valid slug (underscore), so it can never collide with an avatar.
NONE_OPTION = "none_fits"
NONE_DESCRIPTION = "Not a coding question, or none of the other personas fits."

NEXT_NONE_FITS = (
    "No avatar fits. Offer once to create one, using the create-avatar skill: draft it with the user, "
    "and call create_avatar only after they agree. If they decline, answer plainly."
)
NEXT_FALLBACK = (
    "The avatar router is unavailable. Pick the avatar yourself from this index with the avatar rules; "
    "if none fits, use the create-avatar skill."
)


class SelectionState(TypedDict, total=False):
    message: str
    current_slug: str | None
    pinned: bool
    user: str | None
    avatars: list[Avatar]
    probs: dict[str, float]
    error: str
    result: Resolution


def _find(avatars: list[Avatar], slug: str | None) -> Avatar | None:
    return next((a for a in avatars if a.slug == slug), None)


def build_graph(decider: Decider | None, settings: Settings):
    def load(state: SelectionState) -> SelectionState:
        avatars = repo.list_avatars(state.get("user"))
        current = state.get("current_slug")
        if current and _find(avatars, current) is None:
            raise UnknownAvatarError(current, [a.slug for a in avatars])
        if state.get("pinned") and not current:
            raise ValueError("pinned=True needs current_slug: the avatar the user named.")
        return {"avatars": avatars}

    def after_load(state: SelectionState) -> Literal["keep", "none", "fallback", "route"]:
        if state.get("pinned"):
            return "keep"
        if not state["avatars"]:
            return "none"
        if decider is None:
            return "fallback"
        return "route"

    def route(state: SelectionState) -> SelectionState:
        criteria = {a.slug: a.when_to_use for a in state["avatars"]}
        criteria[NONE_OPTION] = NONE_DESCRIPTION
        try:
            return {"probs": decider.choose(state["message"], criteria)}
        except DeciderUnavailable as exc:
            return {"error": f"The avatar router did not answer ({exc})."}

    def decide(state: SelectionState) -> Literal["keep", "switch", "none", "fallback"]:
        if "error" in state:
            return "fallback"
        probs = state["probs"]
        current = state.get("current_slug")
        if probs[NONE_OPTION] >= _none_bar(settings, current):
            return "none"
        if current is None:
            return "switch"
        best = _best(state)
        if best == current or probs[best] - probs[current] < settings.switch_margin:
            return "keep"
        return "switch"

    def keep(state: SelectionState) -> SelectionState:
        avatar = _find(state["avatars"], state["current_slug"])
        probs = state.get("probs")
        if probs is None:
            reason, confidence = "Pinned by the user, so it stays (not scored).", None
        else:
            best = _best(state)
            confidence = probs[avatar.slug]
            if best == avatar.slug:
                reason = f"The current avatar is still the best fit ({confidence:.2f})."
            else:
                reason = (
                    f"'{best}' scored {probs[best]:.2f} against {confidence:.2f} for the current avatar, "
                    f"less than the switch margin ({settings.switch_margin}), so the current one stays."
                )
        return {"result": _use(avatar, reason, confidence, switched=False)}

    def switch(state: SelectionState) -> SelectionState:
        probs = state["probs"]
        best = _best(state)
        avatar = _find(state["avatars"], best)
        current = state.get("current_slug")
        if current is None:
            reason = f"Best fit for this message ({probs[best]:.2f})."
        else:
            reason = f"Clearly a better fit than '{current}' ({probs[best]:.2f} against {probs[current]:.2f})."
        return {"result": _use(avatar, reason, probs[best], switched=current is not None)}

    def none(state: SelectionState) -> SelectionState:
        probs = state.get("probs")
        if probs is None:
            reason = "The avatar library is empty."
        else:
            bar = _none_bar(settings, state.get("current_slug"))
            reason = f"No avatar fits this message (p(none) = {probs[NONE_OPTION]:.2f}, threshold {bar:.2f})."
        return {"result": Resolution(status="none_fits", reason=reason, index=render_index(state["avatars"]), next=NEXT_NONE_FITS)}

    def fallback(state: SelectionState) -> SelectionState:
        reason = state.get("error") or "The avatar router is not configured (AVATARS_DECIDER_URL is empty)."
        return {"result": Resolution(status="fallback", reason=reason, index=render_index(state["avatars"]), next=NEXT_FALLBACK)}

    graph = StateGraph(SelectionState)
    for name, node in [("load", load), ("route", route), ("keep", keep), ("switch", switch), ("none", none), ("fallback", fallback)]:
        graph.add_node(name, node)
    graph.add_edge(START, "load")
    graph.add_conditional_edges("load", after_load)
    graph.add_conditional_edges("route", decide)
    for name in ("keep", "switch", "none", "fallback"):
        graph.add_edge(name, END)
    return graph.compile()


def _none_bar(settings: Settings, current: str | None) -> float:
    """Leaving a current avatar for "none" is a switch too, so it needs the switch margin on top.

    Kev sees one message, not the conversation: a short follow-up ("and the tests?") can look
    like it fits nothing. The extra margin keeps it on the current avatar.
    """
    return settings.none_threshold + (settings.switch_margin if current else 0.0)


def _best(state: SelectionState) -> str:
    probs = state["probs"]
    return max((a.slug for a in state["avatars"]), key=lambda slug: probs[slug])


def _use(avatar: Avatar, reason: str, confidence: float | None, switched: bool) -> Resolution:
    return Resolution(
        status="use",
        slug=avatar.slug,
        profile=render_profile(avatar),
        reason=reason,
        confidence=None if confidence is None else round(confidence, 4),
        switched=switched,
    )
