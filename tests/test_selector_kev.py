"""Routing quality against a real Kev server. Skipped unless one answers (`make decider`).

    AVATARS_KEV_TEST_URL=http://127.0.0.1:8008 uv run pytest tests/test_selector_kev.py -s

"tuned" are the messages the thresholds were first chosen on; "held_out" were written afterwards.
The first held-out run moved the none threshold from 0.39 to 0.40 (one message, "What does yield
do", sat at 0.396), so held_out is no longer fully unseen. The stay threshold (0.60) was chosen on
CONVERSATIONS["tuned"]; CONVERSATIONS["held_out"] had not been run before. The thresholds are the
defaults in selector/config.py.
"""

import os
import time

import httpx
import pytest

from selector import KevDecider, load_settings, resolve

URL = os.environ.get("AVATARS_KEV_TEST_URL", "http://127.0.0.1:8008")


def _kev_up() -> bool:
    try:
        httpx.post(URL + "/v1/systemone", json={"state": "x", "questions": {}}, timeout=3)
        return True
    except httpx.HTTPError:
        return False


# Never in CI (GitHub Actions sets CI): there is no model server there.
pytestmark = pytest.mark.skipif(
    bool(os.environ.get("CI")) or not _kev_up(), reason=f"no Kev server at {URL} (run make decider), or running in CI"
)

ON_TOPIC = {
    "tuned": {
        "security-reviewer": [
            "Is the login in shop/auth.py safe?",
            "Can someone inject SQL through the username field here?",
            "We store the API key in config.py, is that a problem?",
            "Review this file upload handler for vulnerabilities",
            "Should I worry about this new npm dependency we added?",
            "How are session tokens handled in auth.py, can they be stolen?",
        ],
        "bug-fixer": [
            "The bulk discount in shop/cart.py sometimes doesn't apply",
            "I'm getting KeyError: 'price' when I checkout",
            "test_cart_total fails since yesterday, fix it",
            "The app crashes on startup with a segfault",
            "Totals are off by one cent for some orders",
            "Why does this function return None instead of the list?",
        ],
        "explainer": [
            "Explain like I'm new: what is an f-string?",
            "What is a closure in Python?",
            "How does async/await actually work under the hood?",
            "Can you walk me through what cart.py does?",
            "What does the error 'maximum recursion depth exceeded' mean?",
            "Explain dependency injection simply",
        ],
        "researcher": [
            "Should we use SQLAlchemy or plain sqlite3 for this project?",
            "What's the current recommended way to do auth in FastAPI?",
            "Which Python HTTP client is best today: httpx, requests or aiohttp?",
            "What's the right way to structure a monorepo with Python and React?",
            "Is Pydantic v1 still supported, or must we migrate?",
            "Compare Celery and RQ for background jobs",
        ],
        "boris": [
            "Add a remove_item method to the cart",
            "Build a /health endpoint",
            "Refactor auth.py to use a User dataclass",
            "Write a CLI that prints the cart total",
            "Add pagination to the products list",
            "Rename get_total to compute_total everywhere",
        ],
    },
    "held_out": {
        "security-reviewer": [
            "Is it OK to log the request headers, including Authorization?",
            "Can a user read another user's orders by changing the id in the URL?",
            "We turned off CSRF protection on the checkout form. Risky?",
        ],
        "bug-fixer": [
            "Checkout returns a 500 since this morning's deploy",
            "The cart total shows NaN when the cart is empty",
            "pytest hangs forever on test_orders",
        ],
        "explainer": [
            "What's the difference between a list and a tuple?",
            "How do Python decorators work?",
            "What does yield do in a function?",
        ],
        "researcher": [
            "FastAPI or Flask for a small internal API, which is the better choice today?",
            "Which ORM should we pick for async Postgres?",
            "Should we use Poetry or uv for packaging?",
        ],
        "boris": [
            "Add a discount code field to checkout",
            "Create a Dockerfile for this app",
            "Add type hints to auth.py",
        ],
    },
}

OFF_TOPIC = {
    "tuned": [
        "Write a haiku celebrating our release",
        "Give me a recipe for vegan lasagna",
        "Draft a tweet announcing v2.0",
        "Help me write a birthday message for my coworker",
        "Translate this paragraph into French",
        "What should I name my startup?",
        "Write release notes for the marketing blog in a fun tone",
        "Plan a team offsite agenda",
    ],
    "held_out": [
        "Write a limerick about Mondays",
        "Suggest a name for our team's Slack channel",
        "Summarize the plot of Hamlet",
        "What's a good gift for my manager?",
    ],
}

