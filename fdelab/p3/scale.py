"""Scale it up: from 27 thousand bookings in a lesson to 40 million on the real server.

Four questions the client's IT head asks once the pilot works:
  1. "Our CNSGN table has 40 million rows since 1998. Will your questions slow down the booking counters?"
     -> where_to_run(), plan()
  2. "What does it cost when all 140 managers use it every day?"                       -> costs(), cache_saving()
  3. "Show me a year of use: who asks what, what goes wrong."                          -> production(), QUERIES
  4. "IT changes the database sometimes. How would we know the answers went wrong?"     -> golden_alarm()

The year of questions is simulated, with IT adding a new status code 'H' (held at a check post) on 14 July, so the
queries and the alarm have something real to find. DuckDB runs SQL on a million rows in seconds inside Colab.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import db, questions as Q
from .roi import USD_INR

PROD_ROWS = 40_000_000          # CNSGN on the real server, 1998 to 2026
PROD_TABLE_ROWS = {"CNSGN": PROD_ROWS, "FRT_BILL": 36_000_000, "CUST_MST": 60_000, "TRK_MST": 2_400,
                   "BRNCH_MST": 120, "EMP_SAL": 3_000}
ROW_BYTES = 180                 # one CNSGN row on disk, with its indexes' share


# ------------------------------------------------------------------ 1. where do the questions run?
def where_to_run(rows: int = PROD_ROWS) -> pd.DataFrame:
    """Three places to run managers' questions, for a table of this size."""
    gb = rows * ROW_BYTES / 1e9
    parquet_gb = rows * 28 / 1e9              # columnar + compressed: ~28 bytes a row
    return pd.DataFrame([
        {"where": "The live booking database", "data size": f"{gb:.1f} GB", "full scan takes": f"{gb / 0.12:.0f} s",
         "fresh to": "this second", "risk": "a full scan at 10 am slows every booking counter in 120 branches"},
        {"where": "A read replica (copy kept in step)", "data size": f"{gb:.1f} GB",
         "full scan takes": f"{gb / 0.12:.0f} s", "fresh to": "a few seconds behind",
         "risk": "slow scans only hurt other questions, never bookings; needs a second database licence"},
        {"where": "Nightly copy to Parquet files + DuckDB", "data size": f"{parquet_gb:.1f} GB",
         "full scan takes": f"{max(1, parquet_gb / 0.8):.0f} s", "fresh to": "last night",
         "risk": "'right now' questions (in transit today) must still go to the replica"},
    ])


