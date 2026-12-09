"""The business case for a faster, still-right assistant, per year, from the measured designs and Thaali's numbers.

The money is not mostly the AI bill. It's the people: a customer who waits more than 5 seconds asks for a human
about three times as often, and every human chat costs Thaali ₹42. Against it: building it, and keeping it honest
(the golden set on every change, the hourly speed alarm and the daily length alarm, someone who owns them).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from . import assistant as A

USD_INR = 88.0            # assumption: check today's rate


@dataclass
class Assumptions:
    chats_a_month: int = A.CHATS_A_MONTH
    human_if_slow_pct: float = 12.0          # asks for a person when the reply takes over 5 s (Thaali's own data)
    human_if_fast_pct: float = 4.0           # asks for a person anyway
    human_chat_rupees: float = 42.0          # an agent's time per chat, loaded
    eval_runs_a_month: int = 8               # every prompt, model or routing change re-runs the golden set
    eval_cost_usd: float = 3.0               # 48 chats × 3 runs, real models
    monitoring_hours_a_month: float = 12.0
    loaded_cost_per_hour: float = 1100.0     # ₹
    build_cost: float = 2200000.0            # ₹: an eight-week engagement, two engineers and an FDE


def humans(d: A.Design, a: Assumptions) -> float:
    """Human chats a month under a design: slow and fast chats each ask for a person at their own rate."""
    slow = A.latency(d)["over 5 s %"] / 100
    return a.chats_a_month * (slow * a.human_if_slow_pct + (1 - slow) * a.human_if_fast_pct) / 100


def business_case(a: Assumptions | None = None, new: A.Design | None = None) -> dict:
    a = a or Assumptions()
    old, new = A.DESIGNS[A.TODAY], new or A.DESIGNS[A.FINAL]
    bill_old = A.monthly(old) * 12 * USD_INR
    bill_new = A.monthly(new) * 12 * USD_INR
    h_old, h_new = humans(old, a), humans(new, a)
    people = (h_old - h_new) * a.human_chat_rupees * 12
    running = 12 * (a.eval_runs_a_month * a.eval_cost_usd * USD_INR + a.monitoring_hours_a_month
                    * a.loaded_cost_per_hour)
    net = people + bill_old - bill_new - running
    return {
        "human chats a month, today": round(h_old),
        "human chats a month, new": round(h_new),
        "saved on people ₹ a year": round(people),
        "saved on the AI bill ₹ a year": round(bill_old - bill_new),
        "running the checks ₹ a year": round(running),
        "net value ₹ a year": round(net),
        "payback (days)": round(365 * a.build_cost / net) if net > 0 else None,
    }


LABELS = {
    "chats_a_month": ("Chats a month", "Thaali's support volume"),
    "human_if_slow_pct": ("% asking for a person when slow", "replies over 5 s, from Thaali's logs"),
    "human_if_fast_pct": ("% asking for a person when fast", "they would have asked anyway"),
    "human_chat_rupees": ("₹ per human chat", "agent time, loaded"),
    "eval_runs_a_month": ("Golden-set runs a month", "every prompt, model or routing change"),
    "eval_cost_usd": ("USD per golden-set run", "48 chats × 3 runs"),
    "monitoring_hours_a_month": ("Monitoring hours a month", "alarms, the weekly scorecard"),
    "loaded_cost_per_hour": ("₹ per engineer hour", "salary and overheads"),
    "build_cost": ("Build cost, ₹", "eight weeks, two engineers and an FDE"),
}


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    rows = []
    for k, v in asdict(a or Assumptions()).items():
        label, why = LABELS[k]
        rows.append({"assumption": label, "value": f"{v:,.1f}".removesuffix(".0") if isinstance(v, float) else
                     f"{v:,}", "why": why})
    return rows + [{"assumption": "USD to INR", "value": str(USD_INR), "why": "December 2026"}]
