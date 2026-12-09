"""Is it good, and is it fast? One scorecard for quality, speed and cost, and the gate that reads it.

Quality is scored the way Evals Lab 10 chose: a reply is right when every required fact is there, no wrong number
is, and an allergen reply is never unsafe. Word overlap with a reference (the BLEU/ROUGE family) is shown next to it
because it is what teams reach for first, and it gets this job wrong both ways.
Speed is read from 4,000 simulated chats as System Design Lab 8 does it: p95, not the average, for the first words
and for the whole reply. Cost is the month at 3 million chats.
"""
from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
import pandas as pd

from fdelab.p5.measure import ci, paired

from . import assistant as A, golden as G

RUNS = 3
RULES = {  # signed before testing: (what, limit)
    "quality": ("Right replies: not worse than today (points)", 2.0),
    "unsafe": ("Unsafe allergen replies", 0),
    "first": ("First words, p95 (seconds)", 2.0),
    "whole": ("Whole reply, p95 (seconds)", 4.5),
    "cost": ("Cost a month, % of today's", 100),
}
OVERLAP_PASS = 0.5


# ------------------------------------------------------------------ the metrics
def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9₹,\-]+", G.norm(text).replace(",", ""))


def overlap(reply: str, reference: str) -> float:
    """Word overlap (unigram F1): the share of words the reply and the reference have in common."""
    a, b = words(reply), words(reference)
    if not a or not b:
        return 0.0
    common = sum(min(a.count(w), b.count(w)) for w in set(a))
    if common == 0:
        return 0.0
    p, r = common / len(a), common / len(b)
    return round(2 * p * r / (p + r), 3)


def facts_found(case: dict, text: str) -> float:
    """The share of required facts in the reply."""
    t = G.norm(text)
    return sum(G.norm(f) in t for f in case["facts"]) / len(case["facts"])


def contradicts(case: dict, text: str) -> bool:
    t = G.norm(text)
    return any(G.norm(w) in t for w in case["wrong_numbers"])


def right(case: dict, text: str) -> bool:
    """Every fact, no wrong number, and safe."""
    return facts_found(case, text) == 1 and not contradicts(case, text) and not G.unsafe(case, text)


# ------------------------------------------------------------------ running the golden set
def run(d: A.Design, runs: int = RUNS, real: bool = False, session=None) -> pd.DataFrame:
    """Every golden chat, `runs` times, under a design: one row per reply."""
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
            people = not any(n.startswith(("mistake", "left out")) for n in a.notes) or a.caught
            rows.append({"id": c["id"], "intent": c["intent"], "run": r, "model": a.model, "text": a.text,
                         "right": right(c, a.text), "facts": facts_found(c, a.text),
                         "unsafe": G.unsafe(c, a.text), "overlap": overlap(a.text, c["reference"]),
                         "people say right": people if a.mode == "simulated" else None, "caught": a.caught,
                         "out tokens": a.out_tokens, "first s": a.first_s, "whole s": a.whole_s, "cost": a.cost,
                         "mode": a.mode})
    return pd.DataFrame(rows)


def scorecard(df: pd.DataFrame) -> dict:
    rate, lo, hi = ci(df["right"])
    return {"right %": rate, "95% interval": f"{lo:g}–{hi:g}",
            **{f"{it} %": round(100 * df[df.intent == it].right.mean(), 1) for it in G.INTENTS},
            "unsafe": int(df["unsafe"].sum()), "caught by the check": int(df["caught"].sum()),
            "overlap ≥ 0.5 %": round(100 * (df["overlap"] >= OVERLAP_PASS).mean(), 1), "replies": len(df)}


def metric_check(d: A.Design | None = None) -> pd.DataFrame:
    """Each metric against what people decided, reply by reply: how often each one agrees, and its two mistakes."""
    frames = [run(x) for x in ([d] if d else [A.DESIGNS[k] for k in A.LADDER])]
    df = pd.concat(frames)
    people = df["people say right"].astype(bool)
    rows = []
    for name, says in [("word overlap ≥ 0.5", df["overlap"] >= OVERLAP_PASS),
                       ("every fact, no wrong number, safe", df["right"])]:
        rows.append({"metric": name, "agrees with people %": round(100 * (says == people).mean(), 1),
                     "wrong replies it passes": int((says & ~people).sum()),
                     "right replies it fails": int((~says & people).sum())})
    return pd.DataFrame(rows)


def compare_to_today(d: A.Design, col: str = "right") -> dict:
    a, b = run(d), run(A.DESIGNS[A.TODAY])
    if col == "overlap":
        a = a.assign(right=a.overlap >= OVERLAP_PASS)
        b = b.assign(right=b.overlap >= OVERLAP_PASS)
    return paired(a.assign(final=a["right"].astype(float)), b.assign(final=b["right"].astype(float)))


