from avatar_store import AvatarCreate, repo
from avatar_store.sessions import get_session
from selector import Settings
from selector.decider import KIND_QUESTION, QUESTION
from selector.graph import NONE_OPTION
from selector.session import named_avatar, render_context, resolve_turn

SETTINGS = Settings(decider_url="", timeout=1.0, none_threshold=0.40, switch_margin=0.15)


class FakeDecider:
    """First call: p(small_talk) = stay. Second call: fixed probabilities (anything not listed gets 0).

    Records the state of every first call (states) and of every second call (routed).
    """

    def __init__(self, stay=0.0, **probs):
        self.stay = stay
        self.probs = {k.replace("_", "-") if k != NONE_OPTION else k: v for k, v in probs.items()}
        self.states, self.routed = [], []

    def choose(self, state, criteria, instructions=QUESTION):
        if instructions == KIND_QUESTION:
            self.states.append(state)
            return {"continue": 0.0, "small_talk": self.stay, "new_request": 1 - self.stay}
        self.routed.append(state)
        return {option: self.probs.get(option, 0.0) for option in criteria}


def turn(message, decider, session="s1", user="checker"):
    return resolve_turn(message, session, user, decider=decider, settings=SETTINGS)


def test_first_call_sees_the_message_then_up_to_two_previous_ones():
    decider = FakeDecider(boris=0.9)
    for message in ["add a button", "make it blue", "and a test", "now ship it"]:
        turn(message, decider)
    first, second, third, fourth = decider.states
    assert first == "add a button"
    assert second == {"message": "make it blue", "previous_messages": ["add a button"]}
    assert third == {"message": "and a test", "previous_messages": ["add a button", "make it blue"]}
    assert fourth == {"message": "now ship it", "previous_messages": ["make it blue", "and a test"]}
    assert decider.routed == ["add a button", "make it blue", "and a test", "now ship it"]  # always alone


def test_current_avatar_is_remembered_and_kept_within_the_margin():
    turn("add a button", FakeDecider(boris=0.9))
    assert get_session("checker", "s1").current_slug == "boris"
    result = turn("hmm", FakeDecider(explainer=0.5, boris=0.4))  # wins by less than 0.15
    assert result.slug == "boris" and result.switched is False
    result = turn("what is a closure?", FakeDecider(explainer=0.8, boris=0.1))
    assert result.slug == "explainer" and result.switched is True


def test_naming_an_avatar_pins_it_without_a_model_call():
    decider = FakeDecider(explainer=0.9)
    result = turn("Use Boris for this one", decider)
    assert result.status == "use" and result.slug == "boris" and decider.states == decider.routed == []
    assert turn("what is a closure?", decider).slug == "boris"  # still pinned
    session = get_session("checker", "s1")
    assert session.pinned and session.current_slug == "boris"


def test_naming_another_avatar_repins_and_counts_as_a_switch():
    turn("use boris", FakeDecider())
    result = turn("answer as the security reviewer", FakeDecider())
    assert result.slug == "security-reviewer" and result.switched is True


def test_unpin_lets_the_router_pick_again():
    turn("use boris", FakeDecider())
    result = turn("unpin, what is a closure?", FakeDecider(explainer=0.9))
    assert result.slug == "explainer" and result.switched is True
    assert get_session("checker", "s1").pinned is False


def test_named_avatar_needs_exactly_one_whole_word_match():
    avatars = repo.list_avatars()
    assert named_avatar("Ask the Bug Fixer", avatars).slug == "bug-fixer"
    assert named_avatar("bug-fixer please", avatars).slug == "bug-fixer"
    assert named_avatar("boris or the explainer?", avatars) is None  # two: ambiguous
    assert named_avatar("fix this bug", avatars) is None
    assert named_avatar("borish", avatars) is None


def test_none_fits_clears_the_current_avatar():
    turn("add a button", FakeDecider(boris=0.9))
    result = turn("write me a haiku", FakeDecider(none_fits=0.9))
    assert result.status == "none_fits" and "<avatar-none>" in render_context(result)
    assert get_session("checker", "s1").current_slug is None


def test_fallback_keeps_the_saved_avatar():
    turn("add a button", FakeDecider(boris=0.9))
    result = turn("and tests", None)  # no router configured
    assert result.status == "fallback"
    session = get_session("checker", "s1")
    assert session.current_slug == "boris" and session.recent_messages == ["add a button", "and tests"]


def test_a_deleted_or_hidden_current_avatar_is_forgotten():
    turn("add a button", FakeDecider(boris=0.9), user="alice")
    result = turn("what is a closure?", FakeDecider(explainer=0.9), user="bob")  # bob's own session
    assert result.switched is False
    assert get_session("bob", "s1").current_slug == "explainer"
    assert get_session("alice", "s1").current_slug == "boris"


def test_an_archived_pinned_avatar_is_forgotten():
    repo.create_avatar(
        AvatarCreate(name="Release Poet", when_to_use="Release notes.", stance="s", voice="v", cares_about=["c"]),
        owner="checker",
    )
    turn("use the release poet", FakeDecider())
    assert get_session("checker", "s1").current_slug == "release-poet"
    repo.set_archived("release-poet", "checker", archived=True)
    result = turn("add a button", FakeDecider(boris=0.9))
    assert result.slug == "boris" and result.switched is False
    session = get_session("checker", "s1")
    assert session.current_slug == "boris" and session.pinned is False


def test_no_session_id_is_stateless():
    decider = FakeDecider(boris=0.9)
    turn("add a button", decider, session=None)
    turn("and tests", decider, session=None)
    assert decider.states == ["add a button", "and tests"]


def test_follow_up_keeps_the_avatar_and_small_talk_alone_gets_none():
    turn("add a button", FakeDecider(boris=0.9))
    assert turn("explain more", FakeDecider(stay=0.8, explainer=0.9)).slug == "boris"
    assert get_session("checker", "s1").current_slug == "boris"
    hello = turn("hi", FakeDecider(stay=0.9), session="s2")
    assert hello.status == "no_avatar" and render_context(hello).startswith("<no-avatar>")
    assert get_session("checker", "s2").current_slug is None


def test_use_context_carries_the_profile():
    context = render_context(turn("use boris", FakeDecider()))
    assert context.startswith('<avatar slug="boris" switched="false">')
    assert "## Stance" in context and context.endswith("</avatar>")
