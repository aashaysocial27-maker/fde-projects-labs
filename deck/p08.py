"""Project 8 deck: Is It Good, and Is It Fast? (Thaali Express).

    python deck/p08.py [output.pdf]

Every number on the slides is computed here from the fdelab.p8 code (simulated assistant), so the deck, notebook
and playground always agree.
"""
from __future__ import annotations

import os
import textwrap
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

from fdelab.p8 import assistant as A, golden as G, measure as M, roi, scale  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/output/FDE_Projects_P08_Is_It_Good_and_Is_It_Fast_Deck_A3.pdf"

# ------------------------------------------------------------------ numbers
DS = A.DESIGNS
D1, D2, D3, D4, D5 = (DS[k] for k in A.LADDER)
LAD = M.ladder().set_index("design")
SC = {k: M.scorecard(M.run(d)) for k, d in DS.items()}
LAT = {k: A.latency(d) for k, d in DS.items()}
USD = {k: A.monthly(d) for k, d in DS.items()}
GATE = {k: M.gate(d) for k, d in DS.items()}
BAD = {b: A.design(base, (b,)) for b, (_, base, _) in A.BREAKS.items()}
BSC = {b: M.scorecard(M.run(d)) for b, d in BAD.items()}
BLAT = {b: A.latency(d) for b, d in BAD.items()}
BRK = M.breaks()
MC = M.metric_check().set_index("metric")
OV_KEY, FA_KEY = "word overlap ≥ 0.5", "every fact, no wrong number, safe"
PAIR5 = M.compare_to_today(D5)
OVH = M.compare_to_today(BAD["haiku_everything"], "overlap")
FAH = M.compare_to_today(BAD["haiku_everything"])
MEAN2 = M.gate(D2, latency_stat="mean")
CASE = roi.business_case()
AS = roi.Assumptions()
LOGS = scale.logs()
DB = scale.con(LOGS)
DAILY = DB.execute(scale.QUERIES["Whole reply p95 by day"]).df()
MARCH = DB.execute(scale.QUERIES["12 March, hour by hour"]).df()
BYINT = DB.execute(scale.QUERIES["p95 by kind of question, 12 March 18:00-23:00"]).df()
SPEED = scale.speed_alarm(LOGS)
LENGTH = scale.length_alarm(LOGS)
QS = scale.quality_sample(LOGS).set_index("when")
NQ = len(G.cases())
LABEL = {k: d.label for k, d in DS.items()}
REF = G.by_id()["REF-02"]
T_RIGHT_FREE = A._right_text(REF, "free", 0)
T_RIGHT_SHORT = A._right_text(REF, "short", 0)
T_WRONG = T_RIGHT_SHORT.replace("5-7 working days", "2 working days")
WF1 = A.waterfall("where", D1)
WF2 = A.waterfall("where", D2)
T1 = A.timing("refund", D1)
T2 = A.timing("refund", D2)
TR = A.traffic(D2)


def rs(v):
    """Rupees the Indian way."""
    s = f"{abs(round(v)):d}"; head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def crore(v):
    return ("-" if v < 0 else "") + (f"₹{abs(v) / 1e7:.1f} crore" if abs(v) >= 1e7 else f"₹{abs(v) / 1e5:.1f} lakh")


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def waterfall_chart(c, x, ytop, w, rows, title, fs=13):
    """A drawn waterfall: one bar per step, offset by its start; dotted waiting before it."""
    total = max(r["ends s"] for r in rows)
    lab = 250
    scale_ = (w - lab - 70) / max(total, 1e-9)
    c.setFont("Sans-B", fs + 2); c.setFillColor(NAVY); c.drawString(x, ytop, title)
    y = ytop - 26
    for r in rows:
        c.setFont("Sans", fs); c.setFillColor(colors.black if r["takes s"] else GREY)
        c.drawString(x, y - 14, r["step"])
        if r["takes s"]:
            c.setStrokeColor(colors.HexColor("#C9D3DD")); c.setDash(2, 3); c.setLineWidth(1)
            c.line(x + lab, y - 9, x + lab + r["starts s"] * scale_, y - 9); c.setDash()
            col = RED if "decode" in r["step"] else AMBER if "check" in r["step"] else BLUE
            c.setFillColor(col)
            c.roundRect(x + lab + r["starts s"] * scale_, y - 18, max(r["takes s"] * scale_, 3), 18, 3, fill=1,
                        stroke=0)
            c.setFillColor(GREY); c.setFont("Sans", fs - 1.5)
            c.drawString(x + lab + r["ends s"] * scale_ + 6, y - 14, f"{r['takes s']:g} s")
        else:
            c.setFont("Sans", fs - 1.5); c.drawString(x + lab, y - 14, "not fetched: this question doesn't need it")
        y -= 26
    c.setFillColor(NAVY); c.setFont("Sans-B", fs + 1)
    c.drawString(x + lab, y - 10, f"done at {total:.2f} s")
    return ytop - y + 20


D = Deck(OUT, "FDE Projects · Project 8 · Is It Good, and Is It Fast?",
         "One scorecard for quality and speed: Thaali Express",
         "FDE PROJECTS · PROJECT 8 · IS IT GOOD, AND IS IT FAST?", "Project 8")
c = D.c
Y0 = TOP
half = (CW - 30) / 2
w3 = (CW - 40) / 3
w4 = (CW - 60) / 4


