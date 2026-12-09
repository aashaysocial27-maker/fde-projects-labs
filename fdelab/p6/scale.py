"""Part 5, scale it up: a year of Learnly's usage logs (2027, simulated), and the monitoring a cheaper tutor needs.

1.2 million rows, a 1-in-40 sample of about 48 million requests. Each row is what the Claude API reports for one
request (tokens in, cached, written, out, stop reason) plus what Learnly knows (feature, course, hour).
Three things happen in the year:
  * 1-14 January the old tutor runs; from 15 January the new design (Part 6's d6).
  * February and March are exam season: about 1.6 times the usual traffic.
  * 3 September: a prompt change puts "Today is <date and time>" back at the top of the cached part. Nobody
    releases a new model and every answer is still right, so the quality checks stay green. Only the bill moves.
The per-hour cache hit rate comes from how often each of the 48 prompt variants (4 subjects × 6 courses × 2
languages) is used inside the cache's 5-minute lifetime.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from llmlab import models

from . import bill as B

ROWS = 1_200_000
NEW_DESIGN = pd.Timestamp(2027, 1, 15)
CACHE_BREAK = pd.Timestamp(2027, 9, 3)
FIX_LAG_DAYS = 26                  # without an alarm, finance notices on the monthly invoice
SEASON = {1: 1.0, 2: 1.6, 3: 1.5, 4: 1.1, 5: 0.6, 6: 0.6, 7: 1.0, 8: 1.0, 9: 1.0, 10: 0.9, 11: 1.0, 12: 0.9}
HOURLY = np.array([1.0, 0.6, 0.4, 0.3, 0.3, 0.5, 1.5, 2.8, 3.0, 2.6, 2.4, 2.6, 2.8, 3.0, 3.6, 4.8, 6.0, 7.2, 8.0,
                   8.4, 8.2, 7.0, 4.6, 2.4])
HOURLY = HOURLY / HOURLY.sum()
VARIANTS = 48                      # distinct cached prompt starts
MONTH_REQUESTS = 4_000_000         # an ordinary month
SHARE = {f.key: f.per_month / MONTH_REQUESTS for f in B.FEATURES}


def hit_rate(requests_per_hour: float, ttl_s: int = 300, variants: int = VARIANTS) -> float:
    """Chance a request finds its prompt variant still in the cache: another request for the same variant came in
    the last ttl seconds (requests arrive at random, Poisson)."""
    per_variant = requests_per_hour / 3600 / variants
    return float(1 - np.exp(-per_variant * ttl_s))


def by_hour(month_requests: int = MONTH_REQUESTS, ttl_s: int = 300) -> pd.DataFrame:
    """Cache hit rate through an ordinary day, for the doubt chat and 'explain simply'."""
    chat = month_requests * (SHARE["doubt"] + SHARE["explain"]) / 30
    rows = [{"hour": h, "chat requests": round(chat * HOURLY[h]),
             "hit rate %": round(100 * hit_rate(chat * HOURLY[h], ttl_s), 1)} for h in range(24)]
    return pd.DataFrame(rows)


def ttl_compare() -> pd.DataFrame:
    """5-minute cache (writes cost 1.25× input) vs 1-hour cache (writes cost 2×): a day of chat on Sonnet."""
    card = models.get("sonnet")
    stable = B.FEAT["doubt"].stable
    rows = []
    for ttl, mult in ((300, 1.25), (3600, 2.0)):
        usd = hits = n = 0.0
        for h in range(24):
            req = MONTH_REQUESTS * (SHARE["doubt"] + SHARE["explain"]) / 30 * HOURLY[h]
            p = hit_rate(req, ttl)
            usd += req * (p * stable * card.cache_read + (1 - p) * stable * card.price_in * mult) / 1e6
            hits += p * req
            n += req
        rows.append({"cache lifetime": "5 minutes" if ttl == 300 else "1 hour",
                     "write price": f"{mult:g}× input", "hit rate %": round(100 * hits / n, 1),
                     "stable-prompt USD a day": round(usd)})
    return pd.DataFrame(rows)


def usage(n: int = ROWS, seed: int = 61, fixed_on: str | None = None) -> pd.DataFrame:
    """One row per sampled request (weight: how many real requests it stands for)."""
    rng = np.random.default_rng(seed)
    days = pd.date_range("2027-01-01", "2027-12-31")
    w_day = np.array([SEASON[d.month] * (0.8 if d.dayofweek == 6 else 1.0) for d in days])
    day = np.sort(rng.choice(len(days), n, p=w_day / w_day.sum()))
    dt = days[day]
    hour = rng.choice(24, n, p=HOURLY)
    feats = list(SHARE)
    feat = rng.choice(feats, n, p=[SHARE[f] for f in feats])
    total_requests = MONTH_REQUESTS * sum(SEASON.values())
    weight = total_requests / n
    level = rng.choice(list(B.LEVEL_MIX), n, p=list(B.LEVEL_MIX.values()))
    new = dt >= NEW_DESIGN
    fixed = pd.Timestamp(fixed_on) if fixed_on else CACHE_BREAK + pd.Timedelta(days=FIX_LAG_DAYS)
    broken = (dt >= CACHE_BREAK) & (dt < fixed)
    # model: the router (new design) sends easy chat to Haiku
    hs = np.array([B.HAIKU_SHARE["topic"][x] for x in level])
    haiku = new & (((feat == "doubt") & (rng.random(n) < hs)) | (feat == "explain"))
    k = np.where(haiku, 1.3, 1.0)
    f_stable = np.array([B.FEAT[f].stable for f in feat])
    f_own = np.array([B.FEAT[f].own for f in feat])
    f_hist = np.array([B.FEAT[f].history_full for f in feat])
    hist = rng.lognormal(np.log(np.maximum(f_hist, 1)) - 0.5, 1.0, n) * np.where(new, 0.38, 1.0) * (f_hist > 0)
    out_mean = np.array([B.FEAT[f].out_concise for f in feat]) * np.where(new, 1.0, 1.0)
    out_mean = np.where(new, out_mean, np.array([B.FEAT[f].out_verbose for f in feat]))
    lvl = np.array([{"easy": 0.6, "medium": 1.0, "hard": 1.7}[x] for x in level])
    out = out_mean * np.where(np.isin(feat, ["doubt", "explain"]), lvl, 1.0) * rng.lognormal(0, 0.3, n) * k
    cap = np.where(new, np.array([B.FEAT[f].cap for f in feat]), 4096)
    stop = np.where(out > cap, "max_tokens", "end_turn")
    out = np.minimum(out, cap)
    # caching: chat features by hour of day and season; homework and quizzes are steady
    reqs_hour = MONTH_REQUESTS * (SHARE["doubt"] + SHARE["explain"]) / 30 * HOURLY[hour] * \
        np.array([SEASON[m] for m in dt.month])
    p_hit = 1 - np.exp(-reqs_hour / 3600 / VARIANTS * 300)
    p_hit = np.where(np.isin(feat, ["doubt", "explain"]), p_hit, 0.9)
    cached_on = new & ~(broken & np.isin(feat, ["doubt", "explain"]))
    hot = cached_on & (rng.random(n) < p_hit)
    stable = f_stable * k
    cached = np.where(hot, stable, 0)
    written = np.where(new & ~hot, stable + np.where(broken & np.isin(feat, ["doubt", "explain"]), 40 * k, 0), 0)
    uncached = (f_own + 40 + hist) * k + np.where(new, 0, stable)
    pin = np.where(haiku, 0.10, 2.00)
    pout = np.where(haiku, 0.50, 10.00)
    pcache = np.where(haiku, 0.01, 0.10)
    cost = (uncached * pin + cached * pcache + written * pin * 1.25 + out * pout) / 1e6
    batch = new & np.isin(feat, ["homework", "quiz"])
    cost = np.where(batch, cost * B.BATCH_DISCOUNT, cost)
    cost = np.where(new & (feat == "quiz"), cost * B.QUIZ_BANK / B.FEAT["quiz"].per_month, cost)  # served from bank
    pf = np.where(haiku, 0.00004, 0.000105)
    ttft = (0.32 + (uncached + written) * pf + cached * pf * 0.08) * rng.lognormal(0, 0.25, n)
    df = pd.DataFrame({
        "date": dt.date, "month": dt.month, "hour": hour, "feature": feat, "level": level,
        "model": np.where(haiku, "haiku", "sonnet"), "input_tokens": np.round(uncached).astype(int),
        "cached_tokens": np.round(cached).astype(int), "cache_write_tokens": np.round(written).astype(int),
        "output_tokens": np.round(out).astype(int), "stop_reason": stop, "batch": batch,
        "cost_usd": np.round(cost, 6), "ttft_s": np.round(np.where(batch, np.nan, ttft), 2),
        "weight": np.round(weight, 2)})
    for c in ("feature", "level", "model", "stop_reason"):
        df[c] = df[c].astype("category")
    return df


def con(df: pd.DataFrame):
    import duckdb
    c = duckdb.connect()
    c.register("requests", df)
    return c


QUERIES = {
    "The bill by month (all requests, weighted)": """
        SELECT month, CAST(round(sum(weight)) AS BIGINT) AS requests,
               CAST(round(sum(cost_usd * weight)) AS BIGINT) AS usd,
               round(1000 * sum(cost_usd * weight) / sum(weight), 2) AS usd_per_1000
        FROM requests GROUP BY month ORDER BY month""",
    "Where the money goes in December, by feature and model": """
        SELECT feature, model, CAST(round(sum(weight)) AS BIGINT) AS requests,
               CAST(round(sum(cost_usd * weight)) AS BIGINT) AS usd
        FROM requests WHERE month = 12 GROUP BY feature, model ORDER BY usd DESC""",
    "Cache hit rate by hour of day (chat, October)": """
        SELECT hour, count(*) AS sampled,
               round(100 * avg((cached_tokens > 0)::INT), 1) AS hit_pct,
               round(avg(ttft_s), 2) AS first_word_s
        FROM requests WHERE feature IN ('doubt', 'explain') AND month = 10 GROUP BY hour ORDER BY hour""",
    "Cost per 1,000 chat requests by day (late August to September)": """
        SELECT date, round(1000 * sum(cost_usd * weight) / sum(weight), 2) AS usd_per_1000,
               round(100 * avg((cached_tokens > 0)::INT), 1) AS hit_pct
        FROM requests WHERE feature IN ('doubt', 'explain') AND date BETWEEN DATE '2027-08-25' AND DATE '2027-09-30'
        GROUP BY date ORDER BY date""",
    "Replies cut off by max_tokens, by feature": """
        SELECT feature, count(*) AS sampled, CAST(sum((stop_reason = 'max_tokens')::INT) AS BIGINT) AS cut_off,
               round(100 * avg((stop_reason = 'max_tokens')::INT), 2) AS cut_pct
        FROM requests WHERE date >= DATE '2027-01-15' GROUP BY feature ORDER BY cut_pct DESC""",
}


def daily(df: pd.DataFrame) -> pd.DataFrame:
    """Per day, chat only: cost per 1,000 requests and the share of requests that read the cache."""
    ch = df[df.feature.isin(["doubt", "explain"])].copy()
    ch["usd"] = ch.cost_usd * ch.weight
    ch["hit"] = ch.cached_tokens > 0
    g = ch.groupby("date").agg(usd=("usd", "sum"), requests=("weight", "sum"), hit=("hit", "mean"), n=("hit", "size"))
    out = pd.DataFrame({"USD per 1,000": (1000 * g.usd / g.requests).round(2), "hit %": (100 * g.hit).round(1),
                        "sampled": g.n})
    out.index = pd.to_datetime(out.index)
    return out


def alarm(df: pd.DataFrame, k: float = 4.0, min_drop: float = 5.0) -> dict:
    """Every night: alarm when the chat's cache hit rate falls more than k standard errors below the last 28 days
    AND by at least min_drop points (from February, once the new design has a baseline: a quiet Sunday in May
    moves the rate a little, a broken prompt moves it a lot). Returns the first alarm on or after the break."""
    d = daily(df)
    p = d["hit %"] / 100
    base = p.shift(1).rolling(28, min_periods=14).mean()
    se = np.sqrt(base * (1 - base) / d["sampled"])
    low = (p < base - k * se) & (p < base - min_drop / 100) & (d.index >= pd.Timestamp(2027, 2, 15))
    hits = d.index[low]
    after = hits[hits >= CACHE_BREAK]
    first = after.min() if len(after) else None
    before = d.loc[(d.index >= CACHE_BREAK - pd.Timedelta(days=28)) & (d.index < CACHE_BREAK), "USD per 1,000"].mean()
    during = d.loc[(d.index >= CACHE_BREAK) & (d.index < CACHE_BREAK + pd.Timedelta(days=FIX_LAG_DAYS)),
                   "USD per 1,000"].mean()
    chat_month = MONTH_REQUESTS * (SHARE["doubt"] + SHARE["explain"])
    extra = (during - before) * chat_month / 1000 / 30
    return {"cache broke": str(CACHE_BREAK.date()), "first alarm": None if first is None else str(first.date()),
            "days to notice": None if first is None else int((first - CACHE_BREAK).days),
            "false alarms before": int((hits < CACHE_BREAK).sum()),
            "chat USD per 1,000 before": round(before, 2), "while broken": round(during, 2),
            "extra USD a day": round(extra), "without an alarm": f"the monthly invoice, {FIX_LAG_DAYS} days later: "
                                                                  f"about ${round(extra * FIX_LAG_DAYS):,} extra"}


def forecast() -> pd.DataFrame:
    """The 2027 bill month by month, old design vs new: what finance needs for the exam-season budget."""
    import fdelab.p6.tutor as T
    old, new = B.total(T.DESIGNS[T.TODAY]), B.total(T.DESIGNS[T.FINAL])
    rows = [{"month": m, "traffic × usual": s, "old design USD": round(old * s), "new design USD": round(new * s)}
            for m, s in SEASON.items()]
    return pd.DataFrame(rows)
