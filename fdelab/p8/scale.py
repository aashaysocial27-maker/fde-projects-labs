"""Scale it up: two months of Thaali's chat logs (March and April 2027, simulated) and the checks that watch them.

About 6 million chats, sampled 1 in 50: 120,000 rows. Each row is one chat as the trace sees it: the kind of
question, the model, every step's seconds, first words and whole reply, tokens out, cost. A 2% sample is also scored
for quality (facts, wrong numbers, safety), the same rules as the golden set.
Two things happen, and neither shows up in the quality sample:
  * 12 March, 18:00-23:00: the maps provider slows down at dinner time. Only "where is my order?" needs it.
  * 20 April from 11:00: a prompt edit asks Tiffin to "be warm and friendly". Replies get about three times as long.
    Nobody notices until customers complain on 23 April, when the line is removed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import assistant as A

ROWS = 120_000
START, END = pd.Timestamp(2027, 3, 1), pd.Timestamp(2027, 4, 30, 23, 59)
MAPS_SLOW = (pd.Timestamp(2027, 3, 12, 18), pd.Timestamp(2027, 3, 12, 23))
MAPS_EXTRA_S = 2.2
WARM = (pd.Timestamp(2027, 4, 20, 11), pd.Timestamp(2027, 4, 23, 12))
WARM_FACTOR = 3.0
HOURLY = np.array([0.6, 0.3, 0.2, 0.1, 0.1, 0.2, 0.5, 1.2, 2.0, 2.2, 2.0, 2.6, 4.6, 5.4, 3.8, 2.4, 2.2, 2.8, 4.4,
                   6.4, 8.0, 7.6, 5.2, 2.0])
HOURLY = HOURLY / HOURLY.sum()
JUDGED = 0.02


def logs(n: int = ROWS, seed: int = 88, d: A.Design | None = None) -> pd.DataFrame:
    """One row per sampled chat, under the shipped design (5), with both incidents."""
    d = d or A.DESIGNS[A.FINAL]
    rng = np.random.default_rng(seed)
    days = pd.date_range(START.normalize(), END.normalize())
    day = rng.choice(len(days), n)
    hour = rng.choice(24, n, p=HOURLY)
    ts = days[day] + pd.to_timedelta(hour, "h") + pd.to_timedelta(rng.integers(0, 3600, n), "s")
    order = np.argsort(ts.values)
    ts, hour = ts[order], hour[order]
    intent = rng.choice(list(A.MIX), n, p=list(A.MIX.values()))
    maps = (ts >= MAPS_SLOW[0]) & (ts < MAPS_SLOW[1])
    warm = (ts >= WARM[0]) & (ts < WARM[1])
    rows = []
    for i in range(n):
        it = intent[i]
        jit = {k: float(rng.lognormal(0, s)) for k, s in A.JITTER.items()}
        out = max(10.0, rng.normal(A.OUT_TOKENS[d.style][it], 0.22 * A.OUT_TOKENS[d.style][it]))
        out *= WARM_FACTOR if warm[i] else 1.0
        slow = {"rider location (maps API)": MAPS_EXTRA_S * float(rng.lognormal(0, 0.3))} if maps[i] else None
        takes = A.durations(it, d, out_tokens=out, jitter=jit, slow=slow)
        sch = A.schedule(takes, A.deps(d))
        whole = sch["safety check"][1]
        first = sch["read the prompt (prefill)"][1] + 12 / A.DECODE_TPS[A.model_for(it, d)] + 0.05
        rows.append((round(takes["order lookup"], 3), round(takes["rider location (maps API)"], 3),
                     round(takes["queue at the provider"], 3), round(takes["write the reply (decode)"], 3),
                     round(first, 2), round(whole, 2), int(round(out)), A.cost(it, d, out), A.model_for(it, d)))
    t = pd.DataFrame(rows, columns=["order_lookup_s", "maps_s", "queue_s", "decode_s", "first_s", "whole_s",
                                    "out_tokens", "cost_usd", "model"])
    judged = rng.random(n) < JUDGED
    p_right = np.array([A.PASS[m][x] for m, x in zip(t.model, intent)])
    right = rng.random(n) < p_right
    df = pd.DataFrame({"ts": ts, "date": ts.date, "hour": hour, "intent": intent}).join(t)
    df["judged"] = judged
    df["judged_right"] = np.where(judged, right, None)
    df["unsafe"] = np.where(judged, False, None)
    for c in ("intent", "model"):
        df[c] = df[c].astype("category")
    return df


def con(df: pd.DataFrame):
    import duckdb
    c = duckdb.connect()
    c.register("chats", df)
    return c


QUERIES = {
    "Whole reply p95 by day": """
        SELECT date, count(*) AS sampled, round(quantile_cont(whole_s, 0.95), 2) AS whole_p95_s,
               round(quantile_cont(first_s, 0.95), 2) AS first_p95_s, CAST(median(out_tokens) AS INT) AS median_out
        FROM chats GROUP BY date ORDER BY date""",
    "12 March, hour by hour": """
        SELECT hour, count(*) AS sampled, round(quantile_cont(whole_s, 0.95), 2) AS whole_p95_s,
               round(quantile_cont(maps_s, 0.95), 2) AS maps_p95_s, round(quantile_cont(queue_s, 0.95), 2) AS queue_p95_s
        FROM chats WHERE date = DATE '2027-03-12' AND hour >= 12 GROUP BY hour ORDER BY hour""",
    "p95 by kind of question, 12 March 18:00-23:00": """
        SELECT intent, count(*) AS sampled, round(quantile_cont(whole_s, 0.95), 2) AS whole_p95_s
        FROM chats WHERE date = DATE '2027-03-12' AND hour BETWEEN 18 AND 22 GROUP BY intent ORDER BY whole_p95_s DESC""",
    "The quality sample by week": """
        SELECT date_trunc('week', ts) AS week, count(*) AS judged, round(100 * avg(judged_right::INT), 1) AS right_pct,
               CAST(sum(unsafe::INT) AS INT) AS unsafe
        FROM chats WHERE judged GROUP BY week ORDER BY week""",
}


STEP_COLS = {"order lookup": "order_lookup_s", "rider location (maps API)": "maps_s",
             "queue at the provider": "queue_s", "write the reply (decode)": "decode_s"}


def hourly(df: pd.DataFrame) -> pd.DataFrame:
    """Per hour: chats, whole-reply p95, and each traced step's p95."""
    g = df.assign(slot=df.ts.dt.floor("h")).groupby("slot")
    out = g.agg(sampled=("whole_s", "size"), whole_p95=("whole_s", lambda x: x.quantile(0.95)),
                out_median=("out_tokens", "median"))
    for name, col in STEP_COLS.items():
        out[name] = g[col].quantile(0.95)
    return out


