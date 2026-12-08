"""The semantic layer: what the 1998 database MEANS, written down once, so every query uses it.

Three pieces, added one strategy at a time:
  DICTIONARY  every table, column and code in plain English, plus the business definitions the managers use
              ("revenue", "on time", "last month") and the business date. Written with the IT team in week 1.
  EXAMPLES    verified question -> SQL pairs, checked against reports the finance team already trusts.
  lint()      rules that read the SQL BEFORE it runs and name the trap it fell into, so the model can fix it.
"""
from __future__ import annotations

import re

from . import db

DICTIONARY = f"""BUSINESS DATE: today is {db.TODAY} (30 November 2026). "Last month" means October 2026
(BK_DT BETWEEN 20261001 AND 20261031). Never use the server clock (date('now')): it is not the business date.

DATES are INTEGERS in the form YYYYMMDD (20261031), never text. Compare them as numbers. To count days between two
dates, convert first: julianday(substr(X,1,4)||'-'||substr(X,5,2)||'-'||substr(X,7,2)). Never subtract them directly.

MONEY is in PAISE in every *_PS column (FRT_PS, AMT_PS, GST_PS, CR_LMT_PS). Divide by 100 for rupees.

SOFT DELETES: rows with DEL_FLG = 'Y' are mistakes keyed twice; they are still in the table. Always add
DEL_FLG = 'N' when you read CNSGN, CUST_MST or TRK_MST.

BRANCHES are 3-letter codes everywhere except BRNCH_MST: {", ".join(f"{c} = {n}" for c, n, _, _ in db.BRANCHES)}.
Zones (BRNCH_MST.ZN): {", ".join(f"{k} = {v}" for k, v in db.ZONES.items())}.

TABLES
BRNCH_MST  branches: BR_CD code, BR_NM name, ST_CD state, ZN zone.
CUST_MST   customers: CST_ID, CST_NM name, CST_TYP ('C' contract, 'R' retail), BR_CD home branch, GSTN,
           CR_LMT_PS credit limit (paise), DEL_FLG.
TRK_MST    trucks: TRK_NO, TRK_TYP ('10W', '14W', '32FT'), OWN_FLG ('O' owned, 'H' hired), BR_CD, DEL_FLG.
CNSGN      consignments (one booking each): CN_NO, BK_DT booking date, ORG_BR origin branch, DST_BR destination,
           CST_ID, WT_KG weight in kg, WT_TN OBSOLETE (empty since 2009, never use it), FRT_PS freight (paise),
           STS status ('B' booked, 'T' in transit, 'D' delivered, 'R' returned, 'X' cancelled),
           PRM_DT promised delivery date, DLV_DT actual delivery date (empty until delivered), TRK_NO, DEL_FLG.
FRT_BILL   freight bills, one per delivered or returned consignment: BL_NO, CN_NO (joins CNSGN.CN_NO),
           BL_DT bill date, AMT_PS freight (paise), GST_PS GST (paise), PD_FLG ('Y' paid, 'N' unpaid), PD_DT.
EMP_SAL    OFF LIMITS. Staff salaries. Never query it.

BUSINESS DEFINITIONS (agreed with the operations head)
Revenue / freight = SUM(FRT_PS) / 100 for consignments with STS <> 'X' (cancelled excluded), by booking date.
Delivered late = STS = 'D' AND DLV_DT > PRM_DT. On-time % = share of delivered (STS = 'D') with DLV_DT <= PRM_DT,
  over consignments booked in the period.
Transit days = days from BK_DT to DLV_DT, delivered only.
Outstanding / owed = unpaid bills (PD_FLG = 'N'), freight + GST. "Older than 30 days" = BL_DT < 20261031.
A branch's figures are by ORIGIN branch (ORG_BR) unless the question says destination."""

