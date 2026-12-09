"""Project 6 deck: Halve the AI Bill (Learnly).

    python deck/p06.py [output.pdf]

Every number on the slides is computed here from the fdelab.p6 code (simulated tutor), so the deck, notebook and
playground always agree.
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

from fdelab.p6 import bill as B, golden as G, measure as M, roi, scale, tutor as T  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/output/FDE_Projects_P06_Halve_the_AI_Bill_Deck_A3.pdf"

# ------------------------------------------------------------------ numbers
DS = T.DESIGNS
D1, D6 = DS[T.TODAY], DS[T.FINAL]
LAD = M.ladder()
USD = {k: B.total(d) for k, d in DS.items()}
LAT = {k: B.latency(d) for k, d in DS.items()}
SC = {k: M.scorecard(M.run(d)) for k, d in DS.items()}
GATE = {k: M.gate(d) for k, d in DS.items()}
MON1 = B.monthly(D1)
WF = B.waterfall()
BRK = M.breaks()
BAD = {b: T.design(h, (b,)) for b, h in {"cache_date_first": "d2", "trim_no_summary": "d3", "one_small_cap": "d4",
                                         "route_by_length": "d5"}.items()}
BUSD = {b: B.total(d) for b, d in BAD.items()}
BSC = {b: M.scorecard(M.run(d)) for b, d in BAD.items()}
PAIR = M.compare_to_today(D6, "all")
CASE = roi.business_case()
AS = roi.Assumptions()
YEAR = scale.usage()
DB = scale.con(YEAR)
MONTHLY = DB.execute(scale.QUERIES["The bill by month (all requests, weighted)"]).df()
CUT = DB.execute(scale.QUERIES["Replies cut off by max_tokens, by feature"]).df()
HOURS = scale.by_hour()
TTL = scale.ttl_compare()
DAILY = scale.daily(YEAR)
ALARM = scale.alarm(YEAR)
FC = scale.forecast()
GD = pd.DataFrame(G.cases())
NQ = len(GD)
LABEL = {k: d.label for k, d in DS.items()}


def rs(v):
    """Rupees the Indian way."""
    s = f"{abs(round(v)):d}"; head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def lakh(v):
    return ("-" if v < 0 else "") + (f"₹{abs(v) / 1e7:.2f} crore" if abs(v) >= 1e7 else f"₹{abs(v) / 1e5:.1f} lakh")


def pct(k):
    return round(100 * USD[k] / USD["d1"])


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


D = Deck(OUT, "FDE Projects · Project 6 · Halve the AI Bill",
         "Cost and latency optimisation for Learnly's AI tutor",
         "FDE PROJECTS · PROJECT 6 · HALVE THE AI BILL", "Project 6")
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
    c.drawString(x0 + 24, 200 + PH * 0.6 - 44, "Claude bill · USD a month")
    top = 200 + PH * 0.6 - 80
    bh, gap = 46, 8
    maxw = w - 220
    for i, k in enumerate(DS):
        y = top - i * (bh + gap)
        ship = GATE[k]["verdict"] == "SHIP"
        c.setFillColor(colors.HexColor("#C9D3DD")); c.setFont("Sans", 13.5)
        c.drawString(x0 + 24, y - 20, LABEL[k][:24])
        bw = maxw * USD[k] / USD["d1"]
        c.setFillColor(colors.HexColor("#1E6B4E") if ship else colors.HexColor("#8B2E2E"))
        c.roundRect(x0 + 24, y - bh + 2, bw, 20, 5, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 14)
        c.drawString(x0 + 32 + bw, y - bh + 7, f"${USD[k]:,} · {GATE[k]['verdict']}")
    c.setFillColor(colors.HexColor("#06140C")); c.roundRect(x0 + 20, 214, w - 40, 86, 8, fill=1, stroke=0)
    c.setFont("Mono", 12.5); c.setFillColor(colors.HexColor("#4BE08A"))
    for i, ln in enumerate([f"golden set · {NQ} questions × 3 runs",
                            f"first word p95 {LAT['d1']['first word p95 s']} s → {LAT['d6']['first word p95 s']} s",
                            f"bill {pct('d6')}% of today · nothing cut off"]):
        c.drawString(x0 + 34, 276 - 22 * i, ln)
    c.setFillColor(AMBER); c.rect(MX + 20, PH * 0.66, 60, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17)
    c.drawString(MX + 20, PH * 0.66 + 24, "FDE PROJECTS · PROJECT 6 OF 7")
    c.setFont("Sans-B", 60); c.drawString(MX + 20, PH * 0.66 - 72, "Halve the")
    c.drawString(MX + 20, PH * 0.66 - 140, "AI Bill")
    c.setFont("Sans", 23); c.setFillColor(colors.HexColor("#C9D3DD"))
    for i, t in enumerate(["Client: Learnly, an online tutoring app", "4 million AI requests a month. $88,000 of Claude.",
                           "The same tutor for a fraction of the bill,",
                           "answers proven no worse, the first word sooner."]):
        c.drawString(MX + 20, PH * 0.66 - 190 - 30 * i, t)
    bw = (CW - 40 - 5 * 8) / 6
    for i, (s, col) in enumerate(PHASES):
        x = MX + 20 + i * (bw + 8)
        c.setFillColor(col); c.roundRect(x, 110, bw, 44, 8, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 13); c.drawCentredString(x + bw / 2, 127, "%d  %s" % (i + 1, s))
        c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 110, x + bw, 154), thickness=0)
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#8FA7C0"))
    c.drawString(MX + 20, 66, "Learnly, its people, students, traffic and every log row are invented for teaching. The "
                              "golden questions are real school work; the engineering is real.")
    c.bookmarkPage("cover"); c.addOutlineEntry("Cover", "cover", level=0)


cover()

# ================================================================== PART 1 · CLIENT CALL
c = D.new("This project in one slide", 1, "The same tutor, a fraction of the bill, proven no worse")
for i, (t, b, col) in enumerate([
        ("The ask", "\"The AI bill is our second-biggest cost after salaries. <b>Halve it.</b>\" And from academics: "
         "\"<b>Not if the answers get worse.</b>\"", NAVY),
        ("The trap", "Every lever has a shortcut that <b>looks the same</b>: a cache that never hits, a history cut "
         "that forgets, a cap that cuts answers off, a router fooled by short questions.", RED),
        ("What you build", "Six designs, <b>one lever at a time</b>, each measured on the bill, the waiting time and "
         f"{NQ} golden questions; a <b>gate</b>; and <b>nightly alarms</b> on the usage logs.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
y = Y0 - 230
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "The six parts, for this client")
y -= 26
bw = (CW - 5 * 14) / 6
desc = ["Four features, 4 million requests, $88k. Eight ways a cost cut goes wrong. The targets.",
        "How a request is billed. How caching works. The golden set and the gate.",
        "Five levers, one at a time: cache, trim, right-size, route, batch.",
        "Four shortcuts that look the same and fail. Is 97.0% worse than 98.2%?",
        "A year of usage logs. Exam season. The night the cache broke.",
        "Six designs, one table, rupees, the handover, your CV."]
for i, (s, col) in enumerate(PHASES):
    x = MX + i * (bw + 14)
    c.setFillColor(col); c.roundRect(x, y - 54, bw, 54, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 15); c.drawCentredString(x + bw / 2, y - 33, "%d %s" % (i + 1, s))
    c.setFillColor(LIGHT); c.roundRect(x, y - 160, bw, 98, 8, fill=1, stroke=0)
    para(c, desc[i], x + 12, y - 72, bw - 24, st(14.5))
note(c, "simple", "Projects 1 to 5 made AI work, and proved it. Project 6 is what happens next, at every company "
     "that succeeded: <b>the bill arrives</b>. Cutting it is easy. Cutting it without the students noticing, and "
     "keeping it cut, is the job.", MX, y - 186, CW, fs=16)

# ---- 3 meet the client
c = D.new("Meet the client: Learnly", 1, "An online tutoring app · Class 9-12, JEE and NEET · 400,000 students a month")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([("4 million", "AI requests a month", NAVY),
                                 (f"${USD['d1']:,}", f"Claude bill a month (≈ {lakh(USD['d1'] * B.USD_INR)})", RED),
                                 (f"₹{CASE['AI cost per student a month, today ₹']:g}", "AI cost per student a month",
                                  AMBER),
                                 (f"{LAT['d1']['first word p95 s']} s", "until the first word (p95)", BLUE)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
y = Y0 - 140
tbl(c, [["Who", "What they told you"],
        ["CFO, Nandini Rao", "\"The AI bill is now our second-biggest cost after salaries. Halve it.\""],
        ["Head of academics, Dr. Suresh Iyer", "\"A JEE student who gets a wrong answer the night before the exam "
                                               "doesn't come back.\""],
        ["CTO, Farhan Qureshi", "\"Students already wait two seconds for the first word. Don't make it worse.\""],
        ["Finance", "\"February and March are 1.6 times an ordinary month. Budget for it.\""],
        ["A physics teacher", "\"Half my students say 'take g = 9.8' in the first message. Does Buddy remember?\""]],
    [300, half - 300], MX, y, fs=14.5)
x2 = MX + half + 30
para(c, "<b>Learnly Buddy, the AI tutor</b>", x2, y, half, st(17, color=NAVY))
note(c, "client", "Students ask doubts in a chat, tap \"explain it more simply\", upload homework for feedback, and "
     "take practice quizzes. All four call Sonnet with a long system prompt (the persona and the syllabus), and "
     "the chat sends the whole conversation every turn.", x2, y - 34, half, fs=15.5)
note(c, "simple", "Think of a taxi meter that charges for <b>every word read and written</b>. Today the tutor reads "
     "the whole rule book and the whole conversation again, every time a student asks anything.", x2, y - 220, half,
     fs=15.5)

# ---- 4 where requests come from
c = D.new("Where the 4 million requests come from", 1, "Four features, and today's bill for each")
rows = [["Feature", "Requests a month", "Tokens in", "Tokens out", "USD a month", "USD per 1,000"]]
for _, r in MON1.iterrows():
    rows.append([r.feature, f"{int(r.requests):,}", "" if pd.isna(r["tokens in"]) else f"{int(r['tokens in']):,}",
                 "" if pd.isna(r["tokens out"]) else f"{int(r['tokens out']):,}", f"${int(r['USD a month']):,}",
                 f"${r['USD per 1,000 requests']:.2f}"])
tbl(c, rows, [CW * 0.27, CW * 0.16, CW * 0.13, CW * 0.13, CW * 0.16, CW * 0.15], MX, Y0, fs=15,
    colours={len(rows) - 1: LIGHT})
hbars(c, MX, Y0 - 280, half + 60, [(r.feature, int(r["USD a month"]), RED if i == 0 else BLUE,
                                    f"${int(r['USD a month']):,}") for i, (_, r) in enumerate(MON1.iloc[:-1].iterrows())],
      labw=230, fs=14)
note(c, "numbers", f"The doubt chat is <b>{round(100 * MON1['USD a month'][0] / USD['d1'])}%</b> of the bill. Look at "
     "the tokens: almost <b>8,800 in</b> for <b>620 out</b>. The answers aren't the problem. <b>What is sent with "
     "every question is.</b>", MX + half + 90, Y0 - 280, half - 60, fs=16)

# ---- 5 eight ways
c = D.new("Eight ways a cost cut goes wrong", 1, "Four hurt the students. Four don't save, or don't last.")
traps = [("A worse answer", "A cheaper model on a hard JEE question. Confident, wrong, the night before the exam.", RED),
         ("A cut-off answer", "max_tokens too small: the derivation stops before the answer.", RED),
         ("A forgetful tutor", "History trimmed: \"take g = 9.8\" from the first message is gone.", RED),
         ("A slower tutor", "A saving that adds a step before the first word.", RED),
         ("A cache that never hits", "The date at the top of the prompt: every request writes, none reads.", AMBER),
         ("A router fooled by length", "\"Short means easy.\" JEE questions are often short.", AMBER),
         ("Noise", "97.0% vs 98.2% on 56 questions. Worse? Or the same?", PURPLE),
         ("A cut that doesn't last", "Eight months later someone edits the prompt. The invoice shows it a month "
          "later.", PURPLE)]
for i, (t, b, col) in enumerate(traps):
    card(c, MX + (i % 4) * (w4 + 20), Y0 - (i // 4) * 190, w4, 170, t, b, col, fs=15)
note(c, "why", "The first four are why the head of academics is nervous. The last four are why most cost projects "
     "<b>save less than they promised</b>: the cut never happened, was measured on noise, or quietly came undone. "
     "This project handles all eight.", MX, Y0 - 400, CW, fs=16)

# ---- 6 discovery
c = D.new("The discovery call: ten questions before you change anything", 1, "Each answer points at a lever")
qs = [("Money", ["Which feature costs most?", "Input or output tokens?"]),
      ("Prompt", ["What is in the system prompt?", "What changes per request?"]),
      ("Chat", ["How long are chats?", "What do students say early?"]),
      ("Quality", ["What must never get worse?", "Who decides 'worse'?"]),
      ("Time", ["Who waits for what?", "What can wait an hour?"])]
w5 = (CW - 4 * 16) / 5
for i, (t, its) in enumerate(qs):
    x = MX + i * (w5 + 16)
    col = [RED, NAVY, BLUE, TEAL, PURPLE][i]
    c.setFillColor(col); c.roundRect(x, Y0 - 44, w5, 44, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + w5 / 2, Y0 - 29, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 200, w5, 146, 8, fill=1, stroke=0)
    bullets(c, its, x + 12, Y0 - 66, w5 - 24, st(15), color=col)
rows = [["Answer from Learnly", "The lever it points at"],
        ["Doubts: 65% of the bill; 8,800 tokens in, 620 out", "Input first: caching and history"],
        ["Persona + syllabus, 6,000 tokens; then the date and the student", "Cache the stable part, put what changes after"],
        ["Chats run 8+ turns; conventions said at the start (g = 9.8)", "A summary of early turns, not a cut"],
        ["Hard JEE/NEET questions must not get worse", "Route by topic and level; test hard questions on their own"],
        ["Homework feedback can take an hour; quizzes repeat", "Batch API at half price; generate quizzes once"]]
tbl(c, rows, [CW * 0.52, CW * 0.48], MX, Y0 - 230, fs=14.5)

# ---- 7 targets
c = D.new("The targets, signed before building", 1, "By the CFO, the head of academics and the CTO. Code checks them.")
rl = [("Bill", "≤ 50% of today", "the monthly bill at Learnly's traffic, all four features", RED),
      ("Quality", "not worse than today", f"all {NQ} questions (2 points), hard ones and follow-ups (5 points)", NAVY),
      ("Cut off", "none", "no reply stopped by max_tokens on the golden set", AMBER),
      ("Waiting", "≤ 1.5 s", "first word on screen, 95th percentile, doubt chat", BLUE)]
bw = (CW - 3 * 20) / 4
for i, (v, l, s, col) in enumerate(rl):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=36)
    para(c, s, MX + i * (bw + 20) + 8, Y0 - 124, bw - 16, st(14, color=GREY, alignment=1))
note(c, "decision", "\"Not worse than today\", <b>paired</b>: the same questions, three runs each, compared question "
     "by question with today's tutor. A cheaper design may lose a point or two to noise; it must not be <b>clearly"
     "</b> worse, and hard questions get their own rule because that's where cheap models slip.", MX, Y0 - 200, half,
     fs=16)
note(c, "watch", "Sign the targets <b>before</b> you see results. Otherwise the 'acceptable' quality drop always ends "
     "up being exactly what the cheapest design delivered.", MX + half + 30, Y0 - 200, half, fs=16)

# ---- 8 plan
c = D.new("The plan: six designs, one lever at a time", 1, "Free levers first, then the ones that need proof")
flow(c, MX, Y0 - 110, CW, 100, [("1. Today", RED), ("2. + Prompt\ncaching", BLUE), ("3. + Trim the\nhistory", TEAL),
                                ("4. + Right-size\nanswers", AMBER), ("5. + Route\nto Haiku", PURPLE),
                                ("6. + Batch\nand reuse", GREEN)], gap=24, fs=16)
rows = [["Design", "What changes", "Risk to quality"]] + \
    [[d.label, esc(d.what), r] for d, r in zip(DS.values(), ["(the baseline)", "none: the same text, read cheaper",
                                                             "follow-ups, if the summary drops a fact",
                                                             "long answers, if a cap is too small",
                                                             "hard questions, if the router is wrong",
                                                             "none: the same answers, later or reused"])]
tbl(c, rows, [CW * 0.2, CW * 0.55, CW * 0.25], MX, Y0 - 140, fs=13.5)

# ================================================================== PART 2 · DESIGN
c = D.new("How a request is billed", 2, "Four kinds of token, four prices (USD per million tokens)")
rows = [["Token", "Sonnet", "Haiku", "What it is"],
        ["Input, not cached", "2.00", "0.10", "everything sent fresh: prompt, history, question"],
        ["Read from the cache", "0.10", "0.01", "the start of the prompt, if it was sent in the last 5 minutes"],
        ["Written to the cache", "2.50", "0.125", "1.25 × input: the first time a cached start is sent"],
        ["Output", "10.00", "0.50", "the answer, and any thinking before it"]]
tbl(c, rows, [CW * 0.2, CW * 0.1, CW * 0.1, CW * 0.6], MX, Y0, fs=16)
r1 = T.answer(G.by_id()["MAT-M1"], D1)
r6 = T.answer(G.by_id()["MAT-M1"], DS["d2"])
codebox(c, f"""today (design 1), one medium maths doubt
  input      {r1.input_tokens:6,} × $2.00 / 1M
  output     {r1.output_tokens:6,} × $10.00 / 1M
  = ${r1.cost:.4f}

