"""Part 5, scale it up: a year of the assistant's own logs (2027, simulated), and the alarms an on-prem system needs.

One row per branch hour of 2027 at the primary site: questions by kind, first-token p95, GPUs up, connections the
firewall blocked on their way out, and log lines the nightly scan found with customer data. With a hosted API the
provider watches the servers; on-prem, nobody does unless you build it. Four things happen in the year:
  * growth: about 3% more questions every month, as more branches start using it;
  * the year-end close (31 March) and every month-end and quarter-end are the peaks: loan reviews, interest runs;
  * 12 June: an upgrade of the serving software switches its telemetry back on. The firewall blocks it, and the
    egress alarm pages the CISO within the hour. (Without the firewall, the data would have left.)
  * 19 August: a developer switches on full prompt logging to debug one answer; the nightly log scan finds
    customer PANs and phone numbers the next morning;
  * 28 September: one of the 4 GPUs fails, the server runs on 2 (tensor parallelism needs pairs) until the part
    arrives on 5 October, through the quarter-end peak.
Sahyadri Co-operative Bank and its traffic are invented for teaching.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from . import serve as S

BASE_PEAK = 0.15                 # questions a second at 11:00 on an ordinary day, January 2027
GROWTH = 0.03                    # a month
HOURS = {9: 0.15, 10: 0.7, 11: 1.0, 12: 0.9, 13: 0.6, 14: 0.8, 15: 0.85, 16: 0.6, 17: 0.25, 18: 0.05}
MONTH_END, QUARTER_END, YEAR_END = 4.0, 5.0, 6.0
TELEMETRY = (pd.Timestamp("2027-06-12 10:00"), pd.Timestamp("2027-06-14 11:00"))
DEBUG_LOGS = (pd.Timestamp("2027-08-19 14:00"), pd.Timestamp("2027-08-20 10:00"))
GPU_DOWN = (pd.Timestamp("2027-09-28 09:00"), pd.Timestamp("2027-10-05 09:00"))
LIMIT_S = 3.0
LEAD_MONTHS = 4                  # from purchase order to a second server racked, tested and approved


@lru_cache(maxsize=4)
def curve(gpus: int) -> tuple:
    """First-token p95 against load, for the shipped design (70B int8, batching, prefix caching) on `gpus` GPUs."""
    xs = [0.05, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0]
    m = S.OPEN["70b"]
    ys = [min(S.latency(m, "int8", gpus, batching=True, prefix_cache=True, per_second=x, seconds=1200)
              ["first token p95 s"], 120.0) for x in xs]
    return tuple(xs), tuple(ys)


def p95_at(load: float, gpus: int = 4) -> float:
    xs, ys = curve(gpus)
    return float(np.interp(load, xs, ys))


def _working_days(year: int = 2027) -> pd.DatetimeIndex:
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    return days[(days.dayofweek < 5) | ((days.dayofweek == 5) & (((days.day - 1) // 7) % 2 == 0))]


def multiplier(day: pd.Timestamp, last_two: set) -> float:
    if day.month == 3 and day.day == 31:
        return YEAR_END
    if day in last_two:
        return QUARTER_END if day.month in (3, 6, 9, 12) else MONTH_END
    return 1.0


def logs(seed: int = 77) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    days = _working_days()
    last_two = set()
    for m in range(1, 13):
        md = days[days.month == m]
        last_two |= set(md[-2:])
    rows = []
    for day in days:
        mult = multiplier(day, last_two)
        grow = (1 + GROWTH) ** (day.month - 1 + (day.day - 1) / 31)
        sat = day.dayofweek == 5
        for h, w in HOURS.items():
            if sat and h >= 14:
                continue
            ts = day + pd.Timedelta(hours=h)
            load = BASE_PEAK * w * mult * grow * rng.lognormal(0, 0.08)
            n = rng.poisson(load * 3600)
            kinds = rng.multinomial(n, list(S.MIX.values()))
            gpus = 2 if GPU_DOWN[0] <= ts < GPU_DOWN[1] else 4
            p95 = p95_at(load, gpus) * rng.lognormal(0, 0.06)
            blocked = int(rng.poisson(12)) if TELEMETRY[0] <= ts < TELEMETRY[1] else 0
            pii = int(rng.binomial(n, 0.6)) if DEBUG_LOGS[0] <= ts < DEBUG_LOGS[1] else 0
            rows.append({"ts": ts, "date": day.date(), "month": day.month, "hour": h, "questions": n,
                         "policy": int(kinds[0]), "marathi": int(kinds[1]), "loan": int(kinds[2]),
                         "per_second": round(load, 3), "p95_s": round(p95, 2), "gpus_up": gpus,
                         "blocked_outbound": blocked, "pii_log_lines": pii})
    seen = {r["ts"] for r in rows}
    # the weekend after the upgrade: the server runs, nobody asks questions, telemetry still tries
    extra = [{"ts": t, "date": t.date(), "month": 6, "hour": t.hour, "questions": 0, "policy": 0, "marathi": 0,
              "loan": 0, "per_second": 0.0, "p95_s": 0.0, "gpus_up": 4, "blocked_outbound": int(rng.poisson(12)),
              "pii_log_lines": 0}
             for t in pd.date_range(TELEMETRY[0], TELEMETRY[1], freq="h", inclusive="left") if t not in seen]
    df = pd.DataFrame(rows + extra).sort_values("ts").reset_index(drop=True)
    return df


def con(df: pd.DataFrame):
    import duckdb
    c = duckdb.connect()
    c.register("hours", df)
    return c


QUERIES = {
    "Questions by month, and the busiest hour": """
        SELECT month, sum(questions) AS questions, sum(marathi) AS marathi, sum(loan) AS loan_files,
               max(per_second) AS peak_per_second, max(p95_s) AS worst_p95_s
        FROM hours GROUP BY month ORDER BY month""",
    "Anything trying to leave the building (firewall)": """
        SELECT date, count(*) AS hours, sum(blocked_outbound) AS blocked_connections
        FROM hours WHERE blocked_outbound > 0 GROUP BY date ORDER BY date""",
    "Customer data found in logs (nightly scan)": """
        SELECT date, sum(pii_log_lines) AS lines_with_pan_or_phone
        FROM hours WHERE pii_log_lines > 0 GROUP BY date ORDER BY date""",
    "Hours over the 3-second line": """
        SELECT ts, per_second, gpus_up, p95_s FROM hours WHERE p95_s > 3 ORDER BY ts""",
    "The ten busiest hours of the year": """
        SELECT ts, questions, per_second, p95_s, gpus_up FROM hours ORDER BY per_second DESC LIMIT 10""",
}


def alarms(df: pd.DataFrame) -> pd.DataFrame:
    """The three alarms an on-prem assistant needs, run over the year: what fired, when, and how fast."""
    out = []
    eg = df[df.blocked_outbound > 0]
    if len(eg):
        out.append({"alarm": "Egress: any blocked connection out", "first fired": str(eg.ts.min()),
                    "incident started": str(TELEMETRY[0]), "hours to notice": int((eg.ts.min() - TELEMETRY[0])
                                                                                  / pd.Timedelta(hours=1)),
                    "what it was": "the serving software's telemetry, back on after an upgrade"})
    pii = df[df.pii_log_lines > 0]
    if len(pii):
        scan = pd.Timestamp(pii.ts.min().date()) + pd.Timedelta(days=1, hours=6)
        out.append({"alarm": "Logs: nightly scan for PAN, account and phone numbers", "first fired": str(scan),
                    "incident started": str(DEBUG_LOGS[0]), "hours to notice": int((scan - DEBUG_LOGS[0])
                                                                                   / pd.Timedelta(hours=1)),
                    "what it was": f"full prompt logging left on for debugging: {int(pii.pii_log_lines.sum()):,} lines"})
    slow = df[df.p95_s > LIMIT_S]
    if len(slow):
        out.append({"alarm": "Latency: first-token p95 over 3 s for an hour", "first fired": str(slow.ts.min()),
                    "incident started": str(GPU_DOWN[0]), "hours to notice": max(int((slow.ts.min() - GPU_DOWN[0])
                                                                                     / pd.Timedelta(hours=1)), 0),
                    "what it was": f"a GPU failed: {len(slow)} slow hours, all at the quarter-end peak on 2 GPUs"})
    down = df[df.gpus_up < 4]
    if len(down):
        out.append({"alarm": "Hardware: fewer than 4 GPUs up", "first fired": str(down.ts.min()),
                    "incident started": str(GPU_DOWN[0]), "hours to notice": 0,
                    "what it was": "the same GPU failure, caught at the cause: a day before the peak made it slow"})
    return pd.DataFrame(out)


def limit_load(gpus: int = 4) -> float:
    """The load (questions a second) where first-token p95 reaches 3 s."""
    xs, ys = curve(gpus)
    for i in range(1, len(xs)):
        if ys[i] > LIMIT_S:
            return round(xs[i - 1] + (LIMIT_S - ys[i - 1]) * (xs[i] - xs[i - 1]) / (ys[i] - ys[i - 1]), 2)
    return xs[-1]


def forecast(df: pd.DataFrame | None = None) -> dict:
    """When does the busiest hour of the year outgrow one 4-GPU server, if growth stays at 3% a month?"""
    df = logs() if df is None else df
    peak_2027 = float(df.per_second.max())
    peak_month = int(df.loc[df.per_second.idxmax(), "month"])
    limit = limit_load(4)
    # next year's year-end close: the 2027 peak, grown for 12 more months
    months = np.log(limit / peak_2027) / np.log(1 + GROWTH)
    full = pd.Timestamp(2027, peak_month, 1) + pd.DateOffset(months=int(np.floor(months)))
    order = full - pd.DateOffset(months=LEAD_MONTHS)
    return {"busiest hour in 2027 (questions a second)": round(peak_2027, 2), "month": peak_month,
            "one 4-GPU server holds up to": limit, "headroom": f"{limit / peak_2027:.1f}×",
            "months of growth that fills it": round(float(months), 1),
            "the server is full in": full.strftime("%B %Y"),
            f"order the second server by ({LEAD_MONTHS} months' lead time)": order.strftime("%B %Y"),
            "monthly questions in December": int(df[df.month == 12].questions.sum())}
