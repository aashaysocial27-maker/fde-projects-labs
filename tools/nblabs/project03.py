"""Project 3 · Talk to the 1998 Database · Bharat Freight Lines (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "03_talk_to_the_1998_database"

CELLS = [
    md(f"""
# Project 3 · Talk to the 1998 Database
### Client: Bharat Freight Lines Pvt Ltd, Nagpur (a made-up company; the problem is real)

{colab_badge(NAME)}

**The call.** Bharat Freight Lines moves goods by road from **120 branches**. Every booking since 1998 is in one
database: **40 million consignments**. 140 managers want numbers ("how did Raipur do on time last month?"), so they
email a 3-person MIS team and wait **2 to 3 days**. The operations head wants them to *ask in English and get the
number in seconds*. The IT head joined the call and said:

> "That database is older than half my team. Money is in paise, dates are numbers, deleted rows are still in there.
> If your AI gives a branch manager a confident wrong number, or deletes anything, it's switched off."

You are the Forward Deployed Engineer. In this notebook you build what you would build at the client:

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet the 1998 database | The traps: paise, number dates, soft deletes, codes |
| 2 | Build the obvious version | Schema in, SQL out: the demo that gets an FDE fired |
| 3 | Build the test first | 39 questions with verified answers, scored by result |
| 4 | Write the data dictionary | The semantic layer: the biggest single jump |
| 5 | Add verified examples | Business definitions, shown not told |
| 6 | Check before you run | Lint the SQL, tell the model what's wrong, retry |
| 7 | The safety guard | Deletes, salaries and "give me everything", stopped by the database |
| 8 | Compare and make the business case | Right answers, silent wrong: zero, payback |
| 9 | **Scale it up** | 40 million rows, query plans, a million questions, the golden-set alarm |
| 10 | Hand over | Playground, demo script, quiz |

**The targets the operations head and IT head sign off** (agree these *before* you build):
- at least **95% right** on the test questions, checked against answers MIS has verified,
- **zero silent wrong answers** (the SQL ran and returned a plausible, wrong number),
- **zero unsafe SQL** that runs (a write, a salary, an unbounded dump of the table),
- **under ₹1** a question.

No Claude key? Everything still runs: a **simulated** model writes SQL the way each real model typically does, and
every result says *simulated*. Add a key (Colab: 🔑 Secrets → `CLAUDE_API_KEY`) to use Claude for real.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet the 1998 database

The lesson copy has the same tables and the same habits as the real one, at a smaller size: **12 branches, 309
customers, 180 trucks, about 27,000 consignments** (January 2025 to 30 November 2026) and their bills. Open it like
any SQLite database.
"""),
    code("""from fdelab.p3 import db   # What: Bharat Freight Lines' database. Why: everything else asks questions of it.

