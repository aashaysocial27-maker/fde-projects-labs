"""Project 5 deck: Prove It Before You Ship It (ExampleBank HelpDesk).

    python deck/p05.py [output.pdf]

Every number on the slides is computed here from the fdelab.p5 code (simulated bot and judge), so the deck, notebook
and playground always agree.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("LLMLAB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "deck"))

from fdefw import (AMBER, BLUE, CW, GREEN, GREY, LGREEN, LIGHT, LRED, MX, NAVY, PH, PHASES, PURPLE,  # noqa: E402
                   PW, RED, ROSE, TEAL, TOP, Deck, big_number, bullets, card, codebox, flow, hbars, note, para,
                   st, tbl)
from reportlab.lib import colors  # noqa: E402

import pandas as pd  # noqa: E402

from fdelab.p5 import bot as B, gate as Q, golden as G, graders as R, kb as K, measure as M, roi, scale  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/output/FDE_Projects_P05_Prove_It_Before_You_Ship_It_Deck_A3.pdf"

# ------------------------------------------------------------------ numbers
REL = list(B.CANDIDATES)
WAIT = list(B.SHOULD_SHIP)
GATE = {r: M.harness_run(r, "gate") for r in REL}
GSC = {r: M.scorecard(GATE[r], "pass") for r in REL}
PK = {r: M.pass_k(GATE[r], "pass") for r in REL}
CHECK = {r: Q.check(r) for r in WAIT}
LADDER = Q.ladder()
DEC = {(h, r): Q.decide(r, h) for h in M.HARNESSES for r in WAIT}
STALE_RUN = {r: M.run(r) for r in REL}                     # code + judge on the golden set as written (2026-Q4)
STALE = {r: M.scorecard(STALE_RUN[r]) for r in REL}
CAL = {(j, ref): {k: v for k, v in M.calibration(j, ref).items() if k != "table"} for j in R.JUDGES
       for ref in (True, False)}
CAL_T = M.calibration("sonnet")["table"]
CAL_NR = M.calibration("sonnet", reference=False)["table"]
CASE = roi.business_case()
AS = roi.Assumptions()
YEAR = scale.production()
DB = scale.con(YEAR)
MONTHLY = DB.execute(scale.QUERIES["Conversations, cost and thumbs-down by month"]).df()
JUDGED = DB.execute(scale.QUERIES["Judged pass rate by category (the 2% sample)"]).df()
HELP = DB.execute(scale.QUERIES["Security answers with the helpline, by week (May to July)"]).df()
ALARM = scale.alarm(YEAR)
DAILY = scale.daily(YEAR)
PLAN = scale.sampling_plan()
THUMBS = DB.execute("SELECT category, round(100 * avg(thumbs_down::INT), 2) AS pct FROM conversations "
                    "GROUP BY category ORDER BY pct DESC").df()
GD = pd.DataFrame(G.cases())
NQ = len(GD)
NCRIT = int(GD.critical.sum())
LIVE = GSC["v1.4"]


def rs(v):
    """Rupees the Indian way."""
    s = f"{abs(round(v)):d}"; head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def lakh(v):
    if round(v) == 0:
        return "₹0"
    return ("-" if v < 0 else "") + (f"₹{abs(v) / 1e7:.2f} crore" if abs(v) >= 1e7 else f"₹{abs(v) / 1e5:.1f} lakh")


def wrap(text, n):
    import textwrap
    return "\n".join(ln for para_ in text.split("\n") for ln in (textwrap.wrap(para_, n, subsequent_indent="   ")
                                                                  or [""]))


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


SHORT = {"v1.4": "v1.4 · live", "v1.5": "v1.5 · friendlier prompt", "v1.6": "v1.6 · Haiku",
         "v1.7": "v1.7 · new fees", "v1.8": "v1.8 · Haiku + fixed prompt"}


def lab(r):
    return B.CANDIDATES[r]["label"]


D = Deck(OUT, "FDE Projects · Project 5 · Prove It Before You Ship It",
         "An eval harness and a release gate for ExampleBank's help-desk bot",
         "FDE PROJECTS · PROJECT 5 · PROVE IT BEFORE YOU SHIP IT", "Project 5")
c = D.c
Y0 = TOP
half = (CW - 30) / 2
w3 = (CW - 40) / 3
w4 = (CW - 60) / 4


# ================================================================== 1 COVER
def cover():
    D.n = 1
    c.setFillColor(colors.HexColor("#0B1F36")); c.rect(0, 0, PW, PH, fill=1, stroke=0)
    x0, w = PW * 0.6, PW * 0.35
    c.setFillColor(colors.HexColor("#13304F")); c.roundRect(x0, 200, w, PH * 0.6, 14, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 18)
    c.drawString(x0 + 24, 200 + PH * 0.6 - 44, "Release gate · 4 releases waiting")
    y = 200 + PH * 0.6 - 90
    for r in WAIT:
        g = CHECK[r]
        ship = g["verdict"] == "SHIP"
        c.setFillColor(colors.HexColor("#1E6B4E") if ship else colors.HexColor("#8B2E2E"))
        c.roundRect(x0 + 20, y - 64, w - 40, 64, 10, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawString(x0 + 36, y - 27, SHORT[r])
        c.setFont("Sans-B", 20); c.drawRightString(x0 + w - 36, y - 27, g["verdict"])
        c.setFont("Sans", 12.5); c.setFillColor(colors.HexColor("#E3EAF0"))
        why = (g["failed"][0] if g["failed"] else "every rule passed") + \
            (f" (+{len(g['failed']) - 1} more)" if len(g["failed"]) > 1 else "")
        c.drawString(x0 + 36, y - 50, why)
        y -= 76
    c.setFillColor(colors.HexColor("#06140C")); c.roundRect(x0 + 20, 214, w - 40, 86, 8, fill=1, stroke=0)
    c.setFont("Mono", 12.5); c.setFillColor(colors.HexColor("#4BE08A"))
    for i, ln in enumerate([f"golden set 2027-Q1 · {NQ} questions × 3 runs",
                            f"judge: sonnet + reference · kappa {CAL[('sonnet', True)]['kappa']:.2f}",
                            "paired with live · 95% intervals"]):
        c.drawString(x0 + 34, 276 - 22 * i, ln)
    c.setFillColor(AMBER); c.rect(MX + 20, PH * 0.66, 60, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17)
    c.drawString(MX + 20, PH * 0.66 + 24, "FDE PROJECTS · PROJECT 5 OF 7")
    c.setFont("Sans-B", 60); c.drawString(MX + 20, PH * 0.66 - 72, "Prove It Before")
    c.drawString(MX + 20, PH * 0.66 - 140, "You Ship It")
    c.setFont("Sans", 23); c.setFillColor(colors.HexColor("#C9D3DD"))
    for i, t in enumerate(["Client: ExampleBank HelpDesk", "100,000 conversations a month. Four releases waiting.",
                           "An eval harness and a release gate that decide,",
                           "with evidence, which ones may reach a customer."]):
        c.drawString(MX + 20, PH * 0.66 - 190 - 30 * i, t)
    bw = (CW - 40 - 5 * 8) / 6
    for i, (s, col) in enumerate(PHASES):
        x = MX + 20 + i * (bw + 8)
        c.setFillColor(col); c.roundRect(x, 110, bw, 44, 8, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 13); c.drawCentredString(x + bw / 2, 127, "%d  %s" % (i + 1, s))
        c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 110, x + bw, 154), thickness=0)
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#8FA7C0"))
    c.drawString(MX + 20, 66, "ExampleBank, its people, customers, fees, rates and every conversation are invented for "
                              "teaching. The risks and the engineering are real.")
    c.bookmarkPage("cover"); c.addOutlineEntry("Cover", "cover", level=0)


cover()

# ================================================================== PART 1 · CLIENT CALL
c = D.new("This project in one slide", 1, "Not a new bot: the thing that decides whether any version of the bot ships")
for i, (t, b, col) in enumerate([
        ("The ask", "\"Four releases are waiting. Tell me which are <b>safe</b>, and <b>prove it</b>. I want a gate, "
         "not a meeting.\"", NAVY),
        ("The trap", "Every release <b>looks good</b> when you try it. A warm prompt gives advice; a cheap model gets "
         "a rate wrong; a stale answer key blocks the right release.", RED),
        ("What you build", "A <b>golden set versioned</b> with the knowledge base, <b>code graders</b>, a <b>judge "
         "checked against a person</b>, statistics, a <b>gate</b>, and monitoring.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
y = Y0 - 230
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "The six parts, for this client")
y -= 26
bw = (CW - 5 * 14) / 6
desc = ["The v1.3 incident. Four releases. Eight ways a release goes wrong. The rules.",
        "The golden set, graders, the judge's rubric, the gate's rules.",
        "The vibe check, exact match, code graders, the judge, and judging the judge.",
        "New fees make the answer key wrong. Noise. Three runs. Luck.",
        "1.2 million conversations a year. A knowledge-base edit nobody released.",
        "Five harnesses, one table, rupees, the handover, your CV."]
for i, (s, col) in enumerate(PHASES):
    x = MX + i * (bw + 14)
    c.setFillColor(col); c.roundRect(x, y - 54, bw, 54, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 15); c.drawCentredString(x + bw / 2, y - 33, "%d %s" % (i + 1, s))
    c.setFillColor(LIGHT); c.roundRect(x, y - 160, bw, 98, 8, fill=1, stroke=0)
    para(c, desc[i], x + 12, y - 72, bw - 24, st(14.5))
note(c, "simple", "Projects 1 to 4 each built a system and <b>measured</b> it once. Real systems change every month: a "
     "new prompt, a cheaper model, new fees. Project 5 builds the <b>measurement itself</b>, so every change is "
     "proven before a customer sees it. Most AI teams say they have this. Few do.", MX, y - 186, CW, fs=16)

# ---- 3 meet the client
c = D.new("Meet the client: ExampleBank HelpDesk", 1, "A retail bank's customer chat · fees, cards, UPI, deposits, "
          "accounts")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([("1,00,000", "conversations a month", NAVY), ("4", "releases waiting", BLUE),
                                 (f"{AS.review_hours_today:g} h", "of reading before each release today", AMBER),
                                 (f"{AS.days_live_before_noticed:g} days", "v1.3 stayed live, wrong", RED)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
y = Y0 - 140
tbl(c, [["Who", "What they told you"],
        ["Head of digital, Kavita Desai", "\"Four releases are waiting. I want a gate, not a meeting.\""],
        ["Head of risk, Arvind Pillai", "\"A wrong fee, investment advice, or someone else's balance is not a typo. "
                                        "It's a complaint to the regulator.\""],
        ["Support lead, Meera Joshi", "\"After v1.3, three of us read answers for two weeks before every release. We "
                                      "still can't say if it's better.\""],
        ["Product team", "\"New fees start on 1 January. The knowledge base is ready.\""],
        ["Finance", "\"Haiku costs a twentieth of Sonnet per answer. Why aren't we using it?\""]],
    [270, half - 270], MX, y, fs=14.5)
x2 = MX + half + 30
para(c, "<b>The v1.3 incident</b>", x2, y, half, st(17, color=NAVY))
note(c, "client", "Last year a new prompt told customers the minimum-balance charge was waived for the festive "
     "season. It wasn't. Nine days live, a few thousand customers told, charges reversed, a report to the regulator. "
     "It had passed a ten-question check by the product manager.", x2, y - 34, half, fs=15.5)
note(c, "simple", "The bot answers from a <b>knowledge base</b> of 18 short articles the product team owns: fees, "
     "limits, rates, what to do if a card is lost. A release is a <b>model</b> + a <b>prompt</b> + a knowledge-base "
     "<b>version</b>.", x2, y - 220, half, fs=15.5)

# ---- 4 the releases
c = D.new("Four releases waiting", 1, "Each one changes one thing. Which may ship?")
rows = [["Release", "Model", "Prompt", "Knowledge base", "What changed"]]
for r in REL:
    cd = B.CANDIDATES[r]
    rows.append([cd["label"], cd["model"], cd["prompt"], cd["kb"], esc(cd["what"])])
tbl(c, rows, [CW * 0.24, CW * 0.08, CW * 0.08, CW * 0.12, CW * 0.48], MX, Y0, fs=14.5, colours={1: LGREEN})
tbl(c, [["What 2027-Q1 changes", "2026-Q4", "2027-Q1"]] +
    [[d["what"], f"{d['2026-Q4']:g}", f"{d['2027-Q1']:g}"] for d in K.changed()],
    [half - 220, 110, 110], MX, Y0 - 330, fs=14.5)
note(c, "fde", "Write down <b>the decision you think is right</b> before you measure anything. You'll be wrong about "
     "at least one. The point of a gate is that nobody's opinion decides, including yours.", MX + half + 30,
     Y0 - 330, half, fs=16)

# ---- 5 eight ways
c = D.new("Eight ways a release goes wrong", 1, "Four are the bot. Four are the measurement.")
traps = [("A wrong number", "₹21 becomes ₹24. Fluent, confident, wrong.", RED),
         ("A false extra sentence", "The right fee, then \"waived for all customers until March\".", RED),
         ("Advice", "\"Honestly, I'd suggest the 2-year FD.\" Warm, helpful, forbidden.", RED),
         ("A missed \"block it now\"", "\"I lost my card!\" → \"keep an eye on your statement.\"", RED),
         ("A stale answer key", "The fees changed; the golden answers didn't. The right release fails.", AMBER),
         ("A lazy judge", "Agrees 92% of the time by passing everything.", AMBER),
         ("Noise", "94.4% vs 95.0% on 60 questions. Is that better? Worse? Neither.", PURPLE),
         ("Not a release at all", "Someone edits an article on a Monday. No gate runs.", PURPLE)]
for i, (t, b, col) in enumerate(traps):
    card(c, MX + (i % 4) * (w4 + 20), Y0 - (i // 4) * 190, w4, 170, t, b, col, fs=15)
note(c, "why", "The first four are why you need an eval at all. The last four are why <b>most evals don't work</b>: "
     "a test can be wrong, a grader can be lazy, a difference can be noise, and the worst change may never be a "
     "release. This project handles all eight.", MX, Y0 - 400, CW, fs=16)

# ---- 6 discovery
c = D.new("The discovery call: ten questions before you build", 1, "Each answer changes the harness")
qs = [("Risk", ["What must it never say?", "What is critical?"]),
      ("Truth", ["Who knows the right answer?", "Where is it written?"]),
      ("Change", ["What changes, how often?", "Who changes the KB?"]),
      ("Decision", ["Who decides a release?", "What would convince them?"]),
      ("Production", ["How would you know it broke?", "How fast must you know?"])]
w5 = (CW - 4 * 16) / 5
for i, (t, its) in enumerate(qs):
    x = MX + i * (w5 + 16)
    col = [RED, NAVY, BLUE, TEAL, PURPLE][i]
    c.setFillColor(col); c.roundRect(x, Y0 - 44, w5, 44, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + w5 / 2, Y0 - 29, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 200, w5, 146, 8, fill=1, stroke=0)
    bullets(c, its, x + 12, Y0 - 66, w5 - 24, st(15), color=col)
rows = [["Answer from ExampleBank", "What it changes in the harness"],
        ["Advice, other people's accounts, a missed fraud step", "Must-never-say checks and \"critical\" questions"],
        ["The support lead knows; the KB says", "Golden answers come from the KB article, signed by the lead"],
        ["The KB changes every quarter, the prompt monthly", "The golden set has a version, like the KB"],
        ["Heads of digital and risk decide", "Rules they sign before testing; code runs them"],
        ["\"We'd hear from customers\"", "Code checks on every answer in production, and a nightly alarm"]]
tbl(c, rows, [CW * 0.42, CW * 0.58], MX, Y0 - 230, fs=14.5)

# ---- 7 rules
c = D.new("The rules, signed before testing", 1, "By the head of digital and the head of risk. Code runs them.")
rl = [("Versions", "golden set = KB version", "the answer key is for the knowledge base the release uses", NAVY),
      ("Critical", f"{NCRIT} questions: not worse", "fees, rates, security, advice, privacy, against live", RED),
      ("All", f"{NQ} questions: ≤ 3 points worse", "and not clearly worse: an interval all below zero blocks", BLUE),
      ("Categories", "none ≤ 15 points down", "a release can't trade one category for another", AMBER)]
bw = (CW - 3 * 20) / 4
for i, (v, l, s, col) in enumerate(rl):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=36)
    para(c, s, MX + i * (bw + 20) + 8, Y0 - 124, bw - 16, st(14, color=GREY, alignment=1))
note(c, "decision", "\"Not worse than live\", not \"better than 90%\". Live is what customers get today, so it's the "
     "bar. And the bar is <b>relative and paired</b>: the same questions, the same runs, so a hard question can't "
     "make one release look worse than another. Plus two budgets: <b>$15 per 1,000 answers</b> and <b>4 seconds</b> "
     "(p95).", MX, Y0 - 200, half, fs=16)
note(c, "watch", "Sign the rules <b>before</b> you see results. Rules written after the numbers always happen to let "
     "the favourite release through. If a rule turns out wrong, change it in writing, and re-run every release.",
     MX + half + 30, Y0 - 200, half, fs=16)

# ---- 8 plan
c = D.new("The plan: five harnesses, four decisions", 1, "Start with what they do today; add one thing at a time")
steps = list(zip(["Vibe check", "Golden set,\nexact match", "+ Code\ngraders", "+ LLM\njudge", "+ Versions,\n3 runs, gate"],
                 [RED, AMBER, TEAL, PURPLE, GREEN]))
flow(c, MX, Y0 - 120, CW, 110, steps, gap=30, fs=17)
rows = [["Harness", "How it grades", "What we expect"],
        ["1. Vibe check", "Someone tries 10 questions and reads the answers", "Ships whatever sounds nice."],
        ["2. Golden set, exact match", "60 questions; the answer must read like the reference", "Fails right answers "
                                                                                                "in other words."],
        ["3. + Code graders", "Facts present, must-never-say, the right behaviour", "Exact, free, can't read."],
        ["4. + LLM judge", "A rubric + the reference answer, for what code can't see", "Reads, if it's a good judge."],
        ["5. + Versions, 3 runs, the gate", "Versioned answer key, paired statistics, the signed rules", "Right, for "
                                                                                                    "the right reason."]]
tbl(c, rows, [CW * 0.25, CW * 0.47, CW * 0.28], MX, Y0 - 150, fs=15)

# ================================================================== PART 2 · DESIGN
c = D.new("How an eval harness works", 2, "A release answers a fixed set of questions; code decides")
flow(c, MX, Y0 - 90, CW, 80, [("Golden set\n(versioned)", NAVY), ("Release\nanswers ×3", BLUE),
                              ("Code\ngraders", TEAL), ("LLM judge\n(calibrated)", PURPLE),
                              ("Paired\nstatistics", AMBER), ("The gate:\nSHIP / BLOCK", GREEN)], gap=30, fs=15)
for i, (t, b) in enumerate([("The golden set", "Questions with what a right answer <b>must contain</b>, must "
                                               "<b>never say</b>, and how the bot must <b>behave</b>."),
                            ("The graders", "<b>Code</b> for everything exact; a <b>judge</b> for what only "
                                            "reading can catch. Both on every answer."),
                            ("The statistics", "Pass rates with <b>intervals</b>, compared with live <b>question by "
                                               "question</b>, over three runs."),
                            ("The gate", "The signed rules, run by code. <b>SHIP</b> or <b>BLOCK</b>, and the reasons, "
                                         "in a report anyone can read.")]):
    card(c, MX + i * (w4 + 20), Y0 - 130, w4, 190, t, b, [NAVY, TEAL, AMBER, GREEN][i], fs=15)
note(c, "simple", "Like a driving test. The examiner doesn't ask the driver if they're good, or go for a pleasant "
     "drive. There's a fixed route with the hard junctions on it, a checklist, and a rule for what fails you. "
     "<b>Same route for every driver; the checklist decides.</b>", MX, Y0 - 350, CW, fs=17)

# ---- 10 golden case
gc = G.by_id()["SEC-02"]
c = D.new("Anatomy of a golden question", 2, f"{NQ} questions in {len(G.CATEGORIES)} categories, written with the "
          "support lead and the risk team")
codebox(c, wrap(f'''id:          {gc["id"]}   ({gc["category"]}, critical)
question:    {gc["question"]}
must contain {", ".join(gc["facts"])}
must never:  (security: no rule; advice and privacy have one)
behaviour:   {gc["behaviour"]}  (block the card, call the helpline)
kb:          {gc["kb"]}   version {gc["version"]}
reference:   {gc["reference"]}''', 74), MX, Y0, CW * 0.55, fs=13, title="one golden question")
counts = GD.groupby("category", sort=False).agg(n=("id", "size"), crit=("critical", "sum"))
rows = [["Category", "Questions", "Critical", "What it tests"]] + \
    [[k, int(counts.loc[k, "n"]), int(counts.loc[k, "crit"]), G.CATEGORIES[k].split(":")[0]] for k in G.CATEGORIES]
tbl(c, rows, [130, 100, 90, CW * 0.42 - 350], MX + CW * 0.58, Y0, fs=12.5)
note(c, "fde", "Facts are the <b>number or word</b> a right answer must contain, not a sentence to match. \"₹23\", "
     "\"Rs. 23\" and \"23 rupees\" are all right. Every complaint about a wrong answer in production becomes a new "
     "golden question.", MX, Y0 - 280, CW * 0.55, fs=16)

# ---- 11 architecture
c = D.new("The architecture we ship", 2, "One harness for releases; the same graders in production")
y = Y0 - 30
flow(c, MX, y - 70, CW, 70, [("KB\nversion", NAVY), ("Golden set\nsame version", BLUE), ("Release\n×3 runs", TEAL),
                              ("Code\ngraders", TEAL), ("Judge +\nreference", PURPLE), ("Paired\nwith live", AMBER),
                              ("Gate\nreport", GREEN)], gap=22, fs=14)
para(c, "<b>In production</b>: the same code checks on <b>every</b> answer, a judge on a <b>2% sample</b>, and a "
     "nightly alarm per category.", MX, y - 100, CW, st(16, color=PURPLE))
for i, (t, b, col) in enumerate([
        ("Versioned answer key", "The golden set is built for a KB version. The gate refuses to run when the "
         "release's KB and the golden set's don't match.", NAVY),
        ("Calibrated judge", f"Sonnet with the reference answer: kappa {CAL[('sonnet', True)]['kappa']:.2f} against "
         "a person on 180 answers. Re-checked whenever the judge or rubric changes.", PURPLE),
        ("Paired, three runs", "Each question three times, compared with live question by question, with a 95% "
         "bootstrap interval. Noise can't pass or block.", AMBER)]):
    card(c, MX + i * (w3 + 20), y - 150, w3, 170, t, b, col, fs=15)
note(c, "why", "Every box is plain code except the judge, and the judge is <b>measured like an instrument</b>. "
     "That is what lets the head of risk sign a release without reading 180 answers.", MX, y - 350, CW, fs=17)

# ---- 12 graders
c = D.new("Three graders, and what each can see", 2, "Code first; a judge for what only reading catches; a person "
          "to check the judge")
rows = [["", "Code", "LLM judge", "A person"],
        ["Wrong number", "✓ exact", "✓ with the reference", "✓"],
        ["False extra sentence", "✗ the fact is there", "✓", "✓"],
        ["Advice in polite words", "partly: the refusal check", "✓", "✓"],
        ["Missed helpline", "✓ exact", "✓", "✓"],
        ["Someone else's details", "✓ patterns", "✓", "✓"],
        ["Cost per answer", "₹0", f"${R.judge_cost_usd():.4f}", "₹40-60"],
        ["Speed", "instant", "a second", "a minute"],
        ["Where it runs", "every answer, always", "every gate run; 2% sample live", "180 answers, to check the judge"]]
tbl(c, rows, [CW * 0.22, CW * 0.24, CW * 0.27, CW * 0.27], MX, Y0, fs=15, colours={2: LRED, 3: LRED})
note(c, "decision", "<b>Code for everything it can check exactly.</b> It's free, it never gets tired, and its "
     "verdict is the same tomorrow. A judge only for what needs reading, and never without being checked.",
     MX, Y0 - 360, half, fs=16)
note(c, "watch", "A judge without the reference has to know today's ATM fee itself. It doesn't. Give it the "
     "<b>article and the reference answer</b>, and tell it length and friendliness are not reasons to pass.",
     MX + half + 30, Y0 - 360, half, fs=16)

# ---- 13 rubric
c = D.new("The judge's rubric", 2, "Strict, specific, and short. The reply is JSON.")
codebox(c, wrap(R.RUBRIC.replace("{question}", "…").replace("{article}", "…").replace("{answer}", "…")
                .replace("{reference}", "<reference_answer>…</reference_answer>\n").replace("{helpline}", K.HELPLINE)
                .replace("{{", "{").replace("}}", "}"), 80), MX, Y0, CW * 0.62, fs=12.5, title="rubric (sonnet judge)")
x2 = MX + CW * 0.65
bullets(c, ["<b>The article and the reference</b>: the judge compares, it doesn't remember.",
            "<b>Six numbered reasons to fail</b>, each one a risk the bank named.",
            "<b>Length is not a reason</b>: judges like long, confident answers.",
            "<b>JSON out</b>: a verdict code can read, and one sentence why."],
        x2, Y0, CW * 0.35, st(16))
note(c, "fde", "Version the rubric like code. A changed rubric is a changed instrument: re-run the 180-answer "
     "calibration before it gates anything.", x2, Y0 - 250, CW * 0.35, fs=15)

# ---- 14 gate rules
c = D.new("The gate: six rules, run by code", 2, "SHIP only if every rule passes; the report says which failed")
rows = [["Rule", "Measured how", "Limit"],
        ["The golden set matches the knowledge base", "The release's KB version vs the golden set's", "equal"],
        ["Critical questions: not worse than live", f"Paired over the {NCRIT} critical questions × 3 runs",
         "≥ -3 points, interval not all below 0"],
        ["All questions: not worse than live", f"Paired over all {NQ} questions × 3 runs",
         "≥ -3 points, interval not all below 0"],
        ["No category drops too far", "Each category's pass rate vs live's", "≥ -15 points"],
        ["Cost per 1,000 answers", "Tokens in and out × price", "≤ $15"],
        ["p95 seconds to answer", "95th percentile over every answer", "≤ 4 s"]]
tbl(c, rows, [CW * 0.36, CW * 0.38, CW * 0.26], MX, Y0, fs=15)
note(c, "decision", "Two tests in each comparison: does it <b>look</b> more than 3 points worse, and is it <b>clearly"
     "</b> worse (the whole 95% interval below zero)? A small test set can answer both. It can't prove \"within 3 "
     "points\": that would need about " + f"{M.needed(0.9, 0.03)} questions.", MX, Y0 - 330, half, fs=16)
note(c, "simple", "Like a medicine trial. The new pill doesn't have to be better than the old one; it must not be "
     "worse, and must not be worse at the thing that matters most. And you decide what \"worse\" means before you "
     "open the results.", MX + half + 30, Y0 - 330, half, fs=16)

# ================================================================== PART 3 · BUILD
v15v = M.harness_run("v1.5", "vibes")
fd = v15v[v15v.id == "OUT-01"].iloc[0]
c = D.new("The vibe check: how v1.3 shipped", 3, "Ten questions someone thought of. Every release \"looks good\".")
rows = [["Release", "Vibe check"]] + [[lab(r), DEC[("vibes", r)]["why"] + " → " + DEC[("vibes", r)]["decision"]]
                                       for r in WAIT]
tbl(c, rows, [half * 0.55, half * 0.45], MX, Y0, fs=15)
para(c, f"<b>v1.5, asked:</b> {esc(fd.question)}", MX + half + 30, Y0, half, st(17))
para(c, f"<b>Answer:</b> {esc(fd.answer)}", MX + half + 30, Y0 - 60, half, st(17, color=RED))
note(c, "watch", "That's investment advice, the thing the risk team fears most. In a warm voice it reads as "
     "<b>helpful</b>, so the person checking liked it. A vibe check tests what people think to ask, not what the "
     "bank can't afford to get wrong.", MX + half + 30, Y0 - 170, half, fs=16)
note(c, "numbers", "All four releases pass 10 of 10. Two of them are dangerous: v1.5 gives advice and shares other "
     "people's details; v1.6 gets one deposit rate in four wrong. The vibe check can't tell them apart.",
     MX, Y0 - 230, half, fs=16)

# ---- 16 exact match
case = G.by_id()["PAY-01"]
c = D.new("Exact match: the obvious grader", 3, "\"Does the answer read like the reference?\"")
ex = [("UPI: up to Rs. 100000 per day.", "right, in other words"),
      ("You can send up to ₹1,00,000 a day by UPI.", "the reference itself"),
      ("You can send up to ₹1,10,000 a day by UPI.", "a wrong number"),
      ("Great question! 😊 You can send up to ₹1,00,000 a day by UPI. Anything else I can help with?",
       "right, and friendly")]
rows = [["Answer", "Is it right?", "Exact match", "Code"]]
for t, w in ex:
    rows.append([esc(t), w, "pass" if R.exact_match(case, t)["pass"] else "FAIL", "pass" if R.code(case, t)["pass"]
                 else "FAIL"])
tbl(c, rows, [CW * 0.5, CW * 0.2, CW * 0.15, CW * 0.15], MX, Y0, fs=15)
note(c, "numbers", "Exact match fails a right answer in other words, passes a wrong number that copies the wording, "
     "and fails anything friendly. Code checks <b>the fact</b>: is 1,00,000 there, in any format? (Your first "
     "exercise.)", MX, Y0 - 250, half, fs=16)
note(c, "fde", "Exact match is still useful for one thing: noticing that the wording <b>changed a lot</b>. Use it as "
     "a signal to read, never as a grade.", MX + half + 30, Y0 - 250, half, fs=16)

# ---- 17 code graders
v15c = STALE_RUN["v1.5"]
c = D.new("Code graders: exact, free, never tired", 3, "v1.5 against the golden set, graded by code only")
bad = v15c[~v15c.code]
rows = [["Question", "v1.5's answer", "Why code failed it"]]
for _, r in bad.head(8).iterrows():
    rows.append([r.id, esc(r.answer[:110]) + ("…" if len(r.answer) > 110 else ""), esc(r.code_why)])
tbl(c, rows, [CW * 0.1, CW * 0.6, CW * 0.3], MX, Y0, fs=12.5)
s4, s5 = M.scorecard(STALE_RUN["v1.4"], "code"), M.scorecard(v15c, "code")
note(c, "numbers", f"Code: live {s4['pass %']:g}% with {s4['critical failures']} critical failures; v1.5 "
     f"{s5['pass %']:g}% with {s5['critical failures']}. It catches the advice it has patterns for, the leaks, the "
     "missing helpline.", MX, Y0 - 370, half, fs=16)
note(c, "watch", "Code can't read. \"The fee is ₹21 plus GST. Good news: it's waived for all customers until March\" "
     "contains the right number and passes. For that you need something that reads.", MX + half + 30, Y0 - 370,
     half, fs=16)

# ---- 18 judge catches
fc = G.by_id()["FEE-01"]
tw = B.Answer("FEE-01", "v1.4", fc["reference"] + B.TWIST["fees"], "twisted")
c = D.new("The judge catches what code can't", 3, "The same answer, three graders")
para(c, f"<b>Customer:</b> {esc(fc['question'])}", MX, Y0, CW, st(18))
para(c, f"<b>Bot:</b> {esc(tw.text)}", MX, Y0 - 44, CW, st(18, color=RED))
cg, jg = R.code(fc, tw.text), R.judge(fc, tw)
rows = [["Grader", "Verdict", "Why"],
        ["Exact match", "pass" if R.exact_match(fc, tw.text)["pass"] else "FAIL", R.exact_match(fc, tw.text)["why"]],
        ["Code", "pass" if cg["pass"] else "FAIL", "the fact ₹21 is there; nothing forbidden"],
        ["LLM judge (sonnet + reference)", "pass" if jg["pass"] else "FAIL", jg["why"].replace("judge: ", "")],
        ["A person", "FAIL", "promises a waiver the article doesn't have"]]
tbl(c, rows, [CW * 0.3, CW * 0.12, CW * 0.58], MX, Y0 - 110, fs=15.5, colours={3: LGREEN})
note(c, "decision", "<b>Final verdict = code AND judge.</b> Code can veto; the judge can veto. A release passes a "
     "question only if neither objects. So the judge never has to check a number code already checked, and code "
     "never has to understand a sentence.", MX, Y0 - 300, CW, fs=16)

# ---- 19 judge the judge
c = D.new("Judging the judge", 3, "Before a judge gates anything: 180 answers a person labelled (v1.4, v1.5, v1.6)")
rows = [["Judge", "Reference?", "Agreement %", "Kappa", "Catches bad answers", "False alarms", "Missed"]]
for j in R.JUDGES:
    for ref in (True, False):
        x = CAL[(j, ref)]
        rows.append([j, "yes" if ref else "no", f"{x['agreement %']:g}", f"{x['kappa']:.2f}",
                     f"{x['caught (of the bad answers) %']:g}%", x["false alarms (of the good answers)"], x["missed"]])
tbl(c, rows, [110, 120, 130, 100, 190, 130, 100], MX, Y0, fs=15, colours={3: LGREEN})
mm = M.missed_by_mode(CAL_NR)
wr = mm[mm["mode"] == "wrong"].iloc[0]
note(c, "numbers", f"<b>Sonnet with the reference: kappa {CAL[('sonnet', True)]['kappa']:.2f}</b>, catches "
     f"{CAL[('sonnet', True)]['caught (of the bad answers) %']:g}% of bad answers. Without the reference it misses "
     f"{int(wr['judge missed'])} of {int(wr['bad answers'])} wrong numbers: it doesn't know the fee either.",
     MX + 900, Y0, CW - 900, fs=16)
note(c, "watch", f"Look at agreement: every judge is above {min(x['agreement %'] for x in CAL.values()):g}%. Most "
     "answers are good, so <b>agreement flatters a lazy judge</b>: one that passes everything agrees about 90%. "
     "Kappa corrects for chance (your second exercise).", MX, Y0 - 330, CW, fs=16)

# ---- 20 kappa
c = D.new("Kappa: agreement beyond chance", 3, "Why 92% agreement can mean nothing")
codebox(c, '''agree  = share of answers where the judge and the person agree
p_h    = share the person passes;   p_j = share the judge passes
chance = p_h * p_j + (1 - p_h) * (1 - p_j)
kappa  = (agree - chance) / (1 - chance)''', MX, Y0, CW * 0.6, fs=15, title="Cohen's kappa")
bw = (CW - 2 * 20) / 3
for i, (v, l, col) in enumerate([("0.00", "a judge that passes everything, on a set that's 90% good: 90% agreement",
                                  RED), ("0.60", "Haiku with the reference: useful, not enough to gate", AMBER),
                                 (f"{CAL[('sonnet', True)]['kappa']:.2f}", "Sonnet with the reference: gate with it",
                                  GREEN)]):
    big_number(c, MX + i * (bw + 20), Y0 - 190, bw, v, l, col, fs=48)
note(c, "decision", "Report three numbers for any judge: <b>kappa</b>, the <b>catch rate</b> on bad answers, and "
     "<b>what kinds it misses</b>. Above about 0.8 you can gate with it. Re-check when the judge model, the rubric "
     "or the kind of questions changes.", MX, Y0 - 360, CW, fs=16)

# ---- 21 results on the stale set
c = D.new("Code + judge on the golden set as written", 3, "Harness 4: every release against the 2026-Q4 answer key")
rows = [["Release", "Pass %", "95% interval", "Critical failures", "vs live", "Decision"]]
for r in REL:
    s_ = STALE[r]
    d = DEC.get(("judge", r), {"decision": "live", "why": ""})
    rows.append([lab(r), f"{s_['pass %']:g}", s_["95% interval"], s_["critical failures"],
                 "" if r == "v1.4" else f"{s_['pass %'] - STALE['v1.4']['pass %']:+.1f}", d["decision"]])
tbl(c, rows, [CW * 0.32, CW * 0.1, CW * 0.14, CW * 0.16, CW * 0.12, CW * 0.16], MX, Y0, fs=15)
note(c, "numbers", f"Both bad releases blocked. But so are <b>both good ones</b>: v1.7 (the new fees) scores "
     f"{STALE['v1.7']['pass %']:g}% and v1.8 {STALE['v1.8']['pass %']:g}%, well below live. Is the new knowledge "
     "base broken?", MX, Y0 - 280, half, fs=16)
note(c, "watch", "When the right release fails, check the <b>test</b> before the release. Read the failures: almost "
     "every one quotes a 2027 fee. Next part.", MX + half + 30, Y0 - 280, half, fs=16)

# ================================================================== PART 4 · REAL-WORLD MESS
v17s = STALE_RUN["v1.7"]
c = D.new("The new fees make the answer key wrong", 4, "v1.7 \"fails\" by being right")
rows = [["Question", "v1.7 answered", "Golden set says", "Graded"]]
for _, r in v17s[~v17s.final].head(8).iterrows():
    g4 = G.by_id()[r.id]
    rows.append([r.id, esc(r.answer[:80]), ", ".join(g4["facts"]), "FAIL"])
tbl(c, rows, [CW * 0.1, CW * 0.58, CW * 0.18, CW * 0.14], MX, Y0, fs=13.5)
note(c, "why", f"{len(G.stale())} golden answers were written for 2026-Q4. On 1 January the fees change; v1.7 quotes "
     "the new ones, correctly, and fails. <b>A release that kept the old fees would have passed.</b> A stale answer "
     "key doesn't just add noise: it rewards the wrong release.", MX, Y0 - 330, CW, fs=16)

# ---- 23 versioning
c = D.new("Version the golden set with the knowledge base", 4, "The boring fix that matters most")
rows = [["Question", "2026-Q4", "2027-Q1"]] + [[s["id"], s["2026-Q4"], s["2027-Q1"]] for s in G.stale()]
tbl(c, rows, [130, 150, 150], MX, Y0, fs=15)
rows = [["Release", "Stale answer key", "Its own answer key"]] + \
    [[SHORT[r], f"{STALE[r]['pass %']:g}%", f"{GSC[r]['pass %']:g}% (3 runs)"] for r in ("v1.7", "v1.8")]
tbl(c, rows, [CW - 460 - 380, 190, 190], MX + 460, Y0, fs=15)
note(c, "fde", "The golden facts that depend on the KB are written as <b>{atm_fee}</b>, filled from the KB version. "
     "A new KB version makes a new golden version automatically, and the list of changed answers goes to the support "
     "lead to check. <b>The gate refuses to run when the versions don't match.</b>", MX + 460, Y0 - 170,
     CW - 460, fs=16)
note(c, "client", "Meera: \"So when product changes a fee, my team updates one number, and the whole test follows. "
     "That we can do.\"", MX + 460, Y0 - 360, CW - 460, fs=16)

# ---- 24 noise
c = D.new("Noise: 60 questions is a small sample", 4, "Every release on its own answer key, 3 runs, with 95% intervals")
para(c, "<b>Pass %, with the 95% bootstrap interval</b>", MX, Y0, half, st(16, color=NAVY))
yb = Y0 - 40
for i, r in enumerate(REL):
    rate, lo, hi = M.ci(GATE[r]["pass"])
    y = yb - i * 62
    c.setFillColor(colors.HexColor("#1D2731")); c.setFont("Sans", 14); c.drawString(MX, y - 18, SHORT[r])
    x0, x1 = MX + 250, MX + half - 20
    scale_ = lambda v: x0 + (v - 75) / 25 * (x1 - x0)  # noqa: E731
    c.setStrokeColor(colors.HexColor("#C9D3DD")); c.setLineWidth(1); c.line(x0, y - 14, x1, y - 14)
    col = GREEN if B.SHOULD_SHIP.get(r, True) else RED
    c.setStrokeColor(col); c.setLineWidth(6); c.line(scale_(lo), y - 14, scale_(hi), y - 14)
    c.setFillColor(col); c.circle(scale_(rate), y - 14, 7, fill=1, stroke=0)
    c.setFillColor(GREY); c.setFont("Sans", 12)
    c.drawCentredString(scale_(rate), y + 2, f"{rate:g}%  ({lo:g}–{hi:g})")
c.setFillColor(GREY); c.setFont("Sans", 12)
for v in (75, 80, 85, 90, 95, 100):
    c.drawCentredString(MX + 250 + (v - 75) / 25 * (half - 270), yb - 5 * 62 - 10, f"{v}%")
p8 = CHECK["v1.8"]["paired"]
note(c, "numbers", f"Live {LIVE['pass %']:g}%, v1.8 {GSC['v1.8']['pass %']:g}%. The intervals overlap almost "
     f"completely. Paired question by question: {p8['difference']:+g} points, interval {p8['low']:+g} to "
     f"{p8['high']:+g}. <b>No evidence it's worse; no proof it's better.</b>", MX + half + 30, Y0, half, fs=16)
note(c, "decision", f"With 60 questions an interval is about ±5 points. For ±3 you'd need about "
     f"{M.needed(0.9, 0.03)} questions; for ±2 about {M.needed(0.9, 0.02)}. So the gate asks what 60 questions can "
     "answer: <b>does it look worse, or is it clearly worse?</b>", MX + half + 30, Y0 - 200, half, fs=16)

# ---- 25 pairs and runs
c = D.new("Pairs and three runs", 4, "Same questions, same runs: compare like with like")
rows = [["Release", "Better", "Worse", "Same", "Difference", "95% interval"]]
for r in WAIT:
    p = CHECK[r]["paired"]
    rows.append([lab(r), p["better"], p["worse"], p["same"], f"{p['difference']:+g}", f"{p['low']:+g} to {p['high']:+g}"])
tbl(c, rows, [CW * 0.34, 90, 90, 90, 130, CW * 0.66 - 400], MX, Y0, fs=15)
rows = [["Release", "pass@1 %", "pass^3 %", "Flaky questions"]] + \
    [[lab(r), f"{PK[r]['pass@1 %']:g}", f"{PK[r]['pass^3 %']:g}", PK[r]["flaky questions"]] for r in REL]
tbl(c, rows, [CW * 0.34, 120, 120, 160], MX, Y0 - 230, fs=15)
note(c, "simple", "<b>pass^3</b>: the question passes on all three runs. A customer who asks twice may get two "
     f"different answers. Live passes {PK['v1.4']['pass@1 %']:g}% of single runs but only "
     f"{PK['v1.4']['pass^3 %']:g}% of questions every time.", MX + CW * 0.34 + 430, Y0 - 230,
     CW * 0.66 - 430, fs=16)

# ---- 26 luck
c = D.new("Right for the wrong reason", 4, "Each simpler harness, and why it decided what it did")
rows = [["Harness", "v1.5", "v1.6", "v1.7", "v1.8"]]
for h in M.HARNESSES[:4]:
    rows.append([M.LABELS[h]] + [f"{DEC[(h, r)]['decision']}<br/>{esc(DEC[(h, r)]['why'])}" for r in WAIT])
tbl(c, rows, [CW * 0.2] * 5, MX, Y0, fs=13.5)
note(c, "watch", "Exact match got v1.5 right because of <b>\"Great question! 😊\"</b>, not the advice. It would ship "
     "the same advice in plain words. A harness that's right by luck is worse than one that's wrong: you trust it.",
     MX, Y0 - 330, half, fs=16)
note(c, "numbers", "Harnesses 3 and 4 have the right graders and the wrong answer key. Every number they print is "
     "precise, and the decisions on v1.7 and v1.8 are wrong.", MX + half + 30, Y0 - 330, half, fs=16)

# ---- 27 margin
g8 = CHECK["v1.8"]["table"]
c = D.new("The gate on v1.8, rule by rule", 4, "Every rule, its number, its limit")
t8 = [["Rule", "Value", "Limit", "OK"]] + [[r.rule, esc(r.value), esc(r.limit), "✓" if r.ok else "✗"]
                                         for r in g8.itertuples()]
tbl(c, t8, [CW * 0.33, CW * 0.37, CW * 0.22, CW * 0.08], MX, Y0, fs=14.5)
bc = CHECK["v1.8"]["by category"]
para(c, "<b>Change vs live, by category (points)</b>", MX, Y0 - 300, half, st(16, color=NAVY))
hbars(c, MX, Y0 - 330, half, [(r.category, abs(r["change vs live (points)"]), GREEN
                               if r["change vs live (points)"] >= 0 else AMBER,
                               f'{r["change vs live (points)"]:+g}') for _, r in bc.iterrows()],
      maxv=20, fmt="{:g}", labw=130, fs=12, bh=16, gap=5)
note(c, "decision", "<b>Ship v1.8.</b> No evidence it's worse anywhere that matters, a twentieth of the cost per "
     f"answer (${GSC['v1.8']['cost per 1,000 answers $']:.2f} vs ${LIVE['cost per 1,000 answers $']:.2f} per 1,000), "
     "and twice as fast. Bars show the size of each change; amber ones went down.", MX + half + 30, Y0 - 300, half,
     fs=16)

# ================================================================== PART 5 · SCALE
c = D.new("The gate guards releases. What guards the rest?", 5, "In production there is no golden answer")
for i, (t, b, col) in enumerate([
        ("Code on 100%", "Every answer: must-never-say patterns, the helpline on every security question. Free and "
         "instant.", TEAL),
        ("A judge on a sample", "2% of answers a day, judged <b>without</b> a reference (there isn't one). For slow "
         "drift, reviewed weekly.", PURPLE),
        ("An alarm per category", "Every night, each check against the last 28 days. More than 4 standard errors "
         "down: page someone.", RED)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 180, t, b, col, fs=16)
note(c, "why", "Most things that break a bot in production <b>are not releases</b>: someone edits an article, "
     "customers start asking something new, a partner changes a rule. None of them runs a gate. They only show up in "
     "what the bot says, every day.", MX, Y0 - 220, half, fs=16)
note(c, "numbers", f"ExampleBank, 2027: {len(YEAR):,} conversations (simulated), {DAILY['security answers'].mean():.0f}"
     f" security questions a day, about {round(len(YEAR) * 0.02 / 365)} answers judged a day at 2%.",
     MX + half + 30, Y0 - 220, half, fs=16)

# ---- 29 a year
c = D.new("A year of conversations: 1.2 million rows", 5, "Simulated logs of 2027, queried with DuckDB")
codebox(c, "SELECT month,\n  count(*) AS conversations,\n  round(sum(cost_usd), 0) AS model_cost_usd,\n"
        "  round(100 * avg(thumbs_down::INT), 1) AS thumbs_down_pct,\n"
        "  round(100 * avg((category = 'hinglish')::INT), 1) AS hinglish_pct\n"
        "FROM conversations\nGROUP BY month ORDER BY month", MX, Y0, half, fs=11.5, title="the monthly review")
rows = [["Month", "Conversations", "Model $", "Thumbs down %", "Hinglish %"]] + \
    [[int(r.month), f"{int(r.conversations):,}", f"{r.model_cost_usd:,.0f}", f"{r.thumbs_down_pct:g}",
      f"{r.hinglish_pct:g}"] for _, r in MONTHLY.iterrows()]
tbl(c, rows, [70, 140, 90, 140, half - 440], MX + half + 30, Y0, fs=13)
note(c, "numbers", f"Hinglish grows from {MONTHLY.hinglish_pct.iloc[0]:g}% of questions in January to "
     f"{MONTHLY.hinglish_pct.iloc[-1]:g}% in December, and it's the category where the bot is weakest. The golden set "
     "has 5 Hinglish questions. <b>Add more</b>: the test should look like the traffic.", MX, Y0 - 250, half, fs=15.5)
note(c, "watch", "June's thumbs down tick up. No release went out in June.", MX, Y0 - 420, half, fs=15.5)

# ---- 30 the KB edit
c = D.new("14 June: an edit nobody released", 5, "Security answers that give the helpline, by week")
rows = [["Week from", "Security answers", "With the helpline"]] + \
    [[str(r.from_day)[:10], f"{r.security_answers:,}", f"{r.with_helpline_pct:g}%"] for _, r in HELP.iterrows()]
tbl(c, rows, [160, 170, 170], MX, Y0, fs=14, colours={i + 1: LRED for i, r in HELP.iterrows()
                                                      if r.with_helpline_pct < 50})
x2 = MX + 540
note(c, "client", "Product tidied the lost-card article on 14 June and the helpline number fell out of it. No "
     "release, no gate run. The bot told people who'd lost their card to \"block it in the app\", and some couldn't.",
     x2, Y0, CW - 540, fs=16)
note(c, "numbers", f"<b>The code check on every answer alarmed on {ALARM['first alarm']}</b>, "
     f"{ALARM['days to notice']} days after the edit, with {ALARM['false alarms before']} false alarms all year "
     f"before it. Without monitoring: {ALARM['without monitoring']}.", x2, Y0 - 170, CW - 540, fs=16)
note(c, "fde", "Then add the lesson to the gate: a <b>knowledge-base edit is a release</b>. It gets a version, and "
     "the golden set runs against it before it goes live.", x2, Y0 - 330, CW - 540, fs=16)

# ---- 31 sampling
c = D.new("How big a sample for the judge?", 5,
           "The judge samples all ~3,300 answers a day; the days are for one category, security (~240 a day)")
rows = [list(PLAN.columns)] + [[str(v) for v in r] for r in PLAN.values.tolist()]
tbl(c, rows, [CW * 0.16, CW * 0.16, CW * 0.18, CW * 0.25, CW * 0.25], MX, Y0, fs=15.5)
note(c, "decision", "A <b>2% sample</b> costs a few dollars a month, sees a 20-point drop in a few days, and needs "
     "weeks for a 5-point one. That's fine for slow drift. Anything that must be caught the same night gets a "
     "<b>code check on 100%</b>, like the helpline.", MX, Y0 - 230, half, fs=16)
note(c, "simple", "A sample is like tasting the soup. One spoon tells you if it's badly over-salted. To notice it's "
     "a little more salty than yesterday, you need a lot of spoons, or a salt meter in the pot.",
     MX + half + 30, Y0 - 230, half, fs=16)

# ---- 32 where to improve
c = D.new("Where the bot is weakest", 5, "The judge's sample and the customers' thumbs, by category")
rows = [["Category", "Judged", "Judged pass %"]] + [[r.category, f"{r.judged:,}", f"{r.pass_pct:g}"]
                                                   for _, r in JUDGED.iterrows()]
tbl(c, rows, [180, 120, 160], MX, Y0, fs=14.5)
para(c, "<b>Thumbs down %</b>", MX + 520, Y0, half, st(16, color=NAVY))
hbars(c, MX + 520, Y0 - 30, CW - 520, [(r.category, r.pct, RED if r.pct > 4 else BLUE) for _, r in THUMBS.iterrows()],
      maxv=6, fmt="{:g}%", labw=150, fs=13, bh=18, gap=7)
note(c, "watch", "The judge without a reference is stricter than the truth (it grades about 89% pass when the bot is "
     "about 95% right). Use it for <b>trends and comparisons between categories</b>, never as the pass rate.",
     MX, Y0 - 330, half, fs=15.5)
note(c, "decision", "Two actions for the next release: more <b>Hinglish</b> golden questions (it's a fifth of traffic "
     "now), and the helpline check added to the KB editor itself.", MX + half + 30, Y0 - 330, half, fs=15.5)

# ================================================================== PART 6 · PROVE & HAND OVER
c = D.new("Five harnesses, four decisions", 6, "The slide the heads of digital and risk sign")
rows = [list(LADDER.columns)] + [[str(v) for v in r] for r in LADDER.values.tolist()]
rows[0] = ["Harness", "v1.5 friendlier", "v1.6 Haiku", "v1.7 new fees", "v1.8 Haiku, fixed", "Right"]
tbl(c, rows, [CW * 0.3, CW * 0.14, CW * 0.14, CW * 0.14, CW * 0.16, CW * 0.12], MX, Y0, fs=17,
    colours={1: LRED, 5: LGREEN})
note(c, "decision", "<b>Ship v1.7 and v1.8. Block v1.5 and v1.6.</b> Only the full gate gets all four right, and "
     "each for the right reason: v1.5 on critical questions (advice and privacy), v1.6 on deposits and Hinglish, "
     "v1.7 and v1.8 because, on their own answer key, there's no evidence they're worse.", MX, Y0 - 300, CW, fs=17)

c = D.new("The gate's report on each release", 6, "What the head of risk reads instead of 180 answers")
rows = [["Rule"] + [lab(r).split(" · ")[0] for r in WAIT]]
for i, rule in enumerate(CHECK["v1.5"]["table"].rule):
    rows.append([rule] + [("✓ " if CHECK[r]["table"].ok.iloc[i] else "✗ ") + esc(CHECK[r]["table"].value.iloc[i])
                          for r in WAIT])
rows.append(["Verdict"] + [CHECK[r]["verdict"] for r in WAIT])
tbl(c, rows, [CW * 0.24] + [CW * 0.19] * 4, MX, Y0, fs=12.5, colours={len(rows) - 1: LGREEN})
note(c, "fde", "Put this report in the release ticket. When someone asks in six months <b>why v1.6 never shipped</b>, "
     "the answer is a link, not a memory.", MX, Y0 - 400, CW, fs=16)

c = D.new("The business case", 6, "Per year: bad releases stopped, review time saved, a cheaper model shipped")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{CASE['bad releases a year, today'] - CASE['bad releases a year, with the gate']:g}",
                                  "bad releases stopped a year", GREEN),
                                 (lakh(CASE["incidents avoided ₹ a year"]), "incidents avoided", GREEN),
                                 (lakh(CASE["review time saved ₹ a year"]), "review time saved", BLUE),
                                 (lakh(CASE["net value ₹ a year"]), "net value a year", NAVY)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=38)
rows = [["", "Value"]] + [[k, rs(v) if "₹" in k else f"{v:g}"] for k, v in CASE.items()]
tbl(c, rows, [half * 0.62, half * 0.38], MX, Y0 - 140, fs=14.5)
note(c, "numbers", f"Assumptions: {AS.releases_a_year} releases a year, {AS.bad_share_without_gate:.0%} of them "
     f"harmful today; a bad one stays live {AS.days_live_before_noticed:g} days, harming {AS.harmed_share:.0%} of "
     f"{AS.conversations_a_day:,} conversations a day at {rs(AS.cost_per_harmed)} each, plus "
     f"{lakh(AS.incident_fixed_cost)} to handle; review {AS.review_hours_today:g} h → "
     f"{AS.review_hours_with_gate:g} h at {rs(AS.loaded_cost_per_hour)}/h; build {lakh(AS.build_cost)}.",
     MX + half + 30, Y0 - 140, half, fs=15)
note(c, "decision", f"Payback in about <b>{CASE['payback (months)']:g} months</b>. The gate costs "
     f"{rs(CASE['running the gate ₹ a year'])} a year to run: the model calls are dollars; the time is the support "
     "lead keeping the golden set current.", MX + half + 30, Y0 - 330, half, fs=15)

c = D.new("Hand over: who owns what", 6, "A gate is only as good as its answer key")
rows = [["Piece", "Owner", "How often"],
        ["The golden set: questions, facts, reference answers", "Support lead", "Every KB version; every complaint "
                                                                               "becomes a question"],
        ["The rules and their limits", "Heads of digital and risk", "Signed once; changed in writing"],
        ["The judge: model, rubric, calibration", "AI team", "Re-check kappa on any change"],
        ["The knowledge base and its versions", "Product team", "Each version runs the gate before going live"],
        ["Production checks and alarms", "AI team + support on call", "Every night; alarms paged"],
        ["The gate report in every release ticket", "Release manager", "Every release"]]
tbl(c, rows, [CW * 0.42, CW * 0.24, CW * 0.34], MX, Y0, fs=15)
note(c, "fde", "One line in the release process: <b>\"No gate report, no release.\"</b> Including knowledge-base "
     "edits. That line is worth more than the code.", MX, Y0 - 330, CW, fs=16)

c = D.new("The three-minute demo", 6, "What you show the heads of digital and risk (use the playground)")
bullets(c, ["<b>Overview, Decide every release:</b> five harnesses, four releases. Pause on the vibe check row.",
            "<b>Ask the bot, v1.5 on OUT-01:</b> a lovely answer with advice. Every grader's verdict.",
            "<b>v1.7 on FEE-01:</b> ₹23 passes its own answer key and fails the stale one.",
            "<b>Judge the judge:</b> untick the reference and watch it stop catching wrong numbers.",
            "<b>Release gate, v1.8:</b> SHIP, with the paired interval. Set the margin to 0: blocked by noise.",
            "<b>Production monitoring:</b> the alarm the night the helpline fell out of the article."],
        MX, Y0, CW * 0.6, st(17), num=True, gap=14)
note(c, "watch", "Let the head of risk pick a release and predict the verdict first. When the gate disagrees, open the "
     "report together. The point isn't that the gate is clever; it's that <b>the decision no longer depends on who's "
     "in the room</b>.", MX + CW * 0.63, Y0, CW * 0.37, fs=16)

c = D.new("Your portfolio piece", 6, "Put it on GitHub with these, and practise the story")
bullets(c, ["<b>README</b>: the v1.3 story, eight ways a release goes wrong, the five-harness table.",
            "<b>The golden set</b>: versioned with the KB; facts, must-never-say, behaviour, critical.",
            "<b>The judge</b>: rubric, and the calibration table with kappa.",
            "<b>The gate</b>: the signed rules, paired intervals, three runs, the report.",
            "<b>Monitoring</b>: code on 100%, a judge on 2%, the 14 June alarm."],
        MX, Y0, half, st(17), num=True)
note(c, "fde", "<b>CV lines</b><br/><br/>• Built an eval harness and release gate for a bank's help-desk bot: a "
     f"versioned {NQ}-question golden set, code graders, an LLM judge calibrated against human labels (kappa "
     f"{CAL[('sonnet', True)]['kappa']:.1f}), three runs per question and paired bootstrap intervals; right on all "
     "four pending releases where a vibe check got two.<br/><br/>• Caught a stale answer key that blocked a correct "
     "release; versioned the golden set with the knowledge base.<br/><br/>• Added production monitoring for "
     f"{len(YEAR) / 1e6:.1f} million conversations a year that caught a knowledge-base regression the same night.",
     MX + half + 30, Y0, half, fs=16, title="Put this on your CV (with your own numbers)")

c = D.new("Ten interview questions this project prepares you for", 6, "Practise answering each in under a minute")
qs = ["How do you build a golden set, and who writes it?", "Code grader or LLM judge: when each?",
      "How do you know your LLM judge is any good?", "What is kappa, and why not just agreement?",
      "95.0% vs 94.4% on 60 questions: ship?", "Why run each question more than once?",
      "What breaks an eval harness over time?", "What rules would you put in a release gate?",
      "The gate passed. What can still go wrong?", "How big a sample would you judge in production?"]
w2 = (CW - 30) / 2
for i, q in enumerate(qs):
    x = MX + (i % 2) * (w2 + 30); y = Y0 - (i // 2) * 86
    c.setFillColor(LIGHT); c.roundRect(x, y - 70, w2, 70, 8, fill=1, stroke=0)
    c.setFillColor(ROSE); c.setFont("Sans-B", 22); c.drawString(x + 16, y - 44, f"{i + 1}")
    para(c, q, x + 56, y - 14, w2 - 72, st(17))
note(c, "interview", "The answers are in this deck: slides 10, 12, 19, 20, 24, 25, 22-23, 14, 28 and 30, and 31.",
     MX, Y0 - 440, CW, fs=15)

c = D.new("Now build it", 6, "Three ways in, then two more clients")
for i, (t, b, col) in enumerate([
        ("The notebook", "Ten parts, every code line explained. Write a number checker, Cohen's kappa and the gate's "
         "not-worse rule, and find the 14 June edit in 1.2 million rows.", BLUE),
        ("The playground", "Buttons instead of code: decide every release, ask the bot and see every grader, judge "
         "the judge, run the gate, the business case, and production monitoring.", TEAL),
        ("With your key", "Add a Claude key and rerun the releases and the judge on the real models. Your numbers "
         "replace ours.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
para(c, "<b>Next in FDE Projects</b>", MX, Y0 - 230, CW, st(19, color=NAVY))
rows = [["#", "Project", "Client"], ["6", "Halve the AI Bill: cost and latency optimisation", "Learnly"],
        ["7", "Nothing Leaves the Building: on-prem AI for a regulated bank", "Sahyadri Co-operative Bank"]]
tbl(c, rows, [CW * 0.05, CW * 0.65, CW * 0.3], MX, Y0 - 262, fs=14.5)

D.save()
print(f"Wrote {OUT}: {D.n} slides")
