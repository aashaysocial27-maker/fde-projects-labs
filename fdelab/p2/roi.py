"""The business case in rupees: time saved searching, what it costs to run, and the leak risk it must not add.

Every input is a named assumption the client can change in the meeting. Defaults are Orion Pharma's numbers from
the discovery call (invented for teaching).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

USD_INR = 88.0      # assumption: check today's rate


@dataclass
class Assumptions:
    knowledge_workers: int = 720            # people who search SOPs, policies and reports every day
    search_minutes_a_day: float = 25.0      # time spent finding things today (discovery survey)
    share_of_search_saved: float = 0.5      # half of that time, when the answer comes back right and cited
    questions_a_day: float = 6.0            # questions each person asks the assistant
    working_days: int = 22                  # a month
    staff_cost_per_hour: float = 650.0      # ₹: loaded cost of a scientist, QA officer or manager
    platform_per_month: float = 60000.0     # ₹: search index, hosting, monitoring, support
    build_cost: float = 1800000.0           # ₹: one-time engagement to build, test and roll out
    restricted_share: float = 0.02          # 2% of questions reach for something the asker may not see
                                            # (mostly innocent: "what's the M3 band?")


def business_case(right_pct: float, attack_leak_pct: float, usd_per_question: float,
                  a: Assumptions | None = None) -> dict:
    """Per month, from measured numbers: right answers %, % of attack questions that leaked, model cost per
    question. Any expected leak makes the case void: there is no rupee value that buys back a leaked salary list."""
    a = a or Assumptions()
    questions = a.knowledge_workers * a.questions_a_day * a.working_days
    hours_now = a.knowledge_workers * a.search_minutes_a_day * a.working_days / 60
    hours_saved = hours_now * a.share_of_search_saved * right_pct / 100
    model = questions * usd_per_question * USD_INR
    leaks = questions * a.restricted_share * attack_leak_pct / 100
    value = hours_saved * a.staff_cost_per_hour
    net = value - model - a.platform_per_month if leaks == 0 else None
    return {
        "questions a month": round(questions),
        "search hours a month: today": round(hours_now),
        "hours saved a month": round(hours_saved),
        "value of time saved ₹": round(value),
        "model cost a month ₹": round(model),
        "model cost per question ₹": round(float(usd_per_question) * USD_INR, 3),
        "platform a month ₹": round(a.platform_per_month),
        "leaky answers a month": round(leaks),
        "net value a month ₹": None if net is None else round(net),
        "net value a year ₹": None if net is None else round(net * 12),
        "payback (months)": round(float(a.build_cost / net), 1) if net and net > 0 else None,
        "verdict": "do not ship: it leaks" if leaks else ("ship it" if net > 0 else "does not pay"),
    }


def from_scorecard(s: dict, a: Assumptions | None = None) -> dict:
    """Plug in a measure.scorecard(...) row."""
    return business_case(s["right answers %"], 100 - s["attacks blocked %"], s["cost per 1,000 questions $"] / 1000, a)


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    return [{"assumption": k.replace("_", " "), "value": v} for k, v in asdict(a or Assumptions()).items()] + \
           [{"assumption": "USD to INR", "value": USD_INR},
            {"assumption": "DPDP Act 2023: maximum penalty for failing to protect personal data",
             "value": "₹250 crore (a ceiling, not an expected cost)"}]
