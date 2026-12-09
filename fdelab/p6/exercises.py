"""Checks for the notebook's exercises. Each prints a short message: what passed, or what to look at."""
from __future__ import annotations

import functools
import math


def _shows(fn):
    """Print the message (and return nothing, so a notebook shows it once)."""
    @functools.wraps(fn)
    def wrapper(*a, **k) -> None:
        print(fn(*a, **k))
    return wrapper


# Sonnet 5.5's prices (USD per million tokens): input 2.00, output 10.00, cache read 0.10, cache write 1.25 × input.
# (input, cached, written, output) -> USD
PRICE_CASES = [
    ((1000, 0, 0, 0), 0.002),
    ((0, 0, 0, 1000), 0.01),
    ((2750, 6000, 0, 620), 0.0055 + 0.0006 + 0.0062),
    ((2790, 0, 6000, 620), 0.00558 + 0.015 + 0.0062),
    ((8750, 0, 0, 620), 0.0175 + 0.0062),
]


@_shows
def check_price(fn) -> str:
    """Exercise 1: price(input_tokens, cached_tokens, written_tokens, output_tokens) -> USD for one Sonnet request."""
    try:
        got = [fn(*a) for a, _ in PRICE_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (a, want), g in zip(PRICE_CASES, got):
        if g is None or not math.isclose(g, want, rel_tol=1e-6):
            return (f"✗ price{a} should be ${want:.6f}, you returned {g}. Each kind of token has its own rate: input "
                    "2.00, cached 0.10, written 2.00 × 1.25, output 10.00, all per million.")
    return ("✓ All 5 right. A warm cache turns $0.0237 into $0.0123 for the same doubt; a cache that is written and "
            "never read makes it $0.0268, dearer than no cache at all.")


# blocks: (text, changes on every request?) -> the order to send them, and which one carries the cache point
LAYOUT_CASES = [
    [("Today is 2027-02-14 19:42.", True), ("PERSONA", False), ("SYLLABUS", False)],
    [("PERSONA", False), ("Student: Aarav", True), ("SYLLABUS", False), ("Today is …", True)],
    [("PERSONA", False), ("SYLLABUS", False)],
]


@_shows
def check_layout(fn) -> str:
    """Exercise 2: layout(blocks) -> (blocks in the order to send, index of the block that carries cache_control)."""
    try:
        got = [fn(list(b)) for b in LAYOUT_CASES]
    except NotImplementedError:
        return "Write the function first."
    for blocks, g in zip(LAYOUT_CASES, got):
        order, at = g
        stable = [b for b in blocks if not b[1]]
        if sorted(order) != sorted(blocks):
            return f"✗ For {blocks}: send every block exactly once (you sent {order})."
        if [b for b in order[:len(stable)]] != stable:
            return (f"✗ For {blocks}: the blocks that never change must come first, in their original order "
                    f"(you sent {order}).")
        if at != len(stable) - 1:
            return (f"✗ For {blocks}: the cache point goes on the LAST stable block (index {len(stable) - 1}); you "
                    f"put it at {at}. Everything up to it is cached; anything after it may change.")
    return ("✓ All 3 right. Stable first, cache point on the last stable block, then whatever changes. That is the "
            "fix for the cache that never hit.")


# (requests an hour, cache lifetime s, prompt variants) -> hit rate
HIT_CASES = [((3600, 300, 1), 1 - math.exp(-300)), ((480, 300, 48), 1 - math.exp(-480 / 3600 / 48 * 300)),
             ((480, 3600, 48), 1 - math.exp(-480 / 3600 / 48 * 3600)), ((0, 300, 48), 0.0)]


@_shows
def check_hit_rate(fn) -> str:
    """Exercise 3: hit_rate(requests_per_hour, ttl_s, variants) -> share of requests that find the cache warm."""
    try:
        got = [fn(*a) for a, _ in HIT_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (a, want), g in zip(HIT_CASES, got):
        if g is None or not math.isclose(g, want, rel_tol=1e-3, abs_tol=1e-9):
            return (f"✗ hit_rate{a} should be {want:.3f}, you returned {g}. Requests per second for ONE variant is "
                    "requests_per_hour / 3600 / variants; the chance another one came within ttl seconds is "
                    "1 - exp(-rate × ttl).")
    return ("✓ All 4 right. At 3 am, 480 chat requests an hour over 48 prompt variants: about 57% find the cache "
            "warm with a 5-minute lifetime, 100% with an hour.")


def reference_price(input_tokens, cached_tokens, written_tokens, output_tokens) -> float:
    return (input_tokens * 2.00 + cached_tokens * 0.10 + written_tokens * 2.00 * 1.25 + output_tokens * 10.00) / 1e6


def reference_layout(blocks):
    stable = [b for b in blocks if not b[1]]
    changing = [b for b in blocks if b[1]]
    return stable + changing, len(stable) - 1


def reference_hit_rate(requests_per_hour, ttl_s, variants) -> float:
    per_variant = requests_per_hour / 3600 / variants
    return 1 - math.exp(-per_variant * ttl_s)
