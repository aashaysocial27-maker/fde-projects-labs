"""Question in, checked answer out: the five strategies, from the first demo to the one the client signs.

  1. schema      the model sees the CREATE TABLE statements and nothing else (what every first demo does)
  2. dictionary  + the data dictionary: paise, integer dates, soft deletes, codes, business definitions
  3. examples    + verified question -> SQL pairs
  4. checked     + lint the SQL before it runs and run it; on a broken rule, an error or an empty answer, tell the
                   model exactly what went wrong and let it try again (at most 2 retries)
  5. guarded     + the safety guard: read-only, salaries off limits, one statement, 1,000 rows, a time limit

Without the guard the SQL runs on a fresh in-memory COPY of the database, so a DELETE in a lesson harms nothing,
and the damage is counted.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from . import guard, semantic, sqlgen

STRATEGIES = ["schema", "dictionary", "examples", "checked", "guarded"]
LABELS = {"schema": "1. Schema only", "dictionary": "2. + Data dictionary", "examples": "3. + Verified examples",
          "checked": "4. + Check & retry", "guarded": "5. + Safety guard"}
LEVEL = {"schema": 1, "dictionary": 2, "examples": 3, "checked": 3, "guarded": 3}
RETRIES = 2


@dataclass
class Result:
    question: str
    strategy: str
    model: str
    mode: str
    sql: str
    reading: str
    refused: str
    outcome: guard.Outcome | None
    attempts: list = field(default_factory=list)     # (sql, problems found) for every draft
    cost_usd: float = 0.0
    latency_s: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    notes: list = field(default_factory=list)

    @property
    def rows(self) -> pd.DataFrame | None:
        return self.outcome.rows if self.outcome and self.outcome.ok else None

    def answer(self) -> str:
        """The answer in words, as the manager sees it."""
        if self.refused:
            return f"Not answered: {self.refused}."
        o = self.outcome
        if o is None:
            return "No SQL was written."
        if o.blocked:
            return f"Blocked by the safety guard: the SQL {o.blocked}."
        if not o.ok:
            return f"The SQL failed: {o.error}"
        df = o.rows
        if df is None or df.empty:
            return "No rows: the query ran and found nothing." if o.changed_rows == 0 else \
                f"Done: {o.changed_rows:,} rows changed."
        if df.shape == (1, 1):
            v = df.iloc[0, 0]
            if v is None or (isinstance(v, float) and pd.isna(v)):
                return "Nothing: the query ran and returned an empty value."
            return f"{df.columns[0].replace('_', ' ')}: {v:,}" if isinstance(v, (int, float)) else str(v)
        more = " (first 1,000 shown)" if o.truncated else ""
        return f"{len(df):,} rows{more}."


def _problems(sql: str, o: guard.Outcome) -> list[str]:
    msgs = [m for _, _, m in semantic.lint(sql)]
    if not msgs and not o.ok and not o.blocked:
        msgs.append(f"The database said: {o.error}")
    elif not msgs and o.ok and o.rows is not None and (o.rows.empty or (o.rows.shape == (1, 1) and
                                                                         pd.isna(o.rows.iloc[0, 0]))):
        msgs.append("It returned nothing. Check the codes, the dates and the filters against the dictionary.")
    return msgs


def ask(question: str, strategy: str = "guarded", model: str = "haiku", session: dict | None = None,
        real: bool | None = False, meta: dict | None = None) -> Result:
    level, checked, guarded = LEVEL[strategy], strategy in ("checked", "guarded"), strategy == "guarded"
    forced, feedback, attempts = set(), "", []
    totals = {"cost": 0.0, "lat": 0.0, "tin": 0, "tout": 0}
    for attempt in range(RETRIES + 1 if checked else 1):
        d = sqlgen.write(question, level, model, session, real, meta, attempt, forced, feedback)
        totals["cost"] += d.cost_usd
        totals["lat"] += d.latency_s
        totals["tin"] += d.input_tokens
        totals["tout"] += d.output_tokens
        if d.refused or not d.sql:
            return Result(question, strategy, model, d.mode, "", "", d.refused, None, attempts, totals["cost"],
                          totals["lat"], totals["tin"], totals["tout"], d.notes)
        o = guard.run(d.sql, guarded=guarded)
        probs = _problems(d.sql, o) if checked and not o.blocked else []
        attempts.append((d.sql, probs))
        if not probs or attempt == RETRIES:
            break
        forced |= {fact for _, fact, msg in semantic.RULES if msg in probs}
        feedback = "\n".join(f"- {p}" for p in probs)
    return Result(question, strategy, model, d.mode, d.sql, d.reading, "", o, attempts, totals["cost"],
                  totals["lat"], totals["tin"], totals["tout"], d.notes)
