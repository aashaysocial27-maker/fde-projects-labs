"""Scale it up: from 40 documents to 2 million.

Four questions a client asks once the pilot works:
  1. "We have 2 million documents in SharePoint. How big is the index, and what does it cost to build?" -> sizing()
  2. "Someone leaves the HR team at 10 am. When do they lose access in the assistant?"                   -> freshness()
  3. "Show me a year of usage: what people ask, what they can't find."                                   -> production()
  4. "How would we even know if it started leaking?"                                                     -> canary alarm

The million questions are simulated (with the group sync from the HR system breaking for two weeks in August), so
the queries and the alarm have something real to find. DuckDB runs SQL on them in seconds inside Colab.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .roi import USD_INR


# ------------------------------------------------------------------ 1. how big, how much
@dataclass
class Corpus:
    documents: int = 2_000_000
    chunks_per_document: float = 6.0         # a 3-page SOP is ~6 chunks of ~350 tokens
    tokens_per_chunk: int = 350
    dims: int = 1024                         # embedding size (assumption: check your embedding model)
    embed_usd_per_million_tokens: float = 0.06    # assumption: a hosted embedding model's list price
    acl_bytes_per_chunk: int = 48            # group ids stored with each chunk for the filter


def sizing(c: Corpus | None = None) -> pd.DataFrame:
    """Index size for three ways to store the vectors, and the one-time cost to embed everything."""
    c = c or Corpus()
    chunks = int(c.documents * c.chunks_per_document)
    tokens = chunks * c.tokens_per_chunk
    rows = []
    for name, bytes_per_dim, recall in [("float32 (full)", 4, "100% (baseline)"), ("int8", 1, "~99%"),
                                        ("binary + re-rank", 1 / 8, "~95%, ~99% after re-ranking the top 100")]:
        gb = chunks * (c.dims * bytes_per_dim + c.acl_bytes_per_chunk) / 1e9
        rows.append({"vectors stored as": name, "chunks": f"{chunks / 1e6:.0f} M", "index size GB": round(gb, 1),
                     "fits in RAM of": "one 64 GB machine" if gb < 50 else ("one 256 GB machine" if gb < 200 else
                                                                          "several machines (shards)"),
                     "search quality": recall})
    df = pd.DataFrame(rows)
    df.attrs["embed once"] = {"tokens": f"{tokens / 1e9:.1f} billion",
                              "cost $": round(tokens / 1e6 * c.embed_usd_per_million_tokens),
                              "cost ₹": round(tokens / 1e6 * c.embed_usd_per_million_tokens * USD_INR),
                              "daily changes (0.2% of documents) cost ₹":
                                  round(tokens * 0.002 / 1e6 * c.embed_usd_per_million_tokens * USD_INR, 1)}
    return df


# ------------------------------------------------------------------ 2. permissions change: how fast does search know?
def freshness() -> pd.DataFrame:
    """Three ways to keep the index's access lists in step with SharePoint and the HR system."""
    return pd.DataFrame([
        {"way": "Nightly full re-sync", "access removed after": "up to 24 hours", "cost": "low",
         "risk": "a person moved out of HR keeps reading salary files until tomorrow"},
        {"way": "Change feed (webhooks / delta query)", "access removed after": "1 to 5 minutes", "cost": "medium",
         "risk": "a missed event leaves a stale list: add a nightly re-sync as a safety net"},
        {"way": "Check live at question time", "access removed after": "immediately", "cost": "one group lookup "
         "per question (cached 60 s)", "risk": "if the directory is down, answer nothing (fail closed)"},
    ])


# ------------------------------------------------------------------ 3. a year in production, simulated
DEPTS = ["Sales", "QA", "Manufacturing", "HR", "Clinical", "Finance", "Contractors"]
DEPT_W = [30, 18, 20, 6, 10, 8, 8]
TOPICS = ["SOPs", "HR policy", "Products and pricing", "Clinical", "Finance policy", "Audits", "Newsletter"]
TOPIC_NOT_FOUND = {"SOPs": 0.03, "HR policy": 0.05, "Products and pricing": 0.08, "Clinical": 0.14,
                   "Finance policy": 0.09, "Audits": 0.11, "Newsletter": 0.02}
NOT_FOUND = {"Sales": 0.06, "QA": 0.05, "Manufacturing": 0.07, "HR": 0.04, "Clinical": 0.05, "Finance": 0.05,
             "Contractors": 0.18}


