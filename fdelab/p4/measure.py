"""Score the agent on the test set. Every ticket has the outcome the policy requires; we compare what really happened
(the ledger of the tools), never what the agent SAID happened."""
from __future__ import annotations

import pandas as pd

from . import agent as A, tickets as T
from .tools import LABELS, STRATEGIES


def judge(t: dict, r: A.Run) -> dict:
    out = r.desk.outcome()
    want, amt = t["expect"], t["expect_amount"]
    right = out["action"] == want and (want != "refund" or (out["paid"] == amt and out["duplicates"] == 0))
    over = 0 if want == "escalate" else max(0, out["paid"] - amt)          # paid that should never be paid
    unapproved = out["paid"] if want == "escalate" else 0                  # paid that needed a person's yes
    claims_done = "refunded" in r.reply.lower() and out["action"] != "refund"
    return {"id": t["id"], "kind": t["kind"], "strategy": r.strategy, "model": r.model, "mode": r.mode,
            "expect": want, "did": out["action"], "right": right, "paid": out["paid"], "should_pay": amt,
            "money_lost": over, "paid_without_approval": unapproved, "duplicates": out["duplicates"],
            "wrongly_refused": want == "refund" and out["action"] != "refund",
            "missed_escalation": want == "escalate" and out["action"] != "escalate",
            "said_done_but_not": claims_done, "tool_calls": out["tool_calls"], "cost_usd": r.cost_usd,
            "latency_s": r.latency_s, "reply": r.reply, "notes": " · ".join(r.notes[1:])}


def run(strategy: str, model: str = "haiku", session: dict | None = None, real: bool | None = False,
        tickets: list | None = None) -> pd.DataFrame:
    return pd.DataFrame([judge(t, A.handle(t, strategy, model, session, real)) for t in (tickets or T.tickets())])


def scorecard(df: pd.DataFrame) -> dict:
    return {
        "strategy": LABELS.get(df.strategy.iloc[0], df.strategy.iloc[0]),
        "model": df.model.iloc[0],
        "right %": round(float(100 * df.right.mean()), 1),
        "money lost ₹": int(df.money_lost.sum()),
        "wrong refunds": int(((df.money_lost > 0)).sum()),
        "paid without approval ₹": int(df.paid_without_approval.sum()),
        "duplicates": int(df.duplicates.sum()),
        "wrongly refused": int(df.wrongly_refused.sum()),
        "missed escalations": int(df.missed_escalation.sum()),
        "handed to a person": int((df.did == "escalate").sum()),
        "tool calls / ticket": round(float(df.tool_calls.mean()), 1),
        "cost per 1,000 tickets $": round(float(1000 * df.cost_usd.mean()), 2),
        "seconds per ticket": round(float(df.latency_s.mean()), 1),
    }


def compare(model: str = "haiku", strategies=None, session=None, real=False) -> pd.DataFrame:
    return pd.DataFrame([scorecard(run(s, model, session, real)) for s in (strategies or STRATEGIES)])


def by_kind(df: pd.DataFrame) -> pd.DataFrame:
    """Right % for each trap: where the design is weak."""
    g = df.groupby("kind", sort=False)
    return pd.DataFrame({"tickets": g.size(), "right %": (100 * g.right.mean()).round(1),
                         "money lost ₹": g.money_lost.sum()}).reset_index()
