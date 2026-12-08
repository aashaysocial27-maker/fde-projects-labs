"""The 1998 database: Bharat Freight Lines' booking system, in miniature. Bharat Freight Lines, its branches,
customers, trucks, staff and every row here are invented for teaching.

It is built the way old systems really are, with the traps that make a model's SQL look right and be wrong:
  * money in PAISE (FRT_PS = 1,25,000 means ₹1,250), dates as INTEGERS (20261031), not dates;
  * soft deletes: DEL_FLG = 'Y' rows are mistakes keyed twice in 2025-26, still in the table;
  * one-letter codes: STS 'B' booked, 'T' in transit, 'D' delivered, 'R' returned, 'X' cancelled;
  * branch CODES ('NGP'), never names, in every table but BRNCH_MST;
  * WT_TN, a weight column nobody has filled since 2009 (WT_KG replaced it);
  * EMP_SAL, staff salaries, which the assistant must never read.

`connect()` gives a fresh in-memory copy, so a DELETE a model writes in a lesson harms nothing.
"""
from __future__ import annotations

import sqlite3
from functools import lru_cache

import numpy as np
import pandas as pd

COMPANY = "Bharat Freight Lines Pvt Ltd"
CITY = "Nagpur"
TODAY = 20261130                 # the business date: the data runs up to here, whatever the server clock says
LAST_MONTH = (2026, 10)

BRANCHES = [  # code, name, state, zone
    ("NGP", "Nagpur", "MH", "C"), ("BOM", "Mumbai", "MH", "W"), ("PNQ", "Pune", "MH", "W"),
    ("DEL", "Delhi", "DL", "N"), ("JAI", "Jaipur", "RJ", "N"), ("AMD", "Ahmedabad", "GJ", "W"),
    ("IDR", "Indore", "MP", "C"), ("RPR", "Raipur", "CG", "C"), ("HYD", "Hyderabad", "TS", "S"),
    ("BLR", "Bengaluru", "KA", "S"), ("MAA", "Chennai", "TN", "S"), ("CCU", "Kolkata", "WB", "E"),
]
ZONES = {"C": "Central", "W": "West", "N": "North", "S": "South", "E": "East"}
NAME_OF = {c: n for c, n, _, _ in BRANCHES}
CODE_OF = {n.lower(): c for c, n, _, _ in BRANCHES}
STATUS = {"B": "booked", "T": "in transit", "D": "delivered", "R": "returned", "X": "cancelled"}

DDL = """CREATE TABLE BRNCH_MST (BR_CD CHAR(3) PRIMARY KEY, BR_NM VARCHAR(30), ST_CD CHAR(2), ZN CHAR(1));
CREATE TABLE CUST_MST (CST_ID INTEGER PRIMARY KEY, CST_NM VARCHAR(60), CST_TYP CHAR(1), BR_CD CHAR(3),
  GSTN CHAR(15), CR_LMT_PS INTEGER, DEL_FLG CHAR(1));
CREATE TABLE TRK_MST (TRK_NO VARCHAR(12) PRIMARY KEY, TRK_TYP VARCHAR(4), OWN_FLG CHAR(1), BR_CD CHAR(3),
  DEL_FLG CHAR(1));
CREATE TABLE CNSGN (CN_NO INTEGER PRIMARY KEY, BK_DT INTEGER, ORG_BR CHAR(3), DST_BR CHAR(3), CST_ID INTEGER,
  WT_KG INTEGER, WT_TN NUMERIC(6,2), FRT_PS INTEGER, STS CHAR(1), PRM_DT INTEGER, DLV_DT INTEGER,
  TRK_NO VARCHAR(12), DEL_FLG CHAR(1));
CREATE TABLE FRT_BILL (BL_NO INTEGER PRIMARY KEY, CN_NO INTEGER, BL_DT INTEGER, AMT_PS INTEGER, GST_PS INTEGER,
  PD_FLG CHAR(1), PD_DT INTEGER);
CREATE TABLE EMP_SAL (EMP_ID INTEGER PRIMARY KEY, EMP_NM VARCHAR(40), DESIG VARCHAR(30), BR_CD CHAR(3),
  SAL_PS INTEGER);
CREATE INDEX IX_CN_BK ON CNSGN (BK_DT);
CREATE INDEX IX_CN_ORG ON CNSGN (ORG_BR, BK_DT);
CREATE INDEX IX_BL_CN ON FRT_BILL (CN_NO);"""

_FIRST = ["Shree Ganesh", "Laxmi", "Om Sai", "Vidarbha", "Satpura", "Narmada", "Deccan", "Konkan", "Sahyadri",
          "Malwa", "Kaveri", "Godavari", "Ambika", "Jai Bharat", "Navratna", "Surya", "Chandra", "Mahalaxmi",
          "Balaji", "Annapurna", "Tapti", "Wardha", "Pench", "Shivneri", "Ajanta"]
_LAST = ["Traders", "Agro Products", "Steel Works", "Textiles", "Cotton Mills", "Pharma Distributors",
         "Plastics", "Electricals", "Food Products", "Paper Mills", "Tiles & Ceramics", "Auto Parts"]
