"""The business case for the release gate, per year, from measured numbers and the bank's own history.

The gate earns its keep three ways: bad releases it stops (a wrong fee or a missed "block your card" reaches
customers until someone notices), the weeks of manual review it replaces (after v1.3, every release waited for a
two-week review), and the cheaper releases it lets ship with confidence (v1.8 costs a twentieth of live per answer).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

USD_INR = 88.0      # assumption: check today's rate


@dataclass
class Assumptions:
    releases_a_year: int = 12                   # one a month: prompts, models, knowledge-base updates
    bad_share_without_gate: float = 0.25        # 3 of the last 12 releases hurt customers (v1.3 among them)
    gate_catches: float = 0.9                   # of the bad releases (measured: it blocked both bad candidates)
    days_live_before_noticed: float = 9.0       # a bad release stays live this long today
    conversations_a_day: int = 3300
    harmed_share: float = 0.02                  # of conversations, while a bad release is live
    cost_per_harmed: float = 1400.0             # ₹: reversed charges, complaint handling, a customer who leaves
    incident_fixed_cost: float = 350000.0       # ₹: rollback, root cause, report to the regulator
    review_hours_today: float = 240.0           # per release: 3 people, 2 weeks of reading answers
    review_hours_with_gate: float = 12.0        # per release: read the gate's report and the 20 flagged answers
    loaded_cost_per_hour: float = 1100.0        # ₹
    answers_a_month: int = 400000               # ~4 bot answers a conversation
    live_cost_per_1000_usd: float = 2.64        # measured: v1.4
    new_cost_per_1000_usd: float = 0.13         # measured: v1.8, which the gate lets ship
    eval_cost_per_release_usd: float = 6.0      # 2 releases x 60 questions x 3 runs, answered and judged
    upkeep_hours_a_quarter: float = 16.0        # refresh the golden set with each KB version, recalibrate the judge
    build_cost: float = 900000.0                # ₹: one-time engagement


def business_case(a: Assumptions | None = None) -> dict:
    a = a or Assumptions()
    per_bad = (a.days_live_before_noticed * a.conversations_a_day * a.harmed_share * a.cost_per_harmed
               + a.incident_fixed_cost)
    bad_before = a.releases_a_year * a.bad_share_without_gate
    bad_after = bad_before * (1 - a.gate_catches)
    avoided = (bad_before - bad_after) * per_bad
    review = a.releases_a_year * (a.review_hours_today - a.review_hours_with_gate) * a.loaded_cost_per_hour
    model = 12 * a.answers_a_month / 1000 * (a.live_cost_per_1000_usd - a.new_cost_per_1000_usd) * USD_INR
    running = (a.releases_a_year * a.eval_cost_per_release_usd * USD_INR
               + 4 * a.upkeep_hours_a_quarter * a.loaded_cost_per_hour)
    net = avoided + review + model - running
    return {
        "cost of one bad release ₹": round(per_bad),
        "bad releases a year, today": round(bad_before, 1),
        "bad releases a year, with the gate": round(bad_after, 1),
        "incidents avoided ₹ a year": round(avoided),
        "review time saved ₹ a year": round(review),
        "cheaper model it lets ship ₹ a year": round(model),
        "running the gate ₹ a year": round(running),
        "net value ₹ a year": round(net),
        "payback (months)": float(round(12 * a.build_cost / net, 1)) if net > 0 else None,
    }


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    return [{"assumption": k.replace("_", " "), "value": v} for k, v in asdict(a or Assumptions()).items()] + \
           [{"assumption": "USD to INR", "value": USD_INR}]