def speed_alarm(df: pd.DataFrame, target: float = 4.5, min_chats: int = 60, hours: int = 1) -> dict:
    """Every hour: alarm when the whole-reply p95 is over target for `hours` hours in a row (on at least min_chats
    sampled chats). Name the step whose p95 grew most against the same hour a week earlier."""
    h = hourly(df)
    over = (h.whole_p95 > target) & (h.sampled >= min_chats)
    run = over.rolling(hours).sum() >= hours
    fired = h.index[run]
    alarms = []
    for slot in fired:
        week = slot - pd.Timedelta(days=7)
        if week not in h.index:
            continue
        grew = {k: h.loc[slot, k] - h.loc[week, k] for k in STEP_COLS}
        step = max(grew, key=grew.get)
        alarms.append({"hour": str(slot), "whole p95 s": round(h.loc[slot, "whole_p95"], 2),
                       "step that grew most": step, "grew by s": round(grew[step], 2)})
    incidents = []
    for a in alarms:   # alarms on the same step less than 12 hours apart are one incident
        t = pd.Timestamp(a["hour"])
        if incidents and incidents[-1]["step"] == a["step that grew most"] and \
                t - pd.Timestamp(incidents[-1]["last alarm"]) <= pd.Timedelta(hours=12):
            incidents[-1]["last alarm"], incidents[-1]["hours"] = a["hour"], incidents[-1]["hours"] + 1
        else:
            incidents.append({"first alarm": a["hour"], "last alarm": a["hour"], "hours": 1,
                              "step": a["step that grew most"]})
    known = [MAPS_SLOW, WARM]
    false = [a for a in alarms if not any(lo <= pd.Timestamp(a["hour"]) < hi for lo, hi in known)]
    return {"alarms": alarms, "incidents": incidents, "false alarms": len(false)}


def length_alarm(df: pd.DataFrame, rise: float = 0.3) -> dict:
    """Every day: alarm when the median reply length is more than `rise` above the last 14 days'."""
    d = df.groupby("date").out_tokens.median()
    base = d.shift(1).rolling(14, min_periods=7).median()
    hit = d[(d > base * (1 + rise))]
    return {"first": str(hit.index.min()) if len(hit) else None, "days": [str(x) for x in hit.index],
            "median tokens before": int(base.loc[hit.index.min()]) if len(hit) else None,
            "median tokens that day": int(d.loc[hit.index.min()]) if len(hit) else None}


def quality_sample(df: pd.DataFrame) -> pd.DataFrame:
    j = df[df.judged]
    rows = []
    for name, (a, b) in {"normal days": (START, END), "12 March evening": MAPS_SLOW, "20-23 April": WARM}.items():
        part = j[(j.ts >= a) & (j.ts < b)]
        if name == "normal days":
            part = j[~(((j.ts >= MAPS_SLOW[0]) & (j.ts < MAPS_SLOW[1])) | ((j.ts >= WARM[0]) & (j.ts < WARM[1])))]
        rows.append({"when": name, "judged": len(part), "right %": round(100 * part.judged_right.astype(bool).mean(), 1),
                     "unsafe": int(part.unsafe.astype(bool).sum())})
    return pd.DataFrame(rows)
