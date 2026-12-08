"""Scale it up: from 60 invoices to a million.

Three questions a client asks once the pilot works:
  1. "We have 3 years of archive, about a million invoices. How long, and how much?"  -> plan()
  2. "Show me how it's doing across the year, by supplier."                          -> production() + DuckDB
  3. "How do we know it's still right, if nobody looks at 73% of invoices?"          -> audit()

The million rows are simulated from the pilot's measured rates (with one supplier changing its invoice design
in September), so the queries and the drift alarm have something real to find. DuckDB runs SQL on them in
seconds inside Colab: no warehouse needed at this size.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import domain as D
from .roi import USD_INR


@dataclass
class Limits:
    requests_per_minute: int = 4000          # assumption: your account's rate limits (check the Console)
    input_tokens_per_minute: int = 2_000_000
    concurrency: int = 64                    # requests in flight at once from your workers
    batch_size: int = 100_000                # Message Batches API: up to 100,000 requests per batch
    batch_hours: float = 1.0                 # most batches finish within an hour (24 h at most)


def plan(volume: int = 1_000_000, usd_per_invoice: float = 0.0056, seconds_per_invoice: float = 6.3,
         tokens_in_per_invoice: int = 2500, limits: Limits | None = None) -> pd.DataFrame:
    """Live calls vs the Batch API for a backlog: time, cost, and what limits you first."""
    L = limits or Limits()
    by_concurrency = L.concurrency * 60 / seconds_per_invoice          # invoices a minute
    by_rpm = L.requests_per_minute
    by_tpm = L.input_tokens_per_minute / tokens_in_per_invoice
    per_min = min(by_concurrency, by_rpm, by_tpm)
    limit = {by_concurrency: "your concurrency", by_rpm: "requests per minute", by_tpm: "input tokens per minute"}[per_min]
    live_hours = volume / per_min / 60
    batches = math.ceil(volume / L.batch_size)
    rows = [
        {"way": "Live calls (Messages API)", "time": f"{live_hours:,.1f} hours", "limited by": limit,
         "cost $": round(volume * usd_per_invoice), "cost ₹": round(volume * usd_per_invoice * USD_INR),
         "good for": "invoices arriving today: an answer in seconds"},
        {"way": "Message Batches API", "time": f"~{batches * L.batch_hours:,.0f} hours if run one after another "
                                              f"({batches} batches); under a day if submitted together",
         "limited by": "batch queue (results within 24 h)",
         "cost $": round(volume * usd_per_invoice * 0.5), "cost ₹": round(volume * usd_per_invoice * 0.5 * USD_INR),
         "good for": "the archive backlog and nightly bulk: half the price"},
    ]
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ a year in production, simulated
SUPPLIER_MIX = [s.code for s in D.SUPPLIERS]
AUTO_RATE = {"digital PDF": 0.86, "scanned PDF": 0.70, "phone photo": 0.48}


def production(n: int = 1_000_000, seed: int = 7, drift_supplier: str = "V-1006", drift_month: int = 9) -> pd.DataFrame:
    """One row per invoice for a year: month, supplier, format, route, cost, seconds, the first failed check."""
    rng = np.random.default_rng(seed)
    month_w = np.array([7, 7, 8, 8, 8, 9, 9, 9, 10, 12, 8, 7], dtype=float)     # Oct-Nov festive peak
    month = rng.choice(np.arange(1, 13), n, p=month_w / month_w.sum())
    sup_w = np.array([14, 9, 8, 11, 6, 9, 8, 10, 12, 13], dtype=float)
    supplier = rng.choice(np.array(SUPPLIER_MIX), n, p=sup_w / sup_w.sum())
    fmt = rng.choice(np.array(["digital PDF", "scanned PDF", "phone photo"]), n, p=[0.50, 0.40, 0.10])
    base = np.vectorize(AUTO_RATE.get)(fmt)
    drifted = (supplier == drift_supplier) & (month >= drift_month)
    base = np.where(drifted, 0.15, base)                       # new invoice design: checks start failing
    u = rng.random(n)
    reject = u < 0.03
    auto = (~reject) & (u < 0.03 + base * 0.97)
    confirm = (~reject) & (~auto) & (rng.random(n) < 0.25)
    route = np.where(reject, "reject", np.where(auto, "auto", np.where(confirm, "confirm", "review")))
    escalated = (route != "auto") & (route != "reject") | (rng.random(n) < 0.05)
    cost = np.where(escalated, 0.0127, 0.00106) * rng.uniform(0.85, 1.25, n)
    seconds = np.where(escalated, 9.5, 3.2) * rng.lognormal(0, 0.35, n)
    checks = np.array(["Each line: qty x rate = amount", "Sub-total + tax = grand total",
                       "Supplier GSTIN is valid (checksum)", "Invoice date is sensible",
                       "Supplier is in the vendor master", "Right tax type for the supplier's state"])
    fail = np.where(route == "review", rng.choice(checks, n, p=[0.32, 0.27, 0.12, 0.11, 0.10, 0.08]), None)
    fail = np.where(drifted & (route == "review"), "Each line: qty x rate = amount", fail)
    fail = np.where(route == "reject", "Not already received / not an invoice", fail)
    escaped = (route == "auto") & (rng.random(n) < 0.0004)    # the true rate the audit must estimate (0.4 per 1,000)
    df = pd.DataFrame({"invoice": np.arange(1, n + 1), "month": month, "supplier": supplier, "format": fmt,
                       "route": route, "escalated": escalated, "cost_usd": cost.round(5), "seconds": seconds.round(2),
                       "failed_check": fail, "escaped": escaped})
    for col in ("supplier", "format", "route", "failed_check"):      # repeated strings: store each once
        df[col] = df[col].astype("category")
    return df


def save_parquet(df: pd.DataFrame, path: str = "results/year.parquet") -> dict:
    """Write the year to Parquet (columnar, compressed): the format warehouses and DuckDB read fastest."""
    from pathlib import Path
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    c = con(df)
    c.execute(f"COPY invoices TO '{path}' (FORMAT parquet)")
    return {"rows": len(df), "in memory MB": round(df.memory_usage(deep=True).sum() / 1e6, 1),
            "parquet file MB": round(Path(path).stat().st_size / 1e6, 1)}


def con(df: pd.DataFrame):
    """A DuckDB connection with the year's invoices as the table `invoices`."""
    import duckdb
    c = duckdb.connect()
    c.register("invoices", df)
    return c


