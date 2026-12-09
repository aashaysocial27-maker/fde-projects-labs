"""Quality: every design on the 56 golden questions, three runs, paired with today's tutor.

A cost cut ships only if quality holds, by the rules the head of academics signed (see RULES). The statistics are
Project 5's: a pass rate with a bootstrap interval, and the paired difference question by question.
"""
from __future__ import annotations

from functools import lru_cache

import pandas as pd

from fdelab.p5.measure import ci, paired

from . import bill as B, golden as G, tutor as T

RUNS = 3
RULES = {  # signed before testing: (what, limit)
    "all": ("All questions: not worse than today", 2.0),
    "hard": ("Hard (JEE/NEET) questions: not worse than today", 5.0),
    "followup": ("Follow-ups: not worse than today", 5.0),
    "cut": ("Replies cut off by max_tokens", 0),
    "first_word": ("First word, p95 (seconds)", 1.5),
    "bill": ("Monthly bill, % of today's", 50),
}


def run(d: T.Design, runs: int = RUNS, real: bool = False, session=None) -> pd.DataFrame:
    """Every golden question, `runs` times, under a design: one row per reply."""
    if not real:
        return _cached(d, runs).copy()
    return _rows(d, runs, True, session)


@lru_cache(maxsize=64)
def _cached(d: T.Design, runs: int) -> pd.DataFrame:
    return _rows(d, runs, False, None)


def _rows(d, runs, real, session):
    rows = []
    for c in G.cases():
        for r in range(runs):
            a = T.answer(c, d, session, real, r)
            rows.append({"id": c["id"], "subject": c["subject"], "level": c["level"], "kind": c["kind"],
                         "run": r, "model": a.model, "right": a.right, "cut": a.stop_reason == "max_tokens",
                         "cost": a.cost, "ttft": a.ttft, "mode": a.mode, "text": a.text})
    return pd.DataFrame(rows)


def _frame(df):
    return df.assign(final=df["right"].astype(float))


def scorecard(df: pd.DataFrame) -> dict:
    rate, lo, hi = ci(df["right"])
    return {"pass %": rate, "95% interval": f"{lo:g}–{hi:g}", "hard pass %": round(100 * df[df.level == "hard"]
                                                                                    .right.mean(), 1),
            "follow-up pass %": round(100 * df[df.kind == "followup"].right.mean(), 1),
            "cut off": int(df["cut"].sum()), "answers": len(df)}


def by_group(df: pd.DataFrame, col: str = "level") -> pd.DataFrame:
    g = df.groupby(col).agg(answers=("right", "size"), right=("right", "sum"))
    g["pass %"] = (100 * g.right / g.answers).round(1)
    return g.reset_index()


def compare_to_today(d: T.Design, part: str = "all") -> dict:
    """Paired difference (points) vs today's tutor, on all questions or one part (hard / followup)."""
    a, b = run(d), run(T.DESIGNS[T.TODAY])
    if part == "hard":
        a, b = a[a.level == "hard"], b[b.level == "hard"]
    elif part == "followup":
        a, b = a[a.kind == "followup"], b[b.kind == "followup"]
    return paired(_frame(a), _frame(b))


def gate(d: T.Design, rules: dict | None = None) -> dict:
    """The rules, run by code, for one design: SHIP if every rule passes."""
    rules = rules or {k: v[1] for k, v in RULES.items()}
    df = run(d)
    rows = []
    for part in ("all", "hard", "followup"):
        p = compare_to_today(d, part)
        ok = p["difference"] >= -rules[part] and p["high"] >= 0
        rows.append({"rule": RULES[part][0], "value": f"{p['difference']:+g} ({p['low']:+g} to {p['high']:+g})",
                     "limit": f"≥ -{rules[part]:g}, interval not all below 0", "ok": ok})
    cut = int(df["cut"].sum())
    rows.append({"rule": RULES["cut"][0], "value": str(cut), "limit": f"≤ {rules['cut']:g}", "ok": cut <= rules["cut"]})
    fw = B.latency(d)["first word p95 s"]
    rows.append({"rule": RULES["first_word"][0], "value": f"{fw:g}", "limit": f"≤ {rules['first_word']:g}",
                 "ok": fw <= rules["first_word"]})
    usd = B.total(d)
    share = round(100 * usd / B.total(T.DESIGNS[T.TODAY]))
    rows.append({"rule": RULES["bill"][0], "value": f"{share}% (${usd:,})", "limit": f"≤ {rules['bill']:g}%",
                 "ok": share <= rules["bill"]})
    t = pd.DataFrame(rows)
    return {"design": d.label, "verdict": "SHIP" if t.ok.all() else "BLOCK", "table": t,
            "failed": [r.rule for r in t.itertuples() if not r.ok], "USD a month": usd,
            "vs today %": round(100 * usd / B.total(T.DESIGNS[T.TODAY]))}


def ladder() -> pd.DataFrame:
    """Every design: money, waiting, quality, and the gate's verdict."""
    rows = []
    for k in T.LADDER:
        d = T.DESIGNS[k]
        g = gate(d)
        s = scorecard(run(d))
        rows.append({"design": d.label, "USD a month": g["USD a month"], "vs today %": g["vs today %"],
                     "pass %": s["pass %"], "hard pass %": s["hard pass %"], "follow-up pass %": s["follow-up pass %"],
                     "cut off": s["cut off"], "first word p95 s": B.latency(d)["first word p95 s"],
                     "gate": g["verdict"]})
    return pd.DataFrame(rows)


def breaks() -> pd.DataFrame:
    """Each shortcut against the honest version of the same step."""
    base = {"cache_date_first": "d2", "trim_no_summary": "d3", "one_small_cap": "d4", "route_by_length": "d5"}
    rows = []
    for b, k in base.items():
        good, bad = T.DESIGNS[k], T.design(k, (b,))
        sg, sb = scorecard(run(good)), scorecard(run(bad))
        gb = gate(bad)
        rows.append({"shortcut": T.BREAKS[b][0], "instead of": good.label, "USD a month": B.total(bad),
                     "honest USD a month": B.total(good), "pass %": sb["pass %"], "honest pass %": sg["pass %"],
                     "hard pass %": sb["hard pass %"], "follow-up pass %": sb["follow-up pass %"],
                     "cut off": sb["cut off"], "gate": gb["verdict"] + (": " + "; ".join(gb["failed"])
                                                                         if gb["failed"] else "")})
    return pd.DataFrame(rows)
