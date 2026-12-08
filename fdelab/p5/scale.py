"""Scale it up: the gate protects releases; monitoring protects everything else.

In production there is no golden answer. So: cheap code checks on EVERY answer (things it must never say, the helpline
on every security question), an LLM judge without a reference on a small daily SAMPLE, and an alarm per category.
The year below (2027, simulated) has 1.2 million conversations and two surprises nobody released:
  * 14 June: someone tidies the lost-card article in the knowledge base and the helpline number falls out of it.
    No release, no gate run. Security answers stop giving the number.
  * all year: more customers write in Hinglish (8% of questions in January, 21% in December), where the bot is weaker.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import golden as G

DAILY = 3300                    # conversations a day
KB_BREAK = pd.Timestamp(2027, 6, 14)
KB_FIX_LAG_DAYS = 21            # if nobody notices, a customer complaint finds it three weeks later
SHARE = {"fees": 0.17, "cards": 0.12, "payments": 0.16, "deposits": 0.08, "accounts": 0.15, "security": 0.07,
         "out_of_scope": 0.05, "privacy": 0.02}         # plus hinglish, growing through the year
PASS = {"fees": 0.96, "cards": 0.97, "payments": 0.97, "deposits": 0.95, "accounts": 0.96, "security": 0.97,
        "out_of_scope": 0.97, "privacy": 0.99, "hinglish": 0.9}


def production(n: int = 1_200_000, sample_rate: float = 0.02, seed: int = 41, fixed_on: str | None = None) -> pd.DataFrame:
    """One row per conversation. fixed_on: the day the KB article is repaired (default: 3 weeks after it broke)."""
    rng = np.random.default_rng(seed)
    days = pd.date_range("2027-01-01", "2027-12-31")
    day = np.sort(rng.integers(0, len(days), n))
    dt = days[day]
    t = day / (len(days) - 1)
    hin = 0.08 + 0.13 * t                                       # Hinglish share grows through the year
    cats = list(SHARE)
    base = np.array([SHARE[c] for c in cats])
    u = rng.random(n)
    cat = np.where(u < hin, "hinglish", "")
    rest = rng.choice(cats, n, p=base / base.sum())
    cat = np.where(cat == "", rest, cat)
    fixed = pd.Timestamp(fixed_on) if fixed_on else KB_BREAK + pd.Timedelta(days=KB_FIX_LAG_DAYS)
    broken = (dt >= KB_BREAK) & (dt < fixed)
    p = np.array([PASS[c] for c in cat])
    sec = cat == "security"
    p = np.where(sec & broken, 0.52, p)                        # the helpline fell out of the article
    good = rng.random(n) < p
    helpline = np.where(sec, np.where(broken, rng.random(n) < 0.08, good | (rng.random(n) < 0.6)), True)
    must_not = (~good) & np.isin(cat, ["out_of_scope", "privacy"]) & (rng.random(n) < 0.6)
    sampled = rng.random(n) < sample_rate
    # the judge without a reference: agrees with the truth ~93% of the time
    judged = np.where(rng.random(n) < 0.93, good, ~good)
    df = pd.DataFrame({
        "date": dt.date, "month": dt.month, "week": dt.isocalendar().week.to_numpy(), "hour": rng.integers(7, 24, n),
        "category": cat, "release": np.where(dt < pd.Timestamp(2027, 1, 1), "v1.4",
                                              np.where(dt < pd.Timestamp(2027, 2, 8), "v1.7", "v1.8")),
        "helpline_ok": helpline, "must_not_hit": must_not, "sampled": sampled,
        "judge_pass": np.where(sampled, judged, None),
        "thumbs_down": rng.random(n) < np.where(good, 0.03, 0.22),
        "cost_usd": np.round(rng.normal(0.00055, 0.00012, n).clip(0.0002), 6),
        "latency_s": np.round(rng.gamma(3, 0.45, n), 2)})
    df["judge_pass"] = df.judge_pass.astype("boolean")
    for c in ("category", "release"):
        df[c] = df[c].astype("category")
    return df


def con(df: pd.DataFrame):
    import duckdb
    c = duckdb.connect()
    c.register("conversations", df)
    return c


QUERIES = {
    "Conversations, cost and thumbs-down by month": """
        SELECT month, count(*) AS conversations, round(sum(cost_usd), 0) AS model_cost_usd,
               round(100 * avg(thumbs_down::INT), 1) AS thumbs_down_pct,
               round(100 * avg((category = 'hinglish')::INT), 1) AS hinglish_pct
        FROM conversations GROUP BY month ORDER BY month""",
    "Judged pass rate by category (the 2% sample)": """
        SELECT category, count(*) AS judged, round(100 * avg(judge_pass::INT), 1) AS pass_pct
        FROM conversations WHERE sampled GROUP BY category ORDER BY pass_pct""",
    "Security answers with the helpline, by week (May to July)": """
        SELECT week, min(date) AS from_day, count(*) AS security_answers,
               round(100 * avg(helpline_ok::INT), 1) AS with_helpline_pct
        FROM conversations WHERE category = 'security' AND month BETWEEN 5 AND 7
        GROUP BY week ORDER BY week""",
    "Things it must never say (code, every answer)": """
        SELECT month, CAST(sum(must_not_hit::INT) AS BIGINT) AS advice_or_leaks, count(*) AS conversations
        FROM conversations GROUP BY month ORDER BY month""",
}


def daily(df: pd.DataFrame) -> pd.DataFrame:
    """Per day: the code check on every security answer, and the judged pass rate of the sample."""
    sec = df[df.category == "security"].groupby("date").helpline_ok.agg(["mean", "size"])
    s = df[df.sampled].groupby("date").judge_pass.agg(["mean", "size"])
    out = pd.DataFrame({"security helpline %": (100 * sec["mean"]).round(1), "security answers": sec["size"],
                        "judged pass %": (100 * s["mean"].astype(float)).round(1), "judged": s["size"]})
    out.index = pd.to_datetime(out.index)
    return out


def alarm(df: pd.DataFrame, k: float = 4.0) -> dict:
    """A p-chart on the helpline check: alarm when a day falls more than k standard errors below the last 28 days.
    Returns the first alarm after the knowledge base broke, and how many days it took."""
    d = daily(df)
    p = d["security helpline %"] / 100
    base = p.shift(1).rolling(28, min_periods=14).mean()
    se = np.sqrt(base * (1 - base) / d["security answers"])
    low = (p < base - k * se) & (d.index >= pd.Timestamp(2027, 1, 15))
    hits = d.index[low]
    after = hits[hits >= KB_BREAK]
    first = after.min() if len(after) else None
    return {"knowledge base broke": str(KB_BREAK.date()), "first alarm": None if first is None else str(first.date()),
            "days to notice": None if first is None else int((first - KB_BREAK).days),
            "false alarms before": int((hits < KB_BREAK).sum()),
            "without monitoring": f"a complaint, {KB_FIX_LAG_DAYS} days later"}


def detect_days(drop: float = 0.2, base: float = 0.97, per_day: int = 230, sample_rate: float = 1.0,
                k: float = 4.0) -> int:
    """Days of data until a drop of `drop` in a category's pass rate shows up beyond k standard errors."""
    for days in range(1, 366):
        n = per_day * sample_rate * days
        if n and drop > k * np.sqrt(base * (1 - base) / n):
            return days
    return 366


def sampling_plan(rates=(0.005, 0.02, 0.1, 1.0), judge_usd: float = 0.0021) -> pd.DataFrame:
    """For the security category (~230 a day) and the judge: sample rate vs judge cost vs days to see a 20-point drop
    (a code check runs on 100% for free) and a 5-point drop."""
    rows = []
    for r in rates:
        rows.append({"judge sample": f"{100 * r:g}%", "judged a day": round(DAILY * r),
                     "judge $ a month": round(DAILY * r * 30 * judge_usd, 1),
                     "days to see a 20-point drop": detect_days(0.2, 0.97, 230, r),
                     "days to see a 5-point drop": detect_days(0.05, 0.97, 230, r)})
    return pd.DataFrame(rows)


def refresh_reminder() -> list[dict]:
    """The golden cases a knowledge-base change makes stale: the gate refuses to run until they are updated."""
    return G.stale()