with the cache warm (design 2)
  input      {r6.input_tokens:6,} × $2.00 / 1M
  cache read {r6.cached_tokens:6,} × $0.10 / 1M
  output     {r6.output_tokens:6,} × $10.00 / 1M
  = ${r6.cost:.4f}""", MX, Y0 - 230, half, fs=13.5, title="the bill of one request")
note(c, "simple", "Output costs five times input per token, so the instinct is to shorten answers. But a doubt "
     "sends <b>fourteen times more tokens in than out</b>. The biggest line on the bill is the rule book the tutor "
     "re-reads every time.", MX + half + 30, Y0 - 230, half, fs=16)
note(c, "watch", "Haiku counts the same text as about 30% more tokens. Compare prices per <b>request</b>, not per "
     "token.", MX + half + 30, Y0 - 420, half, fs=15)

# ---- 10 anatomy
c = D.new("Anatomy of one doubt, today", 2, "What is sent with a 30-word question on turn 8 of a chat")
f0 = B.FEATURES[0]
hbars(c, MX, Y0, CW, [("Persona + syllabus (never changes)", f0.stable, BLUE, f"{f0.stable:,} tokens"),
                      ("Date, student, course", T.HEADER_TOKENS, AMBER, f"{T.HEADER_TOKENS} tokens"),
                      ("Earlier turns of the chat", f0.history_full, PURPLE, f"{f0.history_full:,} tokens"),
                      ("The question", f0.own, TEAL, f"{f0.own} tokens"),
                      ("The answer (output)", f0.out_verbose, RED, f"{f0.out_verbose} tokens")],
      labw=380, fs=16, bh=34, gap=16)
for i, (t, b, col) in enumerate([
        ("Cache it", f"The {f0.stable:,} tokens that never change: read at a twentieth of the price.", BLUE),
        ("Summarise it", "Earlier turns: a short summary plus the last 6 turns, not all of them.", PURPLE),
        ("Right-size it", "Ask for concise answers; cap each feature at what it needs.", RED)]):
    card(c, MX + i * (w3 + 20), Y0 - 290, w3, 150, t, b, col, fs=16)
note(c, "fde", "Draw this bar for every feature on day one. It tells you which lever is worth the most, and it's "
     "the slide that gets the CFO to sign the plan.", MX, Y0 - 470, CW, fs=16)

# ---- 11 caching
c = D.new("How prompt caching works", 2, "An exact match on the start of the prompt, kept for 5 minutes after its last use")
codebox(c, """client.messages.create(
  model=..., max_tokens=1200,
  system=[
    {"type": "text", "text": PERSONA},
    {"type": "text", "text": SYLLABUS["maths"],
     "cache_control": {"type": "ephemeral"}},   # cached up to here
    {"type": "text", "text": "Today is 2027-02-14. Aarav, JEE"},
  ],
  messages=[...summary + last 6 turns..., question])""", MX, Y0, half + 40, fs=12.5, title="the layout")
bullets(c, ["<b>The start must match exactly</b>, byte for byte, up to the cache point.",
            "<b>First request</b>: writes the cache at 1.25 × the input price.",
            "<b>Every request within 5 minutes</b>: reads it at a twentieth of the price (Sonnet: $0.10 vs $2.00 per million),"
            " and the first word comes sooner.",
            "<b>Each read resets the 5 minutes</b>. A 1-hour cache costs 2 × to write.",
            "The response's <b>usage</b> reports cache reads and writes: that's how you know it works."],
        MX + half + 70, Y0, half - 70, st(16))
note(c, "simple", "Like a teacher who has already read the textbook this morning. Ask a question within five minutes "
     "and they answer straight away; wait an hour and they read the whole book again. <b>But change one word on the "
     "first page</b>, and to them it's a different book.", MX, Y0 - 330, CW, fs=17)

# ---- 12 architecture
c = D.new("The architecture we ship", 2, "Five levers in one request path, and the logs that keep them honest")
flow(c, MX, Y0 - 70, CW, 70, [("Stable prompt\n(cached)", BLUE), ("What changes\n(after it)", AMBER),
                              ("Summary +\nlast 6 turns", PURPLE), ("Router:\ntopic + level", TEAL),
                              ("Concise,\ncap per feature", RED), ("Batch +\nquiz bank", GREEN)], gap=22, fs=14)
para(c, "<b>Around it</b>: a golden set and a gate for every change, and usage logs with nightly alarms on the cache "
     "hit rate, the cost per 1,000 requests and cut-off replies.", MX, Y0 - 100, CW, st(16, color=PURPLE))
for i, (t, b, col) in enumerate([
        ("Haiku for easy and medium", "Unless the question touches a hard topic (integrals, projectiles, isomers…) "
         "or is a follow-up. Hard questions stay on Sonnet.", TEAL),
        ("Caps per feature", "Doubt 1,200 · explain 900 · homework 900 · quiz 3,000: each above its longest good "
         "answer.", RED),
        ("Batch and reuse", f"Homework feedback through the Batch API (half price, within the hour). "
         f"{B.QUIZ_BANK:,} quiz questions generated once, served from the database.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0 - 150, w3, 180, t, b, col, fs=15)
note(c, "why", "None of these needs a new model or a new vendor. They are <b>how you call</b> the model. That's why "
     "they're the first thing an FDE checks when the bill is a problem.", MX, Y0 - 360, CW, fs=17)

# ---- 13 golden set
c = D.new("The golden set: 56 questions", 2, "Real school questions with checked answers; the grader reads the last 'Answer:' line")
counts = GD[GD.kind != "followup"].groupby(["subject", "level"]).size().unstack()[list(G.LEVELS)]
rows = [["Subject"] + list(G.LEVELS) + ["long derivations"]] + \
    [[s] + [int(counts.loc[s, lv]) for lv in G.LEVELS] + [int(GD[(GD.subject == s) & GD.long.astype(bool)].shape[0])]
     for s in G.SUBJECTS] + [["follow-ups", "", "8 (medium)", "", ""]]
tbl(c, rows, [160, 90, 120, 90, 170], MX, Y0, fs=15)
hc = G.by_id()["MAT-H1"]
codebox(c, f"""id:       {hc['id']}  (maths, hard, JEE)
question: {hc['question'][:34]}
          {hc['question'][34:]}