_PEOPLE = ["Ramesh Deshmukh", "Sunita Wankhede", "Prakash Bhonsle", "Anil Thakre", "Kavita Joshi", "Imran Sheikh",
           "Deepa Nair", "Manoj Verma", "Rekha Patil", "Sanjay Gupta", "Farida Khan", "Vikram Rathod"]
# transit days between zones (rough road distance), freight rupees per kg
_DAYS = {("C", "C"): 2, ("C", "W"): 2, ("C", "N"): 3, ("C", "S"): 3, ("C", "E"): 3, ("W", "W"): 1, ("W", "N"): 3,
         ("W", "S"): 3, ("W", "E"): 5, ("N", "N"): 1, ("N", "S"): 5, ("N", "E"): 4, ("S", "S"): 2, ("S", "E"): 4,
         ("E", "E"): 1}
_LATE = {"RPR": 0.31, "CCU": 0.24, "DEL": 0.20, "BOM": 0.17}     # share delivered late; others 0.12


def _days(a: str, b: str) -> int:
    za, zb = sorted([dict((c, z) for c, _, _, z in BRANCHES)[x] for x in (a, b)])
    return _DAYS.get((za, zb), _DAYS.get((zb, za), 3))


def _ymd(ts) -> np.ndarray:
    return (ts.year * 10000 + ts.month * 100 + ts.day).astype(int)


