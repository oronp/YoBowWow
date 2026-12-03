"""Routing quality against a real Kev server. Skipped unless one answers (`make decider`).

    AVATARS_KEV_TEST_URL=http://127.0.0.1:8008 uv run pytest tests/test_selector_kev.py -s

"tuned" are the messages the thresholds were first chosen on; "held_out" were written afterwards.
The first held-out run moved the none threshold from 0.39 to 0.40 (one message, "What does yield
do", sat at 0.396), so held_out is no longer fully unseen. The thresholds are the defaults in
selector/config.py.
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

# (message, current avatar, expected avatar)
FOLLOW_UPS = {
    "tuned": [
        ("ok, and are the tests fine for that?", "security-reviewer", "security-reviewer"),
        ("and what about the logout function?", "security-reviewer", "security-reviewer"),
        ("now do the same for orders.py", "boris", "boris"),
        ("still failing after your change", "bug-fixer", "bug-fixer"),
        ("can you give another example?", "explainer", "explainer"),
        ("what about the licensing of each?", "researcher", "researcher"),
        ("Explain like I'm new: what is an f-string?", "security-reviewer", "explainer"),
        ("is shop/auth.py safe against brute force?", "boris", "security-reviewer"),
        ("I'm getting a TypeError in cart.py line 40", "explainer", "bug-fixer"),
        ("Write a haiku celebrating our release", "boris", "none_fits"),
    ],
    "held_out": [
        ("and the admin endpoints?", "security-reviewer", "security-reviewer"),
        ("what about the other failing test?", "bug-fixer", "bug-fixer"),
        ("also add it to the API", "boris", "boris"),
        ("why is that?", "explainer", "explainer"),
        ("Add a /metrics endpoint", "explainer", "boris"),
        ("Write a limerick about Mondays", "boris", "none_fits"),
    ],
}


def _pick(message, current=None):
    settings = load_settings()
    result = resolve(message, current, decider=KevDecider(URL, timeout=30), settings=settings)
    return result.slug if result.status == "use" else result.status


@pytest.mark.parametrize("split", ["tuned", "held_out"])
def test_routing_quality(split):
    misses = []

    def score(cases):
        correct = 0
        for message, current, want in cases:
            got = _pick(message, current)
            correct += got == want
            if got != want:
                misses.append(f"{message!r}{f' from {current}' if current else ''}: {got} (want {want})")
        return correct

    on = [(m, None, slug) for slug, messages in ON_TOPIC[split].items() for m in messages]
    off = [(m, None, "none_fits") for m in OFF_TOPIC[split]]
    fu = FOLLOW_UPS[split]
    on_ok, off_ok, fu_ok = score(on), score(off), score(fu)
    print(f"\n[{split}] on-topic {on_ok}/{len(on)}, off-topic {off_ok}/{len(off)}, follow-ups {fu_ok}/{len(fu)}")
    print("\n".join("  miss: " + m for m in misses))
    assert on_ok / len(on) >= 0.85
    assert off_ok / len(off) >= 0.75
    assert fu_ok / len(fu) >= 0.8


def test_latency_with_five_avatars():
    decider = KevDecider(URL, timeout=30)
    resolve("warm up", decider=decider)
    times = []
    for _ in range(10):
        start = time.perf_counter()
        resolve("Is the login in shop/auth.py safe?", decider=decider)
        times.append(time.perf_counter() - start)
    times.sort()
    print(f"\nresolve() p50 {times[5] * 1000:.0f} ms, p95 {times[9] * 1000:.0f} ms")
    assert times[9] < 0.15
