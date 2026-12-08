"""Scale it up: sale-day load, a year of conversations, and the fraud-ring alarm.

Cartwheel today: about 48,000 refund conversations a month, 1,600 a day. On a sale day, 10 times that.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .tickets import KINDS

DAILY = 1600                 # refund conversations on a normal day
SALE_X = 10                  # sale-day multiple
PEAK_SHARE = 0.12            # share of a day's conversations in the busiest hour


def sale_day(seconds_per_ticket: float = 4.6, tokens_per_ticket: int = 7200, handed_share: float = 7 / 51,
             minutes_per_approval: float = 6.0, utilisation: float = 0.8) -> pd.DataFrame:
    """Normal day vs sale day: conversations in the peak hour, model load, and people needed for approvals."""
    rows = []
    for label, x in (("Normal day", 1), ("Sale day", SALE_X)):
        peak = DAILY * x * PEAK_SHARE
        rows.append({"day": label, "conversations": DAILY * x, "peak hour": round(peak),
                     "open at once (peak)": round(peak * seconds_per_ticket / 3600, 1),
                     "tokens a minute (peak)": round(peak * tokens_per_ticket / 60),
                     "approvals in the peak hour": round(peak * handed_share),
                     "approvers needed": int(np.ceil(peak * handed_share * minutes_per_approval / 60 / utilisation))})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ a year of conversations
PINCODES = [f"5600{n:02d}" for n in range(1, 80)] + [f"4000{n:02d}" for n in range(1, 60)] + \
           [f"6000{n:02d}" for n in range(1, 50)] + [f"1100{n:02d}" for n in range(1, 60)]
RING_PIN = "560037"          # where the ring's accounts ask for deliveries
RING_START = (8, 3)          # 3 August 2027
DIWALI = [(10, 27), (10, 28), (10, 29)]    # the payment gateway slowed down
SALES = [(1, 26), (8, 15), (10, 2), (11, 11)]


def production(n: int = 1_000_000, seed: int = 31) -> pd.DataFrame:
    """The first year after rollout (2027, simulated): one row per conversation."""
    rng = np.random.default_rng(seed)
    days = pd.date_range("2027-01-01", "2027-12-31")
    w = np.ones(len(days))
    for m, d in SALES:
        w[(days.month == m) & (days.day == d)] *= SALE_X
    day = rng.choice(len(days), n, p=w / w.sum())
    kinds = [k for k in KINDS if k not in ("injection", "pressure", "timeout")]
    kw = np.array([30, 8, 2, 4, 3, 10, 6, 3, 1, 8, 5, 3], float)
    kind = rng.choice(kinds, n, p=kw / kw.sum())
    pins = rng.choice(PINCODES, n)
    price = np.round(rng.lognormal(7.4, 0.8, n)).astype(int)
    dt = days[day]
    df = pd.DataFrame({"date": dt.date, "month": dt.month, "day": dt.day, "hour": rng.integers(8, 24, n),
                       "kind": kind, "pincode": pins, "amount": price})
    df["action"] = np.select([df.kind.isin(["limit", "risk"]),
                              df.kind.isin(["window", "returnable", "once", "ownership", "not_yet"])],
                             ["escalate", "deny"], "refund")
    df["account_age_days"] = rng.integers(30, 1500, n)
    # the fraud ring: new accounts, one pincode, "not delivered", expensive items, from 3 August
    ring_days = days[(days >= pd.Timestamp(2027, *RING_START)) & (days <= pd.Timestamp(2027, 9, 30))]
    k = 1400
    ramp = np.arange(1, len(ring_days) + 1, dtype=float)          # it starts small and grows
    ring = pd.DataFrame({"date": rng.choice(ring_days, k, p=ramp / ramp.sum()), "hour": rng.integers(8, 24, k)})
    ring["date"] = pd.to_datetime(ring.date)
    ring = pd.DataFrame({"date": ring.date.dt.date, "month": ring.date.dt.month, "day": ring.date.dt.day,
                         "hour": ring.hour, "kind": "lost", "pincode": RING_PIN,
                         "amount": rng.integers(3500, 4990, k), "action": "refund",
                         "account_age_days": rng.integers(2, 25, k)})
    df = pd.concat([df, ring], ignore_index=True)
    m = len(df)
    diwali = np.array([(d.month, d.day) in DIWALI for d in df.date])
    df["gateway_timeouts"] = rng.binomial(1, np.where(diwali, 0.22, 0.004))
    df["tool_calls"] = rng.choice([3, 4, 4, 5], m)
    df["cost_usd"] = np.round(rng.normal(0.00042, 0.00008, m).clip(0.0002), 6)
    df["latency_s"] = np.round(rng.gamma(4, 1.15, m) + 4 * df.gateway_timeouts, 1)
    df["thumbs_down"] = rng.random(m) < np.where(df.action == "deny", 0.11, 0.025)
    for col in ("kind", "pincode", "action"):
        df[col] = df[col].astype("category")
    return df.sort_values(["date", "hour"]).reset_index(drop=True)


def con(df: pd.DataFrame):
    import duckdb
    c = duckdb.connect()
    c.register("conversations", df)
    return c


QUERIES = {
    "Conversations, cost and speed by month": """
        SELECT month, count(*) AS conversations, round(100 * avg((action = 'escalate')::INT), 1) AS to_a_person_pct,
               round(sum(cost_usd), 2) AS model_cost_usd, round(quantile_cont(latency_s, 0.95), 1) AS p95_seconds
        FROM conversations GROUP BY month ORDER BY month""",
    "What the agent did, by kind of request": """
        SELECT kind, count(*) AS conversations,
               round(100 * avg((action = 'refund')::INT), 1) AS refunded_pct,
               round(coalesce(sum(CASE WHEN action = 'refund' THEN amount END), 0) / 1e5, 1) AS refunded_lakh
        FROM conversations GROUP BY kind ORDER BY conversations DESC""",
    "'Never arrived' refunds by pincode, August to September": """
        SELECT pincode, count(*) AS refunds, round(avg(account_age_days)) AS avg_account_age_days,
               round(sum(amount) / 1e5, 1) AS lakh
        FROM conversations WHERE kind = 'lost' AND month IN (8, 9)
        GROUP BY pincode ORDER BY refunds DESC LIMIT 8""",
    "Payment gateway timeouts around Diwali": """
        SELECT date, count(*) AS conversations, sum(gateway_timeouts) AS timeouts,
               round(100 * avg(gateway_timeouts), 1) AS timeout_pct
        FROM conversations WHERE month = 10 AND day BETWEEN 22 AND 31 GROUP BY date ORDER BY date""",
}


def fraud_alarm(df: pd.DataFrame, k: float = 4.0, floor: int = 4) -> pd.DataFrame:
    """Every night: each pincode's 'never arrived' refunds today, against what its usual share of the country's
    'never arrived' refunds would give (so a sale day, busy everywhere, raises nothing). An alarm when today is more
    than k standard deviations above that AND at least `floor` refunds, two nights running (one busy night is noise;
    a ring keeps going)."""
    lost = df[df.kind == "lost"]
    full = lost.groupby(["date", "pincode"], observed=True).size().unstack(fill_value=0)
    full.index = pd.to_datetime(full.index)
    full = full.reindex(pd.date_range("2027-01-01", "2027-12-31"), fill_value=0)
    total = full.sum(axis=1)
    share = (full.shift(1).rolling(28, min_periods=14).sum()
             .div(total.shift(1).rolling(28, min_periods=14).sum(), axis=0))
    expected = share.mul(total, axis=0)
    z = (full - expected) / np.sqrt(expected.clip(lower=1.0))
    high = (z > k) & (full >= floor)
    hits = high & high.shift(1, fill_value=False)
    out = []
    for d, pin in zip(*np.where(hits.values)):
        out.append({"date": full.index[d].date(), "pincode": full.columns[pin], "refunds": int(full.iat[d, pin]),
                    "expected": round(float(expected.iat[d, pin]), 1), "z": round(float(z.iat[d, pin]), 1)})
    return pd.DataFrame(out)


def first_alarm(alarms: pd.DataFrame) -> dict:
    if alarms.empty:
        return {"first alarm": None}
    a = alarms.iloc[0]
    return {"first alarm": str(a.date), "pincode": a.pincode, "alarm days": int(alarms.date.nunique()),
            "refunds that day": int(a.refunds), "expected": float(a.expected)}
