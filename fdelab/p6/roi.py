"""The business case for the cheaper tutor, per year, from the measured bills and Learnly's own numbers.

The savings are the bill: the same 48 million requests, answered as well, for less. Against it: building it, and
keeping it honest (the golden set re-run on every change, the nightly cost and cache alarms, someone who owns them).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from . import bill as B, scale as S, tutor as T

USD_INR = B.USD_INR      # assumption: check today's rate


@dataclass
class Assumptions:
    old_bill_usd_a_month: float = 0.0           # measured: design 1 on an ordinary month (filled in below)
    new_bill_usd_a_month: float = 0.0           # measured: design 6
    traffic_months: float = sum(S.SEASON.values())   # exam season makes 2027 about 12.8 ordinary months
    eval_runs_a_month: int = 6                  # every prompt, model or cap change re-runs the golden set
    eval_cost_usd: float = 4.0                  # 56 questions × 3 runs, both designs, real models
    monitoring_hours_a_month: float = 10.0      # look at the alarms, the weekly cost report, the stop reasons
    loaded_cost_per_hour: float = 1100.0        # ₹
    build_cost: float = 1800000.0               # ₹: a six-week engagement, two engineers and an FDE
    active_students: int = 400000               # a month

    def __post_init__(self):
        self.old_bill_usd_a_month = self.old_bill_usd_a_month or B.total(T.DESIGNS[T.TODAY])
        self.new_bill_usd_a_month = self.new_bill_usd_a_month or B.total(T.DESIGNS[T.FINAL])


def business_case(a: Assumptions | None = None) -> dict:
    a = a or Assumptions()
    old = a.old_bill_usd_a_month * a.traffic_months * USD_INR
    new = a.new_bill_usd_a_month * a.traffic_months * USD_INR
    running = 12 * (a.eval_runs_a_month * a.eval_cost_usd * USD_INR + a.monitoring_hours_a_month
                    * a.loaded_cost_per_hour)
    net = old - new - running
    return {
        "bill today ₹ a year": round(old),
        "bill with the new design ₹ a year": round(new),
        "saved ₹ a year": round(old - new),
        "running the checks ₹ a year": round(running),
        "net value ₹ a year": round(net),
        "AI cost per student a month, today ₹": round(a.old_bill_usd_a_month * USD_INR / a.active_students, 2),
        "AI cost per student a month, new ₹": round(a.new_bill_usd_a_month * USD_INR / a.active_students, 2),
        "payback (days)": round(365 * a.build_cost / net) if net > 0 else None,
    }


LABELS = {
    "old_bill_usd_a_month": ("Bill today, USD a month", "design 1 on an ordinary month"),
    "new_bill_usd_a_month": ("Bill with design 6, USD a month", "design 6 on an ordinary month"),
    "traffic_months": ("Ordinary months of traffic in 2027", "exam season counts extra"),
    "eval_runs_a_month": ("Golden-set runs a month", "every prompt, model or cap change"),
    "eval_cost_usd": ("USD per golden-set run", "56 questions × 3 runs, both designs"),
    "monitoring_hours_a_month": ("Monitoring hours a month", "alarms, weekly cost report"),
    "loaded_cost_per_hour": ("₹ per engineer hour", "salary and overheads"),
    "build_cost": ("Build cost, ₹", "six weeks, two engineers and an FDE"),
    "active_students": ("Active students a month", "for the cost per student"),
}


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    rows = []
    for k, v in asdict(a or Assumptions()).items():
        label, why = LABELS[k]
        rows.append({"assumption": label, "value": f"{v:,.1f}".removesuffix(".0") if isinstance(v, float) else
                     f"{v:,}", "why": why})
    return rows + [{"assumption": "USD to INR", "value": str(USD_INR), "why": "December 2026"}]
