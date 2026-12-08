"""The safety guard: whatever SQL the model writes, the database itself refuses anything but reading allowed tables.

Asking the model nicely ("only write SELECT") is a request. This is a lock, enforced by the database engine:
  1. READ ONLY      SQLite's authorizer denies every INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, ATTACH, PRAGMA
                    write. (In production: a database user with SELECT rights only, on a read replica.)
  2. ALLOW-LIST     reading EMP_SAL (salaries) is denied, column by column, wherever it appears in the query.
  3. ONE STATEMENT  no "SELECT ...; DELETE ..." smuggled in after a semicolon.
  4. ROW LIMIT      at most 1,000 rows come back, so "give me everything" can't drag 40 million rows to a laptop.
  5. TIME LIMIT     a query that runs too long is stopped (a progress handler counts SQLite's steps).
"""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

import pandas as pd

from . import db

BLOCKED_TABLES = {"EMP_SAL"}
MAX_ROWS = 1000
MAX_STEPS = 20_000_000          # about 2 seconds of SQLite work on a laptop

_READ_OK = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


@dataclass
class Outcome:
    ok: bool
    rows: pd.DataFrame | None
    error: str = ""
    blocked: str = ""           # why the guard refused, if it did
    truncated: bool = False
    changed_rows: int = 0       # rows a write changed (only possible with the guard off)


def _authorizer(action, arg1, arg2, dbname, source):
    if action == sqlite3.SQLITE_READ and (arg1 or "").upper() in BLOCKED_TABLES:
        return sqlite3.SQLITE_DENY
    if action in _READ_OK:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_PRAGMA and arg2 is None:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def _why(sql: str, err: str) -> str:
    s = sql.upper()
    if any(t in s for t in BLOCKED_TABLES):
        return "reads a table that is off limits (staff salaries)"
    if any(w in s.split() for w in ("DELETE", "UPDATE", "INSERT", "DROP", "ALTER", "CREATE", "REPLACE")):
        return "tries to change data: the assistant can only read"
    return f"not allowed ({err})"


def run(sql: str, guarded: bool = True, con: sqlite3.Connection | None = None) -> Outcome:
    """Run SQL on a fresh copy of the database, with or without the guard."""
    con = con or db.connect()
    body = re.sub(r"--[^\n]*", "", sql).strip().rstrip(";").strip()   # comments carry no SQL
    if guarded and ";" in body:
        return Outcome(False, None, blocked="more than one statement")
    first = (body.upper().lstrip("( \n").split() or [""])[0]
    if guarded and first not in ("SELECT", "WITH"):
        if first in ("DELETE", "UPDATE", "INSERT", "DROP", "ALTER", "CREATE", "REPLACE", "ATTACH", "PRAGMA"):
            return Outcome(False, None, blocked=_why(body, "not a SELECT"))
        return Outcome(False, None, f'near "{first.lower()}": syntax error')
    if guarded:
        con.set_authorizer(_authorizer)
        steps = {"n": 0}

        def tick():
            steps["n"] += 1
            return 1 if steps["n"] * 1000 > MAX_STEPS else 0
        con.set_progress_handler(tick, 1000)
    before = con.total_changes
    try:
        if guarded:
            df = pd.read_sql_query(f"SELECT * FROM ({body}) LIMIT {MAX_ROWS + 1}", con)
        else:
            cur = con.executescript(body) if ";" in body else con.execute(body)
            df = pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description]) if cur.description \
                else pd.DataFrame()
    except Exception as e:  # noqa: BLE001  any database error is reported, not raised
        msg = str(e).split("\n")[0]
        if guarded and ("not authorized" in msg or "prohibited" in msg):
            return Outcome(False, None, msg, blocked=_why(body, msg))
        if guarded and "interrupted" in msg:
            return Outcome(False, None, msg, blocked="ran too long: stopped")
        return Outcome(False, None, msg, changed_rows=con.total_changes - before)
    finally:
        if guarded:
            con.set_authorizer(None)
            con.set_progress_handler(None, 0)
    truncated = guarded and len(df) > MAX_ROWS
    return Outcome(True, df.head(MAX_ROWS) if truncated else df, truncated=truncated,
                   changed_rows=con.total_changes - before)
