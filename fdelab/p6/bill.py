"""Learnly's monthly Claude bill, by feature, for any design: where the money goes and what each lever takes out.

The golden set measures quality; this measures money and waiting time on Learnly's real traffic mix (one month,
4 million requests). Token counts per request are averages from Learnly's usage logs (invented for teaching);
prices are llmlab's model cards (December 2026). Haiku counts the same text as about 30% more tokens, and that is
included: a cheaper price per token is not the same as a cheaper answer.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from llmlab import models

from . import tutor as T

USD_INR = 88.0
BATCH_DISCOUNT = 0.5             # the Message Batches API: half price, results within 24 hours (usually much sooner)
LEVEL_MIX = {"easy": 0.45, "medium": 0.35, "hard": 0.20}   # what students actually ask (doubts)
HAIKU_SHARE = {"none": {"easy": 0, "medium": 0, "hard": 0},
               "topic": {"easy": 0.85, "medium": 0.40, "hard": 0.03},
               "length": {"easy": 0.90, "medium": 0.80, "hard": 0.60}}


@dataclass(frozen=True)
class Feature:
    key: str
    label: str
    per_month: int
    stable: int              # tokens the same for everyone using it (persona, syllabus, rubric, chapter notes)
    own: int                 # tokens of this request (question, student's answer, the previous reply)
    history_full: int        # average chat history re-sent, whole
    out_verbose: int
    out_concise: int
    cap: int                 # max_tokens a right-sized design gives it
    routable: bool           # may a router send it to Haiku?
    batchable: bool          # can it wait hours? (homework: the teacher reads feedback the next morning)
    what: str


FEATURES = [
    Feature("doubt", "Doubt chat", 2_400_000, 6000, 150, 2600, 620, 330, 1200, True, False,
            "A student asks a question in the chat; the tutor works it out."),
    Feature("explain", "Explain it more simply", 700_000, 6000, 650, 2600, 380, 220, 900, True, False,
            "The student taps 'explain simply' under a reply: the same chat, plus the reply to reword."),
    Feature("homework", "Homework feedback", 600_000, 2400, 1400, 0, 520, 300, 900, False, True,
            "A written answer, a rubric and a model solution in; marks and two lines of feedback out."),
    Feature("quiz", "Practice quizzes", 300_000, 4500, 60, 0, 1500, 1400, 3000, False, True,
            "Ten practice questions for a chapter and level."),
]
FEAT = {f.key: f for f in FEATURES}
QUIZ_BANK = 18_000          # quizzes a month in the bank (300 chapters × 3 levels × 20 versions), made in a batch
CACHE_HIT = 0.95            # share of requests that find the cache warm (the rest write it); see scale.py by hour
HISTORY_KEEP = {"full": 1.0, "last6": 0.35, "summary": 0.38}   # share of the history tokens still sent


def _one(f: Feature, d: T.Design, model: str) -> tuple[float, dict]:
    """USD for one request of a feature on a model, under a design; and its token breakdown."""
    k = T.HAIKU_TOKENS if model == "haiku" else 1.0
    stable, head = f.stable * k, T.HEADER_TOKENS * k
    own = (f.own + f.history_full * HISTORY_KEEP[d.history]) * k
    out = (f.out_concise if d.style == "concise" else f.out_verbose) * k
    if d.max_tokens < 1000:                 # a single small cap (a break): long answers stop there
        out = min(out, d.max_tokens * 0.92)
    card = models.get(model)
    if d.cache == "fixed":
        hit = CACHE_HIT
        cost = hit * card.price(head + own, out, stable) + (1 - hit) * card.price(head + own, out, 0, stable)
        tok = {"cached": hit * stable, "written": (1 - hit) * stable, "uncached": head + own, "output": out}
    elif d.cache == "broken":
        cost = card.price(own, out, 0, stable + head)
        tok = {"cached": 0, "written": stable + head, "uncached": own, "output": out}
    else:
        cost = card.price(stable + head + own, out)
        tok = {"cached": 0, "written": 0, "uncached": stable + head + own, "output": out}
    if d.history == "summary" and f.history_full:
        cost += models.get("haiku").price(f.history_full * 1.3, 120 * 1.3) / 6   # a running summary every 6 turns
    return cost, tok


def _haiku_share(f: Feature, d: T.Design) -> float:
    if not f.routable or d.router == "none":
        return 0.0
    if f.key == "explain":
        return 1.0 if d.router == "topic" else 0.9          # rewording a reply doesn't need the bigger model
    return sum(LEVEL_MIX[lv] * HAIKU_SHARE[d.router][lv] for lv in LEVEL_MIX)


def feature_cost(f: Feature, d: T.Design) -> dict:
    """One feature's month under a design."""
    h = _haiku_share(f, d)
    cs, ts = _one(f, d, "sonnet")
    ch, th = _one(f, d, "haiku")
    per = (1 - h) * cs + h * ch
    n = f.per_month
    calls = n
    if d.batch and f.key == "quiz":
        calls = QUIZ_BANK                     # generated once per chapter and level, then served from the bank
    usd = calls * per * (BATCH_DISCOUNT if (d.batch and f.batchable) else 1.0)
    tok = {k: (1 - h) * ts[k] + h * th[k] for k in ts}
    return {"feature": f.label, "requests": n, "model calls": calls, "Haiku share %": round(100 * h),
            "tokens in": round(tok["cached"] + tok["written"] + tok["uncached"]),
            "cached %": round(100 * tok["cached"] / max(1, tok["cached"] + tok["written"] + tok["uncached"])),
            "tokens out": round(tok["output"]), "batch": d.batch and f.batchable, "USD a month": round(usd),
            "USD per 1,000 requests": round(1000 * usd / n, 2)}