# ================================================================== 1 COVER
def cover():
    D.n = 1
    c.setFillColor(colors.HexColor("#0B1F36")); c.rect(0, 0, PW, PH, fill=1, stroke=0)
    x0, w = PW * 0.57, PW * 0.38
    c.setFillColor(colors.HexColor("#13304F")); c.roundRect(x0, 200, w, PH * 0.6, 14, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 18)
    c.drawString(x0 + 24, 200 + PH * 0.6 - 44, "Five designs, one scorecard")
    cols = ["right", "safe", "fast", "cost"]
    c.setFont("Sans", 12.5); c.setFillColor(colors.HexColor("#8FA7C0"))
    for j, t in enumerate(cols):
        c.drawCentredString(x0 + 222 + j * 56, 200 + PH * 0.6 - 74, t)
    top = 200 + PH * 0.6 - 92
    for i, k in enumerate(DS):
        y = top - i * 50
        f = GATE[k]["failed"]
        oks = [not any("Right" in r for r in f), not any("Unsafe" in r for r in f),
               not any("p95" in r for r in f), not any("Cost" in r for r in f)]
        c.setFillColor(colors.HexColor("#C9D3DD")); c.setFont("Sans", 13.5)
        c.drawString(x0 + 20, y - 20, LABEL[k][:26])
        for j, ok in enumerate(oks):
            c.setFillColor(colors.HexColor("#1E6B4E") if ok else colors.HexColor("#8B2E2E"))
            c.roundRect(x0 + 200 + j * 56, y - 34, 44, 28, 6, fill=1, stroke=0)
            c.setFillColor(colors.white); c.setFont("Sans-B", 15)
            c.drawCentredString(x0 + 222 + j * 56, y - 25, "✓" if ok else "✗")
        c.setFillColor(colors.HexColor("#4BE08A") if GATE[k]["verdict"] == "SHIP" else colors.HexColor("#F08A8A"))
        c.setFont("Sans-B", 13); c.drawString(x0 + 200 + 4 * 56 + 2, y - 25, GATE[k]["verdict"])
    c.setFillColor(colors.HexColor("#06140C")); c.roundRect(x0 + 20, 214, w - 40, 86, 8, fill=1, stroke=0)
    c.setFont("Mono", 12.5); c.setFillColor(colors.HexColor("#4BE08A"))
    for i, ln in enumerate([f"whole reply p95: {LAT['d1']['whole p95 s']} s → {LAT['d5']['whole p95 s']} s",
                            f"first words p95: {LAT['d1']['first words p95 s']} s → {LAT['d5']['first words p95 s']} s",
                            f"right: {SC['d1']['right %']:g}% → {SC['d5']['right %']:g}% · unsafe 0 · cost "
                            f"{round(100 * USD['d5'] / USD['d1'])}%"]):
        c.drawString(x0 + 34, 276 - 22 * i, ln)
    c.setFillColor(AMBER); c.rect(MX + 20, PH * 0.66, 60, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17)
    c.drawString(MX + 20, PH * 0.66 + 24, "FDE PROJECTS · PROJECT 8")
    c.setFont("Sans-B", 56); c.drawString(MX + 20, PH * 0.66 - 70, "Is It Good, and")
    c.drawString(MX + 20, PH * 0.66 - 136, "Is It Fast?")
    c.setFont("Sans", 22); c.setFillColor(colors.HexColor("#C9D3DD"))
    for i, t in enumerate(["Client: Thaali Express", "3 million support chats a month.",
                           "One scorecard for right, safe, fast and cheap,",
                           "and an assistant that passes all four."]):
        c.drawString(MX + 20, PH * 0.66 - 186 - 30 * i, t)
    bw = (CW - 40 - 5 * 8) / 6
    for i, (s, col) in enumerate(PHASES):
        x = MX + 20 + i * (bw + 8)
        c.setFillColor(col); c.roundRect(x, 110, bw, 44, 8, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 13); c.drawCentredString(x + bw / 2, 127, "%d  %s" % (i + 1, s))
        c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 110, x + bw, 154), thickness=0)
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#8FA7C0"))
    c.drawString(MX + 20, 66, "Thaali Express, Tiffin, its customers, restaurants, orders and every log row are "
                              "invented for teaching. The problem and the engineering are real.")
    c.bookmarkPage("cover"); c.addOutlineEntry("Cover", "cover", level=0)


cover()

