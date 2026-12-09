"""Checks for the notebook's exercises. Each prints a short message: what passed, or what to look at."""
from __future__ import annotations

import functools
import math

from . import golden as G


def _shows(fn):
    """Print the message (and return nothing, so a notebook shows it once)."""
    @functools.wraps(fn)
    def wrapper(*a, **k) -> None:
        print(fn(*a, **k))
    return wrapper


# (reply, facts) -> share of facts found
FACT_CASES = [
    ("Your refund of ₹1,240 is started. Paid by card, it reaches you within 5-7 working days.",
     ["₹1,240", "5-7 working days"], 1.0),
    ("Your refund of ₹1,240 has been started and will reach you soon.", ["₹1,240", "5-7 working days"], 0.5),
    ("Order TX-48211 is On The Way. It should reach you in about 18 minutes.", ["18 minutes", "on the way"], 1.0),
    ("Sorry about the mix-up!", ["masala dosa", "₹120", "photo"], 0.0),
    ("Please send a PHOTO and I'll refund ₹120 for the masala dosa.", ["masala dosa", "₹120", "photo"], 1.0),
]


@_shows
def check_facts_found(fn) -> str:
    """Exercise 1: facts_found(reply, facts) -> the share of facts in the reply (case doesn't matter)."""
    try:
        got = [fn(r, f) for r, f, _ in FACT_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (r, f, want), g in zip(FACT_CASES, got):
        if g is None or not math.isclose(g, want, abs_tol=1e-9):
            return (f"✗ For {r!r} and facts {f}, the share is {want:g}; you returned {g}. Lower-case both before "
                    "you look, and divide the facts found by the number of facts.")
    return ("✓ All 5 right. 'Will reach you soon' scores 0.5: the customer still doesn't know when. Word overlap "
            "would have scored it well; the facts don't.")


# (step seconds, what each step waits for) -> when the last step ends
FINISH_CASES = [
    ({"a": 1.0, "b": 2.0, "c": 0.5}, {"a": [], "b": ["a"], "c": ["b"]}, 3.5),
    ({"a": 1.0, "b": 2.0, "c": 0.5}, {"a": [], "b": [], "c": ["a", "b"]}, 2.5),
    ({"gw": 0.06, "order": 0.35, "intent": 0.25, "maps": 0.45, "reply": 1.0},
     {"gw": [], "order": ["gw"], "intent": ["gw"], "maps": ["order", "intent"], "reply": ["maps"]}, 1.86),
    ({"a": 3.0, "b": 0.2}, {"a": [], "b": []}, 3.0),
]


@_shows
def check_finish_time(fn) -> str:
    """Exercise 2: finish_time(takes, needs) -> seconds until the last step ends."""
    try:
        got = [fn(dict(t), dict(n)) for t, n, _ in FINISH_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (t, n, want), g in zip(FINISH_CASES, got):
        if g is None or not math.isclose(g, want, abs_tol=1e-6):
            return (f"✗ For {t} with {n}, the last step ends at {want:g} s; you returned {g}. A step starts when "
                    "the LAST thing it waits for has ended (0 if it waits for nothing).")
    return "✓ All 4 right. The total is the longest chain of waiting, not the sum of the steps."


# values -> p95 (nearest rank: the value at position ceil(0.95 × n) in sorted order)
P95_CASES = [(list(range(1, 101)), 95), ([2.0] * 19 + [9.0], 2.0), ([2.0] * 18 + [9.0, 9.5], 9.0),
             ([5.0, 1.0, 3.0, 2.0, 4.0], 5.0), ([1.2], 1.2)]


@_shows
def check_p95(fn) -> str:
    """Exercise 3: p95(values) -> the nearest-rank 95th percentile."""
    try:
        got = [fn(list(v)) for v, _ in P95_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (v, want), g in zip(P95_CASES, got):
        if g is None or not math.isclose(g, want, abs_tol=1e-9):
            return (f"✗ p95 of {v[:8]}{'…' if len(v) > 8 else ''} ({len(v)} values) is {want:g}; you returned {g}. "
                    "Sort them, then take the value at position ceil(0.95 × n), counting from 1.")
    return ("✓ All 5 right. One slow chat in 20 doesn't move the p95; two do. The average of the third case is "
            "2.7 s and looks fine; 1 customer in 10 waited 9 s.")


def reference_facts_found(reply, facts):
    t = G.norm(reply)
    return sum(G.norm(f) in t for f in facts) / len(facts)


def reference_finish_time(takes, needs):
    end = {}
    for step in takes:
        end[step] = max((end[n] for n in needs[step]), default=0.0) + takes[step]
    return max(end.values())


def reference_p95(values):
    v = sorted(values)
    return v[math.ceil(0.95 * len(v)) - 1]
