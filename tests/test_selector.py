import httpx
import pytest

from avatar_store import AvatarCreate, repo
from selector import DeciderUnavailable, KevDecider, Settings, UnknownAvatarError, resolve
from selector.decider import KIND_QUESTION, QUESTION
from selector.graph import NONE_OPTION

SETTINGS = Settings(decider_url="", timeout=1.0, none_threshold=0.39, switch_margin=0.15)
SEEDS = ["security-reviewer", "bug-fixer", "explainer", "researcher", "boris"]


class FakeDecider:
    """First call: p(small_talk) = stay. Second call: fixed probabilities, anything not listed gets 0."""

    def __init__(self, stay=0.0, **probs):
        self.stay = stay
        self.probs = {k.replace("_", "-") if k != NONE_OPTION else k: v for k, v in probs.items()}
        self.kinds = []  # the state of every first call
        self.calls = []  # (state, criteria) of every second call

    def choose(self, state, criteria, instructions=QUESTION):
        if instructions == KIND_QUESTION:
            self.kinds.append(state)
            return {"continue": 0.0, "small_talk": self.stay, "new_request": 1 - self.stay}
        self.calls.append((state, criteria))
        return {option: self.probs.get(option, 0.0) for option in criteria}


class BrokenDecider:
    def choose(self, state, criteria, instructions=QUESTION):
        raise DeciderUnavailable("ConnectError: refused")


def run(message="hi", current=None, pinned=False, decider=None):
    return resolve(message, current, pinned, decider=decider, settings=SETTINGS)


def test_pinned_keeps_current_without_calling_the_model():
    decider = FakeDecider(boris=0.9)
    result = run(current="explainer", pinned=True, decider=decider)
    assert result.status == "use" and result.slug == "explainer"
    assert result.switched is False and result.confidence is None
    assert "## Stance" in result.profile
    assert decider.kinds == [] and decider.calls == []


def test_pinned_needs_a_known_current_slug():
    with pytest.raises(UnknownAvatarError, match="Known slugs: security-reviewer"):
        run(current="nope", pinned=True, decider=FakeDecider())
    with pytest.raises(ValueError, match="needs current_slug"):
        run(pinned=True, decider=FakeDecider())


def test_no_current_picks_the_best_fit():
    result = run(decider=FakeDecider(security_reviewer=0.7, boris=0.2, none_fits=0.1))
    assert result.status == "use" and result.slug == "security-reviewer"
    assert result.switched is False and result.confidence == 0.7


def test_keeps_current_when_another_wins_by_less_than_the_margin():
    result = run(current="boris", decider=FakeDecider(explainer=0.45, boris=0.35, none_fits=0.2))
    assert result.status == "use" and result.slug == "boris" and result.switched is False
    assert "switch margin" in result.reason


def test_switches_when_another_wins_by_the_margin():
    result = run(current="boris", decider=FakeDecider(explainer=0.6, boris=0.2, none_fits=0.2))
    assert result.status == "use" and result.slug == "explainer" and result.switched is True


def test_keeps_current_when_it_is_still_best():
    result = run(current="bug-fixer", decider=FakeDecider(bug_fixer=0.8, none_fits=0.2))
    assert result.slug == "bug-fixer" and result.switched is False


def test_none_fits_at_or_above_the_threshold():
    result = run(decider=FakeDecider(boris=0.3, none_fits=0.39))
    assert result.status == "none_fits"
    assert result.slug is None and "create-avatar" in result.next
    assert "boris · " in result.index
    assert run(decider=FakeDecider(boris=0.4, none_fits=0.38)).slug == "boris"


def test_leaving_a_current_avatar_for_none_needs_the_switch_margin_too():
    vague_follow_up = FakeDecider(explainer=0.1, none_fits=0.5)  # 0.5 < 0.39 + 0.15
    result = run(current="explainer", decider=vague_follow_up)
    assert result.status == "use" and result.slug == "explainer" and result.switched is False
    clearly_off_topic = FakeDecider(boris=0.1, none_fits=0.6)
    assert run(current="boris", decider=clearly_off_topic).status == "none_fits"


def test_request_lists_every_avatar_plus_none():
    decider = FakeDecider(boris=1.0)
    run("add a button", decider=decider)
    ((message, criteria),) = decider.calls  # the second call
    assert message == "add a button"
    assert list(criteria) == [*SEEDS, NONE_OPTION]
    assert criteria["boris"] == repo.get_avatar("boris").when_to_use


def test_first_call_sees_the_history_and_the_second_the_message_alone():
    decider = FakeDecider(boris=1.0)
    resolve("and the tests?", decider=decider, settings=SETTINGS, history=["add a button", "make it blue"])
    (state,) = decider.kinds
    assert state == {"message": "and the tests?", "previous_messages": ["add a button", "make it blue"]}
    assert list(state) == ["message", "previous_messages"]  # order matters to Kev: the new message first
    ((routed, _),) = decider.calls
    assert routed == "and the tests?"