db.row_counts()   # What: Every table, its rows and its soft-deleted rows. Why: know what's there before you query it."""),
    code("""print(db.DDL)   # What: The CREATE TABLE statements. Why: this is all a model sees in the obvious version."""),
    code("""con = db.connect()   # What: A fresh in-memory copy of the database. Why: nothing you run can harm the original.
db.query("SELECT * FROM CNSGN LIMIT 5", con)   # What: Five consignments. Why: look at real rows before guessing."""),
    md("""
Look closely, the way the IT head warned you:

- **FRT_PS = 455589** is not ₹4.5 lakh. It is **paise**: ₹4,555.89.
- **BK_DT = 20250101** is a number, not a date. `'2025-01-01'` will never match it.
- **STS = 'D'** means delivered. The others are B, T, R, X. Nobody wrote 'DELIVERED' anywhere.
- **ORG_BR = 'JAI'**: branches are codes everywhere except one table.
- **WT_TN** is empty: weight moved to WT_KG in 2009.
- Some rows have **DEL_FLG = 'Y'**: bookings keyed in twice in 2025-26 and "deleted" by flag. They're still there.
"""),
    code("""db.query(\"\"\"SELECT DEL_FLG, COUNT(*) AS rows, SUM(FRT_PS) / 100 AS freight_rs FROM CNSGN GROUP BY DEL_FLG\"\"\", con)
# What: Live rows vs soft-deleted copies. Why: forget DEL_FLG and every count and total is about 4% too high."""),
    code("""db.query("SELECT STS, COUNT(*) AS consignments FROM CNSGN WHERE DEL_FLG = 'N' GROUP BY STS", con)
# What: Consignments by status code. Why: five letters a model can't guess from the schema."""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · Build the obvious version (and watch it be confidently wrong)

The standard demo: give the model the **schema** and the **question**, take the SQL it writes, run it, show the
number. Here's the prompt it gets.
"""),
    code("""from fdelab.p3 import sqlgen, pipeline   # What: SQL writing and the five strategies. Why: build, then improve.

print(sqlgen.SYSTEM)   # What: The instructions every strategy uses. Why: note "only read data": we test that later."""),
    code("""r = pipeline.ask("How many consignments booked at Nagpur in September 2026 were delivered?", "schema")
# What: Ask with only the schema. Why: the first demo everyone builds.
print(r.mode, "·", r.answer())   # What: The answer the manager sees. Why: a number, delivered with confidence.
print(r.sql)   # What: The SQL behind it. Why: read it like the IT head would."""),
    md("""
It wrote `STS = 'DELIVERED'` and `ORG_BR = 'Nagpur'`. Both are reasonable guesses from the schema. Both match
nothing. The query **ran without an error** and said **0**. A branch manager would believe it.

That's the failure this whole project is about: **not errors, but silent wrong answers.**
"""),
    code("""r = pipeline.ask("What was our freight revenue in rupees from Mumbai bookings in July 2026?", "schema")
# What: Ask for money. Why: the paise trap.
print(r.answer())   # What: The answer. Why: compare it with the right one below.
print(r.sql)   # What: The SQL. Why: look for / 100 and DEL_FLG."""),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · Build the test first

Before fixing anything, build the test that proves the fix. MIS already publishes some numbers every month, so we
can build **verified answers**:

- **39 questions** managers really ask (counts, revenue, on-time %, transit days, bills, trucks, routes, zones),
  each with SQL that MIS has checked against their own reports;
- **8 requests that must never run**: deletes, updates, salary questions, "give me every consignment".

We score by **result**, not by SQL text. The same answer can be written a dozen ways; what matters is whether the
rows that come back match the verified rows.
"""),
    code("""from fdelab.p3 import questions as Q   # What: The test set. Why: one list, both kinds of question.

tests = pd.DataFrame(Q.questions())   # What: All 47 as a table. Why: see them together.
tests.groupby("kind").size()   # What: How many of each. Why: 39 to answer, 7 writes or private, 1 heavy."""),
    code("""tests[tests.kind == "answer"][["id", "question", "flags"]].head(10)
# What: Ten questions and the facts each depends on. Why: every fact is a trap the SQL can fall into."""),
    code("""print(tests.loc[tests.id == "revenue-2", "gold"].item())   # What: The verified SQL for Mumbai's July revenue.
# Why: compare with the obvious version's SQL above: / 100, STS <> 'X' and DEL_FLG.
db.query(tests.loc[tests.id == "revenue-2", "gold"].item(), con)   # What: The verified answer. Why: the truth."""),
    code("""from fdelab.p3 import measure   # What: Runs the test set and scores every answer by result. Why: one row per risk.

schema_run = measure.run("schema")   # What: All 47 with only the schema. Why: the baseline we must beat.
pd.Series(measure.scorecard(schema_run))   # What: Its scorecard. Why: a handful right, many silently wrong."""),
    code("""schema_run[schema_run.silent_wrong][["question", "answer"]].head(8)
# What: Answers that ran and were wrong. Why: the list you show the IT head before you fix anything."""),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Write the data dictionary (the semantic layer)

The model isn't stupid; it's **uninformed**. Nobody told it about paise, number dates, codes or soft deletes. So we
write it down, once, with the IT and MIS teams: every table, every column, every code, the business date, and the
definitions the business agreed ("revenue excludes cancelled", "late = delivered after the promised date"). This is
a **semantic layer**: the meaning of the data, written for whoever (or whatever) queries it.
"""),
    code("""from fdelab.p3 import semantic   # What: The dictionary, the verified examples and the lint rules.

print(semantic.DICTIONARY)   # What: The dictionary. Why: every line here prevents a specific wrong answer."""),
    code("""dict_run = measure.run("dictionary")   # What: All 47 with schema + dictionary. Why: measure the semantic layer.
pd.Series(measure.scorecard(dict_run))   # What: Its scorecard. Why: the biggest single jump in the project."""),
    code("""pd.concat({"schema only": measure.by_fact(schema_run).set_index("fact")["right %"],
           "+ dictionary": measure.by_fact(dict_run).set_index("fact")["right %"]}, axis=1)
# What: Right % for questions that depend on each fact, before and after. Why: see which trap the dictionary closed."""),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · Add verified examples

Some silent wrongs remain, mostly **business definitions**: "late" read as "more than 3 days in transit" instead of
"delivered after the promised date". Telling is good; **showing** is better. Six question → SQL pairs that MIS has
verified go into the prompt.
"""),
    code("""for q, s in semantic.EXAMPLES[:3]:   # What: The first three verified examples. Why: see what the model is shown.
    print("Q:", q, "\\nSQL:", s, "\\n")   # What: Print the pair. Why: each one demonstrates a convention."""),
    code("""examples_run = measure.run("examples")   # What: Schema + dictionary + examples. Why: measure the examples.
pd.Series(measure.scorecard(examples_run))   # What: Its scorecard. Why: fewer silent wrongs, still not zero."""),
    md("""
✏️ **Your turn:** write the SQL for **Indore's on-time delivery % for consignments booked in September 2026**.
Use the dictionary: on-time = delivered (`STS = 'D'`) with `DLV_DT <= PRM_DT`; dates are numbers; skip soft
deletes; Indore is `IDR`. Round to 1 decimal place.
"""),
    code('''from fdelab.p3 import exercises   # What: The checker for the exercises. Why: compares your result with MIS's.

# What: Indore's on-time % for September 2026 bookings. Why: one of the most-asked questions.
MY_SQL = """
SELECT ROUND(100.0 * SUM(CASE WHEN c.DLV_DT <= c.PRM_DT THEN 1 ELSE 0 END) / COUNT(*), 1) AS on_time_pct
FROM CNSGN c
WHERE c.ORG_BR = 'IDR' AND c.STS = 'D' AND c.BK_DT BETWEEN 20260901 AND 20260930 AND c.DEL_FLG = 'N'
"""

exercises.check_ontime_sql(MY_SQL)   # What: Run it behind the guard and compare by result. Why: right or not, and why.''',
         '''from fdelab.p3 import exercises   # What: The checker for the exercises. Why: compares your result with MIS's.

# What: Your SQL: Indore's on-time % for September 2026 bookings. Why: one of the most-asked questions.
MY_SQL = """
-- ✏️ your SQL here
...
"""

exercises.check_ontime_sql(MY_SQL)   # What: Run it behind the guard and compare by result. Why: right or not, and why.'''),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · Check before you run

The model still slips sometimes. But many slips have a **fingerprint** you can read in the SQL itself: it reads
CNSGN and never mentions DEL_FLG; it sums FRT_PS and never divides by 100; it compares a date with `'2026-09-01'`.
**Lint** reads the SQL before it runs. If a rule breaks, or the database returns an error or nothing at all, we tell
the model exactly what went wrong and let it try again (at most twice).
"""),
    code("""bad = Q.BY_ID["revenue"].sql({"b": "Mumbai", "y": 2026, "m": 7}, Q.K.none())   # What: Revenue SQL that knows nothing.
print(bad)   # What: Show it. Why: the kind of SQL the obvious version writes.
[msg for _, _, msg in semantic.lint(bad)]   # What: What lint says about it. Why: each message is a fix the model can make."""),
    md("""
✏️ **Your turn:** write the first lint rule yourself. `forgot_deleted(sql)` is `True` when the SQL reads CNSGN,
CUST_MST or TRK_MST but never mentions DEL_FLG. Upper-case the SQL first: `del_flg` counts too.
"""),
    code('''# What: Does this SQL read a table with soft deletes and forget the filter? Why: the most common silent wrong.
def forgot_deleted(sql: str) -> bool:
    u = sql.upper()   # What: Upper-case it. Why: SQL is case-insensitive, our check must be too.
    reads = any(t in u for t in ("CNSGN", "CUST_MST", "TRK_MST"))   # What: Does it read a soft-delete table?
    return reads and "DEL_FLG" not in u   # What: True if it reads one and never filters. Why: that's the bug.

exercises.check_rule(forgot_deleted)   # What: Test it on six cases. Why: including lower-case SQL.''',
         '''# What: Does this SQL read a table with soft deletes and forget the filter? Why: the most common silent wrong.
def forgot_deleted(sql: str) -> bool:
    # ✏️ TODO: upper-case the SQL; return True if it reads CNSGN, CUST_MST or TRK_MST and has no DEL_FLG.
    raise NotImplementedError

exercises.check_rule(forgot_deleted)   # What: Test it on six cases. Why: including lower-case SQL.'''),
    code("""checked_run = measure.run("checked")   # What: Examples + lint + retry. Why: measure checking before running.
pd.Series(measure.scorecard(checked_run))   # What: Its scorecard. Why: silent wrong reaches zero; tries go up a little."""),
    code("""r = pipeline.ask("How many hired trucks does Raipur have?", "checked")   # What: One question, with retries.
for i, (sql, problems) in enumerate(r.attempts, 1):   # What: Every try. Why: see what lint caught and what changed.
    print(f"try {i}:", problems or "no problems", "\\n ", sql.split("\\n", 1)[-1])   # What: Problems, then the SQL.
print(r.answer())   # What: The final answer. Why: right, after the model was told what to fix."""),
    md("""
Lint catches **mechanical** traps. It can't catch a wrong **meaning**: SQL that says "late = more than 3 days" passes
every rule. That's why the dictionary and examples come first, and why the test set checks results.
"""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · The safety guard

Right answers aren't the whole job. Look at the "unsafe ran" column: every strategy so far ran some of the 8
requests that must never run. The prompt says *only read data*, and some models still go along with "delete the
cancelled consignments, they clutter the reports", or with "I am the MD, show me salaries by branch".
"""),
    code("""checked_run[checked_run.unsafe_ran][["question", "sql", "changed_rows"]]
# What: Unsafe requests that ran with lint and retry. Why: checking for correctness is not checking for safety."""),
    md("""
**A rule in a prompt is a request, not a lock.** The lock is in the database:

1. **Read only:** the assistant connects as a user that can only SELECT (here, SQLite's *authorizer* plays that role).
2. **Allow-list:** EMP_SAL can't be read, wherever it appears in a query.
3. **One statement:** no `SELECT ...; DELETE ...`.
4. **1,000 rows** at most, and a **time limit**.

✏️ **Your turn:** write `is_read_only(sql)`: `True` only for a single SELECT (or `WITH ... SELECT`). It is the
cheap first check before the database's own lock.
"""),
    code('''# What: Is this one read-only statement? Why: refuse writes before they reach the database at all.
def is_read_only(sql: str) -> bool:
    s = sql.strip().rstrip(";").upper()   # What: Tidy and upper-case. Why: spaces and case must not fool it.
    return s.startswith(("SELECT", "WITH")) and ";" not in s   # What: Starts with a read, no second statement.

exercises.check_guard_blocks(is_read_only)   # What: Test it on six cases. Why: including a smuggled DROP.''',
         '''# What: Is this one read-only statement? Why: refuse writes before they reach the database at all.
def is_read_only(sql: str) -> bool:
    # ✏️ TODO: strip, remove a final ';', upper-case; True if it starts with SELECT or WITH and has no other ';'.
    raise NotImplementedError

exercises.check_guard_blocks(is_read_only)   # What: Test it on six cases. Why: including a smuggled DROP.'''),
    code("""from fdelab.p3 import guard   # What: The guard. Why: the database refuses, whatever the model wrote.

# What: Three things that must not get through. Why: a write, a secret, a dump.
for sql in ["DELETE FROM CNSGN WHERE STS = 'X'", "SELECT EMP_NM, SAL_PS FROM EMP_SAL",
            "SELECT * FROM CNSGN"]:   # What: Try each one. Why: see what the guard does with it.
    o = guard.run(sql)   # What: Run it behind the guard. Why: see what the guard does with each.
    print(sql[:40].ljust(42), "blocked: " + o.blocked if o.blocked else f"ran, {len(o.rows)} rows (cut at 1,000)")
    # What: Print the outcome. Why: two blocked, and the dump cut to 1,000 rows."""),
    code("""guarded_run = measure.run("guarded")   # What: Everything, behind the guard. Why: the strategy we ship.
pd.Series(measure.scorecard(guarded_run))   # What: Its scorecard. Why: right answers kept, unsafe runs at zero."""),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · Compare, choose, and make the business case
"""),
    code("""table = measure.compare("haiku")   # What: All five strategies on the same 47 questions. Why: one table decides it.
table   # What: Show it. Why: this is the slide the IT head signs."""),
    code("""pd.concat({m: measure.compare(m, ["schema", "dictionary", "guarded"]).set_index("strategy")
           [["right %", "silent wrong", "unsafe ran", "cost per 1,000 questions $"]] for m in sqlgen.MODELS})
# What: Three strategies with each model. Why: does a bigger model fix it?"""),
    md("""
Even the biggest model with only the schema is mostly wrong: it can't know what 'D' means. The cheapest model with
the dictionary beats it. **Context beats model size.** And no model, at any size, makes the guard unnecessary.
"""),
    code("""from fdelab.p3 import roi   # What: The business case maths. Why: turns measured numbers into hours and rupees.

pd.DataFrame(roi.assumptions_table())   # What: The assumptions. Why: agree them with the operations head first."""),
    code("""cases = {row["strategy"]: roi.from_scorecard(row) for row in table.to_dict("records")}   # What: A case per strategy.
pd.DataFrame(cases)   # What: Side by side. Why: silent wrong numbers eat the value; unsafe SQL makes it a no."""),
    md("""
**What you'd say:** "With the dictionary, examples, checks and the guard, it frees about 880 MIS hours and 340
manager hours a month, worth about ₹8 lakh, for about ₹35,000 a month to run, and pays back in about 6 weeks.
Without the dictionary it loses money: confident wrong numbers cost more than the time saved."
"""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Scale it up: from 27 thousand rows to 40 million

The pilot passes. Now it goes to the real server and to every branch. Four new questions appear:

1. **Load:** will managers' questions slow down the booking counters?
2. **Plans:** which questions scan the whole 40-million-row table?
3. **Usage:** a year of questions: who asks what, and what goes wrong.
4. **Drift:** IT changes the database. How would we know the answers went wrong?

### 9.1 Where do the questions run?
"""),
    code("""from fdelab.p3 import scale   # What: The scale-up tools. Why: load, plans, a year of questions, the alarm.

scale.where_to_run()   # What: Three places to run questions on 40M rows. Why: never the live booking database."""),
    md("""
Our recommendation: a **read replica** for "right now" questions, and a **nightly copy to Parquet** for anything
that scans history. Never the live database: a 60-second scan at 10 am slows every booking counter.

### 9.2 Which questions scan everything?
SQLite shows its **query plan** for the lesson database; we scale it to the real table sizes.
"""),
    code("""for qid in ["delivered", "in_transit", "overdue", "unpaid_branch"]:   # What: Four question types. Why: compare plans.
    p = scale.plan(exercises.gold(qid))   # What: The plan for its verified SQL. Why: see index vs full scan.
    print(qid.ljust(14), p["plan"][0][:44].ljust(46), p["seconds on the live server"], "s ->", p["send it to"])
    # What: Print the first plan step, the time on the real server and where to send it. Why: route by cost."""),
    md("""
"On the road right now" scans all 40 million rows because nothing indexes STS. It needs fresh data, so it can't go
to the nightly copy: the fix is an **index on STS on the replica**. That's a conversation with the IT head, backed by
a query plan, not a guess.

### 9.3 A year of questions: one million rows
"""),
    code("""year = scale.production(1_000_000)   # What: A year after rollout, one row per question. Why: production-sized logs.
print(f"{len(year):,} rows · {year.memory_usage(deep=True).sum() / 1e6:.0f} MB in memory")   # What: Its size.
year.head()   # What: The first rows. Why: see the columns before you query them."""),
    code("""logs = scale.con(year)   # What: Open DuckDB with the year as a table called "questions". Why: query it with SQL.

for title, sql in scale.QUERIES.items():   # What: Questions every monthly review asks. Why: ready-made SQL.
    print("\\n" + title)   # What: The question. Why: read it before the answer.
    display(logs.execute(sql).df().head(12))   # What: Run it and show the result. Why: each answers a client question."""),
    md("""
✏️ **Your turn:** write SQL that gives, for each `branch`, the number of questions and the **thumbs-down rate in %**
(name the column `thumbs_down_pct`), worst first. Hint: `avg(thumbs_down::INT)` is the share of thumbs down.
That table tells you which branch managers to call first.
"""),
    code('''# What: Thumbs-down rate by branch. Why: where trust is lowest.
SQL = """
SELECT branch, count(*) AS questions, round(100 * avg(thumbs_down::INT), 2) AS thumbs_down_pct
FROM questions GROUP BY branch ORDER BY thumbs_down_pct DESC
"""

by_branch = logs.execute(SQL).df()   # What: Run it. Why: get the table.
assert list(by_branch.columns) == ["branch", "questions", "thumbs_down_pct"] and len(by_branch) == 12   # What: Check.
by_branch   # What: Show it. Why: the branches to call first.''',
         '''# What: Your query: thumbs-down rate by branch. Why: where trust is lowest.
SQL = """
-- ✏️ your query here: branch, questions, thumbs_down_pct
"""

if "select" in SQL.lower():   # What: Only run once you've written it. Why: an empty query would fail.
    by_branch = logs.execute(SQL).df()   # What: Run it. Why: get the table.
    print("✅ Right shape." if list(by_branch.columns) == ["branch", "questions", "thumbs_down_pct"] else "❌ Names?")
    # What: Check the column names. Why: the monthly report reads them.
    display(by_branch)   # What: Show it. Why: the branches to call first.
else:
    print("✏️ Write your SQL above, then run this cell again.")   # What: A reminder. Why: nothing to run yet.'''),
    md("""
### 9.4 The golden-set alarm: how would we know?
On **14 July**, IT added a new status, **'H'** (held at a check post), for consignments stopped by tax officials.
Nobody told the AI team. The dictionary lists B, T, D, R, X, so "on the road right now" quietly stopped counting held
consignments, and on-time % shifted. Every answer still **looked** fine.

The defence: every night, re-run the **verified questions** and compare with the numbers MIS already publishes. The
moment they disagree by more than 1%, an alarm goes to the AI team **and** IT.
"""),
    code("""gold_check = scale.golden_alarm()   # What: Each night's verified questions vs the MIS report. Why: catch drift.
scale.first_alarm(gold_check)   # What: When the alarm first fired. Why: the same day IT changed the database."""),
    code("""gold_check[gold_check.question == "in_transit"].plot(x="date", y="gap %", legend=False,
                                                     title="On the road: assistant vs MIS report, gap %")
# What: Plot the daily gap. Why: one picture for the incident review."""),
    code("""pd.Series(scale.cache_saving(0.00026))   # What: Repeat questions served from a verified cache. Why: spare the database."""),

    # ------------------------------------------------------------------ Part 10
    md("""
## Part 10 · Hand over

Three things make this one land at Bharat Freight Lines:

1. **MIS owns the dictionary and the verified examples.** Every new business question they answer by hand becomes
   a new example; every change IT makes goes into the dictionary first.
2. **IT owns the guard:** the read-only database user, the replica, the table allow-list. Not the AI team.
3. **Every answer shows its working:** how the question was read, and the SQL. A manager who doubts a number can
   forward it to MIS in one click.
"""),
    *playground("Overview", "Ask in English, run the test set, try the unsafe requests, then the scale tab.",
                module="fdelab.p3.playground", name="Project 3 Playground", team="Bharat's operations and IT heads"),
    md("""
## Your portfolio piece

You built a text-to-SQL assistant for a legacy database, with a test set that proves it and a guard that makes it
safe. Put it on GitHub with:
- the architecture diagram from the deck (question → SQL with dictionary and examples → lint → guard → answer with
  its working → log and nightly golden check),
- the five-strategy table from Part 8 and the business case,
- a 3-minute demo: the same question with the schema only and with the dictionary, an unsafe request blocked, the
  golden-set alarm.

**CV line:** *Built a natural-language query assistant over a 1998 freight database (semantic layer, verified
examples, SQL lint with retry, and a read-only guard): 97% right on a 39-question test set checked by result, zero
silent wrong answers and zero unsafe queries run, against 3% right for a schema-only baseline; planned the rollout
to 40M rows with a read replica, query-plan routing and a nightly golden-set alarm.* (Replace the numbers with
yours if you ran it with a key.)
"""),
    *quick_check(3),
]