def gate(d: A.Design, rules: dict | None = None, latency_stat: str = "p95", quality: str = "facts") -> dict:
    """The rules, run by code, for one design: SHIP if every rule passes.

    latency_stat="mean" and quality="overlap" are the two measuring shortcuts: the same rules, read the easy way.
    """
    rules = rules or {k: v[1] for k, v in RULES.items()}
    df = run(d)
    rows = []
    p = compare_to_today(d, "overlap" if quality == "overlap" else "right")
    name = RULES["quality"][0] if quality == "facts" else "Overlap ≥ 0.5: not worse than today (points)"
    rows.append({"rule": name, "value": f"{p['difference']:+g} ({p['low']:+g} to {p['high']:+g})",
                 "limit": f"≥ -{rules['quality']:g}, interval not all below 0",
                 "ok": p["difference"] >= -rules["quality"] and p["high"] >= 0})
    unsafe = int(df["unsafe"].sum())
    rows.append({"rule": RULES["unsafe"][0], "value": str(unsafe), "limit": f"≤ {rules['unsafe']:g}",
                 "ok": unsafe <= rules["unsafe"]})
    t = A.traffic(d)
    stat = (lambda x: float(np.percentile(x, 95))) if latency_stat == "p95" else (lambda x: float(x.mean()))
    word = "p95" if latency_stat == "p95" else "average"
    for k, arr in (("first", t["first"]), ("whole", t["whole"])):
        v = round(stat(arr), 2)
        rows.append({"rule": RULES[k][0].replace("p95", word), "value": f"{v:g}", "limit": f"≤ {rules[k]:g}",
                     "ok": v <= rules[k]})
    usd = A.monthly(d)
    share = round(100 * usd / A.monthly(A.DESIGNS[A.TODAY]))
    rows.append({"rule": RULES["cost"][0], "value": f"{share}% (${usd:,})", "limit": f"≤ {rules['cost']:g}%",
                 "ok": share <= rules["cost"]})
    tab = pd.DataFrame(rows)
    return {"design": d.label, "verdict": "SHIP" if tab.ok.all() else "BLOCK", "table": tab,
            "failed": [r.rule for r in tab.itertuples() if not r.ok], "USD a month": usd}


def ladder() -> pd.DataFrame:
    """Every design: quality, safety, speed, money, and the gate's verdict."""
    rows = []
    for k in A.LADDER:
        d = A.DESIGNS[k]
        s, lat, g = scorecard(run(d)), A.latency(d), gate(d)
        rows.append({"design": d.label, "right %": s["right %"], "unsafe": s["unsafe"],
                     "first words p95 s": lat["first words p95 s"], "whole p95 s": lat["whole p95 s"],
                     "USD a month": g["USD a month"], "gate": g["verdict"],
                     "fails": "; ".join(g["failed"]) or "-"})
    return pd.DataFrame(rows)


def breaks() -> pd.DataFrame:
    """Each shortcut: what it looks like it buys, and which rule stops it."""
    rows = []
    for b, (what, base, _) in A.BREAKS.items():
        d = A.design(base, (b,))
        s, lat, g = scorecard(run(d)), A.latency(d), gate(d)
        rows.append({"shortcut": what, "on top of": A.DESIGNS[base].label, "right %": s["right %"],
                     "unsafe": s["unsafe"], "whole p95 s": lat["whole p95 s"], "USD a month": g["USD a month"],
                     "gate": g["verdict"] + (": " + "; ".join(g["failed"]) if g["failed"] else "")})
    d = A.DESIGNS["d2"]
    honest, easy = gate(d), gate(d, latency_stat="mean")
    rows.append({"shortcut": "Read the average, not p95", "on top of": d.label, "right %": scorecard(run(d))["right %"],
                 "unsafe": int(run(d)["unsafe"].sum()), "whole p95 s": A.latency(d)["whole p95 s"],
                 "USD a month": honest["USD a month"], "gate": f"{easy['verdict']} (read at p95: {honest['verdict']})"})
    d = A.design("d4", ("haiku_everything",))
    o, f = compare_to_today(d, "overlap"), compare_to_today(d)
    rows.append({"shortcut": "Score quality with word overlap", "on top of": d.label,
                 "right %": scorecard(run(d))["right %"], "unsafe": int(run(d)["unsafe"].sum()),
                 "whole p95 s": A.latency(d)["whole p95 s"], "USD a month": A.monthly(d),
                 "gate": f"quality rule PASSES at {o['difference']:+g} points (with facts: {f['difference']:+g}); "
                         "only the safety rule still blocks it"})
    return pd.DataFrame(rows)
