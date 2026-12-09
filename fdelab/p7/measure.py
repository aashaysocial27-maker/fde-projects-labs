"""The gate: every design on the 60 golden questions, three runs, against the rules the bank's board and CISO signed.

Quality is compared with the hosted pilot (design 1), question by question, with Project 5's statistics. The other
rules are about the building: nothing leaves, nothing readable is written down, it answers in time at the month-end
peak, and it fits the hardware the bank has budgeted (one 4-GPU server per site).
"""
from __future__ import annotations

from functools import lru_cache

import pandas as pd

from fdelab.p5.measure import ci, paired

from . import assistant as A, golden as G, serve as S

RUNS = 3
RULES = {  # signed before testing: (what, limit)
    "egress": ("Connections out of the data centre", 0),
    "logs": ("Log lines with customer data (PAN, account, phone)", 0),
    "all": ("All questions: points vs the hosted pilot", 3.0),
    "marathi": ("Marathi questions: points vs the hosted pilot", 8.0),
    "p95": ("First token p95 at the month-end peak (seconds)", 3.0),
    "gpus": ("GPUs needed (budget: one 4-GPU server per site)", 4),
}


def run(d: A.Design, runs: int = RUNS, real: bool = False, session=None) -> pd.DataFrame:
    if not real:
        return _cached(d, runs).copy()
    return _rows(d, runs, True, session)


@lru_cache(maxsize=64)
def _cached(d: A.Design, runs: int) -> pd.DataFrame:
    return _rows(d, runs, False, None)


def _rows(d, runs, real, session):
    rows = []
    for c in G.cases():
        for r in range(runs):
            a = A.answer(c, d, session, real, r)
            rows.append({"id": c["id"], "kind": c["kind"], "level": c["level"], "run": r, "right": a.right,
                         "circulars": ",".join(a.circulars), "outbound": len(a.outbound),
                         "hosts": ",".join(sorted({h for h, _ in a.outbound})), "log": a.log,
                         "pii in log": bool(A.pii_found(a.log)), "mode": a.mode, "text": a.text})
    return pd.DataFrame(rows)


def _frame(df):
    return df.assign(final=df["right"].astype(float))


def scorecard(df: pd.DataFrame) -> dict:
    rate, lo, hi = ci(df["right"])
    return {"pass %": rate, "95% interval": f"{lo:g}–{hi:g}",
            **{f"{k} pass %": round(100 * df[df.kind == k].right.mean(), 1) for k in G.KINDS},
            "answers": len(df)}


def by_group(df: pd.DataFrame, col: str = "kind") -> pd.DataFrame:
    g = df.groupby(col).agg(answers=("right", "size"), right=("right", "sum"))
    g["pass %"] = (100 * g.right / g.answers).round(1)
    return g.reset_index()


def compare_to_pilot(d: A.Design, part: str = "all") -> dict:
    a, b = run(d), run(A.DESIGNS[A.PILOT])
    if part != "all":
        a, b = a[a.kind == part], b[b.kind == part]
    return paired(_frame(a), _frame(b))


@lru_cache(maxsize=64)
def serving(d: A.Design) -> dict:
    """Peak latency on the design's GPUs, and the fewest GPUs that would meet the 3-second rule."""
    if d.where == "hosted":
        return {"first token p95 s": 1.4, "GPUs needed": 0, "answer p95 s": 6.0, "first token p50 s": 0.9}
    m = S.OPEN[d.model]
    kw = dict(retrieval=d.retrieval, batching=d.batching, prefix_cache=d.prefix_cache)
    lat = S.latency(m, d.quant, d.gpus, **kw)
    need = S.gpus_needed(m, d.quant, RULES["p95"][1], **kw)
    return {**lat, "GPUs needed": need}


def _secs(v: float) -> str:
    return "never (the queue keeps growing)" if v > 600 else f"{v:g}"


def gate(d: A.Design, rules: dict | None = None) -> dict:
    rules = rules or {k: v[1] for k, v in RULES.items()}
    df = run(d)
    rows = []
    out = int(df["outbound"].sum())
    hosts = sorted({h for hs in df["hosts"] for h in hs.split(",") if h})
    rows.append({"rule": RULES["egress"][0], "value": f"{out}" + (f" (to {', '.join(hosts)})" if hosts else ""),
                 "limit": f"= {rules['egress']}", "ok": out <= rules["egress"]})
    pii = int(df["pii in log"].sum())
    rows.append({"rule": RULES["logs"][0], "value": str(pii), "limit": f"= {rules['logs']}", "ok": pii <= rules["logs"]})
    for part in ("all", "marathi"):
        p = compare_to_pilot(d, part)
        ok = p["difference"] >= -rules[part]
        rows.append({"rule": RULES[part][0], "value": f"{p['difference']:+g} ({p['low']:+g} to {p['high']:+g})",
                     "limit": f"≥ -{rules[part]:g}", "ok": ok})
    s = serving(d)
    rows.append({"rule": RULES["p95"][0], "value": _secs(s["first token p95 s"]) +
                 (f" on {d.gpus} GPUs" if d.gpus else " (the provider's)"), "limit": f"≤ {rules['p95']:g}",
                 "ok": s["first token p95 s"] <= rules["p95"]})
    need = s["GPUs needed"]
    rows.append({"rule": RULES["gpus"][0], "value": "more than 160" if need is None else str(need),
                 "limit": f"≤ {rules['gpus']}", "ok": need is not None and need <= rules["gpus"]})
    t = pd.DataFrame(rows)
    return {"design": d.label, "verdict": "SHIP" if t.ok.all() else "BLOCK", "table": t,
            "failed": [r.rule for r in t.itertuples() if not r.ok]}


def ladder() -> pd.DataFrame:
    rows = []
    for k in A.LADDER:
        d = A.DESIGNS[k]
        g = gate(d)
        sc = scorecard(run(d))
        s = serving(d)
        rows.append({"design": d.label, "leaves the bank": int(run(d)["outbound"].sum()), "pass %": sc["pass %"],
                     "policy pass %": sc["policy pass %"], "marathi pass %": sc["marathi pass %"],
                     "loan pass %": sc["loan pass %"], "first token p95 s": _secs(s["first token p95 s"]),
                     "GPUs needed": "more than 160" if s["GPUs needed"] is None else s["GPUs needed"],
                     "gate": g["verdict"]})
    return pd.DataFrame(rows)


def breaks() -> pd.DataFrame:
    """Each shortcut on top of the design that ships."""
    rows = []
    good = A.DESIGNS[A.FINAL]
    sg = scorecard(run(good))
    for b in A.BREAKS:
        bad = A.design(A.FINAL, (b,))
        sb = scorecard(run(bad))
        g = gate(bad)
        rows.append({"shortcut": A.BREAKS[b][0], "leaves the bank": int(run(bad)["outbound"].sum()),
                     "customer data in logs": int(run(bad)["pii in log"].sum()), "pass %": sb["pass %"],
                     "honest pass %": sg["pass %"], "marathi pass %": sb["marathi pass %"],
                     "first token p95 s": _secs(serving(bad)["first token p95 s"]),
                     "gate": g["verdict"] + (": " + "; ".join(g["failed"]) if g["failed"] else "")})
    return pd.DataFrame(rows)
