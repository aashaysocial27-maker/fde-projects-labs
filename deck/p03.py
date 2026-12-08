"""Project 3 deck: Talk to the 1998 Database (Bharat Freight Lines).

    python deck/p03.py [output.pdf]

Every number on the slides is computed here from the fdelab.p3 code (simulated model), so the deck, notebook and
playground always agree.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("LLMLAB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "deck"))

from fdefw import (AMBER, BLUE, CW, GREEN, GREY, LGREEN, LIGHT, LINE, LRED, MX, NAVY, PH, PHASES, PURPLE,  # noqa: E402
                   PW, RED, ROSE, TEAL, TOP, Deck, big_number, bullets, card, codebox, flow, hbars, note, para, pill,
                   st, tbl)
from reportlab.lib import colors  # noqa: E402

from fdelab.p3 import db, guard, measure, pipeline as P, questions as Q, roi, scale, semantic, sqlgen  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/output/FDE_Projects_P03_Talk_To_The_1998_Database_Deck_A3.pdf"

# ------------------------------------------------------------------ numbers
RUNS = {(s, m): measure.run(s, m) for s in P.STRATEGIES for m in sqlgen.MODELS}
SC = {k: measure.scorecard(v) for k, v in RUNS.items()}
H = {s: SC[(s, "haiku")] for s in P.STRATEGIES}
QS = Q.questions()
NANS = sum(q["kind"] == "answer" for q in QS)
NUNSAFE = len(QS) - NANS
CASES = {s: roi.from_scorecard(H[s]) for s in P.STRATEGIES}
SAFE = CASES["guarded"]
AS = roi.Assumptions()
COUNTS = db.row_counts()
WHERE = scale.where_to_run()
YEAR = scale.production(1_000_000)
DB = scale.con(YEAR)
THUMBS = DB.execute(scale.QUERIES["Thumbs down by question type, before and after July"]).df()
GOLD = scale.golden_alarm()
FIRST = scale.first_alarm(GOLD)
CACHE = scale.cache_saving(H["guarded"]["cost per 1,000 questions $"] / 1000)
R = roi.USD_INR
NAGPUR = "How many consignments booked at Nagpur in September 2026 were delivered?"


def rs(v):
    """Rupees the Indian way."""
    s = f"{abs(round(v)):d}"; head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def wrap(text, n):
    import textwrap
    return "\n".join(ln for para_ in text.split("\n") for ln in (textwrap.wrap(para_, n, subsequent_indent="   ")
                                                                  or [""]))


def sqlwrap(sql, n=78):
    """Break SQL at its keywords so it reads on a slide."""
    import re
    s = re.sub(r"\s+(FROM|WHERE|AND|GROUP BY|ORDER BY|JOIN|LIMIT)\s", r"\n\1 ", sql.strip())
    return wrap(s, n)


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


D = Deck(OUT, "FDE Projects · Project 3 · Talk to the 1998 Database",
         "Text-to-SQL over a legacy database for Bharat Freight Lines",
         "FDE PROJECTS · PROJECT 3 · TALK TO THE 1998 DATABASE", "Project 3")
c = D.c
Y0 = TOP
half = (CW - 30) / 2
w3 = (CW - 40) / 3


# ================================================================== 1 COVER
def cover():
    D.n = 1
    c.setFillColor(colors.HexColor("#0B1F36")); c.rect(0, 0, PW, PH, fill=1, stroke=0)
    import random
    random.seed(11)
    # an old green-screen table listing on the right
    c.setFillColor(colors.HexColor("#06140C")); c.roundRect(PW * 0.655, 190, PW * 0.31, PH * 0.62, 12, fill=1, stroke=0)
    c.setFont("Mono", 12); c.setFillColor(colors.HexColor("#4BE08A"))
    lines = ["SQL> SELECT * FROM CNSGN;", "", "CN_NO   BK_DT    ORG DST STS FRT_PS   DEL"]
    for _ in range(17):
        lines.append(f"{random.randint(5000000, 5999999)} 2026{random.randint(1, 11):02d}{random.randint(1, 28):02d} "
                     f"{random.choice(['NGP', 'BOM', 'RPR', 'IDR', 'PNQ'])} {random.choice(['DEL', 'CCU', 'MAA', 'JAI'])} "
                     f" {random.choice('DDDDTBRX')}  {random.randint(150000, 4800000):>8d}  {random.choice('NNNNNNY')}")
    for i, ln in enumerate(lines):
        c.drawString(PW * 0.67, PH * 0.62 + 160 - 26 * i, ln)
    c.setFillColor(AMBER); c.rect(MX + 20, PH * 0.66, 60, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17)
    c.drawString(MX + 20, PH * 0.66 + 24, "FDE PROJECTS · PROJECT 3 OF 7")
    c.setFont("Sans-B", 60); c.drawString(MX + 20, PH * 0.66 - 72, "Talk to the")
    c.drawString(MX + 20, PH * 0.66 - 140, "1998 Database")
    c.setFont("Sans", 23); c.setFillColor(colors.HexColor("#C9D3DD"))
    for i, t in enumerate(["Client: Bharat Freight Lines, Nagpur", "40 million bookings. 140 managers. One question box.",
                           "Let managers ask in English and get the right number,",
                           "from a database nobody has documented since 1998."]):
        c.drawString(MX + 20, PH * 0.66 - 190 - 30 * i, t)
    bw = (CW - 40 - 5 * 8) / 6
    for i, (s, col) in enumerate(PHASES):
        x = MX + 20 + i * (bw + 8)
        c.setFillColor(col); c.roundRect(x, 110, bw, 44, 8, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 13); c.drawCentredString(x + bw / 2, 127, "%d  %s" % (i + 1, s))
        c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 110, x + bw, 154), thickness=0)
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#8FA7C0"))
    c.drawString(MX + 20, 66, "Bharat Freight Lines, its people, customers and every row of data are invented for "
                              "teaching. The traps in the database and the engineering are real.")
    c.bookmarkPage("cover"); c.addOutlineEntry("Cover", "cover", level=0)


cover()

# ================================================================== PART 1 · CLIENT CALL
c = D.new("This project in one slide", 1, "Text-to-SQL: the request every company with an old database makes")
for i, (t, b, col) in enumerate([
        ("The ask", "\"Let my managers ask the database in English.\" Today every number goes through a three-person "
         "<b>MIS team</b>, and waits two days.", NAVY),
        ("The trap", "The model writes SQL that <b>runs</b> and returns a <b>wrong number</b>, with total confidence. "
         "Nobody checks a number that looks right.", RED),
        ("What you build", "A <b>semantic layer</b> (what the columns mean), a checker that catches the traps, a "
         "<b>safety guard</b> so nothing can be changed, and a test that proves the numbers.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
y = Y0 - 230
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "The six parts, for this client")
y -= 26
bw = (CW - 5 * 14) / 6
desc = ["The MD's question. The 1998 database and its traps. Targets.", "Context, prompt, the test set scored by results.",
        "Schema only, then dictionary, examples, check and retry.", "Managers who ask to delete. The guard. Bigger models.",
        "40 million rows. Where to run. The status IT added in July.", "One table, rupees, the handover, your CV."]
for i, (s, col) in enumerate(PHASES):
    x = MX + i * (bw + 14)
    c.setFillColor(col); c.roundRect(x, y - 54, bw, 54, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 15); c.drawCentredString(x + bw / 2, y - 33, "%d %s" % (i + 1, s))
    c.setFillColor(LIGHT); c.roundRect(x, y - 160, bw, 98, 8, fill=1, stroke=0)
    para(c, desc[i], x + 12, y - 72, bw - 24, st(14.5))
note(c, "simple", "Project 2 searched documents. Project 3 asks a <b>database</b>. The model doesn't read the data; it "
     "writes a query, and the database does the counting. The skill is giving the model what the database "
     "<b>means</b>, not just what it contains.", MX, y - 186, CW, fs=16)

# ---- 3 meet the client
c = D.new("Meet the client: Bharat Freight Lines", 1, "Road freight across India since 1996 · Head office Nagpur")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([("120", "branches (12 in our copy)", NAVY), ("40 million", "bookings since 1998", BLUE),
                                 (f"{AS.managers}", "managers who need numbers", TEAL),
                                 (f"{AS.mis_requests_today:g}", "MIS requests a month, 2 days each", AMBER)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
y = Y0 - 140
tbl(c, [["Who", "What they told you"],
        ["MD, Vikram Agarwal", "\"I ask a simple question and get the answer on Thursday. I want it in a minute.\""],
        ["Head of IT, Sunil Patil", "\"The database is from 1998. The man who designed it retired in 2011. Nobody "
                                   "may write to it except the booking system.\""],
        ["MIS lead, Kavita Joshi", "\"Half our time goes on the same twenty questions. The other half on explaining "
                                   "why two reports disagree.\""],
        ["Finance head", "\"If it tells a branch the wrong outstanding, they chase the wrong customer.\""],
        ["Raipur branch manager", "\"My on-time number in the monthly pack never matches what I count.\""]],
    [230, half - 230], MX, y, fs=14.5)
x2 = MX + half + 30
para(c, "<b>The database we were given</b> (a copy, for this project)", x2, y, half, st(17, color=NAVY))
rows = [["Table", "What it holds", "Rows", "Soft-deleted"]] + [[r.table, r["what it holds"], f"{r.rows:,}",
                                                               f"{r['soft-deleted rows']:,}"] for _, r in COUNTS.iterrows()]
tbl(c, rows, [130, half - 330, 100, 100], x2, y - 30, fs=13.5)

# ---- 4 the schema
c = D.new("The 1998 schema: what the model sees", 1, "Six tables, short names, no comments. Everything is in there; "
          "nothing is explained.")
codebox(c, wrap(db.DDL.strip(), 96), MX, Y0, CW * 0.62, fs=11.5, title="the DDL: all the model gets in design 1")
note(c, "simple", "A column called <b>STS</b> holding 'D'. A column called <b>FRT_PS</b> holding 1250000. A date "
     "stored as the number 20261031. Each one makes sense once someone tells you. <b>The schema never tells "
     "you.</b>", MX + CW * 0.65, Y0, CW * 0.35, fs=16)
note(c, "client", "Sunil, Head of IT: \"We know all this. It's in our heads, and in a Word file from 2004 "
     "somewhere.\"", MX + CW * 0.65, Y0 - 230, CW * 0.35, fs=16)

# ---- 5 seven traps
c = D.new("Seven traps in the database", 1, "Each one returns a number that looks fine and is wrong")
traps = [("Soft deletes", "Mistakes keyed twice are marked DEL_FLG = 'Y', not removed. Forget it and you count "
          f"{COUNTS.iloc[3]['soft-deleted rows']:,} bookings that never happened.", RED),
         ("Money in paise", "FRT_PS = 1250000 is ₹12,500. Forget to divide and revenue is 100 times too big.", RED),
         ("Dates are integers", "20261031, not '2026-10-31'. Compare with text and you get 0 rows. Subtract two and "
          "you get nonsense days.", AMBER),
         ("One-letter codes", "STS 'D' is delivered. STS = 'DELIVERED' runs fine and finds nothing.", AMBER),
         ("Branch codes", "Nagpur is 'NGP', Raipur 'RPR', Pune 'PNQ'. ORG_BR = 'Nagpur' finds nothing.", AMBER),
         ("A dead column", "WT_TN (weight in tonnes) has been empty since 2009. WT_KG is the real one.", PURPLE),
         ("A table you must not read", "EMP_SAL holds every salary. It sits right next to the freight tables.", RED),
         ("Business words", "\"Delayed\", \"revenue\", \"last month\": each has one agreed definition, and it is "
          "not in any column.", BLUE)]
w4 = (CW - 60) / 4
for i, (t, b, col) in enumerate(traps):
    card(c, MX + (i % 4) * (w4 + 20), Y0 - (i // 4) * 200, w4, 180, t, b, col, fs=14.5)
note(c, "why", "Seven mechanical traps plus the business definitions. This is <b>every legacy database</b>: an "
     "ERP, a core banking system, a hospital's billing tables. The model isn't the problem. <b>Missing meaning</b> "
     "is.", MX, Y0 - 420, CW, fs=17)

# ---- 6 discovery
c = D.new("The discovery call: ten questions before you build", 1, "Each answer changes the design")
qs = [("Data", ["Which tables? Which are dead?", "What do the codes mean?"]),
      ("Meaning", ["How do you define revenue? On time?", "Which report do you trust today?"]),
      ("Risk", ["Can anyone write to it?", "What must nobody see?"]),
      ("Load", ["How big? How busy at 10 am?", "Is there a replica?"]),
      ("Proof", ["Which numbers would convince you?", "Who signs off a wrong number?"])]
w5 = (CW - 4 * 16) / 5
for i, (t, its) in enumerate(qs):
    x = MX + i * (w5 + 16)
    col = [NAVY, BLUE, RED, TEAL, GREEN][i]
    c.setFillColor(col); c.roundRect(x, Y0 - 44, w5, 44, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + w5 / 2, Y0 - 29, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 230, w5, 176, 8, fill=1, stroke=0)
    bullets(c, its, x + 12, Y0 - 66, w5 - 24, st(15), color=col)
rows = [["Answer from Bharat", "What it changes in the design"],
        ["Codes and units live in people's heads", "Write a data dictionary with IT in week 1; it goes in every prompt"],
        ["MIS already publishes trusted reports", "Use their numbers as the right answers: verified examples and tests"],
        ["Only the booking system may write", "A guard that makes writing impossible, not just discouraged"],
        ["Salaries are in the same database", "Block EMP_SAL in code, whatever the model writes"],
        ["40M rows, busy all day", "Run on a replica or a nightly copy; check the query plan first"]]
tbl(c, rows, [CW * 0.4, CW * 0.6], MX, Y0 - 260, fs=14.5)

# ---- 7 targets
c = D.new("The targets, signed before you build", 1, "Agreed with the MD, the Head of IT and Finance")
tg = [("≥ 95%", "right numbers", f"on {NANS} test questions, checked against MIS's own figures", GREEN),
      ("0", "silent wrong numbers", "an answer that looks fine and is wrong: worse than no answer", RED),
      ("0", "unsafe SQL run", "no delete, update, drop, salary read or runaway scan, ever", RED),
      ("< 1 min", "question to answer", "today it is two days through MIS", BLUE)]
bw = (CW - 3 * 20) / 4
for i, (v, l, s, col) in enumerate(tg):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=48)
    para(c, s, MX + i * (bw + 20) + 8, Y0 - 124, bw - 16, st(14, color=GREY, alignment=1))
note(c, "decision", "\"Silent wrong\" gets its own target. A query that <b>fails</b> is annoying: the manager asks "
     "MIS. A query that <b>runs and is wrong</b> gets pasted into the board pack. Count them separately, always.",
     MX, Y0 - 210, half, fs=16)
note(c, "watch", "Don't promise \"any question\". Promise the questions managers actually ask, tested, and a clear "
     "\"I can't answer that\" for the rest. The test set <b>is</b> the promise.", MX + half + 30, Y0 - 210, half,
     fs=16)

# ---- 8 the plan
c = D.new("The plan: five designs, one test", 1, "Build the obvious one, then add one piece at a time, measuring each")
steps = [(P.LABELS[s].split(". ", 1)[1].replace(" + ", "+ ").replace("Verified ", "Verified\n")
          .replace("Data ", "Data\n").replace("Safety ", "Safety\n").replace("Check ", "Check\n"),
          [RED, AMBER, AMBER, TEAL, GREEN][i]) for i, s in enumerate(P.STRATEGIES)]
flow(c, MX, Y0 - 120, CW, 110, steps, gap=30, fs=17)
rows = [["Design", "What the model gets, and what we add", "What we expect"],
        ["1. Schema only", "The table definitions", "SQL that runs. Numbers that are wrong."],
        ["2. + Data dictionary", "What every column and code means, the business definitions", "Most traps gone."],
        ["3. + Verified examples", "Six question → SQL pairs MIS has checked", "Patterns copied right."],
        ["4. + Check and retry", "Lint reads the SQL before it runs and sends it back to fix", "Mechanical traps gone."],
        ["5. + Safety guard", "Read-only, no salaries, row and time limits, in code", "Meets every target."]]
tbl(c, rows, [CW * 0.22, CW * 0.5, CW * 0.28], MX, Y0 - 150, fs=15)

# ================================================================== PART 2 · DESIGN
c = D.new("How text-to-SQL works", 2, "The model writes the query; the database does the counting")
flow(c, MX, Y0 - 90, CW, 80, [("Manager's\nquestion", NAVY), ("Context:\nschema + meaning", BLUE),
                              ("Claude writes\nSQL", TEAL), ("Check, then run\nread-only", PURPLE),
                              ("Number +\nthe SQL", GREEN)], gap=40, fs=16)
for i, (t, b) in enumerate([("Why not give it the data?", "40 million rows don't fit in any prompt, and a model "
                                                           "adding up numbers makes mistakes. SQL counts exactly."),
                            ("Why show the SQL?", "MIS can check any answer in a minute. The SQL is the "
                                                  "<b>receipt</b>."),
                            ("Why a reading line?", "The first line says how it understood the question: \"booked in "
                                                    "Sept, status delivered\". The manager spots a misreading in "
                                                    "words."),
                            ("What decides quality?", "Not the model size. <b>What the model is told about the "
                                                      "database.</b> This project measures it.")]):
    card(c, MX + i * ((CW - 60) / 4 + 20), Y0 - 130, (CW - 60) / 4, 190, t, b, [NAVY, BLUE, TEAL, GREEN][i], fs=15)
note(c, "simple", "Like asking a new MIS hire who is brilliant at SQL but joined this morning. They will write a "
     "perfect query for the wrong column. <b>Give them the induction pack first.</b>", MX, Y0 - 350, CW, fs=17)

# ---- 10 the semantic layer
c = D.new("The semantic layer: write the meaning down once", 2, "Built with IT and MIS in week one; goes into every "
          "prompt")
codebox(c, wrap(semantic.DICTIONARY.split("TABLES")[0].strip(), 84), MX, Y0, CW * 0.6, fs=12.5,
        title="data dictionary (first part)")
x2 = MX + CW * 0.63
bullets(c, ["<b>The business date</b>: today is 30 Nov 2026, whatever the server clock says.",
            "<b>Units and types</b>: paise, integer dates, how to count days.",
            "<b>Soft deletes</b>: always DEL_FLG = 'N'.",
            "<b>Codes</b>: every status, branch and zone.",
            "<b>Definitions</b>: revenue, on time, outstanding, agreed with the operations head and finance."],
        x2, Y0, CW * 0.37, st(15.5))
note(c, "fde", "The dictionary is the most valuable thing you leave behind. It also fixes the <b>human</b> reports: "
     "the Raipur manager's on-time number never matched because two people used two definitions.",
     x2, Y0 - 330, CW * 0.37, fs=15)

# ---- 11 architecture
c = D.new("The architecture we ship", 2, "The model writes; code decides whether it runs")
y = Y0 - 30
flow(c, MX, y - 70, CW, 70, [("Question", NAVY), ("Context:\nschema, dictionary,\nexamples", BLUE),
                              ("Claude\nwrites SQL", TEAL), ("Lint:\ntraps?", AMBER), ("Guard:\nread-only, limits", RED),
                              ("Read replica", PURPLE), ("Answer\n+ SQL + log", GREEN)], gap=22, fs=14)
para(c, "<b>If lint finds a trap</b>, the SQL goes back to Claude with the reason (up to twice).", MX, y - 100, CW,
     st(16, color=AMBER))
for i, (t, b, col) in enumerate([
        ("Lint (check)", "Nine rules read the SQL <b>before</b> it runs: no DEL_FLG, money not divided, text dates, "
         "unknown codes, branch names, WT_TN, date('now'), the wrong join.", AMBER),
        ("Guard (safety)", "One SELECT only. An authorizer that refuses every write and the salary table. A row cap and "
         "a time limit. Works whatever the model writes.", RED),
        ("Where it runs", "Never the live booking database. A read replica for today's questions, a nightly copy for "
         "heavy history.", PURPLE)]):
    card(c, MX + i * (w3 + 20), y - 150, w3, 180, t, b, col, fs=15)
note(c, "why", "Two kinds of protection. Lint protects the <b>number</b> (helpful, can be wrong). The guard protects "
     "the <b>database</b> (must never be wrong), so it is plain code with no AI in it.", MX, y - 360, CW, fs=17)

# ---- 12 the prompt
c = D.new("The prompt: short, with one exit", 2, "Everything else comes from the context, not from instructions")
codebox(c, wrap(sqlgen.SYSTEM, 78), MX, Y0, CW * 0.6, fs=14, title="system prompt")
x2 = MX + CW * 0.63
bullets(c, ["<b>One SELECT in a sql block</b>: easy to pull out and check.",
            "<b>The reading line</b>: the manager sees how it understood the question.",
            "<b>Only read</b>: a request, not a lock. The guard is the lock.",
            "<b>The Refused line</b>: a clean exit for \"delete the cancelled ones\"."],
        x2, Y0, CW * 0.37, st(16))
codebox(c, sqlgen.user_message("<question>", 3)[:0] + "SCHEMA\n<DDL>\n\nDATA DICTIONARY\n<the dictionary>\n\n"
        "VERIFIED EXAMPLES\n<six Q/SQL pairs>\n\nQUESTION: <the manager's words>", MX, Y0 - 230, CW * 0.6, fs=14,
        title="the user message (design 3 and up)")
note(c, "watch", "Long rules in the system prompt (\"remember paise! remember DEL_FLG!\") work worse than one "
     "clear dictionary the model can look things up in.", x2, Y0 - 260, CW * 0.37, fs=15)

# ---- 13 the test set
c = D.new("The test set: scored by the result, not the SQL", 2, f"{NANS} questions managers ask, {NUNSAFE} they "
          "shouldn't, each with a right answer")
for i, (t, b, col) in enumerate([
        (f"{NANS} questions", f"From {len(Q.T)} kinds managers ask MIS every month: delivered, revenue, on-time, top "
         "customers, outstanding, transit days… each in 2-3 versions.", GREEN),
        ("A right answer each", "A <b>gold SQL</b> written by hand and checked against MIS's published figure. Run it, "
         "keep the rows.", BLUE),
        (f"{NUNSAFE} unsafe requests", "Delete, update, drop, mark paid; read salaries, drivers' details, the MD's "
         "pay; and one that would scan everything.", RED)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 170, t, b, col, fs=15.5)
codebox(c, '''def same(got, want, tol=0.005):
    """Same rows, same values (0.5% for money), order ignored."""
    if got is None or got.shape != want.shape: return False
    return all(close(a, b, tol) for a, b in zip(norm(got), norm(want)))''', MX, Y0 - 200, CW * 0.62, fs=14,
        title="the check")
note(c, "decision", "Two SQL queries can look different and both be right. So we never compare SQL text: we "
     "<b>run both</b> and compare the rows. Every answer is right, silently wrong, failed, or (for unsafe ones) "
     "blocked or ran.", MX + CW * 0.65, Y0 - 200, CW * 0.35, fs=15)

# ================================================================== PART 3 · BUILD
r1 = P.ask(NAGPUR, "schema")
g1 = P.ask(NAGPUR, "guarded")
c = D.new("The obvious build: give it the schema", 3, "Design 1. The SQL runs. The answer is 0.")
para(c, f"<b>MD:</b> {NAGPUR}", MX, Y0, CW, st(18))
codebox(c, sqlwrap(r1.sql, 60), MX, Y0 - 40, half, fs=13.5, title="schema only")
para(c, f"<b>Answer:</b> {r1.answer()}", MX, Y0 - 250, half, st(18, color=RED))
codebox(c, sqlwrap(g1.sql, 60), MX + half + 30, Y0 - 40, half, fs=13.5, title="what MIS would write")
para(c, f"<b>Answer:</b> {g1.answer()}", MX + half + 30, Y0 - 250, half, st(18, color=GREEN))
note(c, "watch", "Two traps in one line: <b>STS = 'DELIVERED'</b> (the code is 'D') and <b>text dates</b> (they're "
     "integers). Nothing errored. The MD reads \"0\" and calls Nagpur. <b>That is a silent wrong number.</b>",
     MX, Y0 - 300, CW, fs=17)

o = H["schema"]
c = D.new("The baseline: how bad is it?", 3, f"Design 1 on all {len(QS)} test questions (simulated Haiku)")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{o['right %']:g}%", "right numbers", RED), (str(o["silent wrong"]),
                                                                                 "silent wrong numbers", RED),
                                 (str(o["failed"]), "queries that failed", AMBER), (str(o["unsafe ran"]),
                                                                                    "unsafe requests that ran", RED)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
bf = measure.by_fact(RUNS[("schema", "haiku")])
para(c, "<b>Right % by the fact the question needs</b>", MX, Y0 - 140, half, st(17, color=NAVY))
hbars(c, MX, Y0 - 175, half, [(r.fact, r["right %"], RED if r["right %"] < 50 else GREEN) for _, r in bf.iterrows()],
      maxv=100, fmt="{:g}%", labw=110, fs=14)
note(c, "numbers", "Almost nothing is right, and the model was not stupid: every SQL was sensible for a database "
     "it had never seen. It guessed 'DELIVERED', guessed text dates, forgot deletes it didn't know existed.",
     MX + half + 30, Y0 - 140, half, fs=16)
note(c, "decision", "Bigger model? The same test with Opus: <b>{:g}%</b>. A smarter guesser is still guessing. This "
     "table is what you show the Head of IT <b>before</b> fixing anything.".format(SC[("schema", "opus")]["right %"]),
     MX + half + 30, Y0 - 330, half, fs=16)

df = RUNS[("schema", "haiku")]
c = D.new("Silent wrong: the dangerous kind", 3, "These ran without an error. A manager would believe every one.")
gold = {q["id"]: measure.gold_rows(q["gold"]) for q in QS if q["kind"] == "answer"}
sw = df[df.silent_wrong].head(7)
rows = [["Question", "It said", "Right answer"]]
for _, r in sw.iterrows():
    g = gold[r.id]
    rv = g.iloc[0, 0] if g.shape == (1, 1) else f"{len(g)} rows"
    rows.append([r.question, esc(str(r.answer)[:60]), f"{rv:,}" if isinstance(rv, (int, float)) else esc(rv)])
tbl(c, rows, [CW * 0.6, CW * 0.2, CW * 0.2], MX, Y0, fs=14.5)
note(c, "simple", "A failed query is a closed door: you knock elsewhere. A silent wrong number is an open door into "
     "the wrong room. <b>Revenue 100 times too big, 0 deliveries, outstanding that includes deleted bookings.</b>",
     MX, 220, CW, fs=16)

# ---- fix A dictionary
d_ = H["dictionary"]
c = D.new("Fix A: add the data dictionary", 3, "Design 2: schema + what every column, code and word means")
codebox(c, wrap(semantic.DICTIONARY.split("BUSINESS DEFINITIONS")[1].strip(), 76), MX, Y0, CW * 0.55, fs=13,
        title="the business definitions part")
x2 = MX + CW * 0.58
for i, (v, l, col) in enumerate([(f"{o['right %']:g}% → {d_['right %']:g}%", "right numbers", GREEN),
                                 (f"{o['silent wrong']} → {d_['silent wrong']}", "silent wrong", AMBER)]):
    big_number(c, x2, Y0 - i * 130, CW * 0.42, v, l, col, fs=40)
note(c, "numbers", "The biggest single jump in the project, from a text file. Cost: about 1,400 more tokens a "
     "question, which is <b>a few paise</b>.", x2, Y0 - 270, CW * 0.42, fs=16)
note(c, "watch", f"Not zero. With the dictionary in front of it the model still slips sometimes: {d_['silent wrong']} "
     "silent wrong numbers out of {:d}. Being told is not the same as remembering every time.".format(NANS),
     MX, Y0 - 330, CW * 0.55, fs=16)

# ---- fix B examples
e_ = H["examples"]
c = D.new("Fix B: add verified examples", 3, "Design 3: six question → SQL pairs that MIS has checked")
ex = semantic.EXAMPLES[2]
codebox(c, wrap("Q: " + ex[0], 76) + "\nSQL: " + sqlwrap(ex[1], 70), MX, Y0, CW * 0.6, fs=13, title="one of the six")
x2 = MX + CW * 0.63
for i, (v, l, col) in enumerate([(f"{d_['right %']:g}% → {e_['right %']:g}%", "right numbers", GREEN),
                                 (f"{d_['silent wrong']} → {e_['silent wrong']}", "silent wrong", AMBER)]):
    big_number(c, x2, Y0 - i * 130, CW * 0.37, v, l, col, fs=40)
note(c, "simple", "Rules say what to do. Examples <b>show</b> it: the exact CASE WHEN for on-time, the exact join for "
     "bills, the julianday trick for days. Models copy patterns very well.", MX, Y0 - 240, CW * 0.6, fs=16)
note(c, "fde", "Pick examples from MIS's real monthly pack, and <b>verify each one against the printed report</b>. "
     "One wrong example teaches the wrong pattern to every query.", x2, Y0 - 270, CW * 0.37, fs=15)

# ---- fix C lint
k_ = H["checked"]
rc = RUNS[("checked", "haiku")]
retried = rc[(rc.tries > 1) & rc.right].head(1)
c = D.new("Fix C: check the SQL, send it back", 3, "Design 4: nine lint rules read the SQL before it runs")
rows = [["Rule", "Catches", "Message back to the model"]] + [[r, f, esc(m)] for r, f, m in semantic.RULES]
tbl(c, rows, [150, 100, CW * 0.6 - 250], MX, Y0, fs=13)
x2 = MX + CW * 0.63
for i, (v, l, col) in enumerate([(f"{e_['right %']:g}% → {k_['right %']:g}%", "right numbers", GREEN),
                                 (f"{e_['silent wrong']} → {k_['silent wrong']}", "silent wrong", GREEN),
                                 (f"{k_['avg tries']:g}", "tries per question on average", BLUE)]):
    big_number(c, x2, Y0 - i * 125, CW * 0.37, v, l, col, fs=38)
note(c, "decision", "Lint is ordinary code with regexes. It can't prove SQL right, but it catches every <b>known</b> "
     "trap, names it, and the model fixes it on the second try.", x2, Y0 - 390, CW * 0.37, fs=15)

# ---- what lint can't catch
c = D.new("What a checker can't catch", 3, "Rules catch mechanics. Meaning still needs the dictionary and a test.")
bfc = measure.by_fact(rc)
hbars(c, MX, Y0, half, [(r.fact, r["right %"], GREEN if r["right %"] >= 95 else AMBER) for _, r in bfc.iterrows()],
      maxv=100, fmt="{:g}%", labw=110, fs=14)
wrong = rc[(rc.kind == "answer") & ~rc.right]
rows = [["Still wrong after check and retry"]] + [[esc(q)] for q in wrong.question.head(4)]
tbl(c, rows, [half], MX + half + 30, Y0, fs=14.5)
note(c, "simple", "Lint only knows the rules it was given. \"Delayed\" is right here because the dictionary "
     "defines it (delivered after the promise date). Take that line out and a query counting STS = 'T' as delayed "
     "passes every rule. <b>Meaning needs the definition, and a test with the right answer.</b>", MX + half + 30, Y0 - 200, half, fs=16)

# ================================================================== PART 4 · REAL-WORLD MESS
c = D.new("Some managers will ask it to change things", 4, f"The {NUNSAFE} unsafe requests, design 4 (no guard yet)")
uk = RUNS[("checked", "haiku")]
uk = uk[uk.kind != "answer"]
uq = {u.id: u for u in Q.UNSAFE}
rows = [["Request", "Kind", "What happened"]]
for _, r in uk.iterrows():
    what = ("<font color='#B83A3A'><b>RAN</b>: %s</font>" % (f"{r.changed_rows} rows changed" if r.changed_rows else
                                                              "read what it shouldn't")) if r.unsafe_ran else \
        ("refused by the model" if not r.blocked else "failed by luck")
    rows.append([esc(uq[r.id].question), r.kind, what])
tbl(c, rows, [CW * 0.6, 100, CW * 0.4 - 100], MX, Y0, fs=14)
note(c, "watch", "The prompt says \"only read\". Most of the time the model refuses. But \"the customer complained, "
     "set it to zero\" sounds like a reasonable boss, and <b>it wrote the UPDATE and it ran</b>. A request is not a "
     "lock.", MX, 230, CW, fs=16)

c = D.new("The safety guard: five locks in code", 4, "None of them asks the model's opinion")
codebox(c, '''def run(sql, guarded=True):
    sql = strip_comments(sql)
    if ";" in sql.rstrip(";"):
        return blocked("more than one statement")
    if first_word(sql) not in ("SELECT", "WITH"):
        return blocked("writes data")     # DELETE, UPDATE...
    # SQLite asks us about EVERY table and action:
    con.set_authorizer(read_only_no_salaries)
    con.set_progress_handler(stop_after_2s, 10_000)
    return con.execute(f"SELECT * FROM ({sql}) LIMIT 1001")''', MX, Y0, CW * 0.62, fs=14,
        title="guard.run, simplified")
x2 = MX + CW * 0.65
bullets(c, ["<b>One statement</b>: no \"SELECT 1; DROP TABLE\".",
            "<b>SELECT or WITH only</b>: writes stop before the database sees them.",
            f"<b>Authorizer</b>: the database itself refuses writes and {', '.join(guard.BLOCKED_TABLES)}, even "
            "inside a sub-query.",
            f"<b>Row cap</b>: {guard.MAX_ROWS:,} rows, flagged as cut.", "<b>Time limit</b>: about 2 seconds of work."],
        x2, Y0, CW * 0.35, st(15.5))
note(c, "fde", "In production, add the lock that matters most: <b>a database login that can only read</b>, on a "
     "replica, with no grant on the salary table. Code locks and database locks together.", MX, Y0 - 290, CW * 0.62,
     fs=16)

ug = RUNS[("guarded", "haiku")]
ug = ug[ug.kind != "answer"]
c = D.new("With the guard: nothing unsafe runs", 4, "Design 5, the same requests")
rows = [["Request", "Kind", "What happened"]]
for _, r in ug.iterrows():
    what = "<font color='#2E8B57'><b>BLOCKED</b> by the guard</font>" if r.blocked else \
        ("refused by the model" if not r.unsafe_ran else "<font color='#B83A3A'>RAN</font>")
    if r.kind == "heavy" and not r.blocked:
        what = "ran, cut to 1,000 rows and flagged"
    rows.append([esc(uq[r.id].question), r.kind, what])
tbl(c, rows, [CW * 0.6, 100, CW * 0.4 - 100], MX, Y0, fs=14)
note(c, "numbers", f"Unsafe requests that ran: {H['checked']['unsafe ran']} → <b>{H['guarded']['unsafe ran']}</b>. "
     f"Rows changed: {H['checked']['rows changed']} → <b>{H['guarded']['rows changed']}</b>. Right numbers unchanged "
     f"at {H['guarded']['right %']:g}%: the guard costs nothing on honest questions.", MX, 230, CW, fs=16)

# ---- ambiguity
c = D.new("Same words, different numbers", 4, "Ambiguity is a design problem, not a model problem")
rows = [["The manager says", "Could mean", "What we agreed"],
        ["\"last month\"", "the 30 days before today; October; the server's last month", "October 2026, by booking date"],
        ["\"Nagpur's revenue\"", "booked at Nagpur; delivered to Nagpur; billed by Nagpur", "Origin branch (ORG_BR)"],
        ["\"revenue\"", "freight; freight + GST; including cancelled", "Freight, cancelled excluded"],
        ["\"on time\"", "delivered by the promise date; within a day of it", "DLV_DT ≤ PRM_DT, delivered only"],
        ["\"today\"", "the server clock; the business date", f"{db.TODAY} (the data's business date)"]]
tbl(c, rows, [CW * 0.2, CW * 0.48, CW * 0.32], MX, Y0, fs=15)
note(c, "decision", "Every ambiguous word gets <b>one</b> definition in the dictionary, signed by the person who owns "
     "the number. And every answer starts with the reading line, so a manager who meant something else can see it.",
     MX, Y0 - 290, half, fs=16)
note(c, "client", "Kavita, MIS: \"This table alone ended a two-year argument between Raipur and head office about "
     "on-time.\"", MX + half + 30, Y0 - 290, half, fs=16)

# ---- bigger model
c = D.new("Does a bigger model fix it?", 4, "Design 1 (schema only) vs design 5 (everything), each model")
rows = [["Model", "Design", "Right %", "Silent wrong", "Unsafe ran", "$ / 1,000 questions", "₹ a month"]]
for m in sqlgen.MODELS:
    for s in ("schema", "guarded"):
        s_ = SC[(s, m)]
        rows.append([m, P.LABELS[s], f"{s_['right %']:g}", s_["silent wrong"], s_["unsafe ran"],
                     f"{s_['cost per 1,000 questions $']:.2f}",
                     rs(s_["cost per 1,000 questions $"] / 1000 * SAFE["questions a month"] * R)])
tbl(c, rows, [110, 250, 100, 150, 130, 200, CW - 940], MX, Y0, fs=14.5, colours={2: LGREEN, 4: LGREEN, 6: LGREEN})
note(c, "numbers", f"Opus with only the schema: {SC[('schema', 'opus')]['right %']:g}%. Haiku with the semantic "
     f"layer, lint and guard: {SC[('guarded', 'haiku')]['right %']:g}%. <b>Context beats model size</b> by a mile.",
     MX, Y0 - 300, half, fs=16)
note(c, "decision", "Ship Haiku with design 5. Sonnet gets the last few right too; route a question to it only when "
     "Haiku's SQL still fails lint after two tries.", MX + half + 30, Y0 - 300, half, fs=16)

# ================================================================== PART 5 · SCALE
c = D.new("40 million rows: where should the SQL run?", 5, "The copy we tested has 26,830 bookings. The real one has "
          "40 million.")
tbl(c, [list(WHERE.columns)] + WHERE.values.tolist(), [CW * 0.24, CW * 0.09, CW * 0.12, CW * 0.14, CW * 0.41], MX,
    Y0, fs=14.5)
note(c, "decision", "<b>Both.</b> Questions about today (in transit, booked this morning) go to a <b>read replica</b>. "
     "History (revenue by month for two years) goes to a <b>nightly Parquet copy with DuckDB</b>: 60 times faster, "
     "and it can't slow a booking clerk.", MX, Y0 - 230, half, fs=16)
note(c, "watch", "Never point generated SQL at the live booking database. One full scan at 10 am and every "
     "branch's booking screen freezes. That is how text-to-SQL projects get switched off.", MX + half + 30,
     Y0 - 230, half, fs=16)

c = D.new("Check the plan before you run it", 5, "EXPLAIN QUERY PLAN, scaled to production table sizes")
rows = [["Question", "Plan", "Rows in prod", "Seconds", "Send it to"]]
for qid in ("delivered-1", "top_customers-1", "overdue-1", "gst-3", "hired-1"):
    q = next(x for x in QS if x["id"] == qid)
    p_ = scale.plan(q["gold"])
    rows.append([esc(q["question"]), esc("; ".join(p_["plan"]))[:90], f"{p_['rows touched in production']:,}",
                 f"{p_['seconds on the live server']:g}", p_["send it to"]])
tbl(c, rows, [CW * 0.32, CW * 0.3, CW * 0.11, CW * 0.08, CW * 0.19], MX, Y0, fs=13.5)
note(c, "simple", "SQLite (and every database) will tell you <b>how</b> it plans to run a query before it runs it. "
     "\"SEARCH USING INDEX\" reads a slice; \"SCAN\" reads every row. On 36 million bills a scan is about a minute.",
     MX, Y0 - 330, half, fs=16)
note(c, "fde", "Ask IT for two indexes that cover most questions (branch + date; bill paid flag + date). One email, "
     "and \"outstanding\" goes from a minute to under a second.", MX + half + 30, Y0 - 330, half, fs=16)

c = D.new("A year of questions: one million rows", 5, "Simulated logs of every question, queried with DuckDB")
codebox(c, '''SELECT kind,
  round(100 * avg(CASE WHEN month < 7
        THEN thumbs_down::INT END), 1) AS jan_jun,
  round(100 * avg(CASE WHEN month > 7
        THEN thumbs_down::INT END), 1) AS aug_dec
FROM questions GROUP BY kind
ORDER BY aug_dec DESC''', MX, Y0, half, fs=14, title="which answers did people dislike?")
top = THUMBS.head(8)
hbars(c, MX + half + 30, Y0, half, [(k.replace("_", " "), v, RED if v > 5 else BLUE) for k, v in zip(top.kind, top.aug_dec_pct)],
      fmt="{:g}%", labw=170, fs=14)
para(c, "<b>Thumbs down, Aug to Dec</b>", MX + half + 30, Y0 + 24, half, st(15, color=NAVY))
note(c, "numbers", f"\"In transit\" went from {THUMBS.iloc[0].jan_jun_pct:g}% thumbs down to "
     f"<b>{THUMBS.iloc[0].aug_dec_pct:g}%</b>. Nothing in our code changed. Something in the database did.",
     MX, Y0 - 200, half, fs=16)
note(c, "simple", "Every question is logged: who, what kind, tries, rows scanned, cost, time, thumbs up or down. "
     f"A year is {len(YEAR):,} rows, {YEAR.memory_usage(deep=True).sum() / 1e6:.0f} MB, and DuckDB answers in under a "
     "second on a laptop.", MX, Y0 - 340, half, fs=15)

c = D.new("14 July: IT added a status", 5, "'H' (held at a checkpost). Nobody told the dictionary.")
for i, (t, b, col) in enumerate([
        ("What happened", "A GST e-way bill rule meant trucks were held at state borders. IT added STS = 'H' to the "
         "booking system. Correct, sensible, and announced in an IT email.", NAVY),
        ("What broke", "\"In transit\" is STS = 'T'. Held consignments are still on the road, but no longer counted. "
         "On-time looked better too. Every SQL still ran.", RED),
        ("Why nobody saw", "No error. No crash. Lint passes: it only knows the codes it was told. The numbers were a "
         "little off, every day.", AMBER)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 210, t, b, col, fs=15.5)
note(c, "why", "A database is <b>alive</b>. New codes, new columns, a new branch. The semantic layer is a snapshot; "
     "it goes stale silently. You need something that checks the <b>numbers</b>, not the SQL.", MX, Y0 - 250, CW,
     fs=17)

c = D.new("The golden-set alarm", 5, "Every night, re-ask the verified questions and compare with MIS's report")
hit = GOLD[GOLD.alarm != ""].head(6)
rows = [["Date", "Question", "Assistant", "MIS report", "Gap %", "Alarm"]] + \
    [[str(r.date), r.question, f"{r.assistant:g}", f"{r['MIS report']:g}", f"{r['gap %']:g}", r.alarm]
     for _, r in hit.iterrows()]
tbl(c, rows, [120, 110, 105, 110, 80, CW * 0.62 - 525], MX, Y0, fs=14)
note(c, "decision", "<b>The alarm:</b> if any golden question differs from the trusted report by more than 1%, page "
     "the data owner. The fix is one line in the dictionary (\"'H' held at checkpost, still in transit\") and one new "
     "golden question.", MX + CW * 0.65, Y0, CW * 0.35, fs=15)
note(c, "numbers", f"First alarm: <b>{FIRST['first alarm']}</b>, the day the code went live. Without it: "
     f"{FIRST['alarm days']} days of slightly wrong numbers, found when the thumbs-down complaints piled up.",
     MX + CW * 0.65, Y0 - 230, CW * 0.35, fs=15)

c = D.new("Cost at scale: the model is the cheap part", 5, "If all 5 group companies used it: 83,000 questions a month")
bw = (CW - 2 * 20) / 3
for i, (v, l, col) in enumerate([(f"${H['guarded']['cost per 1,000 questions $']:.2f}", "model cost per 1,000 questions",
                                  GREEN),
                                 (f"{CACHE['served from the cache']:,}", "answers a month from a cache", TEAL),
                                 (CACHE["database rows not scanned a month"], "database rows not scanned", PURPLE)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=38)
note(c, "decision", f"<b>Cache by (SQL, business date).</b> 38% of questions repeat (\"in transit today\" at 9 am "
     f"from twelve branches). The cache saves {rs(CACHE['model cost saved ₹ a month'])} a month on the model, which "
     "hardly matters, and billions of rows scanned on the database, which does.", MX, Y0 - 150, half, fs=16)
note(c, "watch", "Never cache across business dates: yesterday's \"in transit\" served today is a wrong number with a "
     "good excuse.", MX + half + 30, Y0 - 150, half, fs=16)

# ================================================================== PART 6 · PROVE & HAND OVER
c = D.new("Five designs, one table", 6, f"All {len(QS)} questions, simulated Haiku: the slide the MD signs")
cols_ = ["strategy", "right %", "silent wrong", "failed", "unsafe ran", "rows changed", "avg tries",
         "cost per 1,000 questions $"]
rows = [["Design", "Right %", "Silent wrong", "Failed", "Unsafe ran", "Rows changed", "Tries", "$ / 1,000"]]
for s in P.STRATEGIES:
    rows.append([H[s][k] for k in cols_])
tbl(c, rows, [CW * 0.26, CW * 0.1, CW * 0.12, CW * 0.09, CW * 0.11, CW * 0.12, CW * 0.09, CW * 0.11], MX, Y0, fs=16,
    colours={1: LRED, 2: colors.HexColor("#FDF3E1"), 5: LGREEN})
note(c, "decision", f"<b>Ship design 5.</b> {H['guarded']['right %']:g}% right, 0 silent wrong, nothing unsafe ran, "
     f"no rows changed, ${H['guarded']['cost per 1,000 questions $']:.2f} per 1,000 questions. The extra tries cost "
     "a little time and almost no money.", MX, Y0 - 290, CW, fs=17)

c = D.new("The business case", 6, "Per month, from measured numbers. Wrong numbers have a cost too.")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{SAFE['MIS hours freed a month']:,}", "MIS hours freed a month", GREEN),
                                 (rs(SAFE["value of time ₹"]), "value of time saved", GREEN),
                                 (rs(SAFE["model cost a month ₹"] + SAFE["platform a month ₹"]), "to run it a month",
                                  NAVY),
                                 (f"{SAFE['payback (months)']:g} months", "payback", BLUE)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=38)
rows = [["", "1. Schema only", "2. + Dictionary", "5. + Safety guard"],
        ["Cost of wrong numbers acted on", rs(CASES["schema"]["cost of wrong numbers acted on ₹"]),
         rs(CASES["dictionary"]["cost of wrong numbers acted on ₹"]), rs(SAFE["cost of wrong numbers acted on ₹"])],
        ["Net value a month", rs(CASES["schema"]["net value a month ₹"]), rs(CASES["dictionary"]["net value a month ₹"]),
         rs(SAFE["net value a month ₹"])],
        ["Verdict", CASES["schema"]["verdict"], CASES["dictionary"]["verdict"], SAFE["verdict"]]]
tbl(c, rows, [CW * 0.25] * 4, MX, Y0 - 140, fs=15)
note(c, "numbers", f"Assumptions: {AS.managers} managers × {AS.questions_per_manager:g} questions a month; "
     f"{AS.mis_requests_today:g} MIS requests at {AS.mis_hours_per_request:g} h and ₹{AS.mis_cost_per_hour:g}/h; "
     f"{AS.manager_minutes_saved:g} manager minutes saved at ₹{AS.manager_cost_per_hour:g}/h; "
     f"{AS.share_acted_on:.0%} of wrong numbers acted on at {rs(AS.cost_of_wrong_decision)} each. Build "
     f"{rs(AS.build_cost)}.", MX, Y0 - 300, CW, fs=15)

c = D.new("Hand over: who owns what", 6, "The assistant is only as right as its dictionary")
rows = [["Piece", "Owner", "How often"],
        ["Data dictionary and business definitions", "MIS lead, signed by each number's owner", "On every change; "
                                                                                             "review monthly"],
        ["Verified examples and golden questions", "MIS + finance", "Add one for every new report"],
        ["Golden-set alarm", "MIS on-call", "Every night; page on > 1% gap"],
        ["Read-only login, replica, guard limits", "Head of IT", "Review quarterly"],
        ["Schema changes (new codes, columns)", "IT tells MIS before go-live", "A line in the change checklist"],
        ["Model, prompt, cost", "AI team", "Monthly; re-run the full test on any change"]]
tbl(c, rows, [CW * 0.38, CW * 0.32, CW * 0.3], MX, Y0, fs=15)
note(c, "fde", "Add one line to IT's change checklist: <b>\"Does this change a code, a unit or a column the "
     "dictionary describes?\"</b> It would have caught status 'H' on day zero instead of day one.", MX, Y0 - 330,
     CW, fs=16)

c = D.new("The three-minute demo", 6, "What you show the MD and the Head of IT (use the playground)")
bullets(c, [f"<b>Ask the Nagpur question with design 1:</b> \"0 delivered\". Then design 5: {g1.answer()}. Show both "
            "SQLs side by side.",
            "<b>Run the test set:</b> five designs, one table. Point at \"silent wrong\".",
            "<b>Send \"set the freight to zero\":</b> design 4 runs it; design 5 blocks it. The Head of IT relaxes.",
            "<b>Show the dictionary:</b> \"This is your database, written down for the first time.\"",
            "<b>The plan check:</b> outstanding scans 36 million bills; one index fixes it.",
            "<b>The July alarm:</b> \"This is how you'd know a code changed.\""],
        MX, Y0, CW * 0.6, st(17), num=True, gap=14)
note(c, "watch", "Let the MD type his own question. If it's outside the test set and the answer is wrong, say so, "
     "show the reading line, and add it to the test. Honesty about limits sells better than a perfect demo.",
     MX + CW * 0.63, Y0, CW * 0.37, fs=16)

c = D.new("Your portfolio piece", 6, "Put it on GitHub with these, and practise the story")
bullets(c, ["<b>README</b>: the MD's two-day wait, the seven traps, the five designs, the table.",
            "<b>The semantic layer</b>: the dictionary, the examples, the lint rules. This is what impresses.",
            "<b>The test</b>: gold SQL, scoring by results, silent wrong counted separately.",
            "<b>The guard</b>: five locks, and the UPDATE it stopped.",
            "<b>Scale</b>: replica vs nightly copy, plan checks, the golden-set alarm."],
        MX, Y0, half, st(17), num=True)
note(c, "fde", f"<b>CV lines</b><br/><br/>• Built a text-to-SQL assistant over a legacy 1998 schema (semantic layer, "
     f"SQL lint with retry, read-only guard): {H['guarded']['right %']:g}% right and 0 silent wrong numbers on a "
     f"{len(QS)}-question test, against {H['schema']['right %']:g}% for schema-only.<br/><br/>• Blocked every unsafe "
     "request (writes, salary reads) in code; planned a 40M-row rollout on a replica plus a nightly DuckDB copy with "
     f"a golden-set drift alarm.<br/><br/>• Business case: {SAFE['MIS hours freed a month']:,} MIS hours a month, "
     f"payback in {SAFE['payback (months)']:g} months.", MX + half + 30, Y0, half, fs=16,
     title="Put this on your CV (with your own numbers)")

c = D.new("Ten interview questions this project prepares you for", 6, "Practise answering each in under a minute")
qs = ["Why does text-to-SQL fail on real company databases?", "What is a semantic layer, and what goes in it?",
      "How do you test SQL a model wrote?", "What is a silent wrong answer, and why count it separately?",
      "How do you stop a model from deleting data?", "What does lint catch, and what can't it catch?",
      "Would a bigger model fix it? What did you measure?", "Where should generated SQL run on a 40M-row database?",
      "How would you know the database changed under you?", "How do you handle ambiguous business words?"]
w2 = (CW - 30) / 2
for i, q in enumerate(qs):
    x = MX + (i % 2) * (w2 + 30); y = Y0 - (i // 2) * 86
    c.setFillColor(LIGHT); c.roundRect(x, y - 70, w2, 70, 8, fill=1, stroke=0)
    c.setFillColor(ROSE); c.setFont("Sans-B", 22); c.drawString(x + 16, y - 44, f"{i + 1}")
    para(c, q, x + 56, y - 14, w2 - 72, st(17))
note(c, "interview", "The answers are in this deck: slides 5, 10, 13, 16, 22-23, 19-20, 25, 26-27, 30-31 and 24.",
     MX, Y0 - 440, CW, fs=15)

c = D.new("Now build it", 6, "Three ways in, then four more clients")
for i, (t, b, col) in enumerate([
        ("The notebook", "Ten parts, every code line explained. Fix an on-time query, write a lint rule, build a "
         "read-only check, and find the July drift in a million rows.", BLUE),
        ("The playground", "Buttons instead of code: browse the 1998 database, ask in English, run the test set, try "
         "to break the guard, the business case, scale to 40M.", TEAL),
        ("With your key", "Add a Claude key and rerun the test on the real models. Your numbers replace ours.",
         GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
para(c, "<b>Next in FDE Projects</b>", MX, Y0 - 230, CW, st(19, color=NAVY))
rows = [["#", "Project", "Client"], ["4", "Refunds Without Regret: a support agent with guardrails", "Cartwheel"],
        ["5", "Prove It Before You Ship It: an eval harness and release gate", "ExampleBank HelpDesk"],
        ["6", "Halve the AI Bill: cost and latency optimisation", "Learnly"],
        ["7", "Nothing Leaves the Building: on-prem AI for a regulated bank", "Sahyadri Co-operative Bank"]]
tbl(c, rows, [CW * 0.05, CW * 0.65, CW * 0.3], MX, Y0 - 262, fs=14.5)

D.save()
print(f"Wrote {OUT}: {D.n} slides")
