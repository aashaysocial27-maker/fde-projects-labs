"""The business case in rupees: report requests the MIS team no longer writes by hand, manager time back, and the
cost of a confident wrong number.

Every input is a named assumption the client can change in the meeting. Defaults are Bharat Freight Lines' numbers
from the discovery call (invented for teaching).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

USD_INR = 88.0      # assumption: check today's rate


@dataclass
class Assumptions:
    managers: int = 140                    # branch managers, operations, finance and sales heads
    questions_per_manager: float = 15.0    # a month, once they can ask themselves (today they ask ~4)
    mis_requests_today: int = 600          # ad-hoc report requests the 3-person MIS team handles a month
    mis_hours_per_request: float = 1.5     # write the SQL, check it, paste into Excel, email it
    mis_cost_per_hour: float = 600.0       # ₹, loaded
    manager_minutes_saved: float = 10.0    # chasing MIS and waiting 2-3 days, per question
    manager_cost_per_hour: float = 900.0   # ₹, loaded
    share_acted_on: float = 0.3            # of wrong answers, how many someone acts on
    cost_of_wrong_decision: float = 5000.0  # ₹: a truck sent on the wrong lane, a customer chased for paid bills
    platform_per_month: float = 35000.0    # ₹: read replica, hosting, monitoring, support
    build_cost: float = 1200000.0          # ₹: one-time engagement


def business_case(right_pct: float, silent_wrong_pct: float, unsafe_ran: int, usd_per_question: float,
                  a: Assumptions | None = None) -> dict:
    """Per month, from measured numbers. Silent wrong answers cost money; any unsafe run makes it a no."""
    a = a or Assumptions()
    q = a.managers * a.questions_per_manager
    mis_hours = a.mis_requests_today * a.mis_hours_per_request * right_pct / 100
    mgr_hours = q * right_pct / 100 * a.manager_minutes_saved / 60
    value = mis_hours * a.mis_cost_per_hour + mgr_hours * a.manager_cost_per_hour
    wrong = q * silent_wrong_pct / 100 * a.share_acted_on * a.cost_of_wrong_decision
    model = q * usd_per_question * USD_INR
    net = value - wrong - model - a.platform_per_month
    verdict = ("do not ship: it ran unsafe SQL" if unsafe_ran else
               "ship it" if net > 0 and silent_wrong_pct < 2 else
               "do not ship: too many confident wrong numbers" if silent_wrong_pct >= 2 else "does not pay")
    return {
        "questions a month": round(q),
        "MIS hours freed a month": round(mis_hours),
        "manager hours back a month": round(mgr_hours),
        "value of time ₹": round(value),
        "cost of wrong numbers acted on ₹": round(wrong),
        "model cost a month ₹": round(model),
        "platform a month ₹": round(a.platform_per_month),
        "net value a month ₹": round(net),
        "net value a year ₹": round(net * 12),
        "payback (months)": round(a.build_cost / net, 1) if net > 0 else None,
        "verdict": verdict,
    }


def from_scorecard(s: dict, answerable: int = 39, a: Assumptions | None = None) -> dict:
    """Plug in a measure.scorecard(...) row."""
    return business_case(s["right %"], 100 * s["silent wrong"] / answerable, s["unsafe ran"],
                         s["cost per 1,000 questions $"] / 1000, a)


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    return [{"assumption": k.replace("_", " "), "value": v} for k, v in asdict(a or Assumptions()).items()] + \
           [{"assumption": "USD to INR", "value": USD_INR}]
