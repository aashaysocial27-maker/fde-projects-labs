"""The business case in rupees: what the client saves, what it costs, when it pays back.

Every input is a named assumption the client can change in the meeting. Defaults are Saraswati's numbers from
the discovery call (invented for teaching).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

USD_INR = 88.0      # assumption: check today's rate


@dataclass
class Assumptions:
    invoices_per_month: int = 6000
    manual_minutes: float = 4.0            # typing one invoice into the ERP today
    staff_cost_per_hour: float = 320.0     # loaded cost of an ops executive, ₹
    manual_error_rate: float = 0.021       # 2.1% of hand-typed invoices have a mistake
    cost_per_error: float = 160.0          # ₹: chasing, re-posting, lost GST credit (average)
    platform_per_month: float = 15000.0    # ₹: hosting, storage, monitoring, support
    build_cost: float = 600000.0           # ₹: one-time engagement to build and roll out


def business_case(auto_pct: float, person_minutes_per_invoice: float, model_usd_per_invoice: float,
                  escaped_per_1000: float, a: Assumptions | None = None) -> dict:
    """Today vs with the pipeline, per month, from measured pipeline numbers."""
    a = a or Assumptions()
    n = a.invoices_per_month
    hours_now = n * a.manual_minutes / 60
    cost_now = hours_now * a.staff_cost_per_hour + n * a.manual_error_rate * a.cost_per_error
    hours_ai = n * person_minutes_per_invoice / 60
    ai_model = n * model_usd_per_invoice * USD_INR
    errors_ai = n * escaped_per_1000 / 1000
    cost_ai = hours_ai * a.staff_cost_per_hour + errors_ai * a.cost_per_error + ai_model + a.platform_per_month
    saving = cost_now - cost_ai
    return {
        "staff hours a month: today": round(hours_now),
        "staff hours a month: with AI": round(hours_ai),
        "hours freed a month": round(hours_now - hours_ai),
        "invoices with no person %": round(auto_pct, 1),
        "mistakes a month: today": round(n * a.manual_error_rate),
        "mistakes a month: with AI (escaped)": round(errors_ai, 1),
        "model cost a month ₹": round(ai_model),
        "model cost per invoice ₹": round(model_usd_per_invoice * USD_INR, 2),
        "total cost a month: today ₹": round(cost_now),
        "total cost a month: with AI ₹": round(cost_ai),
        "saving a month ₹": round(saving),
        "saving a year ₹": round(saving * 12),
        "payback (months)": round(a.build_cost / saving, 1) if saving > 0 else None,
    }


def from_summary(s: dict, a: Assumptions | None = None) -> dict:
    """Plug in a measure.summary(...) result."""
    return business_case(s["auto (no person) %"], s["person-minutes per invoice"], s["model cost per invoice $"],
                         s["escaped per 1,000 invoices"], a)


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    return [{"assumption": k.replace("_", " "), "value": v} for k, v in asdict(a or Assumptions()).items()] + \
           [{"assumption": "USD to INR", "value": USD_INR}]