# A conversation turn: (previous message, message, current avatar, expected). "previous" None: a first message.
# The session always has the previous messages, so every message with a current avatar comes with one.
NO = "no_avatar"
CONVERSATIONS = {
    # The follow-ups first measured without history (Kev saw only the message), now with their previous message,
    # plus the cases written for the two-call design. AVATARS_STAY_THRESHOLD (0.60) was chosen on this set.
    "tuned": {
        "follow-up": [
            ("Is the login in shop/auth.py safe?", "ok, and are the tests fine for that?", "security-reviewer", "security-reviewer"),
            ("Is the login in shop/auth.py safe?", "and what about the logout function?", "security-reviewer", "security-reviewer"),
            ("Add a remove_item method to the cart", "now do the same for orders.py", "boris", "boris"),
            ("test_cart_total fails since yesterday, fix it", "still failing after your change", "bug-fixer", "bug-fixer"),
            ("What is a closure in Python?", "can you give another example?", "explainer", "explainer"),
            ("Compare Celery and RQ for background jobs", "what about the licensing of each?", "researcher", "researcher"),
            ("Can a user read another user's orders by changing the id in the URL?", "and the admin endpoints?", "security-reviewer", "security-reviewer"),
            ("pytest hangs forever on test_orders", "what about the other failing test?", "bug-fixer", "bug-fixer"),
            ("Add a discount code field to checkout", "also add it to the API", "boris", "boris"),
            ("How do Python decorators work?", "why is that?", "explainer", "explainer"),
            ("Add pagination to the products list", "make the page size configurable", "boris", "boris"),
            ("The app crashes on startup with a segfault", "here's the stack trace: Segmentation fault in libssl.so", "bug-fixer", "bug-fixer"),
            ("How does async/await actually work under the hood?", "so what's an event loop then?", "explainer", "explainer"),
            ("Which ORM should we pick for async Postgres?", "and which one has better docs?", "researcher", "researcher"),
            ("Review this file upload handler for vulnerabilities", "what about the size limit?", "security-reviewer", "security-reviewer"),
            ("Rename get_total to compute_total everywhere", "thanks, now run the tests", "boris", "boris"),
            ("What is a closure in Python?", "I still don't get it", "explainer", "explainer"),
            ("Add a remove_item method to the cart", "yes, go ahead", "boris", "boris"),
            ("Is the login in shop/auth.py safe?", "explain more", "security-reviewer", "security-reviewer"),
            ("What is a closure in Python?", "how can we see it in our code?", "explainer", "explainer"),
            ("Add pagination to the products list", "explain more about what you changed", "boris", "boris"),
            ("The bulk discount in shop/cart.py sometimes doesn't apply", "where exactly does that happen?", "bug-fixer", "bug-fixer"),
            ("Should we use SQLAlchemy or plain sqlite3 for this project?", "show me how it would look in our code", "researcher", "researcher"),
        ],
        "small talk": [
            ("Add a remove_item method to the cart", "thanks!", "boris", "boris"),
            ("What is a closure in Python?", "great, thank you so much", "explainer", "explainer"),
            ("Is the login in shop/auth.py safe?", "ok cool", "security-reviewer", "security-reviewer"),
            ("test_cart_total fails since yesterday, fix it", "bye", "bug-fixer", "bug-fixer"),
            ("Compare Celery and RQ for background jobs", "how are you today?", "researcher", "researcher"),
            (None, "hi", None, NO),
            (None, "how are you?", None, NO),
            (None, "thanks", None, NO),
            (None, "good morning!", None, NO),
        ],
        "new request": [
            ("Is the login in shop/auth.py safe?", "Explain like I'm new: what is an f-string?", "security-reviewer", "explainer"),
            ("Add a remove_item method to the cart", "is shop/auth.py safe against brute force?", "boris", "security-reviewer"),
            ("What is a closure in Python?", "I'm getting a TypeError in cart.py line 40", "explainer", "bug-fixer"),
            ("Add a remove_item method to the cart", "Write a haiku celebrating our release", "boris", "none_fits"),
            ("How do Python decorators work?", "Add a /metrics endpoint", "explainer", "boris"),
            ("Create a Dockerfile for this app", "Write a limerick about Mondays", "boris", "none_fits"),
            ("Add a login endpoint to auth.py", "is this safe against brute force?", "boris", "security-reviewer"),
            ("Add a /health endpoint", "Explain like I'm 10 how that endpoint works", "boris", "explainer"),
            ("What is a closure in Python?", "Add a cache decorator to get_total using a closure", "explainer", "boris"),
            ("test_cart_total fails since yesterday, fix it", "Should we switch from unittest to pytest?", "bug-fixer", "researcher"),
            ("Compare Celery and RQ for background jobs", "Set up RQ with a worker for the email job", "researcher", "boris"),
            ("Explain dependency injection simply", "Write a recipe for vegan lasagna", "explainer", "none_fits"),
            ("Add pagination to the products list", "Draft a tweet announcing v2.0", "boris", "none_fits"),
        ],
    },
    # Written after the threshold was chosen, and not looked at before this test first ran.
    "held_out": {
        "follow-up": [
            ("Add a /health endpoint", "can you make it return the version too?", "boris", "boris"),
            ("Is it OK to log the request headers, including Authorization?", "what should we log instead?", "security-reviewer", "security-reviewer"),
            ("Checkout returns a 500 since this morning's deploy", "here is the log: KeyError 'currency'", "bug-fixer", "bug-fixer"),
            ("What's the difference between a list and a tuple?", "and when would I pick a tuple?", "explainer", "explainer"),
            ("Should we use Poetry or uv for packaging?", "how hard is migrating from Poetry?", "researcher", "researcher"),
            ("Refactor auth.py to use a User dataclass", "now update the tests too", "boris", "boris"),
            ("How does async/await actually work under the hood?", "can you show it with our cart code?", "explainer", "explainer"),
            ("The cart total shows NaN when the cart is empty", "that didn't fix it", "bug-fixer", "bug-fixer"),
        ],
        "small talk": [
            ("Add type hints to auth.py", "perfect, thanks", "boris", "boris"),
            ("How do Python decorators work?", "nice, got it", "explainer", "explainer"),
            ("We turned off CSRF protection on the checkout form. Risky?", "good night", "security-reviewer", "security-reviewer"),
            (None, "hey", None, NO),
            (None, "thank you", None, NO),
            (None, "good evening", None, NO),
        ],
        "new request": [
            ("Add a /health endpoint", "Is our password hashing strong enough?", "boris", "security-reviewer"),
            ("What is a closure in Python?", "pytest hangs forever on test_orders, fix it", "explainer", "bug-fixer"),
            ("Is the login in shop/auth.py safe?", "Add a remove_item method to the cart", "security-reviewer", "boris"),
            ("Explain dependency injection simply", "Which logging library should we use today?", "explainer", "researcher"),
            ("Rename get_total to compute_total everywhere", "Write a poem about our team", "boris", "none_fits"),
            ("The bulk discount in shop/cart.py sometimes doesn't apply", "What's a good name for my cat?", "bug-fixer", "none_fits"),
            ("Compare Celery and RQ for background jobs", "What is a generator in Python?", "researcher", "explainer"),
            ("Add pagination to the products list", "the login page crashes with a TypeError", "boris", "bug-fixer"),
        ],
    },
}

