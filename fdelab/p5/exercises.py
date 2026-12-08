"""Checks for the notebook's exercises. Each prints a short message: what passed, or what to look at."""
from __future__ import annotations

import functools


def _shows(fn):
    """Print the message (and return nothing, so a notebook shows it once)."""
    @functools.wraps(fn)
    def wrapper(*a, **k) -> None:
        print(fn(*a, **k))
    return wrapper


# (answer text, the number a right answer must contain) -> found?
NUMBER_CASES = [
    ("After that it's ₹21 plus GST each.", "21", True),
    ("After that it is Rs. 21 per transaction.", "21", True),
    ("Each one costs Rs21.", "21", True),
    ("You can send up to ₹1,00,000 a day.", "100000", True),
    ("You can send up to 1,00,000 rupees a day.", "100000", True),
    ("The fee is ₹210 a year.", "21", False),             # 21 is inside 210: not the same number
    ("Valid for 121 days.", "21", False),
    ("A 1-year FD earns 6.8% a year.", "6.8", True),
    ("A 1-year FD earns 6.80% a year.", "6.8", True),
    ("A 1-year FD earns 6.6% a year.", "6.8", False),
]


@_shows
def check_has_number(fn) -> str:
    """Exercise 1: has_number(text, value) -> True if the answer contains that number in any common format."""
    try:
        got = [fn(t, v) for t, v, _ in NUMBER_CASES]
    except NotImplementedError:
        return "Write the function first."
    wrong = [(t, v, w, g) for (t, v, w), g in zip(NUMBER_CASES, got) if bool(g) != w]
    if not wrong:
        return (f"✓ All {len(NUMBER_CASES)} right. ₹1,00,000, Rs. 100000 and 6.80% all count; 210 and 121 don't "
                "count as 21. That's the fact check in graders.code().")
    t, v, w, g = wrong[0]
    return (f"✗ {len(wrong)} of {len(NUMBER_CASES)} wrong. First: has_number({t!r}, {v!r}) should be {w}, you "
            f"returned {g}. (Remove commas inside numbers, find whole numbers, compare them as numbers.)")


KAPPA_CASES = [
    ([True] * 8 + [False] * 2, [True] * 8 + [False] * 2, 1.0),
    ([True] * 9 + [False], [True] * 10, 0.0),                       # 90% agreement, and it tells you nothing
    ([True, True, True, False, False, True, False, True], [True, False, True, False, True, True, False, True], 0.4667),
]


@_shows
def check_kappa(fn) -> str:
    """Exercise 2: kappa(human, judge) -> Cohen's kappa for two lists of pass/fail labels."""
    try:
        got = [fn(h, j) for h, j, _ in KAPPA_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (h, j, w), g in zip(KAPPA_CASES, got):
        if g is None or abs(float(g) - w) > 0.01:
            return (f"✗ For {sum(h)}/{len(h)} human passes and {sum(j)}/{len(j)} judge passes, kappa should be {w}; "
                    f"you returned {g}. kappa = (agreement - chance) / (1 - chance), chance = p_h*p_j + "
                    "(1-p_h)*(1-p_j).")
    return ("✓ Right, including the trap: a judge that passes everything agrees 90% of the time with a set that is "
            "90% good, and its kappa is 0. Agreement alone flatters a lazy judge.")


GATE_CASES = [
    ((+1.7, -2.2, +6.1), "SHIP"),     # v1.7: a little better, can't tell for sure: no evidence it is worse
    ((-6.1, -12.8, +0.6), "BLOCK"),   # looks 6 points worse
    ((-1.0, -2.5, -0.2), "BLOCK"),    # only 1 point down, but clearly worse: the whole interval is below 0
    ((-2.9, -8.0, +2.0), "SHIP"),     # within the margin, and not clearly worse
    ((-3.1, -8.0, +2.0), "BLOCK"),
]


@_shows
def check_not_worse(fn) -> str:
    """Exercise 3: not_worse(difference, low, high, margin=3.0) -> 'SHIP' or 'BLOCK'."""
    try:
        got = [fn(*a) for a, _ in GATE_CASES]
    except NotImplementedError:
        return "Write the function first."
    wrong = [(a, w, g) for (a, w), g in zip(GATE_CASES, got) if g != w]
    if not wrong:
        return ("✓ All right. Block if it LOOKS more than 3 points worse, or if it is CLEARLY worse (the whole 95% "
                "interval below zero), even by 1 point.")
    a, w, g = wrong[0]
    return (f"✗ {len(wrong)} of {len(GATE_CASES)} wrong. First: difference {a[0]:+}, interval {a[1]:+} to "
            f"{a[2]:+} should be {w}; you returned {g!r}.")


def reference_has_number(text: str, value: str) -> bool:
    import re
    clean = re.sub(r"(?<=\d),(?=\d)", "", text)
    return float(value) in [float(x) for x in re.findall(r"\d+(?:\.\d+)?", clean)]


def reference_kappa(human, judge) -> float:
    n = len(human)
    agree = sum(h == j for h, j in zip(human, judge)) / n
    ph, pj = sum(human) / n, sum(judge) / n
    chance = ph * pj + (1 - ph) * (1 - pj)
    return 1.0 if chance == 1 else (agree - chance) / (1 - chance)


def reference_not_worse(difference: float, low: float, high: float, margin: float = 3.0) -> str:
    return "SHIP" if difference >= -margin and high > 0 else "BLOCK"