answer:   {G.ANSWER_TEXT[hc['id']]}
grader:   the last line starting 'Answer:'
          must match {hc['answers'][0]}
no Answer line (cut off) = wrong""", MX + 660, Y0, CW - 660, fs=13, title="one golden question")
note(c, "fde", "Follow-ups are the questions trimming breaks: the key fact (\"take g = 9.8\", \"we use π = 22/7\") is "
     "said in the <b>first</b> message, then seven more turns, then the question. Write them from real chats.",
     MX, Y0 - 300, half, fs=16)
note(c, "watch", "Hard questions are only 16 of 56. A 1-point overall drop can hide a 10-point drop on hard ones. "
     "That's why hard questions get <b>their own rule</b>.", MX + half + 30, Y0 - 300, half, fs=16)

# ---- 14 gate
c = D.new("The gate: six rules, run by code", 2, "Every design, 56 questions × 3 runs, paired with today")
rows = [["Rule", "Measured how", "Limit"]] + [[r.rule, {0: "paired with today over all 56 × 3",
                                                      1: "paired over the hard questions",
                                                      2: "paired over the 8 follow-ups",
                                                      3: "stop_reason = max_tokens",
                                                      4: "doubt chat, simulated over 20,000 requests",
                                                      5: "four features at Learnly's traffic"}[i], r.limit]
                                              for i, r in GATE["d6"]["table"].iterrows()]
tbl(c, rows, [CW * 0.38, CW * 0.36, CW * 0.26], MX, Y0, fs=15.5)
note(c, "decision", "Each quality rule asks two things: is it <b>more</b> than the limit worse, and is it <b>clearly"
     "</b> worse (every one of the 95% interval's values below zero)? With 56 questions the interval is a few points "
     "wide; the limit sets how much noise you accept.", MX, Y0 - 330, half, fs=16)
note(c, "simple", "Like swapping a branded medicine for a generic. It doesn't have to be better. It must be the "
     "same for the patients who matter most, and cheaper. And you decide what \"the same\" means before the trial.",
     MX + half + 30, Y0 - 330, half, fs=16)

# ================================================================== PART 3 · BUILD
c = D.new("Design 2: prompt caching", 3, "The same 6,000 tokens, read at a twentieth of the price")
rows = [["", "1. Today", "2. + Prompt caching"],
        ["USD a month", f"${USD['d1']:,}", f"${USD['d2']:,}"],
        ["% of today", "100%", f"{pct('d2')}%"],
        ["First word p50 / p95", f"{LAT['d1']['first word p50 s']} / {LAT['d1']['first word p95 s']} s",
         f"{LAT['d2']['first word p50 s']} / {LAT['d2']['first word p95 s']} s"],
        ["Pass % (golden set)", SC["d1"]["pass %"], SC["d2"]["pass %"]],
        ["Gate", GATE["d1"]["verdict"], GATE["d2"]["verdict"] + " (bill over 50%)"]]
tbl(c, rows, [half * 0.4, half * 0.3, half * 0.3], MX, Y0, fs=16, colours={1: LGREEN})
note(c, "numbers", f"Caching alone takes <b>${int(WF.iloc[0]['saves USD a month']):,}</b> a month off the bill, more "
     "than every other lever together, and <b>doesn't change a word</b> of any answer. The first word comes sooner "
     "because the model doesn't re-read the syllabus.", MX + half + 30, Y0, half, fs=16)
note(c, "watch", f"In the usage logs, a cache hit rate of about {TTL['hit rate %'][0]:g}% over the day; at 3 am it "
     f"falls to about {HOURS['hit rate %'][3]:g}% (few students, 48 prompt variants). Part 5 decides whether a "
     "1-hour cache is worth it.", MX + half + 30, Y0 - 200, half, fs=16)
note(c, "fde", "Free on quality, so it goes <b>first</b>. But it's still a change: it goes through the gate like any "
     "other.", MX, Y0 - 320, half, fs=16)

# ---- 16 trim
fup = G.by_id()["FUP-1"]
rr = {n: T.answer(fup, d) for n, d in [("full", DS["d2"]), ("last 6", BAD["trim_no_summary"]), ("summary", DS["d3"])]}
c = D.new("Design 3: trim the history, keep a summary", 3, "A Haiku summary of the early turns + the last 6 turns")
codebox(c, f"""turn 1  student: {fup['history'][0][1][:60]}
        …{len(fup['history']) // 2 - 1} more turns about other questions…
now     student: {fup['question'][:62]}""", MX, Y0, CW, fs=13.5, title=f"a follow-up ({fup['id']})")
rows = [["History sent", "Fresh tokens in", "Answer line", "Verdict"]] + \
    [[n, f"{r.input_tokens:,}", r.text.splitlines()[-1], "RIGHT" if r.right else "WRONG"] for n, r in rr.items()]
tbl(c, rows, [CW * 0.2, CW * 0.2, CW * 0.4, CW * 0.2], MX, Y0 - 130, fs=16, colours={2: LRED})
note(c, "numbers", f"Over Learnly's traffic the summary keeps about {round(100 * B.HISTORY_KEEP['summary'])}% of the "
     f"history tokens: the bill falls to <b>${USD['d3']:,} ({pct('d3')}% of today)</b>, and the first word p95 to "
     f"<b>{LAT['d3']['first word p95 s']} s</b>. Follow-ups: {SC['d3']['follow-up pass %']:g}%.", MX, Y0 - 330, half,
     fs=16)
note(c, "decision", "The summary is written by Haiku <b>once every few turns</b>, not on every request, and it's "
     "told to keep the student's conventions, goals and names. Its cost is in the bill above.", MX + half + 30,
     Y0 - 330, half, fs=16)

# ---- 17 right-size
c = D.new("Design 4: right-size the answers", 3, "Ask for concise answers; cap each feature above its longest good answer")
rows = [["Feature", "Tokens out today", "Concise", "max_tokens"]] + \
    [[f.label, f.out_verbose, f.out_concise, f"{f.cap:,}"] for f in B.FEATURES]
tbl(c, rows, [CW * 0.2, CW * 0.13, CW * 0.1, CW * 0.1], MX, Y0, fs=16)
note(c, "numbers", f"The bill: <b>${USD['d4']:,} ({pct('d4')}% of today)</b>. The last word arrives sooner too: p50 "
     f"{LAT['d3']['last word p50 s']} s → {LAT['d4']['last word p50 s']} s. Pass rate unchanged "
     f"({SC['d4']['pass %']:g}%), nothing cut off.", MX + CW * 0.56, Y0, CW * 0.44, fs=16)
note(c, "watch", "Concise isn't the same as short. A JEE derivation still needs its steps; the cap is for the "
     "runaway answer, not the normal one. Watch <b>stop_reason</b>: if it's max_tokens, the student got no answer.",
     MX + CW * 0.56, Y0 - 180, CW * 0.44, fs=16)
note(c, "fde", "Set each cap from data: the longest <b>good</b> answer for that feature on the golden set and in the "
     "logs, plus a margin. Then alarm on cut-off replies in production.", MX, Y0 - 250, CW * 0.53, fs=16)

# ---- 18 route
c = D.new("Design 5: route to Haiku, by what the question needs", 3, "Easy and medium to Haiku; hard, hard topics and follow-ups to Sonnet")
rows = [["Level", "Share of doubts", "Share to Haiku", "Haiku pass (sim.)", "Sonnet pass (sim.)"]] + \
    [[lv, f"{B.LEVEL_MIX[lv]:.0%}", f"{B.HAIKU_SHARE['topic'][lv]:.0%}", f"{T.BASE_PASS['haiku'][lv]:.0%}",
      f"{T.BASE_PASS['sonnet'][lv]:.0%}"] for lv in G.LEVELS]
tbl(c, rows, [CW * 0.1, CW * 0.13, CW * 0.13, CW * 0.13, CW * 0.13], MX, Y0, fs=16)
codebox(c, "def route(question):\n    if question.level == 'hard': return 'sonnet'\n"
        "    if question.is_follow_up:    return 'sonnet'\n    if any(t in question.text for t in HARD_TOPICS):\n"
        "        return 'sonnet'\n    return 'haiku'", MX, Y0 - 200, CW * 0.6, fs=14, title="the router (the level comes "
        "from the syllabus tag)")
note(c, "numbers", f"<b>${USD['d5']:,} a month ({pct('d5')}% of today)</b>. Pass {SC['d5']['pass %']:g}% vs "
     f"{SC['d1']['pass %']:g}% today; hard questions {SC['d5']['hard pass %']:g}% (unchanged), follow-ups "
     f"{SC['d5']['follow-up pass %']:g}%. First word p95 {LAT['d5']['first word p95 s']} s: Haiku is faster.",
     MX + CW * 0.65, Y0, CW * 0.35, fs=16)
note(c, "watch", "The router's mix drifts: a new syllabus, a new course. Log the model per request and alarm when "
     "the Haiku share moves.", MX + CW * 0.65, Y0 - 230, CW * 0.35, fs=16)

# ---- 19 batch
c = D.new("Design 6: batch and reuse", 3, "What doesn't need an answer this second shouldn't pay for one")
rows = [["Feature", "Before (design 5)", "After (design 6)", "How"]]
for f in B.FEATURES[2:]:
    a, b = B.feature_cost(f, DS["d5"]), B.feature_cost(f, DS["d6"])
    rows.append([f.label, f"${a['USD a month']:,}", f"${b['USD a month']:,}",
                 "Batch API: half price, back within the hour" if f.key == "homework" else
                 f"{B.QUIZ_BANK:,} questions generated once in a batch, served from the DB"])
tbl(c, rows, [CW * 0.18, CW * 0.15, CW * 0.15, CW * 0.52], MX, Y0, fs=16)
note(c, "numbers", f"The final design: <b>${USD['d6']:,} a month, {pct('d6')}% of today</b>. Same answers as design "
     "5, because the same model writes them; only when and how often changes.", MX, Y0 - 170, half, fs=16)
note(c, "client", "\"Homework feedback within the hour is fine. Students upload at night and read it in the "
     "morning.\" Ask the people who use it, not the people who built it: the answer is usually yes.",
     MX + half + 30, Y0 - 170, half, fs=16)

# ---- 20 waterfall
c = D.new("What each step takes off the bill", 3, "USD a month, at Learnly's traffic")
hbars(c, MX, Y0, CW * 0.65, [(r.step, int(r["saves USD a month"]), [BLUE, TEAL, AMBER, PURPLE, GREEN][i],
                              f"−${int(r['saves USD a month']):,}") for i, (_, r) in enumerate(WF.iterrows())],
      labw=300, fs=16, bh=40, gap=20)
big_number(c, MX + CW * 0.7, Y0, CW * 0.3, f"${USD['d1'] - USD['d6']:,}", "saved a month", GREEN)
big_number(c, MX + CW * 0.7, Y0 - 140, CW * 0.3, f"{100 - pct('d6')}%", "off the bill", GREEN)
note(c, "decision", "The order matters. <b>Free levers first</b> (caching, trimming with a summary): they can't hurt "
     "an answer. Then the ones that can (right-sizing, routing), each proven on the golden set. Then the ones that "
     "only change when (batch, reuse).", MX, Y0 - 330, CW, fs=17)

# ================================================================== PART 4 · REAL-WORLD MESS
c = D.new("The cache that never hit", 4, "The first attempt at caching made the bill bigger")
codebox(c, """system=[
  {"text": "Today is 2027-02-14 19:42. Aarav, JEE"},
  {"text": PERSONA + SYLLABUS,
   "cache_control": {"type": "ephemeral"}},
]""", MX, Y0, half, fs=12.5, title="first attempt: the date first")
codebox(c, """system=[
  {"text": PERSONA + SYLLABUS,
   "cache_control": {"type": "ephemeral"}},
  {"text": "Today is 2027-02-14 19:42. Aarav, JEE"},
]""", MX + half + 30, Y0, half, fs=12.5, title="fixed: stable first")
b = BAD["cache_date_first"]
rows = [["", "No cache", "Date first", "Stable first"],
        ["USD a month", f"${USD['d1']:,}", f"${BUSD['cache_date_first']:,}", f"${USD['d2']:,}"],
        ["First word p95", f"{LAT['d1']['first word p95 s']} s", f"{B.latency(b)['first word p95 s']} s",
         f"{LAT['d2']['first word p95 s']} s"],
        ["Cache reads", "-", "none", "most requests"]]
tbl(c, rows, [CW * 0.25, CW * 0.2, CW * 0.2, CW * 0.2], MX, Y0 - 200, fs=16, colours={1: LRED})
note(c, "watch", "Nothing errors. Every answer is still right. The response's usage shows <b>cache_creation_input_"
     "tokens</b> on every request and <b>cache_read_input_tokens = 0</b>. If nobody reads those two numbers, the "
     f"'optimisation' costs ${BUSD['cache_date_first'] - USD['d1']:,} a month more than doing nothing.", MX,
     Y0 - 360, CW, fs=16)

# ---- 22 trim without summary
c = D.new("Trim without a summary", 4, "Keep the last 6 turns and drop the rest")
s_bad, s_ok = BSC["trim_no_summary"], SC["d3"]
rows = [["", "Last 6 turns only", "Summary + last 6"],
        ["USD a month", f"${BUSD['trim_no_summary']:,}", f"${USD['d3']:,}"],
        ["Pass % (all)", s_bad["pass %"], s_ok["pass %"]],
        ["Follow-ups pass %", s_bad["follow-up pass %"], s_ok["follow-up pass %"]],
        ["Gate", "BLOCK", GATE["d3"]["verdict"]]]
tbl(c, rows, [half * 0.4, half * 0.3, half * 0.3], MX, Y0, fs=16, colours={3: LRED})
note(c, "numbers", f"The shortcut saves <b>${USD['d3'] - BUSD['trim_no_summary']:,} a month</b> more than the "
     f"summary, and follow-ups fall from {s_ok['follow-up pass %']:g}% to {s_bad['follow-up pass %']:g}%. The student "
     "said \"take g = 9.8\" in turn 1; the tutor quietly uses 10.", MX + half + 30, Y0, half, fs=16)
note(c, "why", "A blanket pass rate hides this: overall it's 'only' "
     f"{round(s_ok['pass %'] - s_bad['pass %'], 1)} points. Follow-ups are 8 of 56 questions, and a big share of "
     "real chats. That's why they have <b>their own rule</b>.", MX, Y0 - 250, CW, fs=16)

# ---- 23 one cap
c = D.new("One max_tokens of 300 for everything", 4, "Copied from the 'explain simply' feature")
hr = T.answer(G.by_id()["MAT-H1"], BAD["one_small_cap"])
codebox(c, f"""question: {G.by_id()['MAT-H1']['question']}
stop_reason: {hr.stop_reason}   output tokens: {hr.output_tokens}
{hr.text[-160:]}
                 ← no 'Answer:' line""", MX, Y0, half, fs=13.5, title="a hard JEE question, cap 300")
s_bad = BSC["one_small_cap"]
rows = [["", "Cap 300", "Caps per feature"],
        ["USD a month", f"${BUSD['one_small_cap']:,}", f"${USD['d4']:,}"],
        ["Pass % (all)", s_bad["pass %"], SC["d4"]["pass %"]],
        ["Hard pass %", s_bad["hard pass %"], SC["d4"]["hard pass %"]],
        ["Cut off", s_bad["cut off"], SC["d4"]["cut off"]]]
tbl(c, rows, [half * 0.4, half * 0.3, half * 0.3], MX + half + 30, Y0, fs=16, colours={3: LRED, 4: LRED})
note(c, "watch", "A student who gets half a derivation gets <b>no answer</b>, and often asks again: the saving is "
     "partly eaten by retries. The cheap reply that never arrives is the most expensive one.", MX, Y0 - 300, CW, fs=16)

# ---- 24 route by length
c = D.new("Route by question length", 4, "\"Short questions are easy.\" JEE questions are often short.")
rows = [["Question", "Level", "Characters", "By length", "By topic"]]
for qid in ["MAT-H1", "PHY-H2", "CHE-H1", "MAT-E1", "BIO-M1"]:
    q = G.by_id()[qid]
    rows.append([esc(q["question"][:58]) + ("…" if len(q["question"]) > 58 else ""), q["level"], len(q["question"]),
                 T.route(q, "length"), T.route(q, "topic")])
tbl(c, rows, [CW * 0.52, CW * 0.1, CW * 0.12, CW * 0.13, CW * 0.13], MX, Y0, fs=14.5)
s_bad = BSC["route_by_length"]
note(c, "numbers", f"By length: <b>${BUSD['route_by_length']:,}</b> a month, hard questions <b>"
     f"{s_bad['hard pass %']:g}%</b>. By topic: ${USD['d5']:,}, hard questions {SC['d5']['hard pass %']:g}%. "
     f"The cheaper router saves ${USD['d5'] - BUSD['route_by_length']:,} a month and costs JEE students "
     f"{round(SC['d5']['hard pass %'] - s_bad['hard pass %'], 1)} points.", MX, Y0 - 270, half, fs=16)
note(c, "fde", "Route by something that <b>means</b> difficulty (the syllabus level, a list of hard topics, whether "
     "it's a follow-up), never by something that's merely easy to measure. Then prove it on the hard questions.",
     MX + half + 30, Y0 - 270, half, fs=16)

# ---- 25 noise
c = D.new(f"Is {SC['d6']['pass %']:.1f}% worse than {SC['d1']['pass %']:.1f}%?", 4, "Pair the questions; decide with the interval")
rows = [["Design", "Pass %", "95% interval", "Hard %", "Follow-ups %"]] + \
    [[LABEL[k], SC[k]["pass %"], SC[k]["95% interval"], SC[k]["hard pass %"], SC[k]["follow-up pass %"]] for k in DS]
tbl(c, rows, [CW * 0.25, CW * 0.1, CW * 0.14, CW * 0.1, CW * 0.12], MX, Y0, fs=15)
note(c, "numbers", f"Design 6 vs today, paired question by question: <b>{PAIR['difference']:+g} points</b> (95% "
     f"interval {PAIR['low']:+g} to {PAIR['high']:+g}). {PAIR['worse']} questions worse, {PAIR['better']} better, "
     f"{PAIR['same']} the same. Inside the 2-point limit and not clearly worse.", MX + CW * 0.74, Y0, CW * 0.26, fs=15)
note(c, "decision", "The head of academics agreed to 2 points <b>before</b> seeing this. Without that, every "
     "meeting about the 1.2 points would end differently depending on who was in the room.", MX, Y0 - 330, half, fs=16)
note(c, "simple", "Two coins that land heads 98 and 97 times in 100 are probably the same coin. To prove a 1-point "
     "difference you'd need thousands of questions. The gate asks the question a small test can answer: <b>is it "
     "clearly worse?</b>", MX + half + 30, Y0 - 330, half, fs=16)

# ---- 26 the gate on design 6
c = D.new("The gate on design 6, rule by rule", 4, "Every rule, its number, its limit")
rows = [["Rule", "Value", "Limit", ""]] + [[r.rule, r.value, r.limit, "✓" if r.ok else "✗"]
                                          for _, r in GATE["d6"]["table"].iterrows()]
tbl(c, rows, [CW * 0.42, CW * 0.2, CW * 0.3, CW * 0.08], MX, Y0, fs=17)
rows = [["Shortcut", "USD a month", "Gate fails on"]] + \
    [[r.shortcut, f"${int(r['USD a month']):,}", r.gate.replace("BLOCK: ", "")] for _, r in BRK.iterrows()]
tbl(c, rows, [CW * 0.25, CW * 0.12, CW * 0.63], MX, Y0 - 300, fs=14)

# ================================================================== PART 5 · SCALE
c = D.new("A year of usage logs: 1.2 million rows", 5, "Simulated 2027 · every row as the API reports it · DuckDB")
codebox(c, "\n".join(ln.strip() for ln in scale.QUERIES["The bill by month (all requests, weighted)"].strip()
                          .replace(", CAST", ",\n CAST").replace(", round", ",\n round").splitlines()), MX, Y0, half, fs=12,
        title="the monthly review")
rows = [["Month", "Requests", "USD", "USD per 1,000"]] + \
    [[int(r.month), f"{int(r.requests):,}", f"{int(r.usd):,}", f"{r.usd_per_1000:g}"] for _, r in MONTHLY.iterrows()]
tbl(c, rows, [80, 160, 120, 150], MX + half + 30, Y0, fs=13.5,
    colours={i + 1: LRED for i, r in MONTHLY.iterrows() if r.usd_per_1000 > 5})
note(c, "numbers", f"{len(YEAR):,} rows, a 1-in-40 sample of about {YEAR.weight.sum() / 1e6:.0f} million requests "
     "(each row carries its weight). The new design went live on 15 January: January is half old, half new. "
     "<b>And September is twice the cost per 1,000 of any other month.</b>", MX, Y0 - 230, half, fs=16)
note(c, "watch", "February and March are 1.5-1.6 × an ordinary month (board exams, JEE Main). Budget by month, not "
     "by twelfths.", MX, Y0 - 410, half, fs=15.5)

# ---- 28 forecast
c = D.new("Exam season: the budget finance asked for", 5, "The 2027 bill month by month, old design vs new (USD)")
mx = int(FC["old design USD"].max())
bx, bwid, y = MX + 170, CW * 0.62 - 170 - 230, Y0
for _, r in FC.iterrows():
    c.setFillColor(colors.HexColor("#1D2731")); c.setFont("Sans", 13.5)
    c.drawString(MX, y - 15, f"Month {int(r.month)} · × {r['traffic × usual']:g}")
    c.setFillColor(LRED); c.roundRect(bx, y - 22, bwid * r["old design USD"] / mx, 22, 4, fill=1, stroke=0)
    c.setFillColor(GREEN); c.roundRect(bx, y - 22, bwid * r["new design USD"] / mx, 22, 4, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#1D2731")); c.setFont("Sans-B", 13.5)
    c.drawString(bx + bwid + 12, y - 15, f"${int(r['old design USD']):,} → ${int(r['new design USD']):,}")
    y -= 30
para(c, "<font color='#B83A3A'>■</font> old design   <font color='#2E8B57'>■</font> new design", MX, y - 6, 400,
     st(14))
big_number(c, MX + CW * 0.66, Y0, CW * 0.34, lakh(CASE["bill today ₹ a year"]), "a year, old design", RED)
big_number(c, MX + CW * 0.66, Y0 - 140, CW * 0.34, lakh(CASE["bill with the new design ₹ a year"]),
           "a year, new design", GREEN)
note(c, "fde", "Give finance the month-by-month line, not the annual total: February's bill is what they "
     "have to approve.", MX + CW * 0.66, Y0 - 300, CW * 0.34, fs=15.5)

# ---- 29 cache through the day
c = D.new("The cache through the day", 5, "A cached start lives 5 minutes after its last use · 48 prompt variants")
hbars(c, MX, Y0, CW * 0.55, [(f"{int(r.hour):02d}:00 · {int(r['chat requests']):,}/h", r["hit rate %"],
                              RED if r["hit rate %"] < 80 else BLUE, f"{r['hit rate %']:g}%")
                             for _, r in HOURS.iterrows() if r.hour % 2 == 0], maxv=100, labw=220, fs=13, bh=18,
      gap=7)
rows = [list(TTL.columns)] + [[str(v) for v in r] for r in TTL.values.tolist()]
tbl(c, rows, [CW * 0.11, CW * 0.09, CW * 0.08, CW * 0.12], MX + CW * 0.6, Y0, fs=13.5)
note(c, "decision", "At night each variant is used less than once every 5 minutes, so the cache goes cold. A "
     "<b>1-hour cache</b> costs 2 × to write instead of 1.25 ×, and here it's cheaper overall: "
     f"${int(TTL.iloc[1, 3])} a day for the stable prompt instead of ${int(TTL.iloc[0, 3])}.", MX + CW * 0.6,
     Y0 - 140, CW * 0.4, fs=15.5)
note(c, "watch", "More variants (a new language, a new course) means fewer hits per variant. Keep the cached part "
     "<b>shared</b>: one syllabus per subject, not per student or per class.", MX + CW * 0.6, Y0 - 320, CW * 0.4,
     fs=15.5)

# ---- 30 the cache broke
c = D.new("3 September: the night the cache broke", 5, "Chat cost per 1,000 requests and cache hit rate, by day")
win = DAILY.loc["2027-08-29":"2027-09-08"]
rows = [["Date", "USD per 1,000", "Cache hit %"]] + [[str(i)[:10], f"{r['USD per 1,000']:g}", f"{r['hit %']:g}"]
                                                     for i, r in win.iterrows()]
tbl(c, rows, [160, 150, 140], MX, Y0, fs=14, colours={i + 1: LRED for i, (_, r) in enumerate(win.iterrows())
                                                      if r["hit %"] < 50})
x2 = MX + 500
note(c, "client", "A product manager added \"Today is …\" to the top of the system prompt, so the tutor could "
     "answer \"how many days to my exam?\". A good idea, in the wrong place. Every answer was still right.", x2, Y0,
     CW - 500, fs=16)
note(c, "numbers", f"<b>The nightly alarm on the cache hit rate fired on {ALARM['first alarm']}</b>, the same day, "
     f"with {ALARM['false alarms before']} false alarms all year before it (without the 5-point floor: "
     f"{scale.alarm(YEAR, 4, 0)['false alarms before']}). Chat cost per 1,000 went from "
     f"${ALARM['chat USD per 1,000 before']:g} to ${ALARM['while broken']:g}: about ${ALARM['extra USD a day']:,} a "
     f"day. Without an alarm: {ALARM['without an alarm']}.", x2, Y0 - 160, CW - 500, fs=16)
note(c, "fde", "Then fix the cause, not just the prompt: the date goes <b>after</b> the cache point, and a test in "
     "CI fails any change that puts something variable above it.", x2, Y0 - 340, CW - 500, fs=16)

# ---- 31 what to alarm on
c = D.new("What to watch every night", 5, "Five numbers from the usage logs keep the bill down")
rows = [["Number", "Normal", "Alarm when", "Catches"],
        ["Cache hit rate (chat)", "≈ 99% by day", "k standard errors below the last 28 days", "a variable above the "
                                                                                             "cache point"],
        ["USD per 1,000 requests, by feature", "chat ≈ $2.9", "20% above the last 28 days", "anything that costs more"],
        ["Share of doubts to Haiku", "≈ 53%", "moves by 10 points", "a router change, a new course"],
        ["Replies cut off by max_tokens", f"quiz {CUT.cut_pct[0]:g}%, doubt {CUT[CUT.feature == 'doubt'].cut_pct.iloc[0]:g}%",
         "doubles", "a cap too small for new content"],
        ["First word p95", f"{LAT['d6']['first word p95 s']} s", "above 1.5 s", "a slower model, a cold cache"]]
tbl(c, rows, [CW * 0.26, CW * 0.16, CW * 0.3, CW * 0.28], MX, Y0, fs=15)
note(c, "numbers", f"In production some replies are cut off after all ({CUT.cut_off.sum():,} sampled rows, mostly "
     "quizzes on long topics). The golden set didn't catch them: it isn't the whole syllabus. The alarm is how you "
     "learn which caps to raise.", MX, Y0 - 320, half, fs=16)
note(c, "simple", "The bill is like an electricity meter. Reading it once a month tells you that something was left "
     "on. Reading it every night tells you <b>which night, and what</b>.", MX + half + 30, Y0 - 320, half, fs=16)

# ================================================================== PART 6 · PROVE & HAND OVER
c = D.new("Six designs, one table", 6, "The slide the CFO, the head of academics and the CTO sign")
rows = [["Design", "USD a month", "vs today", "Pass %", "Hard %", "Follow-ups %", "Cut off", "First word p95", "Gate"]]
for _, r in LAD.iterrows():
    rows.append([r.design, f"${int(r['USD a month']):,}", f"{int(r['vs today %'])}%", r["pass %"], r["hard pass %"],
                 r["follow-up pass %"], int(r["cut off"]), f"{r['first word p95 s']} s", r.gate])
tbl(c, rows, [CW * 0.2, CW * 0.11, CW * 0.08, CW * 0.08, CW * 0.08, CW * 0.11, CW * 0.08, CW * 0.13, CW * 0.13], MX,
    Y0, fs=16, colours={6: LGREEN})
note(c, "decision", "Ship design 6. Each design between is a <b>safe stopping point</b>: if routing worries the head "
     "of academics, design 4 already meets every target at a third of today's bill.", MX, Y0 - 330, half, fs=16)
note(c, "numbers", f"From ${USD['d1']:,} to <b>${USD['d6']:,} a month</b>; first word p95 "
     f"{LAT['d1']['first word p95 s']} s → <b>{LAT['d6']['first word p95 s']} s</b>; pass "
     f"{SC['d1']['pass %']:g}% → {SC['d6']['pass %']:g}% (not clearly worse), hard and follow-ups unchanged.",
     MX + half + 30, Y0 - 330, half, fs=16)

# ---- 33 business case
c = D.new("The business case", 6, "Per year, at 2027's traffic (exam season included)")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(lakh(CASE["saved ₹ a year"]), "saved a year", GREEN),
                                 (f"{CASE['payback (days)']} days", f"payback on a {lakh(AS.build_cost)} build", BLUE),
                                 (f"₹{CASE['AI cost per student a month, today ₹']:g} → "
                                  f"₹{CASE['AI cost per student a month, new ₹']:g}", "AI cost per student a month",
                                  TEAL),
                                 (lakh(CASE["running the checks ₹ a year"]), "a year to run the checks", AMBER)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=34)
rows = [["", "₹ a year"]] + [[k, rs(v) if "₹" in k and "student" not in k else v] for k, v in CASE.items()
                             if "per student" not in k and "payback" not in k]
tbl(c, rows, [half * 0.62, half * 0.38], MX, Y0 - 150, fs=15)
rows = [["Assumption", "Value", "Why"]] + [[a["assumption"], a["value"], a["why"]] for a in roi.assumptions_table()]
tbl(c, rows, [half * 0.42, half * 0.18, half * 0.4], MX + half + 30, Y0 - 150, fs=12.5)

# ---- 34 hand over
c = D.new("Hand over: who owns what", 6, "A bill stays down only while someone watches it")
rows = [["What", "Owner", "How often"],
        ["The targets (bill, quality, waiting time)", "CFO, head of academics, CTO", "Signed once; changed in writing"],
        ["The golden set (56, growing)", "Head of academics' team", "Every wrong answer reported becomes a question"],
        ["The prompt layout: what is cached, what comes after", "AI team", "CI test on every prompt change"],
        ["Router topics and caps per feature", "AI team + subject leads", "Reviewed each new course or syllabus"],
        ["The nightly alarms (cache, $/1,000, Haiku share, cut-offs)", "AI team on call", "Every night"],
        ["The monthly forecast for finance", "Finance + AI team", "Monthly, from the usage logs"]]
tbl(c, rows, [CW * 0.44, CW * 0.26, CW * 0.3], MX, Y0, fs=15)
note(c, "fde", "One line in the release process: <b>\"No gate report, no prompt change.\"</b> Including a one-line "
     "date added to the top of the prompt.", MX, Y0 - 330, CW, fs=16)

# ---- 35 demo
c = D.new("The three-minute demo", 6, "What you show the CFO, the head of academics and the CTO (use the playground)")
bullets(c, ["<b>Overview, Compare every design:</b> six rows. Pause on design 2: cheaper, still blocked.",
            "<b>Ask the tutor, MAT-M1:</b> design 1, then design 6. Tokens cached, cost a fraction, first word sooner.",
            "<b>Same question, design 2 + 'Cache with the date first':</b> every token written, none read.",
            "<b>Break it, 'One max_tokens of 300':</b> the JEE derivation stops before the answer.",
            "<b>Quality gate, design 6:</b> SHIP. Set the all-questions limit to 0: blocked by a 1.2-point wobble.",
            "<b>A year of usage, Check the alarm:</b> 3 September, caught the same night."],
        MX, Y0, CW * 0.6, st(17), num=True, gap=14)
note(c, "watch", "Let the head of academics pick the question. When the cheap design gets it right, show the gate's "
     "hard-question rule; when a shortcut gets it wrong, show that the gate blocked it. The point is that <b>quality "
     "is measured, not promised</b>.", MX + CW * 0.63, Y0, CW * 0.37, fs=16)

# ---- 36 portfolio
c = D.new("Your portfolio piece", 6, "Put it on GitHub with these, and practise the story")
bullets(c, ["<b>README</b>: the CFO's line, the bar of one request, the six-design table.",
            "<b>The waterfall</b>: what each lever saved, in order.",
            "<b>The shortcuts</b>: four that look the same, and why each failed the gate.",
            "<b>The gate</b>: signed targets, paired intervals, hard questions and follow-ups.",
            "<b>Monitoring</b>: the usage logs, the 3 September alarm, the exam-season forecast."],
        MX, Y0, half, st(17), num=True)
note(c, "fde", f"<b>CV lines</b><br/><br/>• Cut an AI tutor's Claude bill by {100 - pct('d6')}% "
     f"(${USD['d1'] / 1000:.0f}k → ${USD['d6'] / 1000:.0f}k a month at 4 million requests) with prompt caching, "
     "history summaries, right-sized answers, topic-based routing and batching, proven on a 56-question golden set "
     f"paired with the old design; first word p95 {LAT['d1']['first word p95 s']} s → "
     f"{LAT['d6']['first word p95 s']} s.<br/><br/>• Found a caching attempt that raised the bill "
     f"{round(100 * BUSD['cache_date_first'] / USD['d1']) - 100}%; fixed the prompt layout.<br/><br/>• Built nightly "
     "cost alarms on a year of usage logs that caught a broken cache the same night.",
     MX + half + 30, Y0, half, fs=16, title="Put this on your CV (with your own numbers)")

# ---- 37 interview
c = D.new("Ten interview questions this project prepares you for", 6, "Practise answering each in under a minute")
qs = ["\"Halve the AI bill.\" Where do you start?", "How does prompt caching work, and how does it fail?",
      "How do you cut chat history without breaking follow-ups?", "How do you choose max_tokens?",
      "When do you route to a smaller model, and how?", "What can use the Batch API?",
      "97.0% vs 98.2% on 56 questions: is it worse?", "5-minute or 1-hour cache?",
      "What keeps the bill down after you leave?", "How do you forecast an AI bill?"]
w2 = (CW - 30) / 2
for i, q in enumerate(qs):
    x = MX + (i % 2) * (w2 + 30); y = Y0 - (i // 2) * 86
    c.setFillColor(LIGHT); c.roundRect(x, y - 70, w2, 70, 8, fill=1, stroke=0)
    c.setFillColor(ROSE); c.setFont("Sans-B", 22); c.drawString(x + 16, y - 44, f"{i + 1}")
    para(c, q, x + 56, y - 14, w2 - 72, st(17))
note(c, "interview", "The answers are in this deck: slides 4 and 10, 11 and 21, 16 and 22, 17 and 23, 18 and 24, 19, "
     "25, 29, 30-31, and 28.", MX, Y0 - 440, CW, fs=15)

# ---- 38 now build it
c = D.new("Now build it", 6, "Three ways in, then one more client")
for i, (t, b, col) in enumerate([
        ("The notebook", "Ten parts, every code line explained. Price a request, lay out a prompt for caching, "
         "work out the cache hit rate at 3 am, and find the night the cache broke in 1.2 million rows.", BLUE),
        ("The playground", "Buttons instead of code: compare every design, see the bill by feature, ask the tutor "
         "any way and see every token, try the shortcuts, run the gate, and a year of usage.", TEAL),
        ("With your key", "Add a Claude key and ask the tutor for real: the usage block shows real cache reads and "
         "writes. Your numbers replace ours.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
para(c, "<b>Next in FDE Projects</b>", MX, Y0 - 230, CW, st(19, color=NAVY))
rows = [["#", "Project", "Client"],
        ["7", "Nothing Leaves the Building: on-prem AI for a regulated bank", "Sahyadri Co-operative Bank"]]
tbl(c, rows, [CW * 0.05, CW * 0.65, CW * 0.3], MX, Y0 - 262, fs=14.5)

D.save()
print(f"Wrote {OUT}: {D.n} slides")