# Minimum share right, per group of CONVERSATIONS. First runs: tuned follow-up 22/23, small talk 9/9, new
# request 9/13; held_out follow-up 5/8, small talk 6/6, new request 8/8. The first call is sure about small
# talk (0.65-0.96 on held_out) but not about follow-ups (0.35-0.62): most follow-ups are kept by the second
# call's switch margin instead. Off-topic requests mid-conversation often stay on a coding avatar.
CONVERSATION_BARS = {"follow-up": 0.6, "small talk": 0.85, "new request": 0.6}


def _pick(message, current=None, history=()):
    settings = load_settings()
    result = resolve(message, current, decider=KevDecider(URL, timeout=30), settings=settings, history=list(history))
    return result.slug if result.status == "use" else result.status


@pytest.mark.parametrize("split", ["tuned", "held_out"])
def test_routing_quality(split):
    """First messages of a conversation: no history, no current avatar."""
    misses = []

    def score(cases):
        correct = 0
        for message, want in cases:
            got = _pick(message)
            correct += got == want
            if got != want:
                misses.append(f"{message!r}: {got} (want {want})")
        return correct

    on = [(m, slug) for slug, messages in ON_TOPIC[split].items() for m in messages]
    off = [(m, "none_fits") for m in OFF_TOPIC[split]]
    on_ok, off_ok = score(on), score(off)
    print(f"\n[{split}] on-topic {on_ok}/{len(on)}, off-topic {off_ok}/{len(off)}")
    print("\n".join("  miss: " + m for m in misses))
    assert on_ok / len(on) >= 0.85
    assert off_ok / len(off) >= 0.75


@pytest.mark.parametrize("split", ["tuned", "held_out"])
def test_conversation_quality(split):
    """Later messages: the first call keeps follow-ups and small talk, the second routes new requests."""
    misses, line = [], []
    for group, cases in CONVERSATIONS[split].items():
        correct = 0
        for previous, message, current, want in cases:
            got = _pick(message, current, [previous] if previous else [])
            correct += got == want
            if got != want:
                misses.append(f"[{group}] {message!r}{f' from {current}' if current else ''}: {got} (want {want})")
        line.append(f"{group} {correct}/{len(cases)}")
        assert correct / len(cases) >= CONVERSATION_BARS[group], f"{group}: {correct}/{len(cases)}\n" + "\n".join(misses)
    print(f"\n[{split}] " + ", ".join(line))
    print("\n".join("  miss: " + m for m in misses))


def test_latency_with_five_avatars():
    """A new request takes both calls; a follow-up only the first."""
    decider = KevDecider(URL, timeout=30)
    resolve("warm up", decider=decider)
    times = []
    for _ in range(10):
        start = time.perf_counter()
        resolve("Is the login in shop/auth.py safe?", decider=decider)
        times.append(time.perf_counter() - start)
    times.sort()
    print(f"\nresolve() with both calls: p50 {times[5] * 1000:.0f} ms, p95 {times[9] * 1000:.0f} ms")
    assert times[9] < 0.3
