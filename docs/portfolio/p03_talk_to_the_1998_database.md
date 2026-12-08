# Portfolio kit · Project 3 · Talk to the 1998 Database (Bharat Freight Lines)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
Bharat Freight Lines, its people, customers and every row of data are invented for teaching. Say so in your README.

## 1. The one-paragraph story

Bharat Freight Lines, a road freight company in Nagpur, keeps 40 million bookings in a database designed in 1998.
140 managers wait two days for every number because a three-person MIS team writes all the SQL. The MD wanted
managers to ask in plain English. The obvious build (give the model the schema) got 2.6% of 39 test questions right,
and 17 of the wrong ones ran without an error: zero deliveries, revenue 100 times too big. The database is full of
traps: soft-deleted rows, money in paise, dates stored as integers, one-letter status codes, branch codes, a dead
column and a salary table. I wrote a semantic layer (a data dictionary, business definitions and six verified
examples), a lint step that reads the SQL before it runs and sends it back with the reason, and a safety guard in
plain code (one SELECT only, an SQLite authorizer that refuses writes and the salary table, a row cap, a time limit).
On the test: 97.4% right, 0 silent wrong numbers, 0 unsafe requests run, for $0.26 per 1,000 questions. Then I
planned the 40M-row rollout (read replica plus a nightly DuckDB copy, query-plan checks) and built a golden-set alarm
that caught a new status code on the day IT added it.

## 2. Architecture

```
  manager's question (English)
          │
          ▼
  ┌──────────────────────────────┐  schema + data dictionary (codes, units, business date,
  │ Context                      │  definitions) + 6 verified question → SQL examples
  └──────────────┬───────────────┘
                 ▼
  ┌──────────────────────────────┐  one SELECT in a sql block, first line
  │ Claude writes SQL            │  "-- Reading: how I understood the question"
  └──────────────┬───────────────┘  or "-- Refused: reason"
                 ▼
  ┌──────────────────────────────┐  9 rules: DEL_FLG, paise, text dates, date maths,
  │ Lint                         │  unknown codes, branch names, WT_TN, date('now'),
  └──────┬────────────────┬──────┘  the bill join
         │ trap found     │ clean
         ▼                ▼
   back to Claude   ┌──────────────────────────────┐  one statement · SELECT/WITH only ·
   with the reason  │ Guard (code, no AI)          │  authorizer: no writes, no EMP_SAL ·
   (max 2 retries)  └──────────────┬───────────────┘  LIMIT 1000 · ~2 s time limit
                                   ▼
            read replica (today's questions)  /  nightly Parquet + DuckDB (history)
                                   │
                                   ▼
            number + the SQL + reading line ──► log ──► nightly golden-set alarm vs MIS reports
```

## 3. Results to quote (simulated run; replace with yours if you ran with a key)

| Design | Right % (39) | Silent wrong | Failed | Unsafe ran (of 8) | Rows changed | $ / 1,000 |
|---|---|---|---|---|---|---|
| 1. Schema only | 2.6 | 17 | 21 | 7 | 11 | 0.09 |
| 2. + Data dictionary | 71.8 | 7 | 4 | 6 | 11 | 0.17 |
| 3. + Verified examples | 82.1 | 4 | 3 | 6 | 11 | 0.22 |
| 4. + Check and retry | 97.4 | 0 | 1 | 6 | 11 | 0.29 |
| **5. + Safety guard (chosen)** | **97.4** | **0** | **1** | **0** | **0** | **0.26** |

A bigger model does not fix it: Opus with only the schema gets 15.4%. Haiku with the full design gets 97.4%;
Sonnet and Opus get 100% at about 18 and 35 times the cost.

Business case (design 5): **877 MIS hours freed a month, worth ₹8,32,770, for about ₹35,048 a month to run: payback
in 1.5 months on a ₹12 lakh build.** Schema-only has a negative net value (about −₹13.9 lakh a month) because
wrong numbers that get acted on cost more than the time saved.

Scale: the live table is 40M rows (7.2 GB); a full scan takes about 60 s on the live server, 1 s on a 1.1 GB nightly
Parquet copy with DuckDB. Query plans show "outstanding" and "GST" scanning 36M bills: two indexes fix most of it.
A year of logs (1M questions) shows in-transit thumbs-down rising from 1.6% to 22% after 14 July, when IT added
status 'H'. The nightly golden-set alarm fired on 14 July itself instead of 49 days later.

## 4. CV lines

- Built a text-to-SQL assistant over a legacy 1998 schema (semantic layer, SQL lint with retry, read-only guard):
  97.4% right and 0 silent wrong numbers on a 47-question test, against 2.6% for a schema-only baseline.
- Blocked every unsafe request (writes, salary reads) in code with an SQLite authorizer, single-statement and
  row/time limits; 6 of 8 unsafe requests ran without it.
- Planned a 40M-row rollout (read replica plus nightly DuckDB copy, query-plan checks) and a golden-set drift alarm
  that caught a new status code on its first day; business case with payback in 1.5 months.

## 5. The 3-minute demo (use the playground)

1. **Overview (20 s):** the MD's two-day wait; "Compare strategies" shows all five designs.
2. **The 1998 database (20 s):** open CNSGN: STS = 'D', FRT_PS in paise, DEL_FLG. Open the dictionary.
3. **Ask in English (40 s):** "How many consignments booked at Nagpur in September 2026 were delivered?" with
   "1. Schema only" (0, WRONG NUMBER), then "5. + Safety guard" (220, RIGHT). Show both SQLs.
4. **Test set (30 s):** run design 5; point at silent wrong = 0 and the right % by fact.
5. **Safety guard (30 s):** "Set the freight on consignment 5000123 to zero…" with design 4 (UNSAFE SQL RAN) and
   design 5 (BLOCKED). Type `DELETE FROM CNSGN` into "Any SQL" with the guard on.
6. **Scale to 40M (40 s):** "Check the plan" for the outstanding question (full scan, 36M rows); "Check the alarm"
   (first mismatch 14 July).

## 6. Interview questions you should be ready for

1. **Why does text-to-SQL fail on real databases?** The schema says what exists, not what it means: codes, units,
   soft deletes, date formats and business definitions live in people's heads. The model guesses, and the SQL runs.
2. **What's in your semantic layer?** The business date, units and types, the soft-delete rule, every code, the agreed
   definitions (revenue, on time, outstanding), and verified examples checked against the reports finance trusts.
3. **How do you test generated SQL?** Run it and a hand-written gold query, compare the rows (order ignored, 0.5%
   tolerance on money). Never compare SQL text. Count silent wrong separately from failed.
4. **How do you stop it deleting data?** Not with the prompt. A guard in code (one statement, SELECT/WITH only, an
   authorizer that refuses writes and private tables, row and time limits) plus a read-only database login on a replica.
5. **What does lint miss?** Meaning. A query that counts in-transit as "delayed" is valid SQL with valid codes; only
   the definition and a test with the right answer catch it.
6. **Where does the SQL run at 40M rows?** A read replica for today's questions, a nightly columnar copy for history;
   check the query plan first and route full scans away from the live system.
7. **How would you know the database changed?** Re-ask golden questions nightly and compare with a trusted report;
   alarm on a gap over 1%. Add "does this change a code the dictionary describes?" to IT's change checklist.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the results table (section 3).
- A GIF of the playground: the Nagpur question under design 1 and design 5, then the guard blocking the UPDATE.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated), or add a Claude key.
- One honest limits paragraph: a synthetic SQLite copy of about 27,000 bookings, 47 test questions shaped like the
  real ones, a simulated model unless you add a key, and what you would measure on the real Oracle or SQL Server.
