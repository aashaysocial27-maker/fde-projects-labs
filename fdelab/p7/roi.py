"""The business case for an on-prem assistant, per year, from the year of logs and the bank's own numbers.

The honest headline: on-prem is not the cheap option. The hosted API would cost a fraction of two GPU servers. The
bank buys the servers because its board's rule (C18) allows nothing else, and the case still pays because of the
staff time it saves: a branch officer who used to phone the regional office or dig through a circular binder gets
the answer, with the circular named, in seconds. Right-sizing the hardware (Part 3) is what keeps the payback short.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from llmlab import models

from . import scale as S, serve as V

USD_INR = 88.0           # assumption: check today's rate


def _questions_a_year() -> int:
    return int(S.logs().questions.sum())


@dataclass
class Assumptions:
    questions_a_year: int = 0                     # measured: the year of logs (filled in below)
    minutes_saved: float = 4.0                    # per question: no phone call to the regional office, no binder
    staff_cost_per_hour: float = 450.0            # ₹, a branch officer's loaded cost
    servers: int = 2                              # one per site: the data centre and the disaster-recovery site
    server_cost: float = 18000000.0               # ₹ per 4-GPU server, with storage and networking
    years_of_life: int = 4                        # depreciation
    power_and_cooling: float = 1800000.0          # ₹ a year, both sites
    operations: float = 3600000.0                 # ₹ a year: two engineers part-time, patches, the alarms, audits
    build_cost: float = 4500000.0                 # ₹: a ten-week engagement, the bank's team and an FDE

    def __post_init__(self):
        self.questions_a_year = self.questions_a_year or _questions_a_year()


def hosted_api_cost(questions: int) -> float:
    """What the hosted pilot (design 1) would have cost for the same questions, ₹ a year: the comparison the board
    will ask for."""
    card = models.get("sonnet")
    per_q = sum(V.MIX[k] * card.price(V.TOKENS[k]["input"], V.TOKENS[k]["output"]) for k in V.MIX)
    return questions * per_q * USD_INR


def business_case(a: Assumptions | None = None) -> dict:
    a = a or Assumptions()
    value = a.questions_a_year * a.minutes_saved / 60 * a.staff_cost_per_hour
    capex = a.servers * a.server_cost
    running = capex / a.years_of_life + a.power_and_cooling + a.operations
    net = value - running
    cash_running = a.power_and_cooling + a.operations
    return {
        "staff time saved ₹ a year": round(value),
        "servers, depreciated ₹ a year": round(capex / a.years_of_life),
        "power, cooling and operations ₹ a year": round(cash_running),
        "net value ₹ a year": round(net),
        "cash up front ₹ (servers + build)": round(capex + a.build_cost),
        "payback (months)": round(12 * (capex + a.build_cost) / (value - cash_running), 1)
        if value > cash_running else None,
        "on-prem cost per question ₹": round(running / a.questions_a_year, 2),
        "hosted API would cost ₹ a year": round(hosted_api_cost(a.questions_a_year)),
        "on-prem ÷ hosted": round(running / hosted_api_cost(a.questions_a_year), 1),
    }


def oversized() -> dict:
    """The same case if the bank had bought what design 5 needs (8 GPUs a site) instead of right-sizing."""
    a = Assumptions(server_cost=2 * Assumptions().server_cost)
    return business_case(a)


LABELS = {
    "questions_a_year": ("Questions a year", "the year of logs, 2027"),
    "minutes_saved": ("Minutes saved per question", "no call to the regional office"),
    "staff_cost_per_hour": ("₹ per staff hour", "a branch officer, loaded"),
    "servers": ("Servers", "one per site: DC and DR"),
    "server_cost": ("₹ per 4-GPU server", "with storage and networking"),
    "years_of_life": ("Years of life", "depreciation"),
    "power_and_cooling": ("Power and cooling, ₹ a year", "both sites"),
    "operations": ("Operations, ₹ a year", "patches, alarms, audits"),
    "build_cost": ("Build cost, ₹", "ten weeks, bank team and an FDE"),
}


def assumptions_table(a: Assumptions | None = None) -> list[dict]:
    rows = []
    for k, v in asdict(a or Assumptions()).items():
        label, why = LABELS[k]
        rows.append({"assumption": label, "value": f"{v:,.1f}".removesuffix(".0") if isinstance(v, float) else
                     f"{v:,}", "why": why})
    return rows + [{"assumption": "USD to INR", "value": str(USD_INR), "why": "December 2026"}]