QUERIES = {
    "Automation and cost by month": """
        SELECT month, count(*) AS invoices,
               round(100 * avg((route = 'auto')::INT), 1) AS auto_pct,
               round(sum(cost_usd), 0) AS model_cost_usd,
               round(quantile_cont(seconds, 0.95), 1) AS p95_seconds
        FROM invoices GROUP BY month ORDER BY month""",
    "Why invoices go to review": """
        SELECT failed_check, count(*) AS invoices, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
        FROM invoices WHERE route IN ('review', 'reject') GROUP BY failed_check ORDER BY invoices DESC""",
    "Auto rate by supplier, before and after September": """
        SELECT supplier,
               round(100 * avg(CASE WHEN month < 9 THEN (route = 'auto')::INT END), 1) AS auto_pct_jan_aug,
               round(100 * avg(CASE WHEN month >= 9 THEN (route = 'auto')::INT END), 1) AS auto_pct_sep_dec
        FROM invoices GROUP BY supplier ORDER BY auto_pct_sep_dec""",
}


def drift_alarm(df: pd.DataFrame, drop_points: float = 25.0) -> pd.DataFrame:
    """Flag a supplier whose auto-approval rate this month fell well below its own average so far."""
    c = con(df)
    q = f"""
        WITH m AS (SELECT supplier, month, avg((route = 'auto')::INT) * 100 AS auto_pct, count(*) AS n
                   FROM invoices GROUP BY supplier, month),
             b AS (SELECT supplier, month, auto_pct, n,
                          avg(auto_pct) OVER (PARTITION BY supplier ORDER BY month
                                              ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS usual
                   FROM m)
        SELECT supplier, month, round(usual, 1) AS usual_auto_pct, round(auto_pct, 1) AS this_month_pct,
               round(usual - auto_pct, 1) AS drop_points, n AS invoices
        FROM b WHERE usual - auto_pct >= {drop_points} ORDER BY month, supplier"""
    return c.execute(q).df()


# ------------------------------------------------------------------ the audit: is it still right?
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval for a rate seen k times in n (Wilson score)."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - r) / d, (c + r) / d


def audit(df: pd.DataFrame, sample_pct: float = 0.5, seed: int = 3) -> dict:
    """A person re-checks a random sample of auto-approved invoices. Estimate the escaped-error rate from it."""
    auto = df[df["route"] == "auto"]
    n = max(1, int(len(auto) * sample_pct / 100))
    s = auto.sample(n, random_state=seed)
    k = int(s["escaped"].sum())
    lo, hi = wilson(k, n)
    return {"auto-approved invoices": len(auto), "audited": n, "errors found": k,
            "estimated escaped per 1,000": round(1000 * k / n, 2),
            "95% range per 1,000": f"{1000 * lo:.2f} to {1000 * hi:.2f}",
            "person-hours for the audit (2 min each)": round(n * 2 / 60, 1)}
