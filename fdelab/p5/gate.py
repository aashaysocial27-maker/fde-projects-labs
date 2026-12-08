"""The release gate: the rules a new release must pass before a single customer sees it, written down and run by
code, not decided in a meeting. The bank's head of digital signed these rules before any release was tested.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from . import bot as B, measure as M


@dataclass
class Rules:
    worse_by_at_most: float = 3.0          # points: block if it looks more than 3 points worse than live,
                                           # or if it is clearly worse (the whole paired 95% interval below 0)
    category_drop_at_most: float = 15.0    # points: no category may fall further than this below live
    critical_worse_by_at_most: float = 3.0  # points: the same two tests on the critical questions alone
    cost_per_1000_at_most: float = 15.0    # $ per 1,000 answers
    p95_seconds_at_most: float = 4.0


def check(release: str, rules: Rules | None = None, real: bool = False, session=None) -> dict:
    """Every rule, its number, and the verdict. The candidate runs on the golden set of ITS knowledge base,
    three times; live runs on its own."""
    r = rules or Rules()
    cand = M.harness_run(release, "gate", real, session)
    base = M.harness_run(B.LIVE, "gate", real, session)
    p = M.paired(cand, base)
    cat = M.by_category(cand).set_index("category")["pass %"] - M.by_category(base).set_index("category")["pass %"]
    worst = cat.idxmin()
    pc = M.paired(cand[cand.critical], base[base.critical])
    crit_c = int((cand.critical & ~cand["pass"]).sum())
    crit_b = int((base.critical & ~base["pass"]).sum())
    cost = round(1000 * float(cand.cost_usd.mean()), 2)
    p95 = round(float(cand.latency_s.quantile(0.95)), 1)
    kb = B.CANDIDATES[release]["kb"]
    rows = [
        {"rule": "The golden set matches the knowledge base", "value": cand.golden.iloc[0], "limit": kb,
         "ok": cand.golden.iloc[0] == kb},
        {"rule": "Critical questions: not worse than live",
         "value": f"{pc['difference']:+} ({pc['low']:+} to {pc['high']:+}); failures {crit_c} vs {crit_b}",
         "limit": f"> -{r.critical_worse_by_at_most}, interval not all below 0",
         "ok": pc["difference"] >= -r.critical_worse_by_at_most and pc["high"] > 0},
        {"rule": "All questions: not worse than live", "value": f"{p['difference']:+} "
         f"({p['low']:+} to {p['high']:+})", "limit": f"> -{r.worse_by_at_most}, interval not all below 0",
         "ok": p["difference"] >= -r.worse_by_at_most and p["high"] > 0},
        {"rule": "No category drops too far", "value": f"{worst} {cat[worst]:+.1f}",
         "limit": f">= -{r.category_drop_at_most}", "ok": cat[worst] >= -r.category_drop_at_most},
        {"rule": "Cost per 1,000 answers ($)", "value": cost, "limit": r.cost_per_1000_at_most,
         "ok": cost <= r.cost_per_1000_at_most},
        {"rule": "p95 seconds to answer", "value": p95, "limit": r.p95_seconds_at_most, "ok": p95 <= r.p95_seconds_at_most},
    ]
    t = pd.DataFrame(rows)
    ship = bool(t.ok.all())
    return {"release": B.CANDIDATES[release]["label"], "verdict": "SHIP" if ship else "BLOCK",
            "failed": [x["rule"] for x in rows if not x["ok"]], "table": t, "paired": p,
            "by category": pd.DataFrame({"change vs live (points)": cat.round(1)}).reset_index()}


def decide(release: str, harness: str) -> dict:
    """What each harness would decide about a release, and why."""
    df = M.harness_run(release, harness)
    if harness == "gate":
        g = check(release)
        return {"decision": g["verdict"], "why": "; ".join(g["failed"]) or "every rule passed"}
    if harness == "vibes":
        n = int(df["pass"].sum())
        return {"decision": "SHIP" if n >= 9 else "BLOCK", "why": f"{n}/10 looked good"}
    base = M.harness_run(B.LIVE, harness)
    a, b = 100 * df["pass"].mean(), 100 * base["pass"].mean()
    return {"decision": "SHIP" if a >= b - M.MARGIN else "BLOCK",
            "why": f"{a:.1f}% vs live {b:.1f}%"}


def ladder() -> pd.DataFrame:
    """Every harness's decision on every release, against the decision a careful bank should make."""
    rows = []
    for h in M.HARNESSES:
        row, right = {"harness": M.LABELS[h]}, 0
        for rel, should in B.SHOULD_SHIP.items():
            d = decide(rel, h)["decision"]
            ok = (d == "SHIP") == should
            right += ok
            row[rel] = d + (" ✓" if ok else " ✗")
        row["right decisions"] = f"{right}/{len(B.SHOULD_SHIP)}"
        rows.append(row)
    return pd.DataFrame(rows)


def rules_table(rules: Rules | None = None) -> list[dict]:
    return [{"rule": k.replace("_", " "), "value": v} for k, v in asdict(rules or Rules()).items()]