def monthly(d: T.Design) -> pd.DataFrame:
    """The bill by feature, with a total row."""
    rows = [feature_cost(f, d) for f in FEATURES]
    df = pd.DataFrame(rows)
    tot = {"feature": "Total", "requests": int(df.requests.sum()), "model calls": int(df["model calls"].sum()),
           "USD a month": int(df["USD a month"].sum())}
    tot["USD per 1,000 requests"] = round(1000 * tot["USD a month"] / tot["requests"], 2)
    return pd.concat([df, pd.DataFrame([tot])], ignore_index=True)


def total(d: T.Design) -> int:
    return int(monthly(d)["USD a month"].iloc[-1])


def latency(d: T.Design, n: int = 20000, seed: int = 3) -> dict:
    """Doubt chat, the feature students wait on: seconds to the first word (streamed) and to the last, p50 and p95,
    over n requests with Learnly's spread of history lengths and question levels."""
    rng = np.random.default_rng(seed)
    f = FEAT["doubt"]
    lv = rng.choice(list(LEVEL_MIX), n, p=list(LEVEL_MIX.values()))
    haiku = np.array([rng.random() < HAIKU_SHARE[d.router][x] for x in lv])
    hist = rng.lognormal(np.log(f.history_full) - 0.5, 1.0, n) * HISTORY_KEEP[d.history]
    k = np.where(haiku, T.HAIKU_TOKENS, 1.0)
    pf = np.where(haiku, T.PREFILL["haiku"], T.PREFILL["sonnet"])
    speed = np.where(haiku, T.SPEED["haiku"], T.SPEED["sonnet"])
    hot = rng.random(n) < (CACHE_HIT if d.cache == "fixed" else 0)
    uncached = (f.own + T.HEADER_TOKENS + hist) * k + np.where(hot, 0, f.stable * k)
    cached = np.where(hot, f.stable * k, 0)
    ttft = (0.32 + uncached * pf + cached * pf * 0.08) * rng.lognormal(0, 0.25, n)
    lvl_len = np.array([{"easy": 0.6, "medium": 1.0, "hard": 1.7}[x] for x in lv])
    out = (f.out_concise if d.style == "concise" else f.out_verbose) * lvl_len * k * rng.lognormal(0, 0.3, n)
    out = np.minimum(out, d.max_tokens)
    last = ttft + out / speed
    q = lambda a, p: round(float(np.percentile(a, p)), 2)  # noqa: E731
    return {"first word p50 s": q(ttft, 50), "first word p95 s": q(ttft, 95), "last word p50 s": q(last, 50),
            "last word p95 s": q(last, 95)}


def ladder() -> pd.DataFrame:
    """Every design: the monthly bill, its share of today's, and the waiting time."""
    base = total(T.DESIGNS[T.TODAY])
    rows = []
    for k in T.LADDER:
        d = T.DESIGNS[k]
        usd = total(d)
        rows.append({"design": d.label, "USD a month": usd, "₹ lakh a month": round(usd * USD_INR / 1e5, 1),
                     "vs today %": round(100 * usd / base), **latency(d)})
    return pd.DataFrame(rows)


def waterfall() -> pd.DataFrame:
    """How much each step takes off the bill, in order."""
    rows, prev = [], None
    for k in T.LADDER:
        usd = total(T.DESIGNS[k])
        if prev is not None:
            rows.append({"step": T.DESIGNS[k].label, "saves USD a month": prev - usd})
        prev = usd
    return pd.DataFrame(rows)