def test_first_call_without_history_sees_the_message_alone():
    decider = FakeDecider(boris=1.0)
    run("add a button", decider=decider)
    assert decider.kinds == ["add a button"]


def test_continuing_message_keeps_the_current_avatar_without_a_second_call():
    decider = FakeDecider(stay=0.7, explainer=1.0)
    result = run("explain more", current="security-reviewer", decider=decider)
    assert result.status == "use" and result.slug == "security-reviewer" and result.switched is False
    assert "continues the conversation" in result.reason and result.confidence is None
    assert decider.calls == []


def test_small_talk_without_an_avatar_is_no_avatar():
    decider = FakeDecider(stay=0.9, boris=1.0)
    result = run("hi", decider=decider)
    assert result.status == "no_avatar" and result.slug is None
    assert "don't offer to create one" in result.next
    assert decider.calls == []


def test_below_the_stay_threshold_the_second_call_decides():
    decider = FakeDecider(stay=0.59, explainer=0.9)  # threshold 0.60
    result = run("what is a closure?", current="boris", decider=decider)
    assert result.slug == "explainer" and result.switched is True
    assert len(decider.calls) == 1


def test_new_avatars_are_scored_right_away():
    repo.create_avatar(
        AvatarCreate(name="Release Poet", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]),
        origin="agent",
    )
    decider = FakeDecider(release_poet=0.9)
    assert run(decider=decider).slug == "release-poet"


def test_only_the_users_avatars_are_scored():
    repo.create_avatar(
        AvatarCreate(name="Release Poet", when_to_use="Release notes", stance="s", voice="v", cares_about=["c"]),
        origin="user",
        owner="alice",
    )
    decider = FakeDecider()
    resolve("hi", decider=decider, settings=SETTINGS, user="bob")
    resolve("hi", decider=decider, settings=SETTINGS, user="alice")
    (_, bob), (_, alice) = decider.calls
    assert "release-poet" not in bob and "release-poet" in alice


def test_no_decider_is_fallback():
    result = run()
    assert result.status == "fallback" and "not configured" in result.reason
    assert result.slug is None and result.index is None and result.next is None


def test_decider_failure_is_fallback():
    result = run(current="boris", decider=BrokenDecider())
    assert result.status == "fallback" and "ConnectError" in result.reason


def test_second_call_failure_is_fallback():
    class FailsSecond(FakeDecider):
        def choose(self, state, criteria, instructions=QUESTION):
            if instructions == QUESTION:
                raise DeciderUnavailable("ReadTimeout")
            return super().choose(state, criteria, instructions)

    result = run(current="boris", decider=FailsSecond())
    assert result.status == "fallback" and "ReadTimeout" in result.reason


def test_empty_library_is_none_fits_without_a_model_call(monkeypatch):
    monkeypatch.setattr(repo, "list_avatars", lambda user=None: [])
    decider = FakeDecider()
    result = run(decider=decider)
    assert result.status == "none_fits" and "empty" in result.reason
    assert decider.kinds == [] and decider.calls == []


def test_default_decider_follows_the_env(monkeypatch):
    monkeypatch.setenv("AVATARS_DECIDER_URL", "")
    assert resolve("hi").status == "fallback"
    monkeypatch.setenv("AVATARS_DECIDER_URL", "http://127.0.0.1:9")  # nothing listens on the discard port
    monkeypatch.setenv("AVATARS_DECIDER_TIMEOUT", "0.5")
    result = resolve("hi")
    assert result.status == "fallback" and "did not answer" in result.reason


def _kev(handler):
    """An httpx client that answers with handler instead of the network."""
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_kev_decider_request_and_response():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["body"] = request.read()
        return httpx.Response(200, json={"answers": {"q": {"probabilities": {"a": 0.25, "b": 0.75}}}})

    probs = KevDecider("http://kev.local/", timeout=1, client=_kev(handler)).choose("msg", {"a": "A", "b": "B"})
    assert probs == {"a": 0.25, "b": 0.75}
    assert seen["url"] == "http://kev.local/v1/systemone"
    body = seen["body"].replace(b" ", b"")
    assert b'"type":"choice"' in body and QUESTION.replace(" ", "").encode() in body


@pytest.mark.parametrize(
    "response",
    [httpx.Response(500, text="boom"), httpx.Response(200, json={"answers": {}}), httpx.Response(200, text="not json")],
)
def test_kev_decider_bad_responses_raise_unavailable(response):
    with pytest.raises(DeciderUnavailable):
        KevDecider("http://kev.local", timeout=1, client=_kev(lambda request: response)).choose("msg", {"a": "A"})


def test_profile_carries_only_this_users_notes():
    repo.add_memory("explainer", "alice", "Use one analogy at most.")
    alice = resolve("hi", "explainer", True, user="alice", decider=FakeDecider(), settings=SETTINGS)
    bob = resolve("hi", "explainer", True, user="bob", decider=FakeDecider(), settings=SETTINGS)
    assert "Use one analogy at most." in alice.profile
    assert "Use one analogy at most." not in bob.profile