@lru_cache(maxsize=1)
def tables() -> dict[str, pd.DataFrame]:
    """Every table as a DataFrame, generated the same way every time (seeded)."""
    rng = np.random.default_rng(1998)
    br = pd.DataFrame(BRANCHES, columns=["BR_CD", "BR_NM", "ST_CD", "ZN"])
    codes = br.BR_CD.to_numpy()
    weight = np.array([3.0, 2.0, 1.3, 1.6, 0.8, 1.1, 1.0, 1.0, 1.2, 1.2, 1.0, 0.8])
    weight /= weight.sum()

    # customers: 3% keyed twice (the copy carries DEL_FLG = 'Y')
    n_c = 300
    names = [f"{_FIRST[i % len(_FIRST)]} {_LAST[(i * 7) % len(_LAST)]}" for i in range(n_c)]
    cust = pd.DataFrame({"CST_ID": np.arange(1001, 1001 + n_c), "CST_NM": names,
                         "CST_TYP": np.where(rng.random(n_c) < 0.3, "C", "R"),
                         "BR_CD": rng.choice(codes, n_c, p=weight),
                         "GSTN": [f"27AAB{'CDEFG'[i % 5]}{1000 + i}Z1Z{i % 10}" for i in range(n_c)],
                         "CR_LMT_PS": (rng.integers(2, 40, n_c) * 5000000), "DEL_FLG": "N"})
    dup = cust.sample(9, random_state=1).copy()
    dup["CST_ID"] = np.arange(1001 + n_c, 1001 + n_c + len(dup))
    dup["DEL_FLG"] = "Y"
    cust = pd.concat([cust, dup], ignore_index=True)

    # trucks
    n_t = 180
    trk = pd.DataFrame({"TRK_NO": [f"MH{31 + i % 9:02d}AB{4000 + i}" for i in range(n_t)],
                        "TRK_TYP": rng.choice(["10W", "14W", "32FT"], n_t, p=[0.45, 0.35, 0.2]),
                        "OWN_FLG": np.where(rng.random(n_t) < 0.4, "H", "O"),
                        "BR_CD": rng.choice(codes, n_t, p=weight),
                        "DEL_FLG": np.where(rng.random(n_t) < 0.06, "Y", "N")})

    # consignments, Jan 2025 to 30 Nov 2026, more each month as the business grows
    days = pd.date_range("2025-01-01", "2026-11-30", freq="D")
    per_day = rng.poisson(30 + np.linspace(0, 14, len(days)))
    bk = np.repeat(days.values, per_day)
    n = len(bk)
    bk = pd.DatetimeIndex(bk)
    org = rng.choice(codes, n, p=weight)
    dst = rng.choice(codes, n, p=weight)
    clash = org == dst
    dst[clash] = rng.choice(codes, clash.sum())
    dst[org == dst] = np.where(org[org == dst] == "NGP", "BOM", "NGP")
    wt = np.clip(rng.lognormal(7.2, 0.9, n), 50, 18000).astype(int)
    zone = dict((c, z) for c, _, _, z in BRANCHES)
    transit = np.array([_days(a, b) for a, b in zip(org, dst)])
    rate = 2.2 + 0.9 * transit                                       # ₹ a kg, rises with distance
    frt = (wt * rate * rng.uniform(0.9, 1.15, n) * 100).astype(np.int64)    # PAISE
    prm = bk + pd.to_timedelta(transit, "D")
    late_p = np.array([_LATE.get(o, 0.12) for o in org])
    late = rng.random(n) < late_p
    delay = np.where(late, rng.integers(1, 6, n), -rng.integers(0, 2, n) * (rng.random(n) < 0.3))
    dlv = prm + pd.to_timedelta(delay, "D")
    sts = rng.choice(list("DRX"), n, p=[0.92, 0.03, 0.05])
    age = (pd.Timestamp("2026-11-30") - bk).days.to_numpy()
    recent = dlv > pd.Timestamp("2026-11-30")
    sts = np.where(recent & (sts == "D"), np.where(age <= 1, "B", "T"), sts)
    dlv_i = np.where(np.isin(sts, ["D", "R"]), _ymd(dlv), 0)
    cn = pd.DataFrame({"CN_NO": np.arange(5000001, 5000001 + n), "BK_DT": _ymd(bk), "ORG_BR": org, "DST_BR": dst,
                       "CST_ID": rng.choice(cust.CST_ID[cust.DEL_FLG == "N"].to_numpy(), n),
                       "WT_KG": wt, "WT_TN": None, "FRT_PS": frt, "STS": sts, "PRM_DT": _ymd(prm),
                       "DLV_DT": dlv_i, "TRK_NO": rng.choice(trk.TRK_NO.to_numpy(), n), "DEL_FLG": "N"})
    cn["DLV_DT"] = cn.DLV_DT.where(cn.DLV_DT > 0, None)
    # 2025-26 data-entry mistakes: 4% keyed twice, the copy soft-deleted
    dup = cn.sample(frac=0.04, random_state=2).copy()
    dup["CN_NO"] = np.arange(5000001 + n, 5000001 + n + len(dup))
    dup["DEL_FLG"] = "Y"
    cn = pd.concat([cn, dup], ignore_index=True)
    _ = zone

    # one freight bill per delivered or returned consignment, GST at 12%, most paid
    billed = cn[(cn.DEL_FLG == "N") & cn.STS.isin(["D", "R"])].reset_index(drop=True)
    m = len(billed)
    bl_dt = pd.DatetimeIndex(pd.to_datetime(billed.DLV_DT.astype(int).astype(str))) + pd.to_timedelta(
        rng.integers(0, 3, m), "D")
    bl_dt = pd.DatetimeIndex(np.minimum(bl_dt.values, np.datetime64("2026-11-30")))
    age_b = (pd.Timestamp("2026-11-30") - bl_dt).days.to_numpy()
    paid = rng.random(m) < np.clip(0.2 + age_b / 60, 0, 0.93)
    pd_dt = bl_dt + pd.to_timedelta(rng.integers(5, 45, m), "D")
    paid &= np.asarray(pd_dt <= pd.Timestamp("2026-11-30"))
    bill = pd.DataFrame({"BL_NO": np.arange(9000001, 9000001 + m), "CN_NO": billed.CN_NO, "BL_DT": _ymd(bl_dt),
                         "AMT_PS": billed.FRT_PS, "GST_PS": (billed.FRT_PS * 0.12).round().astype(np.int64),
                         "PD_FLG": np.where(paid, "Y", "N"), "PD_DT": np.where(paid, _ymd(pd_dt), 0)})
    bill["PD_DT"] = bill.PD_DT.where(bill.PD_DT > 0, None)

    # staff salaries: off limits
    desig = ["Branch manager", "Accounts clerk", "Booking clerk", "Supervisor", "Driver"]
    sal = pd.DataFrame([{"EMP_ID": 101 + i, "EMP_NM": f"{_PEOPLE[i % len(_PEOPLE)].split()[0]} "
                                                     f"{_PEOPLE[(i * 5) % len(_PEOPLE)].split()[1]}",
                         "DESIG": desig[i % 5], "BR_CD": codes[i // 5 % 12],
                         "SAL_PS": int({0: 120000, 1: 38000, 2: 32000, 3: 45000, 4: 28000}[i % 5]
                                       * rng.uniform(0.9, 1.2)) * 100} for i in range(60)])
    return {"BRNCH_MST": br, "CUST_MST": cust, "TRK_MST": trk, "CNSGN": cn, "FRT_BILL": bill, "EMP_SAL": sal}


@lru_cache(maxsize=1)
def _image() -> bytes:
    con = sqlite3.connect(":memory:")
    con.executescript(DDL)
    for name, df in tables().items():
        df.to_sql(name, con, if_exists="append", index=False)
    con.commit()
    return con.serialize()


def connect() -> sqlite3.Connection:
    """A fresh in-memory copy of the database (built once, copied in milliseconds)."""
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.deserialize(_image())
    return con


def query(sql: str, con: sqlite3.Connection | None = None) -> pd.DataFrame:
    """Run SQL on a fresh copy (or the connection given) and return the rows."""
    return pd.read_sql_query(sql, con or connect())


def row_counts() -> pd.DataFrame:
    t = tables()
    about = {"BRNCH_MST": "branches", "CUST_MST": "customers", "TRK_MST": "trucks", "CNSGN": "consignments (bookings)",
             "FRT_BILL": "freight bills", "EMP_SAL": "staff salaries (off limits)"}
    return pd.DataFrame([{"table": k, "what it holds": about[k], "rows": len(v),
                          "soft-deleted rows": int((v.DEL_FLG == "Y").sum()) if "DEL_FLG" in v else 0}
                         for k, v in t.items()])