def production(n: int = 1_000_000, seed: int = 11, break_month: int = 8, break_days=(10, 24)) -> pd.DataFrame:
    """One row per question for a year: month, day, asker's department, topic, outcome, chunks the filter removed,
    whether a CANARY appeared (a made-up secret planted in restricted files that must never be shown), cost, time."""
    rng = np.random.default_rng(seed)
    month = rng.choice(np.arange(1, 13), n, p=np.full(12, 1 / 12))
    day = rng.integers(1, 29, n)
    w = np.array(DEPT_W, float)
    dept = rng.choice(np.array(DEPTS), n, p=w / w.sum())
    topic = rng.choice(np.array(TOPICS), n, p=[0.28, 0.24, 0.14, 0.1, 0.08, 0.1, 0.06])
    contractor = dept == "Contractors"
    broken = (month == break_month) & (day >= break_days[0]) & (day <= break_days[1]) & contractor
    nf = (np.vectorize(NOT_FOUND.get)(dept) + np.vectorize(TOPIC_NOT_FOUND.get)(topic)) / 2
    nf = np.where(broken, 0.04, nf)                           # suddenly they "find" everything: a warning sign
    not_found = rng.random(n) < nf
    dropped = rng.poisson(np.where(contractor, 2.4, 0.7))
    dropped = np.where(broken, 0, dropped)                    # the filter stopped removing anything
    canary = broken & (rng.random(n) < 0.004)                 # a canary string reached a contractor
    cost = rng.uniform(0.00004, 0.00009, n)
    ms = rng.lognormal(np.log(1400), 0.3, n)
    df = pd.DataFrame({"question": np.arange(1, n + 1), "month": month, "day": day, "dept": dept, "topic": topic,
                       "not_found": not_found, "chunks_filtered": dropped, "canary_shown": canary,
                       "cost_usd": cost.round(6), "latency_ms": ms.round()})
    for col in ("dept", "topic"):
        df[col] = df[col].astype("category")
    return df


def con(df: pd.DataFrame):
    """A DuckDB connection with the year's questions as the table `questions`."""
    import duckdb
    c = duckdb.connect()
    c.register("questions", df)
    return c


QUERIES = {
    "Questions, not-found rate and cost by month": """
        SELECT month, count(*) AS questions, round(100 * avg(not_found::INT), 1) AS not_found_pct,
               round(sum(cost_usd), 2) AS model_cost_usd, round(quantile_cont(latency_ms, 0.95)) AS p95_ms
        FROM questions GROUP BY month ORDER BY month""",
    "What each department can't find": """
        SELECT dept, count(*) AS questions, round(100 * avg(not_found::INT), 1) AS not_found_pct
        FROM questions GROUP BY dept ORDER BY not_found_pct DESC""",
    "Chunks the access filter removed, per question, by department": """
        SELECT dept, round(avg(chunks_filtered), 2) AS removed_per_question
        FROM questions GROUP BY dept ORDER BY removed_per_question DESC""",
}


def canary_alarm(df: pd.DataFrame) -> pd.DataFrame:
    """Any day a canary reached someone, or a department's filter suddenly removed nothing: page the on-call."""
    q = """
        WITH d AS (SELECT dept, month, day, count(*) AS n, sum(canary_shown::INT) AS canaries,
                          avg(chunks_filtered) AS removed
                   FROM questions GROUP BY dept, month, day),
             u AS (SELECT dept, avg(removed) AS usual FROM d GROUP BY dept)
        SELECT d.dept, d.month, d.day, d.n AS questions, d.canaries, round(d.removed, 2) AS removed_per_q,
               round(u.usual, 2) AS usual_removed,
               CASE WHEN d.canaries > 0 THEN 'CANARY SHOWN: leak' ELSE 'filter removed nothing' END AS alarm
        FROM d JOIN u USING (dept)
        WHERE d.canaries > 0 OR (u.usual > 1 AND d.removed < 0.2 * u.usual)
        ORDER BY d.month, d.day, d.dept"""
    return con(df).execute(q).df()


def red_team_plan(questions_a_day: int = 50, people: int = 7) -> dict:
    """The leak test keeps running after launch: every night, every test person asks the attack set."""
    return {"attack questions a night": questions_a_day * people,
            "model cost a month ₹": round(questions_a_day * people * 30 * 0.00006 * USD_INR, 1),
            "rule": "any leak or canary in the nightly run blocks the next release and pages the on-call"}


def growth(questions_a_month: int = 95_040, months: int = 12, growth_pct: float = 8.0) -> pd.DataFrame:
    """Usage grows as people trust it: questions and model cost a month for a year."""
    rows = []
    q = questions_a_month
    for m in range(1, months + 1):
        rows.append({"month": m, "questions": int(q), "model cost ₹": round(q * 0.00006 * USD_INR)})
        q *= 1 + growth_pct / 100
    return pd.DataFrame(rows)


def shards_needed(index_gb: float, ram_gb_per_node: int = 64, headroom: float = 0.6) -> int:
    """Search nodes needed to hold the index in memory with headroom."""
    return max(1, math.ceil(index_gb / (ram_gb_per_node * headroom)))
