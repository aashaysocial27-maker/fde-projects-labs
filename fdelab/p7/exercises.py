"""Checks for the notebook's exercises. Each prints a short message: what passed, or what to look at."""
from __future__ import annotations

import functools
import math
import re

from . import assistant as A, serve as S


def _shows(fn):
    """Print the message (and return nothing, so a notebook shows it once)."""
    @functools.wraps(fn)
    def wrapper(*a, **k) -> None:
        print(fn(*a, **k))
    return wrapper


# (layers, kv_heads, head_dim, tokens) -> bytes, at 2 bytes a number
KV_CASES = [((80, 8, 128, 1), 327_680), ((80, 8, 128, 5000), 1_638_400_000), ((32, 8, 128, 1000), 131_072_000),
            ((64, 8, 128, 7400), 1_939_865_600)]


@_shows
def check_kv(fn) -> str:
    """Exercise 1: kv_bytes(layers, kv_heads, head_dim, tokens) -> bytes of KV cache for one request (fp16)."""
    try:
        got = [fn(*a) for a, _ in KV_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (a, want), g in zip(KV_CASES, got):
        if g is None or not math.isclose(g, want, rel_tol=1e-9):
            return (f"✗ kv_bytes{a} should be {want:,}, you returned {g}. Two tensors (K and V) × layers × KV heads × "
                    "head size × 2 bytes, for every token.")
    return ("✓ All 4 right. One 5,000-token question on the 70B model holds 1.6 GB of GPU memory while it is "
            "answered. That, not the weights, is what limits how many questions fit at once.")


# (gpus, params in billions, bytes per parameter, KV GB per request) -> requests in flight
SLOT_CASES = [((4, 70, 2, 1.72), 86), ((4, 70, 1, 1.72), 126), ((2, 70, 2, 1.72), 2), ((1, 70, 2, 1.72), 0),
              ((1, 8, 1, 0.7), 91)]


def _slots(g, p, b, kv):
    free = g * S.GPU_GB * (1 - S.RESERVED) - p * b
    return max(int(free // kv), 0)


@_shows
def check_slots(fn) -> str:
    """Exercise 2: slots(gpus, params_billion, bytes_per_param, kv_gb_per_request) -> questions that fit at once."""
    try:
        got = [fn(*a) for a, _ in SLOT_CASES]
    except NotImplementedError:
        return "Write the function first."
    for (a, _), g in zip(SLOT_CASES, got):
        want = _slots(*a)
        if g != want:
            return (f"✗ slots{a} should be {want}, you returned {g}. Usable memory is 90% of 80 GB a GPU; take the "
                    "weights away (billions × bytes = GB); divide what is left by the KV per request, rounding down; "
                    "never below 0.")
    return ("✓ All 5 right. int8 weights free 70 GB: 40 more questions in flight on the same 4 GPUs. On 2 GPUs at "
            "fp16, the 70B model fits with room for only 2 questions: it 'works' in a demo and falls over at 10:00.")


REDACT_CASES = [
    "Borrower: Rajesh Pawar · A/c 002345671122 · PAN BQZPP7732L · Mobile 99701 22894",
    "Customer AKPPD4821K called from 9822041763 about a/c 002345678901: gold worth ₹2,40,000, 95 days overdue.",
    "No customer data here: gold loans at 9.25%, helpline 1800-233-0101, RTGS from ₹2 lakh.",
]


@_shows
def check_redact(fn) -> str:
    """Exercise 3: redact(text) -> the text with PAN, account and phone numbers replaced by [PAN], [ACCOUNT], [PHONE]."""
    try:
        got = [fn(t) for t in REDACT_CASES]
    except NotImplementedError:
        return "Write the function first."
    for t, g in zip(REDACT_CASES, got):
        if not isinstance(g, str):
            return f"✗ redact should return text, you returned {g!r}."
        left = A.pii_found(g)
        if left:
            return f"✗ Still in the log: {', '.join(left)}. In: {g}"
        for keep in re.findall(r"₹\d[\d,]*\d|\d+ days|9\.25%|1800-233-0101|₹2 lakh", t):
            if keep not in g:
                return f"✗ You removed '{keep}', which isn't customer data. The log needs it to debug the answer."
    if "[PAN]" not in got[0] or "[ACCOUNT]" not in got[0] or "[PHONE]" not in got[0]:
        return "✗ Use the labels [PAN], [ACCOUNT] and [PHONE], so a reader knows what was there."
    return ("✓ All 3 right. The log keeps what you need to debug (amounts, days, rates) and loses what C18 forbids. "
            "Run the same patterns as a nightly scan over every log: it is the alarm in Part 9.")


# The references (what a right answer looks like; the notebook hides them until you've tried).
def reference_kv(layers, kv_heads, head_dim, tokens):
    return 2 * layers * kv_heads * head_dim * 2 * tokens


def reference_slots(gpus, params_billion, bytes_per_param, kv_gb_per_request):
    free = gpus * 80 * 0.9 - params_billion * bytes_per_param
    return max(int(free // kv_gb_per_request), 0)


def reference_redact(text):
    text = re.sub(r"\b[A-Z]{5}\d{4}[A-Z]\b", "[PAN]", text)
    text = re.sub(r"\b\d{12}\b", "[ACCOUNT]", text)
    return re.sub(r"\b[6-9]\d{4} ?\d{5}\b", "[PHONE]", text)