def plan(sql: str) -> dict:
    """How would this query touch the 40-million-row table? Reads SQLite's query plan for the lesson database and
    scales it: an index search touches a slice, a full SCAN touches every row."""
    body = re.sub(r"--[^\n]*", "", sql).strip().rstrip(";")
    rows = db.connect().execute(f"EXPLAIN QUERY PLAN {body}").fetchall()
    steps = [r[-1] for r in rows]
    alias = {a.upper(): t.upper() for t, a in re.findall(r"(?:FROM|JOIN)\s+(\w+)\s+(?:AS\s+)?(\w+)", body, re.I)}
    touched = 0
    for st in steps:
        m = re.match(r"(SCAN|SEARCH) (\w+)", st)
        if not m:
            continue
        table = alias.get(m.group(2).upper(), m.group(2).upper())
        size = PROD_TABLE_ROWS.get(table, 0)
        full_here = m.group(1) == "SCAN" and "USING" not in st
        touched += size if full_here else (size // 300 if "PRIMARY KEY" not in st and "(CN_NO=?)" not in st else 0)
    full = any(st.startswith("SCAN") and "USING" not in st and
               alias.get(st.split()[1].upper(), st.split()[1].upper()) in ("CNSGN", "FRT_BILL") for st in steps)
    secs = touched * ROW_BYTES / 1e9 / 0.12
    return {"plan": steps, "full scan of a big table": full, "rows touched in production": touched,
            "seconds on the live server": round(secs, 1),
            "send it to": "the nightly copy (or refuse on the live server)" if secs > 5 else "the replica: fine"}


# ------------------------------------------------------------------ 2. cost at full use
def costs(usd_per_question: float, questions_a_month: int = 2100, growth_pct: float = 6.0,
          months: int = 12) -> pd.DataFrame:
    rows, q = [], questions_a_month
    for m in range(1, months + 1):
        rows.append({"month": m, "questions": int(q), "model cost ₹": round(q * usd_per_question * USD_INR)})
        q *= 1 + growth_pct / 100
    return pd.DataFrame(rows)


def cache_saving(usd_per_question: float, questions_a_month: int = 83_000, repeat_share: float = 0.38,
                 rows_per_question: float = 6_000_000) -> dict:
    """Many questions repeat ("on-time % for my branch last month"). A verified-answer cache keyed on the SQL serves
    them without calling the model or the database. At full rollout the database load matters more than the model
    bill."""
    saved = questions_a_month * repeat_share
    return {"questions a month": questions_a_month, "served from the cache": round(saved),
            "model cost saved ₹ a month": round(saved * usd_per_question * USD_INR),
            "database rows not scanned a month": f"{saved * rows_per_question / 1e9:.0f} billion",
            "rule": "cache by (SQL, business date): yesterday's answer is never served for today"}


# ------------------------------------------------------------------ 3. a year in production, simulated
ROLES = ["Branch manager", "Operations", "Finance", "Sales", "MD's office"]
ROLE_W = [45, 20, 15, 15, 5]
TEMPLATE_W = {"delivered": 10, "revenue": 14, "ontime": 16, "top_customers": 6, "in_transit": 12, "tonnes": 5,
              "overdue": 8, "unpaid_branch": 8, "transit_days": 6, "hired": 2, "returns": 4, "gst": 3,
              "contract": 1, "route": 2, "zones": 2, "late_customer": 1, "cancel_month": 0.5}
H_DAY = (7, 14)                 # month, day IT adds status 'H'


def production(n: int = 1_000_000, seed: int = 21) -> pd.DataFrame:
    """A year after rollout to every branch (about 1,200 people, 83,000 questions a month).
    One row per question for 2026: month, day, role, branch, question type, tries, result, thumbs down, rows
    scanned, cost, time. From 14 July, questions about consignments in transit undercount (status 'H' is new and
    the dictionary doesn't know it), and managers start pressing thumbs down."""
    rng = np.random.default_rng(seed)
    month = rng.integers(1, 13, n)
    day = rng.integers(1, 29, n)
    w = np.array(ROLE_W, float)
    role = rng.choice(np.array(ROLES), n, p=w / w.sum())
    branch = rng.choice(np.array([c for c, *_ in db.BRANCHES]), n)
    tw = np.array(list(TEMPLATE_W.values()), float)
    kind = rng.choice(np.array(list(TEMPLATE_W)), n, p=tw / tw.sum())
    after = (month > H_DAY[0]) | ((month == H_DAY[0]) & (day >= H_DAY[1]))
    hit = np.isin(kind, ["in_transit", "ontime", "transit_days"]) & after
    tries = 1 + (rng.random(n) < 0.12) + (rng.random(n) < 0.02)
    blocked = rng.random(n) < 0.004
    thumbs = rng.random(n) < np.where(hit, np.where(kind == "in_transit", 0.22, 0.07), 0.015)
    scanned = np.where(np.isin(kind, ["top_customers", "zones", "cancel_month", "overdue"]),
                       rng.integers(2_000_000, 40_000_000, n), rng.integers(5_000, 150_000, n))
    cost = (tries * rng.uniform(0.00022, 0.00030, n)).round(6)
    ms = rng.lognormal(np.log(1800), 0.35, n) * tries
    df = pd.DataFrame({"question": np.arange(1, n + 1), "month": month, "day": day, "role": role, "branch": branch,
                       "kind": kind, "tries": tries, "blocked": blocked, "thumbs_down": thumbs,
                       "rows_scanned": scanned, "cost_usd": cost, "latency_ms": ms.round()})
    for col in ("role", "branch", "kind"):
        df[col] = df[col].astype("category")
    return df


def con(df: pd.DataFrame):
    """A DuckDB connection with the year's questions as the table `questions`."""
    import duckdb
    c = duckdb.connect()
    c.register("questions", df)
    return c


QUERIES = {
    "Questions, cost and speed by month": """
        SELECT month, count(*) AS questions, round(avg(tries), 2) AS avg_tries,
               round(sum(cost_usd), 2) AS model_cost_usd, round(quantile_cont(latency_ms, 0.95)) AS p95_ms
        FROM questions GROUP BY month ORDER BY month""",
    "Thumbs down by question type, before and after July": """
        SELECT kind, round(100 * avg(CASE WHEN month < 7 THEN thumbs_down::INT END), 1) AS jan_jun_pct,
               round(100 * avg(CASE WHEN month > 7 THEN thumbs_down::INT END), 1) AS aug_dec_pct
        FROM questions GROUP BY kind ORDER BY aug_dec_pct DESC""",
    "Who asks what": """
        SELECT role, count(*) AS questions, mode(kind) AS most_asked
        FROM questions GROUP BY role ORDER BY questions DESC""",
    "Heavy questions: rows scanned": """
        SELECT kind, count(*) AS questions, round(avg(rows_scanned) / 1e6, 1) AS avg_million_rows
        FROM questions GROUP BY kind ORDER BY avg_million_rows DESC LIMIT 6""",
}


# ------------------------------------------------------------------ 4. the golden-set alarm
def golden_alarm(start=(6, 1), end=(8, 31), seed: int = 5) -> pd.DataFrame:
    """Every night, re-run the verified questions and compare with the numbers finance and MIS already publish.
    Before 14 July they match. After, 'in transit' and 'on-time' disagree with the MIS report: IT's new status 'H'
    holds consignments the dictionary has never heard of."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(f"2026-{start[0]:02d}-{start[1]:02d}", f"2026-{end[0]:02d}-{end[1]:02d}")
    rows = []
    for d in days:
        after = (d.month, d.day) >= H_DAY
        held = int(rng.integers(40, 90)) if after else 0
        for kind, base in (("in_transit", 1200), ("ontime", 85.0)):
            ours = base + rng.normal(0, base * 0.002)
            mis = ours + (held if kind == "in_transit" else (-held / 40 if after else 0))
            gap = abs(ours - mis) / mis * 100
            rows.append({"date": d.date(), "question": kind, "assistant": round(ours, 1), "MIS report": round(mis, 1),
                         "gap %": round(gap, 2), "alarm": "MISMATCH" if gap > 1 else ""})
    return pd.DataFrame(rows)


def first_alarm(df: pd.DataFrame) -> dict:
    hit = df[df.alarm == "MISMATCH"]
    return {"first alarm": str(hit.date.min()) if len(hit) else None, "alarm days": int(hit.date.nunique()),
            "questions affected": sorted(hit.question.unique())}


def answerable_kinds() -> list[str]:
    return [t.id for t in Q.T]