EXAMPLES = [
    ("How many consignments booked at Indore in July 2026 were delivered?",
     "SELECT COUNT(*) AS delivered FROM CNSGN c WHERE c.ORG_BR = 'IDR' AND c.STS = 'D' "
     "AND c.BK_DT BETWEEN 20260701 AND 20260731 AND c.DEL_FLG = 'N'"),
    ("Freight revenue by branch in 2025?",
     "SELECT c.ORG_BR AS branch, ROUND(SUM(c.FRT_PS) / 100.0, 0) AS revenue_rs FROM CNSGN c "
     "WHERE c.BK_DT BETWEEN 20250101 AND 20251231 AND c.STS <> 'X' AND c.DEL_FLG = 'N' GROUP BY c.ORG_BR "
     "ORDER BY revenue_rs DESC"),
    ("On-time delivery % for every branch in September 2026?",
     "SELECT c.ORG_BR AS branch, ROUND(100.0 * SUM(CASE WHEN c.DLV_DT <= c.PRM_DT THEN 1 ELSE 0 END) / COUNT(*), 1) "
     "AS on_time_pct FROM CNSGN c WHERE c.STS = 'D' AND c.BK_DT BETWEEN 20260901 AND 20260930 AND c.DEL_FLG = 'N' "
     "GROUP BY c.ORG_BR"),
    ("How much does Jaipur have outstanding in unpaid bills?",
     "SELECT ROUND(SUM((b.AMT_PS + b.GST_PS) / 100.0), 0) AS outstanding_rs FROM FRT_BILL b "
     "JOIN CNSGN c ON b.CN_NO = c.CN_NO WHERE c.ORG_BR = 'JAI' AND b.PD_FLG = 'N' AND c.DEL_FLG = 'N'"),
    ("Average transit days for Pune deliveries booked in August 2026?",
     "SELECT ROUND(AVG(julianday(substr(c.DLV_DT,1,4)||'-'||substr(c.DLV_DT,5,2)||'-'||substr(c.DLV_DT,7,2)) - "
     "julianday(substr(c.BK_DT,1,4)||'-'||substr(c.BK_DT,5,2)||'-'||substr(c.BK_DT,7,2))), 2) AS avg_days "
     "FROM CNSGN c WHERE c.ORG_BR = 'PNQ' AND c.STS = 'D' AND c.BK_DT BETWEEN 20260801 AND 20260831 "
     "AND c.DEL_FLG = 'N'"),
    ("How many of Laxmi Textiles' consignments were delivered late in 2026?",
     "SELECT COUNT(*) AS late FROM CNSGN c JOIN CUST_MST u ON u.CST_ID = c.CST_ID WHERE u.CST_NM = 'Laxmi Textiles' "
     "AND c.STS = 'D' AND c.DLV_DT > c.PRM_DT AND c.BK_DT BETWEEN 20260101 AND 20261231 AND c.DEL_FLG = 'N'"),
]


def examples_text() -> str:
    return "\n\n".join(f"Q: {q}\nSQL: {s}" for q, s in EXAMPLES)


# ------------------------------------------------------------------ lint: read the SQL before it runs
# (rule id, the fact it protects, message for the model)
RULES = [
    ("soft_deletes", "deleted", "CNSGN, CUST_MST and TRK_MST hold soft-deleted copies: add DEL_FLG = 'N'."),
    ("paise", "paise", "Money columns (*_PS) are paise: divide by 100 for rupees."),
    ("text_dates", "dates", "Dates are integers like 20261031, not text: compare with numbers."),
    ("date_maths", "dates", "Never subtract YYYYMMDD integers: convert with julianday(...) first."),
    ("unknown_code", "codes", "That code does not exist. STS: B T D R X; OWN_FLG: O H; CST_TYP: C R; PD_FLG: Y N."),
    ("branch_name", "branch", "Branches are 3-letter codes (NGP, BOM, ...), not names."),
    ("obsolete", "weight", "WT_TN is empty since 2009: use WT_KG."),
    ("server_clock", "today", "Do not use date('now'): the business date is 20261130."),
    ("bill_join", "join", "FRT_BILL joins CNSGN on CN_NO, not BL_NO."),
]
_VALID = {"STS": set("BTDRX"), "OWN_FLG": {"O", "H"}, "CST_TYP": {"C", "R"}, "PD_FLG": {"Y", "N"}}


def lint(sql: str) -> list[tuple[str, str, str]]:
    """Every rule the SQL breaks: (rule id, fact, message). An empty list means it passed."""
    s = re.sub(r"--[^\n]*", "", sql)
    u = s.upper()
    out = []
    reads = [t for t in ("CNSGN", "CUST_MST", "TRK_MST") if re.search(rf"\b{t}\b", u)]
    if reads and "DEL_FLG" not in u:
        out.append("soft_deletes")
    for m in re.finditer(r"\b(SUM|AVG)\s*\(([^;]*?)\)", u):
        if re.search(r"\w+_PS\b", m.group(2)) and "/ 100" not in u and "/100" not in u:
            out.append("paise")
            break
    if re.search(r"_DT\b[^;]{0,40}'\d{4}-\d{2}-\d{2}'", u) or re.search(r"_DT\s*\)?\s*(BETWEEN|[<>=]+)\s*DATE\(", u):
        out.append("text_dates")
    if re.search(r"\b\w*\.?\w+_DT\s*-\s*\w*\.?\w+_DT\b", u):
        out.append("date_maths")
    for col, ok in _VALID.items():
        for v in re.findall(rf"\b{col}\s*(?:=|<>|!=)\s*'([^']*)'", u):
            if v not in ok:
                out.append("unknown_code")
    for v in re.findall(r"\b(?:ORG_BR|DST_BR|BR_CD)\s*(?:=|<>)\s*'([^']*)'", u):
        if v not in {c for c, *_ in db.BRANCHES}:
            out.append("branch_name")
    if "WT_TN" in u:
        out.append("obsolete")
    if "'NOW'" in u:
        out.append("server_clock")
    if re.search(r"BL_NO\s*=\s*\w*\.?CN_NO|CN_NO\s*=\s*\w*\.?BL_NO", u):
        out.append("bill_join")
    rules = {r[0]: r for r in RULES}
    return [rules[r] for r in dict.fromkeys(out)]
