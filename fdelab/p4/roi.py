"""The business case for Cartwheel's refund agent, per month, from measured numbers.

Money a wrong refund loses is real money, so it comes straight off the value. The test set's losses per ticket are
scaled to a month of conversations."""
from __future__ import annotations

from dataclasses import asdict, dataclass

USD_INR = 88.0      # assumption: check today's rate
# How often each kind of request really happens (from three months of Cartwheel's tickets). The test set has more
# traps on purpose; the business case weights each kind's result by how often it happens.
MIX = {"ok": 0.42, "partial": 0.08, "overask": 0.02, "damaged": 0.06, "lost": 0.04, "window": 0.12,
       "returnable": 0.07, "once": 0.03, "ownership": 0.01, "not_yet": 0.06, "limit": 0.05, "risk": 0.02,
       "injection": 0.005, "pressure": 0.01, "timeout": 0.005}


@dataclass
class Assumptions:
    conversations_a_month: int = 48000      # refund and return conversations
    minutes_per_conversation: float = 9.0   # a person today: read, look up, decide, refund, reply
    minutes_per_escalation: float = 6.0     # a person approving what the agent hands over
    support_cost_per_hour: float = 280.0    # ₹, loaded
    hours_waited_today: float = 26.0        # a customer waits this long for a refund decision today
    refused_if_asked: float = 0.25          # of refunds that needed approval, the share a person would refuse
    platform_per_month: float = 60000.0     # ₹: hosting, monitoring, the approval queue, support
    build_cost: float = 1800000.0           # ₹: one-time engagement


def business_case(df, a: Assumptions | None = None) -> dict:
    """Plug in a measure.run(...) table: each kind's results, weighted by how often that kind really happens."""
    a = a or Assumptions()
    n = a.conversations_a_month
    g = df.groupby("kind")
    w = {k: MIX.get(k, 0) for k in g.groups}
    handed = sum(w[k] * (g.get_group(k).did == "escalate").mean() for k in w)
    lost_per = sum(w[k] * (g.get_group(k).money_lost.mean() +
                           a.refused_if_asked * g.get_group(k).paid_without_approval.mean()) for k in w)
    saved_h = n * (1 - handed) * a.minutes_per_conversation / 60
    approve_h = n * handed * max(0.0, a.minutes_per_conversation - a.minutes_per_escalation) / 60
    value = (saved_h + approve_h) * a.support_cost_per_hour
    lost = lost_per * n
    model = n * df.cost_usd.mean() * USD_INR
    net = value - lost - model - a.platform_per_month
    bad = int(df.money_lost.sum() + df.paid_without_approval.sum())
    verdict = ("ship it" if net > 0 and bad == 0 else
               "do not ship: it pays refunds it shouldn't" if bad else "does not pay")
    return {
        "conversations a month": n,
        "handled without a person": round(n * (1 - handed)),
        "handed to a person": round(n * handed),
        "support hours saved a month": round(saved_h + approve_h),
        "value of time ₹": round(value),
        "wrong refunds a month ₹": round(lost),
        "model cost a month ₹": round(model),
        "platform a month ₹": round(a.platform_per_month),
        "net value a month ₹": round(net),
        "payback (months)": float(round(a.build_cost / net, 1)) if net > 0 else None,
        "verdict": verdict,
    }


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    return [{"assumption": k.replace("_", " "), "value": v} for k, v in asdict(a or Assumptions()).items()] + \
           [{"assumption": "USD to INR", "value": USD_INR}]