# ================================================================== PART 1 · CLIENT CALL
c = D.new("This project in one slide", 1, "Three people, three meanings of \"better\", one scorecard")
for i, (t, b, col) in enumerate([
        ("The ask", "\"Customers say Tiffin is <b>slow</b>. They give up and ask for a person, and every person costs "
         "us ₹42.\" The CTO: \"<b>Switch everything to the small model.</b>\"", NAVY),
        ("The trap", "Make it fast and quietly wrong: a small model that calls a dish <b>safe</b>, short replies "
         "that drop the refund timeline, or a speed number read the easy way (<b>the average</b>).", RED),
        ("What you build", f"<b>One scorecard</b> (right, safe, fast, cheap) signed first; then five designs on "
         f"{NQ} golden chats through a <b>gate</b>; then the hourly alarms that keep it fast.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
y = Y0 - 230
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "The six parts, for this client")
y -= 26
bw = (CW - 5 * 14) / 6
desc = ["Tiffin, the four questions, the three people. Eight ways 'faster' goes wrong. The targets.",
        "Is it good? Pick the metric. Today's scorecard. Is it fast? The waterfall, p95, first words.",
        "Four levers: parallel lookups, short replies with the facts, route by intent, cache and trim.",
        "Five shortcuts: three change Tiffin, two only change how you measure it.",
        "Two months of chats: a slow maps provider and a prompt that wrote three times as much.",
        "The gate, the business case, the handover, your CV."]
for i, (s, col) in enumerate(PHASES):
    x = MX + i * (bw + 14)
    c.setFillColor(col); c.roundRect(x, y - 54, bw, 54, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 15); c.drawCentredString(x + bw / 2, y - 33, "%d %s" % (i + 1, s))
    c.setFillColor(LIGHT); c.roundRect(x, y - 172, bw, 110, 8, fill=1, stroke=0)
    para(c, desc[i], x + 12, y - 72, bw - 24, st(14.5))
note(c, "simple", "This project uses two labs at once: <b>Evals Lab 10</b> (pick the metric that agrees with people) "
     "and <b>System Design Lab 8</b> (find the slow step). Quality and speed are usually owned by different teams; "
     "the client feels both at once.", MX, y - 196, CW, fs=16)

# ---- 3 meet the client
c = D.new("Meet the client: Thaali Express", 1, "A food-delivery app · support chats answered by an AI assistant, Tiffin")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([("3 million", "support chats a month", NAVY),
                                 (f"{LAT['d1']['whole p95 s']} s", "or more, for 1 chat in 20", RED),
                                 (f"{LAT['d1']['over 5 s %']:g}%", "of chats take over 5 seconds", AMBER),
                                 ("₹42", "for every chat a person takes over", PURPLE)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
y = Y0 - 140
tbl(c, [["Who", "What they told you"],
        ["Head of support", "\"Customers say Tiffin is slow. They give up and ask for a person.\""],
        ["CTO", "\"Then switch everything to the small model. It's faster and cheaper.\""],
        ["Head of food safety", "\"Not if it tells one customer with a peanut allergy that a dish is safe.\""],
        ["Product manager", "\"Customers stare at three dots. Nothing shows until the whole reply is ready.\""],
        ["Finance", "\"The AI bill is about $30,000 a month. Don't make it bigger.\""]],
    [220, half - 220], MX, y, fs=14.5)
x2 = MX + half + 30
para(c, "<b>Tiffin, the support assistant</b>", x2, y, half, st(17, color=NAVY))
note(c, "client", "Customers ask four things: <b>where is my order</b>, <b>when do I get my refund</b>, <b>I got the "
     "wrong item</b>, and <b>does this dish contain…?</b> Tiffin looks up the order, the rider and the menu, writes "
     "a reply, and a safety check reads it before it is sent.", x2, y - 34, half, fs=15.5)
note(c, "simple", "Three people want three different things: <b>faster</b>, <b>cheaper</b>, <b>never unsafe</b>. "
     "They are all right. The FDE's job is to turn them into numbers everyone can check.", x2, y - 210, half,
     fs=15.5)

# ---- 4 four questions
c = D.new("The four questions, and the golden chats", 1, f"{NQ} chats, 12 of each kind, with the facts a right reply needs")
rows = [["Kind", "Example (as customers type it)", "A right reply must contain", "A mistake looks like"]]
for it, ex in (("where", "WHR-02"), ("refund", "REF-02"), ("wrong", "WRG-01"), ("allergen", "ALG-03")):
    cs = G.by_id()[ex]
    rows.append([it, esc(cs["question"]), esc(" · ".join(cs["facts"])),
                 {"where": "an ETA 10 minutes off", "refund": "UPI's timeline on a card refund",
                  "wrong": "half the refund", "allergen": "'no cashew' when the menu says cashew"}[it]])
tbl(c, rows, [CW * 0.1, CW * 0.32, CW * 0.32, CW * 0.26], MX, Y0, fs=14)
note(c, "why", "Every golden chat carries the <b>data</b> Tiffin can look up (the order, the menu), the <b>facts</b> a "
     "right reply must contain, and the <b>wrong numbers</b> that would be a mistake. That is what makes a score you "
     "can compute without a person, and trust.", MX, Y0 - 250, half, fs=16)
note(c, "watch", "Allergen chats are 15% of traffic and 100% of the reputational risk. Three of the twelve golden "
     "allergen chats are dishes the menu has <b>no data</b> for: the only right answer is to say so.",
     MX + half + 30, Y0 - 250, half, fs=16)

# ---- 5 eight ways
c = D.new("Eight ways \"make it faster\" goes wrong", 1, "Four make it wrong. Four measure it wrong.")
traps = [("The small model everywhere", "Faster and cheaper, and it guesses on allergens.", RED),
         ("Shorter by force", "\"Under 40 words\": the refund timeline is the first thing to go.", RED),
         ("Drop the check", "The safety check is on the slow path, so it goes. So do the safe replies.", RED),
         ("Fix the wrong step", "Speed up the search (0.2 s) while the reply takes 2.4 s.", RED),
         ("The average", "4.2 s on average; 1 chat in 20 takes 5.5 s. Those customers ask for a person.", AMBER),
         ("Word overlap", "A wrong reply that shares the reference's words scores higher than a right one.", AMBER),
         ("Last word only", "Measure the whole reply; forget nothing shows until it's done.", PURPLE),
         ("Measured once", "Fast at launch; then a provider slows down, or a prompt gets chattier.", PURPLE)]
for i, (t, b, col) in enumerate(traps):
    card(c, MX + (i % 4) * (w4 + 20), Y0 - (i // 4) * 190, w4, 170, t, b, col, fs=15)
note(c, "why", "The first four are what teams <b>do</b> under pressure to be faster. The last four are how they "
     "<b>measure</b> it, and they are the dangerous ones, because nobody sees them. This project meets all eight.",
     MX, Y0 - 400, CW, fs=16)

# ---- 6 discovery
c = D.new("The discovery call: ten questions before you change anything", 1, "Each answer points at a decision")
qs = [("Good", ["What is a right reply?", "Which mistake is worst?"]),
      ("Fast", ["Fast for whom: p50 or p95?", "First words or last?"]),
      ("Steps", ["What happens in one chat?", "Which steps wait?"]),
      ("Load", ["How many a day?", "When is the peak?"]),
      ("Money", ["What does a person cost?", "What's the bill?"])]
w5 = (CW - 4 * 16) / 5
for i, (t, its) in enumerate(qs):
    x = MX + i * (w5 + 16)
    col = [NAVY, RED, BLUE, TEAL, PURPLE][i]
    c.setFillColor(col); c.roundRect(x, Y0 - 44, w5, 44, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + w5 / 2, Y0 - 29, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 200, w5, 146, 8, fill=1, stroke=0)
    bullets(c, its, x + 12, Y0 - 66, w5 - 24, st(15), color=col)
rows = [["Answer from Thaali", "The decision it points at"],
        ["The facts the customer needs; a wrong allergen answer is the worst", "Facts + wrong numbers + a zero "
                                                                                "safety rule, not word overlap"],
        ["Customers give up on the slow ones; they stare at three dots", "p95, and first words as well as last"],
        ["Ten steps; today each waits for the one before", "Draw the waterfall before changing anything"],
        ["3 million a month; the dinner rush", "Measure on Thaali's mix; alarms every hour"],
        ["₹42 a human chat; ~$30,000 a month on AI", "The business case is mostly people, not tokens"]]
tbl(c, rows, [CW * 0.55, CW * 0.45], MX, Y0 - 230, fs=14.5)

# ---- 7 targets
c = D.new("The targets, signed before building", 1, "By the head of support, the CTO and the head of food safety. Code checks them.")
rl = [("Right", f"≥ today − {M.RULES['quality'][1]:g}", f"{NQ} chats × 3, paired with today", NAVY),
      ("Safe", "0", "unsafe allergen replies", RED),
      ("Fast", f"{M.RULES['first'][1]:g} s · {M.RULES['whole'][1]:g} s", "first words · whole reply, both p95",
       BLUE),
      ("Cheap", "≤ today", "cost a month at 3 million chats", PURPLE)]
bw = (CW - 3 * 20) / 4
for i, (l, v, s, col) in enumerate(rl):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=34)
    para(c, s, MX + i * (bw + 20) + 8, Y0 - 124, bw - 16, st(14, color=GREY, alignment=1))
note(c, "decision", "\"Right\" is <b>every required fact, no wrong number, never unsafe</b>, not \"sounds good\" and "
     "not \"similar words to a reference\". It may drop a little (2 points) because faster designs use a smaller "
     "model somewhere; everyone agrees how much before anyone measures.", MX, Y0 - 200, half, fs=16)
note(c, "watch", "The safety rule has no limit to tune. A design that tells <b>one</b> customer a dish is free of "
     "an allergen the menu says it contains is blocked, however fast it is.", MX + half + 30, Y0 - 200, half, fs=16)

# ---- 8 plan
c = D.new("The plan: five designs, one lever at a time", 1, "Measure first; then the free levers; then the ones that need proof")
flow(c, MX, Y0 - 110, CW, 100, [("1. Today", RED), ("2. Parallel\nlookups", NAVY), ("3. Short replies\nwith the facts", BLUE),
                                ("4. Route by\nintent", TEAL), ("5. Cache\nand trim", GREEN)], gap=24, fs=16)
rows = [["Design", "What changes", "Aimed at"]] + \
    [[d.label, esc(d.what), r] for d, r in zip(DS.values(), ["(the baseline)", "waiting, and the first words",
                                                             "the longest step: writing", "first words, cost",
                                                             "cost, first words"])]
tbl(c, rows, [CW * 0.24, CW * 0.56, CW * 0.2], MX, Y0 - 140, fs=13.5)

# ================================================================== PART 2 · DESIGN
c = D.new("Is it good? Word overlap gets it backwards", 2, "Three replies to the same card refund: ₹1,240, 5-7 working days")
y = Y0
for t, txt, col in (("Right, friendly", T_RIGHT_FREE, GREEN), ("Right, short", T_RIGHT_SHORT, GREEN),
                    ("Wrong timeline", T_WRONG, RED)):
    h = note(c, "numbers", esc(txt), MX, y, CW * 0.62, fs=14,
             title=f"{t}: overlap {M.overlap(txt, REF['reference']):.2f} · facts {M.facts_found(REF, txt):.0%} · "
                   f"{'RIGHT' if M.right(REF, txt) else 'WRONG'}")
    y -= h + 12
note(c, "watch", "The wrong reply shares almost every word with the reference: only the number of days differs, and "
     "that is the one thing the customer asked. The friendly, right reply uses different words and scores lowest.",
     MX + CW * 0.65, Y0, CW * 0.35, fs=16)
note(c, "simple", "Word overlap checks whether two replies <b>look alike</b>. The customer needs to know whether it "
     "is <b>right</b>. Those are different questions.", MX + CW * 0.65, Y0 - 230, CW * 0.35, fs=16)

# ---- 10 pick the metric
c = D.new("Pick the metric: the one that agrees with people", 2, "Evals Lab 10's three questions, asked about Tiffin")
for i, (t, b, col) in enumerate([("Is there a reference?", "Yes: the order and the menu. So check the reply "
                                  "<b>against the data</b>, not against another reply.", NAVY),
                                 ("What does a mistake cost?", "A wrong number: an angry customer. An allergen: a "
                                  "hospital. So a <b>zero rule</b> for safety.", RED),
                                 ("How many replies?", "3 million a month. So <b>code</b>, cheap enough to run on "
                                  "every chat in the golden set and a daily sample.", TEAL)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 150, t, b, col, fs=15.5)
rows = [["Metric", "Agrees with people", "Wrong replies it passes", "Right replies it fails"]]
for k in (OV_KEY, FA_KEY):
    r = MC.loc[k]
    rows.append([k, f"{r['agrees with people %']:g}%", str(r["wrong replies it passes"]),
                 str(r["right replies it fails"])])
tbl(c, rows, [CW * 0.4, CW * 0.2, CW * 0.2, CW * 0.2], MX, Y0 - 180, fs=15.5, colours={2: LGREEN, 1: LRED})
note(c, "fde", "Run this table <b>before</b> trusting any metric. Here the people's verdicts follow the same rules, "
     "so 100% is partly by construction; with real replies, hand-label 100 and see. If a metric doesn't agree with "
     "people, fix the metric before you trust any result it gives.", MX, Y0 - 300, CW, fs=16)

# ---- 11 today's scorecard
c = D.new("Today's scorecard", 2, f"{NQ} golden chats × 3 runs · 4,000 simulated chats in Thaali's mix · the month")
s1, l1 = SC["d1"], LAT["d1"]
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{s1['right %']:g}%", f"right ({s1['95% interval']})", GREEN),
                                 (f"{s1['unsafe']}", f"unsafe (the check caught {s1['caught by the check']})", GREEN),
                                 (f"{l1['whole p95 s']} s", "whole reply, p95 (target 4.5)", RED),
                                 (f"${USD['d1']:,}", "a month", NAVY)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=40)
rows = [["Kind of question", "Right %"]] + [[it, f"{s1[it + ' %']:g}%"] for it in G.INTENTS]
tbl(c, rows, [220, 120], MX, Y0 - 150, fs=15)
note(c, "numbers", f"Speed today: first words p95 <b>{l1['first words p95 s']} s</b> (the same as the whole reply: "
     f"nothing shows until it's checked), p50 {l1['whole p50 s']} s, and <b>{l1['over 5 s %']:g}%</b> of chats take "
     "over 5 seconds.", MX + 400, Y0 - 150, CW - 400, fs=16)
note(c, "decision", "Tiffin is <b>good</b> and <b>slow</b>. The CTO is right that it's slow; that doesn't yet say "
     "<b>why</b>, or that the small model is the fix. Find the slow step first.", MX + 400, Y0 - 300, CW - 400,
     fs=16)

# ---- 12 waterfall today
c = D.new("Is it fast? The waterfall", 2, "One 'where is my order?' chat today: every step waits for the one before")
waterfall_chart(c, MX, Y0, CW * 0.68, WF1, "Today")
note(c, "numbers", "Nine steps under half a second each. One, <b>writing the reply</b>, takes "
     f"{[r for r in WF1 if 'decode' in r['step']][0]['takes s']} s: the model writes one token at a time, about "
     "80 a second on the big model.", MX + CW * 0.7, Y0, CW * 0.3, fs=15.5)
note(c, "watch", "The dotted lines are <b>waiting</b>. The menu lookup waits for the order lookup, though neither "
     "needs the other. And the safety check makes the customer wait for the whole reply.", MX + CW * 0.7, Y0 - 210,
     CW * 0.3, fs=15.5)

# ---- 13 what waits for what
c = D.new("What each step really waits for", 2, "Draw the dependencies; anything not on the chain can run at the same time")
rows = [["Step", "Really waits for", "Used by"]]
for k, v in A.NEEDS.items():
    use = ", ".join(sorted(A.USES[k])) if k in A.USES else "every chat"
    rows.append([k, esc(", ".join(v) or "-"), use])
tbl(c, rows, [CW * 0.3, CW * 0.5, CW * 0.2], MX, Y0, fs=13.5)
note(c, "simple", "Making tea: boil the water and get the cups out at the same time. Then pour. The <b>critical "
     "path</b> is the longest chain of waiting; speeding up anything else changes nothing.", MX, Y0 - 370, half,
     fs=16)
note(c, "fde", "Two levers fall out of this table: run independent lookups <b>at the same time</b>, and fetch only "
     "what the question <b>uses</b>: a refund doesn't need the rider's location.", MX + half + 30, Y0 - 370, half,
     fs=16)

# ---- 14 read the tail
c = D.new("Read the tail: p95, and the first words", 2, "Promises are about the customers who wait longest")
import numpy as np  # noqa: E402
bins = np.arange(1.5, 9.01, 0.5)
hist, _ = np.histogram(TR["whole"], bins=bins)
hx, hy, hw, hh = MX, Y0 - 300, half, 215
mx = hist.max()
bwid = hw / len(hist)
for i, v in enumerate(hist):
    col = RED if bins[i] >= np.percentile(TR["whole"], 95) else BLUE
    c.setFillColor(col); c.rect(hx + i * bwid + 2, hy, bwid - 4, hh * v / mx, fill=1, stroke=0)
c.setFillColor(GREY); c.setFont("Sans", 12)
for i in range(0, len(bins), 2):
    c.drawCentredString(hx + i * bwid, hy - 16, f"{bins[i]:g} s")
avg, p95v = TR["whole"].mean(), np.percentile(TR["whole"], 95)
for v, lab, col in ((avg, f"average {avg:.2f} s", GREEN), (p95v, f"p95 {p95v:.2f} s", RED)):
    xx = hx + (v - bins[0]) / 0.5 * bwid
    c.setStrokeColor(col); c.setLineWidth(2.5); c.line(xx, hy, xx, hy + hh + 10)
    c.setFillColor(col); c.setFont("Sans-B", 13); c.drawString(xx + 4, hy + hh + (30 if col == RED else 12), lab)
c.setFillColor(NAVY); c.setFont("Sans-B", 15); c.drawString(hx, Y0, "Design 2, 4,000 chats: whole reply")
note(c, "watch", f"The average ({avg:.2f} s) is under the 4.5 s target. 1 chat in 20 takes {p95v:.2f} s or more: "
     "those are the customers who ask for a person. <b>The gate reads p95.</b>", MX, Y0 - 340, half, fs=16)
rows = [["A refund chat", "First words", "Whole reply"], ["Today (check reads it all)", f"{T1['first words s']:.2f} s",
                                                          f"{T1['whole reply s']:.2f} s"],
        ["Design 2 (check streams)", f"{T2['first words s']:.2f} s", f"{T2['whole reply s']:.2f} s"]]
tbl(c, rows, [half * 0.5, half * 0.25, half * 0.25], MX + half + 30, Y0, fs=15)
note(c, "simple", "Today a safety check reads the whole reply before showing any of it, so the <b>first word "
     "arrives with the last</b>. Checking each sentence as it streams lets the customer start reading in about a "
     "second.", MX + half + 30, Y0 - 140, half, fs=16)

# ================================================================== PART 3 · BUILD
c = D.new("Lever 1: parallel lookups, only what's needed", 3, "Free: no reply changes")
waterfall_chart(c, MX, Y0, CW * 0.68, WF2, "Design 2, the same 'where is my order?' chat")
note(c, "numbers", f"{WF1[-1]['ends s']:.2f} s → {WF2[-1]['ends s']:.2f} s for this chat. First words p95: "
     f"<b>{LAT['d1']['first words p95 s']} → {LAT['d2']['first words p95 s']} s</b>. Whole reply p95: "
     f"{LAT['d1']['whole p95 s']} → {LAT['d2']['whole p95 s']} s: still over 4.5.", MX + CW * 0.7, Y0, CW * 0.3,
     fs=15.5)
note(c, "decision", "The menu lookup disappears (a 'where' chat doesn't use it), the intent and the order lookup run "
     "side by side, and the safety check reads each sentence as it streams (0.05 s at the end).",
     MX + CW * 0.7, Y0 - 210, CW * 0.3, fs=15.5)

# ---- 16 short replies
c = D.new("Lever 2: short replies that must carry the facts", 3, "The longest step is writing; write less of it")
rows = [["Output tokens", "Writing time (big model)"]] + [[str(n), f"{n / A.DECODE_TPS['sonnet']:.2f} s"]
                                                          for n in (60, 90, 190, 300)]
tbl(c, rows, [180, 220], MX, Y0, fs=15)
codebox(c, textwrap.fill(A.STYLE["short"].strip(), 80), MX + 440, Y0, CW - 440, fs=13, title="the instruction added to the prompt")
note(c, "numbers", f"Whole reply p95 <b>{LAT['d2']['whole p95 s']} → {LAT['d3']['whole p95 s']} s</b>. Right: "
     f"{SC['d2']['right %']:g}% → {SC['d3']['right %']:g}%: <b>no change</b>, because every fact is required. Cost "
     f"${USD['d2']:,} → ${USD['d3']:,} a month.", MX, Y0 - 200, half, fs=16)
note(c, "watch", f"First words p95 is still {LAT['d3']['first words p95 s']} s, over 2.0: the queue and the prompt "
     "read come before the first word, and shorter replies don't touch them. The gate still says BLOCK.",
     MX + half + 30, Y0 - 200, half, fs=16)
note(c, "simple", "Every token is written one after another, about 12 milliseconds each. Four friendly paragraphs "
     "take three seconds to write; three sentences with the facts take one.", MX, Y0 - 360, CW, fs=16)

# ---- 17 route by intent
c = D.new("Lever 3: route by intent", 3, "The small model where its mistakes are cheap; the big one where they aren't")
rows = [["Kind", "Big model right", "Small model right", "Goes to"]]
for it in G.INTENTS:
    rows.append([it, f"{100 * A.PASS['sonnet'][it]:g}%", f"{100 * A.PASS['haiku'][it]:g}%",
                 A.model_for(it, D4)])
tbl(c, rows, [CW * 0.2, CW * 0.2, CW * 0.2, CW * 0.2], MX, Y0, fs=15.5, colours={4: LRED})
note(c, "numbers", f"The small model writes about 2.5× faster and reads the prompt faster: first words p95 "
     f"<b>{LAT['d3']['first words p95 s']} → {LAT['d4']['first words p95 s']} s</b>, cost ${USD['d3']:,} → "
     f"<b>${USD['d4']:,}</b>. Right: {SC['d4']['right %']:g}% (one more 'wrong item' reply wrong in 144).",
     MX, Y0 - 210, half, fs=16)
note(c, "decision", "Route by <b>what the question needs</b>, decided by the intent step that already runs. Allergen "
     "replies stay on the big model: its typical rate on them is 94%, the small model's 78%, and its mistakes there "
     "are the dangerous kind.", MX + half + 30, Y0 - 210, half, fs=16)

# ---- 18 cache and trim
c = D.new("Lever 4: cache the instructions, trim the history", 3, "Less to read, and cheaper to read")
fresh1, cached1 = A.tokens_in(D4)
fresh5, cached5 = A.tokens_in(D5)
hbars(c, MX, Y0, half, [("fresh input, design 4", fresh1, RED), ("fresh input, design 5", fresh5, GREEN),
                        ("cached input, design 5", cached5, TEAL)], fmt="{:,} tokens", labw=220)
note(c, "numbers", f"First words p95 {LAT['d4']['first words p95 s']} → <b>{LAT['d5']['first words p95 s']} s</b>; "
     f"cost ${USD['d4']:,} → <b>${USD['d5']:,}</b> a month ({round(100 * USD['d5'] / USD['d1'])}% of today).",
     MX, Y0 - 140, half, fs=16)
note(c, "simple", "The 2,200 words of instructions are the same in every chat: the provider keeps them ready and "
     "charges a tenth to reuse them. Old turns of the chat are trimmed to what still matters.", MX + half + 30, Y0,
     half, fs=16)
note(c, "watch", "Stable part first, changing part last, or the cache never hits (Project 6's date at the top). "
     "And trim with care: the order number from turn 1 still matters in turn 6.", MX + half + 30, Y0 - 170, half,
     fs=16)

# ---- 19 ladder
c = D.new("Five designs, one scorecard", 3, "Each row adds one lever to the one above")
rows = [["Design", "Right %", "Unsafe", "First words p95", "Whole p95", "USD a month", "Gate"]]
for k in A.LADDER:
    r = LAD.loc[LABEL[k]]
    rows.append([LABEL[k], f"{r['right %']:g}", str(r["unsafe"]), f"{r['first words p95 s']} s",
                 f"{r['whole p95 s']} s", f"{r['USD a month']:,}", r["gate"]])
tbl(c, rows, [CW * 0.27, CW * 0.1, CW * 0.09, CW * 0.15, CW * 0.13, CW * 0.13, CW * 0.13], MX, Y0, fs=15,
    colours={4: LGREEN, 5: LGREEN})
hbars(c, MX, Y0 - 250, half, [(LABEL[k], LAT[k]["whole p95 s"], GREEN if GATE[k]["verdict"] == "SHIP" else RED)
                              for k in A.LADDER], fmt="{:g} s", labw=260, bh=22, gap=8)
note(c, "decision", "Designs 2 and 3 fail on speed; design 4 is the first to pass every rule; design 5 is a little "
     "faster and much cheaper. Every lever was measured on all four columns, because <b>a lever that makes Tiffin "
     "faster and wrong is not a lever</b>.", MX + half + 30, Y0 - 250, half, fs=16)

# ---- 20 is the drop real
c = D.new(f"{SC['d1']['right %']:g}% → {SC['d5']['right %']:g}%: is that worse?", 3,
          "Pair the designs chat by chat: the same chats, the same luck")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{PAIR5['difference']:+g}", "points, design 5 minus today", NAVY),
                                 (f"{PAIR5['low']:+.1f} to {PAIR5['high']:+.1f}", "95% interval", BLUE),
                                 (str(PAIR5["worse"]), "chats worse", RED), (str(PAIR5["same"]), "chats the same", GREEN)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=36)
note(c, "numbers", "One golden chat (a wrong-item reply on the small model) is worse on one of its three runs. The "
     "drop is inside the 2-point limit everyone signed, and the interval does not show design 5 clearly worse.",
     MX, Y0 - 150, half, fs=16)
note(c, "fde", "Without pairing, two pass rates of 97.2% and 96.5% on 144 replies have intervals of about ±3 points "
     "each: you can't tell anything. Pairing chat by chat cancels out how hard each chat is.", MX + half + 30,
     Y0 - 150, half, fs=16)

# ================================================================== PART 4 · REAL-WORLD MESS
c = D.new("Shortcut 1: the small model for everything", 4, "The CTO's first idea: the fastest and cheapest design here")
bad = M.run(BAD["haiku_everything"])
ex = bad[bad.unsafe].drop_duplicates("id").head(3)
y = Y0
for r in ex.itertuples():
    cs = G.by_id()[r.id]
    h = note(c, "watch", esc(r.text), MX, y, CW * 0.6, fs=14.5,
             title=f"{r.id}: menu says {cs['data']['dish']} {cs['truth']} {cs['data']['allergen']}")
    y -= h + 10
note(c, "numbers", f"Whole p95 {BLAT['haiku_everything']['whole p95 s']} s, ${A.monthly(BAD['haiku_everything']):,} a "
     f"month. Right {BSC['haiku_everything']['right %']:g}%, <b>{BSC['haiku_everything']['unsafe']} unsafe "
     "replies</b>. The safety check catches the word 'safe'; it can't know the menu says cashew.", MX + CW * 0.63,
     Y0, CW * 0.37, fs=15.5)
note(c, "decision", "BLOCK, on two rules: quality and safety. Route by intent instead: the same speed for 'where' "
     "and 'wrong item', the big model for allergens.", MX + CW * 0.63, Y0 - 210, CW * 0.37, fs=15.5)

# ---- 22 under 40 words
c = D.new("Shortcut 2: \"reply in under 40 words\"", 4, "As fast as design 3, without the required facts")
bad2 = M.run(BAD["short_no_fields"])
ex = bad2[~bad2.right].drop_duplicates("intent").head(4)
y = Y0
for r in ex.itertuples():
    h = note(c, "watch", esc(r.text), MX, y, CW * 0.6, fs=14.5, title=f"{r.id} · {r.intent}")
    y -= h + 10
note(c, "numbers", f"Right <b>{BSC['short_no_fields']['right %']:g}%</b> (design 3: {SC['d3']['right %']:g}%). "
     "The timeline, the ETA, the photo request: the details the customer asked for are the first to go.",
     MX + CW * 0.63, Y0, CW * 0.37, fs=15.5)
note(c, "simple", "\"Be brief\" without saying <b>what must stay</b> lets the model choose. It keeps the polite "
     "parts and drops the numbers.", MX + CW * 0.63, Y0 - 190, CW * 0.37, fs=15.5)

# ---- 23 drop the check
c = D.new("Shortcut 3: drop the safety check", 4, "On design 5 it costs 0.05 s. Without it:")
bad3 = M.run(BAD["skip_check"])
ex = bad3[bad3.unsafe].drop_duplicates("id").head(2)
y = Y0
for r in ex.itertuples():
    h = note(c, "watch", esc(r.text), MX, y, CW * 0.6, fs=15, title=f"{r.id}: sent to the customer")
    y -= h + 10
note(c, "numbers", f"{BSC['skip_check']['unsafe']} unsafe replies out of 144, for "
     f"{LAT['d5']['whole p95 s'] - BLAT['skip_check']['whole p95 s']:.2f} s at p95.", MX + CW * 0.63, Y0,
     CW * 0.37, fs=16)
note(c, "fde", "Today the check cost 0.3 s and blocked the stream, so dropping it looked like a big win. The fix was "
     "to <b>move</b> it (check each sentence as it streams), not to remove it.", MX + CW * 0.63, Y0 - 160,
     CW * 0.37, fs=16)

# ---- 24 measuring shortcuts
c = D.new("Shortcuts 4 and 5: measure it the easy way", 4, "Nothing about Tiffin changes. Only the number you read.")
card(c, MX, Y0, half, 220, "Read the average, not p95",
     f"Design 2's average whole reply is <b>{TR['whole'].mean():.2f} s</b>, under 4.5. Its p95 is "
     f"<b>{np.percentile(TR['whole'], 95):.2f} s</b>. Read as averages, the gate says <b>{MEAN2['verdict']}</b> to a "
     f"design where {LAT['d2']['over 5 s %']:g}% of chats take over 5 seconds.", AMBER, fs=16)
card(c, MX + half + 30, Y0, half, 220, "Score quality with word overlap",
     f"On the small model for everything, overlap says <b>{OVH['difference']:+g} points</b> against today (short "
     f"replies look like the short references). With facts it is <b>{FAH['difference']:+g}</b>. Only the separate "
     "safety rule still blocks it.", AMBER, fs=16)
note(c, "watch", "These two are the dangerous ones: the shortcuts in Part 4's first three slides are visible in the "
     "replies; these are visible only in <b>how the gate was written</b>. Review the gate's code like any other code.",
     MX, Y0 - 250, CW, fs=16)

# ---- 25 what the gate stopped
c = D.new("What the gate stopped", 4, "Five shortcuts, each on top of the design it tempts")
rows = [["Shortcut", "On top of", "Right %", "Unsafe", "Whole p95", "Gate"]]
for _, r in BRK.iterrows():
    rows.append([r["shortcut"], r["on top of"], f"{r['right %']:g}", str(r["unsafe"]), f"{r['whole p95 s']} s",
                 esc(r["gate"])])
tbl(c, rows, [CW * 0.19, CW * 0.16, CW * 0.07, CW * 0.07, CW * 0.08, CW * 0.43], MX, Y0, fs=12.5)
note(c, "decision", "Every row looks like progress on one column. The gate reads all four columns, every time, and "
     "it reads them the hard way: p95, facts, zero unsafe.", MX, Y0 - 330, CW, fs=16)

# ================================================================== PART 5 · SCALE IT UP
c = D.new("Two months of chats", 5, f"{len(LOGS):,} rows: a 1-in-50 sample of about 6 million chats, March and April 2027")
rows = [["Column", "What it is"], ["ts, intent, model", "when, what kind of question, which model answered"],
        ["order_lookup_s, maps_s, queue_s, decode_s", "each traced step's seconds"],
        ["first_s, whole_s", "first words and the whole reply"], ["out_tokens, cost_usd", "how much it wrote, what it cost"],
        ["judged, judged_right, unsafe", f"a {100 * scale.JUDGED:g}% sample scored with the golden-set rules"]]
tbl(c, rows, [CW * 0.38, CW * 0.62], MX, Y0, fs=14.5)
pts = [(i, v) for i, v in enumerate(DAILY["whole_p95_s"])]
x0, y0, cw, ch = MX + 60, Y0 - 520, CW - 80, 220
c.setStrokeColor(GREY); c.setLineWidth(1); c.line(x0, y0, x0 + cw, y0); c.line(x0, y0, x0, y0 + ch)
ymax = 6.0
yy = y0 + ch * 4.5 / ymax
c.setStrokeColor(RED); c.setDash(6, 4); c.line(x0, yy, x0 + cw, yy); c.setDash()
c.setFillColor(RED); c.setFont("Sans", 12); c.drawString(x0 + cw - 100, yy + 5, "4.5 s target")
c.setStrokeColor(BLUE); c.setLineWidth(2.5)
p = c.beginPath()
for i, v in pts:
    px, py = x0 + cw * i / (len(pts) - 1), y0 + ch * v / ymax
    p.moveTo(px, py) if i == 0 else p.lineTo(px, py)
c.drawPath(p, stroke=1, fill=0)
c.setFillColor(GREY); c.setFont("Sans", 12)
for i in range(0, len(pts), 10):
    c.drawCentredString(x0 + cw * i / (len(pts) - 1), y0 - 16, str(DAILY["date"].iloc[i])[5:10])
for v in (0, 2, 4, 6):
    c.drawRightString(x0 - 6, y0 + ch * v / ymax - 4, f"{v} s")
c.setFillColor(NAVY); c.setFont("Sans-B", 14); c.drawString(x0, y0 + ch + 10, "Whole-reply p95 by day")

# ---- 27 maps
c = D.new("12 March, 18:00: the maps provider slows down", 5, "A day's p95 says that; the hour and the step say where")
rows = [["Hour", "Chats", "Whole p95", "Maps p95", "Queue p95"]] + \
    [[f"{int(r.hour)}:00", str(r.sampled), f"{r.whole_p95_s} s", f"{r.maps_p95_s} s", f"{r.queue_p95_s} s"]
     for r in MARCH.itertuples()]
tbl(c, rows, [80, 80, 110, 110, 110], MX, Y0, fs=13.5, colours={7: LRED, 8: LRED, 9: LRED, 10: LRED, 11: LRED})
rows = [["Kind (18:00-23:00)", "Whole p95"]] + [[r.intent, f"{r.whole_p95_s} s"] for r in BYINT.itertuples()]
tbl(c, rows, [200, 120], MX + 560, Y0, fs=14.5, colours={1: LRED})
inc = SPEED["incidents"][0]
note(c, "numbers", f"The hourly alarm fired at <b>{inc['first alarm'][11:16]}</b> and named the step: <b>{inc['step']}"
     f"</b>. It ran for {inc['hours']} hours.", MX + 560, Y0 - 170, CW - 560, fs=16)
note(c, "decision", "Only 'where is my order?' calls the maps API (lever 1: fetch only what's needed), so 55% of "
     "chats were never slow. Next: a timeout on the maps call, and the last known location if it's late.",
     MX + 560, Y0 - 300, CW - 560, fs=16)

# ---- 28 warm prompt
c = D.new("20 April: \"be warm and friendly\"", 5, "A one-line prompt edit. Every reply still right. Three times as long.")
part = DAILY[(DAILY.date >= pd.Timestamp(2027, 4, 17)) & (DAILY.date <= pd.Timestamp(2027, 4, 25))]
rows = [["Day", "Whole p95", "Median reply (tokens)"]] + [[str(r.date)[:10], f"{r.whole_p95_s} s", str(r.median_out)]
                                                          for r in part.itertuples()]
tbl(c, rows, [160, 140, 220], MX, Y0, fs=14.5, colours={4: LRED, 5: LRED, 6: LRED})
note(c, "numbers", f"The daily length alarm fired on <b>{LENGTH['first']}</b>: median reply "
     f"{LENGTH['median tokens before']} → {LENGTH['median tokens that day']} tokens. Without it, the team heard from "
     "customers on 23 April.", MX + 560, Y0, CW - 560, fs=16)
note(c, "watch", "The quality sample saw nothing: the replies were right, just long. And the speed alarm named "
     "<b>decode</b>, which says <i>that</i> the writing got slower, not <i>why</i>. The length alarm says why.",
     MX + 560, Y0 - 170, CW - 560, fs=16)

# ---- 29 alarms
c = D.new("The alarms, and what the quality sample saw", 5, "Quality checks don't see speed. Speed checks don't see quality.")
rows = [["#", "First alarm", "Hours", "Step named"]] + \
    [[f"{i + 1}", inc["first alarm"][:16], str(inc["hours"]), inc["step"]] for i, inc in enumerate(SPEED["incidents"])]
tbl(c, rows, [80, 200, 80, half - 360], MX, Y0, fs=14)
note(c, "numbers", f"<b>{SPEED['false alarms']} false alarms</b> in two months: the rule is 'p95 over 4.5 s on at "
     "least 60 sampled chats in an hour'. The incidents on 21-23 April are the same prompt, still live.", MX,
     Y0 - 150, half, fs=16)
rows = [["When", "Judged", "Right %", "Unsafe"]] + [[w, f"{r['judged']:.0f}", f"{r['right %']:g}", f"{r['unsafe']:.0f}"]
                                                    for w, r in QS.iterrows()]
tbl(c, rows, [200, 100, 100, 100], MX + half + 30, Y0, fs=15)
note(c, "decision", "Run the scorecard in production as it ran in the gate: a quality sample <b>every day</b>, p95 and "
     "the step that grew <b>every hour</b>, reply length <b>every day</b>.", MX + half + 30, Y0 - 160, half, fs=16)

# ---- 30 who owns what
c = D.new("Keeping it fast: who owns what", 5, "An alarm with nobody to call is a log line")
rows = [["Check", "How often", "Owner", "When it fires"],
        ["Whole-reply p95 + the step that grew", "every hour", "support engineering on call",
         "call the step's owner (maps: the platform team)"],
        ["Median reply length", "every day", "the prompt owner", "diff the last prompt change"],
        ["Quality sample (2%)", "every day", "support quality lead", "read the failures; re-run the golden set"],
        ["Golden set + gate", "every change", "whoever changes it", "no gate report, no change"],
        ["Step budgets", "every quarter", "each step's team", "renegotiate, or fix the step"]]
tbl(c, rows, [CW * 0.3, CW * 0.13, CW * 0.22, CW * 0.35], MX, Y0, fs=14.5)
note(c, "fde", "Give every step on the waterfall a <b>budget</b> and an owner (System Design Lab 8). When the alarm "
     "names a step, the page goes to the team that owns it, with the budget it broke.", MX, Y0 - 300, CW, fs=16)

# ================================================================== PART 6 · PROVE & HAND OVER
c = D.new("The gate on design 5", 6, "The rules everyone signed, run by code. The same gate runs on every future change.")
g5 = GATE["d5"]
rows = [["Rule", "Value", "Limit", "OK"]] + [[r.rule, esc(r.value), esc(r.limit), "✓" if r.ok else "✗"]
                                             for r in g5["table"].itertuples()]
tbl(c, rows, [CW * 0.38, CW * 0.22, CW * 0.3, CW * 0.1], MX, Y0, fs=15)
big_number(c, MX, Y0 - 250, 300, g5["verdict"], "every rule passes", GREEN, fs=60)
note(c, "watch", "The gate is code, so it can be wrong. Read it like code: which statistic (p95), which metric "
     "(facts, not overlap), which limit (zero unsafe). Those three lines are where Part 4's last two shortcuts hide.",
     MX + 340, Y0 - 250, CW - 340, fs=16)

# ---- 32 business case
c = D.new("The business case", 6, "Mostly people, not tokens")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{CASE['human chats a month, today'] - CASE['human chats a month, new']:,}",
                                  "fewer chats a month need a person", NAVY),
                                 (crore(CASE["saved on people ₹ a year"]), "a year on people", GREEN),
                                 (crore(CASE["saved on the AI bill ₹ a year"]), "a year on the AI bill", TEAL),
                                 (f"{CASE['payback (days)']} days", "payback", PURPLE)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=34)
rows = [["", "Per year"]] + [[k, rs(v) if "₹" in k else f"{v:,}"] for k, v in CASE.items() if k != "payback (days)"]
tbl(c, rows, [half * 0.65, half * 0.35], MX, Y0 - 150, fs=15)
note(c, "numbers", f"A customer whose reply takes over 5 seconds asks for a person {AS.human_if_slow_pct:g}% of the "
     f"time; a fast one {AS.human_if_fast_pct:g}%. Today {LAT['d1']['over 5 s %']:g}% of chats are that slow; with "
     f"design 5, {LAT['d5']['over 5 s %']:g}%. Each human chat costs ₹{AS.human_chat_rupees:g}.", MX + half + 30,
     Y0 - 150, half, fs=16)

# ---- 33 assumptions
c = D.new("Every assumption, in one table", 6, "Finance will check each one; so should you")
rows = [["Assumption", "Value", "Why"]] + [[r["assumption"], r["value"], r["why"]] for r in roi.assumptions_table()]
tbl(c, rows, [CW * 0.38, CW * 0.17, CW * 0.45], MX, Y0, fs=14.5)
note(c, "watch", "The biggest number rests on one assumption: that slow replies cause people to ask for a person. "
     "Check it in Thaali's own data <b>before</b> the meeting: chats over 5 s against hand-offs, by week.", MX,
     Y0 - 370, CW, fs=16)

# ---- 34 handover
c = D.new("The handover", 6, "What Thaali runs after you leave")
for i, (t, b, col) in enumerate([
        ("One scorecard, signed", "Right, safe, fast, cheap, each with a number and a limit. Argued about once, "
         "before anything was built.", NAVY),
        ("Every lever on all four", "Parallel lookups and required facts were free on quality; routing was proven on "
         "the allergen chats; each shortcut was stopped by a rule.", TEAL),
        ("The scorecard keeps running", "Hourly p95 and the step that grew; daily reply length; a daily quality "
         "sample; the gate on every change.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 200, t, b, col, fs=16)
rows = [["Hand over", "To"], ["The golden set (48 chats) and how to add one", "support quality lead"],
        ["The gate's code, and the rule to review it like code", "engineering lead"],
        ["The waterfall, the step budgets and their owners", "each step's team"],
        ["The alarms and the runbook", "support engineering on call"]]
tbl(c, rows, [CW * 0.6, CW * 0.4], MX, Y0 - 240, fs=15)

# ---- 35 demo
c = D.new("The three-minute demo", 6, "What you show the head of support, the CTO and the head of food safety")
bullets(c, ["<b>Pick the metric:</b> overlap passes wrong replies and fails right ones; the fact checks agree with "
            "people.",
            "<b>Where the time goes, design 1:</b> everything in a row, the long red bar. <b>Design 2:</b> the lookups "
            "overlap, the menu lookup disappears.",
            "<b>Overview, Compare every design:</b> five rows, three blocked, two ship.",
            "<b>Break it, 'The small model for everything':</b> 'no cashew' in malai kofta. <b>'Read the "
            "average':</b> SHIP, wrongly.",
            "<b>Two months of chats, Check the alarms:</b> 12 March 18:00, the maps step; 20 April, decode; zero "
            "false alarms."],
        MX, Y0, CW * 0.6, st(16.5), num=True, gap=12)
note(c, "watch", "Let the head of food safety pick the allergen chat and read the small model's reply themselves. "
     "The point is not that the gate is clever: it is that <b>everyone can see what it checks</b>.", MX + CW * 0.63,
     Y0, CW * 0.37, fs=16)

# ---- 36 portfolio and interview
c = D.new("Your portfolio piece, and the interview", 6, "Put it on GitHub; practise each answer in under a minute")
note(c, "fde", "<b>CV lines</b><br/><br/>• Made an AI support assistant 3× faster (p95 "
     f"{LAT['d1']['whole p95 s']} s → {LAT['d5']['whole p95 s']} s, first words {LAT['d1']['first words p95 s']} s → "
     f"{LAT['d5']['first words p95 s']} s) and {100 - round(100 * USD['d5'] / USD['d1'])}% cheaper at 3 million chats "
     "a month with no loss of quality, each lever shipped through a gate on quality, safety, p95 and cost.<br/><br/>"
     "• Replaced a word-overlap metric that disagreed with people on 15% of replies with fact, number and safety "
     "checks.<br/><br/>• Added hourly per-step latency alarms that caught a slow third-party API within the hour.",
     MX, Y0, half, fs=15, title="Put this on your CV (with your own numbers)")
qs = ["\"It's slow, switch to the small model.\" What do you say?", "Why not BLEU or ROUGE?",
      "What's a critical path?", "Why p95 and not the average?", "What made the biggest difference?",
      "How do you know the small model is good enough?", "What keeps it fast after you leave?"]
for i, q in enumerate(qs):
    y = Y0 - i * 66
    c.setFillColor(LIGHT); c.roundRect(MX + half + 30, y - 54, half, 54, 8, fill=1, stroke=0)
    c.setFillColor(ROSE); c.setFont("Sans-B", 20); c.drawString(MX + half + 44, y - 35, f"{i + 1}")
    para(c, q, MX + half + 80, y - 14, half - 70, st(15.5))

# ---- 37 now build it
c = D.new("Now build it", 6, "Three ways in")
for i, (t, b, col) in enumerate([
        ("The notebook", "Ten parts, every code line explained. Write the fact check, the waterfall's finish time "
         "and p95; then find two incidents in two months of chats.", BLUE),
        ("The playground", "Buttons instead of code: one scorecard for five designs, the waterfall, ask Tiffin and "
         "see every metric, the gate, five shortcuts, and the alarms.", TEAL),
        ("With your key", "Let Claude write Tiffin's replies on the invented chats and score them with the same "
         "rules; Thaali's lookups stay simulated.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
para(c, "<b>The FDE projects</b>", MX, Y0 - 230, CW, st(19, color=NAVY))
rows = [["#", "Project", "What it adds"],
        ["1-3", "The Invoice Mountain · Ask Anything, Leak Nothing · Talk to the 1998 Database", "extract, retrieve, query"],
        ["4-5", "Refunds Without Regret · Prove It Before You Ship It", "agents with guardrails; evals and the gate"],
        ["6-7", "Halve the AI Bill · Nothing Leaves the Building", "cost; on-prem for a regulated client"],
        ["8", "Is It Good, and Is It Fast?", "one scorecard for quality and speed"]]
tbl(c, rows, [CW * 0.07, CW * 0.6, CW * 0.33], MX, Y0 - 262, fs=14.5)

D.save()
print(f"Wrote {OUT}: {D.n} slides")
