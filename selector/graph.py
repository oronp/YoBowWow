"""The selection graph: two questions to the decider, one after the other.

    START -> load -> keep                      (pinned: no model call)
                  -> none                      (empty library)
                  -> fallback                  (no decider configured)
                  -> kind -> keep | no_avatar  (1st call: continues the conversation, or small talk)
                          -> fallback          (decider failed)
                          -> route -> keep | switch | none | fallback   (2nd call: which avatar)

The first call sees the message with the previous ones; the second sees the message alone.
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from avatar_store import Avatar, repo
from avatar_store.render import render_index, render_profile
from selector.config import Settings
from selector.decider import KIND_OPTIONS, KIND_QUESTION, Decider, DeciderUnavailable
from selector.models import Resolution, UnknownAvatarError

# Not a valid slug (underscore), so it can never collide with an avatar.
NONE_OPTION = "none_fits"
NONE_DESCRIPTION = "Not a coding question, or none of the other personas fits."

NEXT_NO_AVATAR = (
    "This message needs no avatar (small talk or a reaction). Answer plainly and don't offer to create one; "
    "if you are in the middle of a flow, like drafting an avatar, carry on with it."
)
NEXT_NONE_FITS = (
    "No avatar fits. Offer once to create one, using the create-avatar skill: draft it with the user, "
    "and call create_avatar only after they agree. If they decline, answer plainly."
)


class SelectionState(TypedDict, total=False):
    message: str
    history: list[str]  # the user's previous messages in this conversation, oldest first
    current_slug: str | None
    pinned: bool
    user: str | None
    avatars: list[Avatar]
    stay: float  # p(continue) + p(small_talk) from the first call
    probs: dict[str, float]
    error: str
    result: Resolution


def _find(avatars: list[Avatar], slug: str | None) -> Avatar | None:
    return next((a for a in avatars if a.slug == slug), None)


def build_graph(decider: Decider | None, settings: Settings):
    def load(state: SelectionState) -> SelectionState:
        avatars = state.get("avatars")
        if avatars is None:
            avatars = repo.list_avatars(state.get("user"))
        current = state.get("current_slug")
        if current and _find(avatars, current) is None:
            raise UnknownAvatarError(current, [a.slug for a in avatars])
        if state.get("pinned") and not current:
            raise ValueError("pinned=True needs current_slug: the avatar the user named.")
        return {"avatars": avatars}

    def after_load(state: SelectionState) -> Literal["keep", "none", "fallback", "kind"]:
        if state.get("pinned"):
            return "keep"
        if not state["avatars"]:
            return "none"
        if decider is None:
            return "fallback"
        return "kind"

    def kind(state: SelectionState) -> SelectionState:
        """First call: does this message need an avatar decision at all?"""
        history = state.get("history") or []
        # The message goes first: with the history first, Kev followed the old topic more often.
        kev_state = {"message": state["message"], "previous_messages": history} if history else state["message"]
        try:
            probs = decider.choose(kev_state, KIND_OPTIONS, KIND_QUESTION)
        except DeciderUnavailable as exc:
            return {"error": f"The avatar router did not answer ({exc})."}
        if history:
            return {"stay": probs["continue"] + probs["small_talk"]}
        # A first message can't continue anything: small talk against a new request only. (Measured on
        # the Kev test messages: requests reach 0.49 at most, small talk other than "ok" 0.80 at least.)
        talk, new = probs["small_talk"], probs["new_request"]
        return {"stay": talk / (talk + new) if talk + new > 0 else 0.0}

    def after_kind(state: SelectionState) -> Literal["keep", "no_avatar", "fallback", "route"]:
        if "error" in state:
            return "fallback"
        if state["stay"] >= settings.stay_threshold:
            return "keep" if state.get("current_slug") else "no_avatar"
        return "route"

    def route(state: SelectionState) -> SelectionState:
        """Second call: which avatar, from the message alone."""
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
        if state.get("pinned"):
            reason, confidence = "Pinned by the user, so it stays (not scored).", None
        elif probs is None:
            reason = f"The message continues the conversation (p = {state['stay']:.2f}), so the current avatar stays."
            confidence = None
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
        return {"result": _use(avatar, reason, confidence, switched=False, user=state.get("user"))}

    def switch(state: SelectionState) -> SelectionState:
        probs = state["probs"]
        best = _best(state)
        avatar = _find(state["avatars"], best)
        current = state.get("current_slug")
        if current is None:
            reason = f"Best fit for this message ({probs[best]:.2f})."
        else:
            reason = f"Clearly a better fit than '{current}' ({probs[best]:.2f} against {probs[current]:.2f})."
        return {"result": _use(avatar, reason, probs[best], switched=current is not None, user=state.get("user"))}

    def none(state: SelectionState) -> SelectionState:
        probs = state.get("probs")
        if probs is None:
            reason = "The avatar library is empty."
        else:
            bar = _none_bar(settings, state.get("current_slug"))
            reason = f"No avatar fits this message (p(none) = {probs[NONE_OPTION]:.2f}, threshold {bar:.2f})."
        return {"result": Resolution(status="none_fits", reason=reason, index=render_index(state["avatars"]), next=NEXT_NONE_FITS)}

    def no_avatar(state: SelectionState) -> SelectionState:
        reason = f"Small talk or a reaction, and no avatar yet (p = {state['stay']:.2f})."
        return {"result": Resolution(status="no_avatar", reason=reason, next=NEXT_NO_AVATAR)}

    def fallback(state: SelectionState) -> SelectionState:
        reason = state.get("error") or "The avatar router is not configured (AVATARS_DECIDER_URL is empty)."
        return {"result": Resolution(status="fallback", reason=reason)}

    graph = StateGraph(SelectionState)
    nodes = [
        ("load", load),
        ("kind", kind),
        ("route", route),
        ("keep", keep),
        ("switch", switch),
        ("none", none),
        ("no_avatar", no_avatar),
        ("fallback", fallback),
    ]
    for name, node in nodes:
        graph.add_node(name, node)
    graph.add_edge(START, "load")
    graph.add_conditional_edges("load", after_load)
    graph.add_conditional_edges("kind", after_kind)
    graph.add_conditional_edges("route", decide)
    for name in ("keep", "switch", "none", "no_avatar", "fallback"):
        graph.add_edge(name, END)
    return graph.compile()


def _none_bar(settings: Settings, current: str | None) -> float:
    """Leaving a current avatar for "none" is a switch too, so it needs the switch margin on top.

    The second call sees the message alone: a follow-up the first call missed ("and the tests?")
    can look like it fits nothing. The extra margin keeps it on the current avatar.
    """
    return settings.none_threshold + (settings.switch_margin if current else 0.0)


def _best(state: SelectionState) -> str:
    probs = state["probs"]
    return max((a.slug for a in state["avatars"]), key=lambda slug: probs[slug])


def _use(avatar: Avatar, reason: str, confidence: float | None, switched: bool, user: str | None) -> Resolution:
    return Resolution(
        status="use",
        slug=avatar.slug,
        profile=render_profile(avatar, repo.list_memories(avatar.slug, user)),  # the user's notes: never cached
        reason=reason,
        confidence=None if confidence is None else round(confidence, 4),
        switched=switched,
    )
