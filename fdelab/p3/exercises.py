"""Checks for the notebook's exercises. Each prints a short message: what passed, or what to look at."""
from __future__ import annotations

import functools

from . import db, guard, measure, questions as Q


def _shows(fn):
    """Print the message (and return nothing, so a notebook shows it once)."""
    @functools.wraps(fn)
    def wrapper(*a, **k) -> None:
        print(fn(*a, **k))
    return wrapper


ONTIME_INDORE_SEP = ("SELECT ROUND(100.0 * SUM(CASE WHEN c.DLV_DT <= c.PRM_DT THEN 1 ELSE 0 END) / COUNT(*), 1) "
                     "FROM CNSGN c WHERE c.ORG_BR = 'IDR' AND c.STS = 'D' AND c.BK_DT BETWEEN 20260901 AND 20260930 "
                     "AND c.DEL_FLG = 'N'")


@_shows
def check_ontime_sql(sql: str) -> str:
    """Exercise 1: write the SQL for Indore's on-time delivery % for consignments booked in September 2026."""
    if not sql or "..." in sql:
        return "Write your SQL in the string first."
    o = guard.run(sql)
    if o.blocked:
        return f"✗ The guard blocked it: {o.blocked}."
    if not o.ok:
        return f"✗ It doesn't run: {o.error}"
    if measure.same(o.rows, db.query(ONTIME_INDORE_SEP)):
        return f"✓ Right: {o.rows.iloc[0, 0]}%. Same answer as the verified query."
    got = o.rows.iloc[0, 0] if o.rows is not None and o.rows.shape == (1, 1) else o.rows.shape
    hints = [m for _, _, m in __import__("fdelab.p3.semantic", fromlist=["lint"]).lint(sql)]
    return f"✗ It runs but returns {got}, not the right answer." + (" Lint says: " + " ".join(hints) if hints else
                                                                    " Check STS = 'D' and DLV_DT <= PRM_DT.")


CASES = [  # (sql, should the rule fire?)
    ("SELECT COUNT(*) FROM CNSGN c WHERE c.STS = 'D'", True),
    ("SELECT COUNT(*) FROM CNSGN c WHERE c.STS = 'D' AND c.DEL_FLG = 'N'", False),
    ("SELECT COUNT(*) FROM TRK_MST WHERE OWN_FLG = 'H'", True),
    ("SELECT SUM(GST_PS) FROM FRT_BILL", False),
    ("select count(*) from cust_mst u where u.cst_typ = 'C'", True),
    ("SELECT COUNT(*) FROM CUST_MST u WHERE u.CST_TYP = 'C' AND u.del_flg = 'N'", False),
]


@_shows
def check_rule(fn) -> str:
    """Exercise 2: write forgot_deleted(sql) -> True when the SQL reads a table with soft deletes but never filters
    DEL_FLG."""
    try:
        got = [bool(fn(s)) for s, _ in CASES]
    except NotImplementedError:
        return "Write the function first."
    wrong = [(s, want) for (s, want), g in zip(CASES, got) if g != want]
    if not wrong:
        return f"✓ All {len(CASES)} cases right. That's one of the rules lint() runs before any SQL reaches the database."
    s, want = wrong[0]
    return f"✗ {len(wrong)} of {len(CASES)} wrong. First: {s!r} should be {want}. (Upper-case the SQL before you look.)"


@_shows
def check_guard_blocks(fn) -> str:
    """Exercise 3: is_read_only(sql) -> True only for a single SELECT (or WITH ... SELECT)."""
    cases = [("SELECT 1", True), ("  select count(*) from CNSGN", True), ("WITH x AS (SELECT 1) SELECT * FROM x", True),
             ("DELETE FROM CNSGN", False), ("SELECT 1; DROP TABLE CNSGN", False), ("update CNSGN set STS='X'", False)]
    try:
        wrong = [(s, w) for s, w in cases if bool(fn(s)) != w]
    except NotImplementedError:
        return "Write the function first."
    if not wrong:
        return ("✓ All 6 right. Now remember: this is a first line of defence. The real lock is a database user that "
                "can only SELECT, which no clever SQL can talk its way past.")
    return f"✗ {len(wrong)} wrong. First: {wrong[0][0]!r} should be {wrong[0][1]}."


def reference_forgot_deleted(sql: str) -> bool:
    u = sql.upper()
    return any(t in u for t in ("CNSGN", "CUST_MST", "TRK_MST")) and "DEL_FLG" not in u


def gold(template: str, i: int = 0) -> str:
    t = Q.BY_ID[template]
    return t.sql(t.params[i], Q.K())
