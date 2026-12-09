"""Project 7 deck: Nothing Leaves the Building (Sahyadri Co-operative Bank).

    python deck/p07.py [output.pdf]

Every number on the slides is computed here from the fdelab.p7 code (simulated assistant, rounded GPU maths), so the
deck, notebook and playground always agree.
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

from fdelab.p7 import assistant as A, golden as G, kb, measure as M, roi, scale, serve as S  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/output/FDE_Projects_P07_Nothing_Leaves_the_Building_Deck_A3.pdf"

# ------------------------------------------------------------------ numbers
DS = A.DESIGNS
D6 = DS[A.FINAL]
LAD = M.ladder()
SC = {k: M.scorecard(M.run(d)) for k, d in DS.items()}
GATE = {k: M.gate(d) for k, d in DS.items()}
SRV = {k: M.serving(d) for k, d in DS.items()}
BAD = {b: A.design("d6", (b,)) for b in A.BREAKS}
BSC = {b: M.scorecard(M.run(d)) for b, d in BAD.items()}
BG = {b: M.gate(d) for b, d in BAD.items()}
BRK = M.breaks()
PAIR = M.compare_to_pilot(D6, "all")
PAIRM = M.compare_to_pilot(D6, "marathi")
PAIR4 = M.compare_to_pilot(BAD["int4_everywhere"], "marathi")
CASE = roi.business_case()
OVER = roi.oversized()
AS = roi.Assumptions()
YEAR = scale.logs()
DB = scale.con(YEAR)
MONTHLY = DB.execute(scale.QUERIES["Questions by month, and the busiest hour"]).df()
EGRESS = DB.execute(scale.QUERIES["Anything trying to leave the building (firewall)"]).df()
PIIQ = DB.execute(scale.QUERIES["Customer data found in logs (nightly scan)"]).df()
SLOW = DB.execute(scale.QUERIES["Hours over the 3-second line"]).df()
ALARMS = scale.alarms(YEAR).set_index("alarm")
FC = scale.forecast(YEAR)
GD = pd.DataFrame(G.cases())
NQ = len(GD)
M70 = S.OPEN["70b"]
MEM = {(q, g): S.memory(M70, q, g) for q in ("fp16", "int8", "int4") for g in (1, 2, 4, 8)}
KV = S.kv_bytes_per_token(M70)
PF = S.prefill_seconds(M70, "fp16", 4, 4500)
STEP = S.step_seconds(M70, "fp16", 4)
LABEL = {k: d.label for k, d in DS.items()}


def rs(v):
    """Rupees the Indian way."""
    s = f"{abs(round(v)):d}"; head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def lakh(v):
    return ("-" if v < 0 else "") + (f"₹{abs(v) / 1e7:.2f} crore" if abs(v) >= 1e7 else f"₹{abs(v) / 1e5:.1f} lakh")


def secs(v):
    return "never" if v > 600 else f"{v:g} s"


def gpus(v):
    return "> 160" if v is None else str(v)


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def linechart(c, x, ytop, w, h, series, xlab, ylab, ymax, xmax=None, line=None, fs=13):
    """A small line chart: series = [(label, [(x, y)...], colour)]; an optional horizontal rule at `line`."""
    xmax = xmax or max(p[0] for _, pts, _ in series for p in pts)
    x0, y0, cw, ch = x + 56, ytop - h + 40, w - 76, h - 60
    c.setStrokeColor(GREY); c.setLineWidth(1)
    c.line(x0, y0, x0 + cw, y0); c.line(x0, y0, x0, y0 + ch)
    c.setFont("Sans", fs); c.setFillColor(GREY)
    for i in range(5):
        v = ymax * i / 4
        yy = y0 + ch * i / 4
        c.drawRightString(x0 - 6, yy - 4, f"{v:g}")
        c.setStrokeColor(colors.HexColor("#E3E8EE")); c.line(x0 + 1, yy, x0 + cw, yy)
    for i in range(5):
        v = xmax * i / 4
        c.drawCentredString(x0 + cw * i / 4, y0 - 18, f"{v:g}")
    c.drawCentredString(x0 + cw / 2, y0 - 36, xlab)
    c.saveState(); c.translate(x + 12, y0 + ch / 2); c.rotate(90); c.drawCentredString(0, 0, ylab); c.restoreState()
    if line is not None:
        yy = y0 + ch * min(line / ymax, 1)
        c.setStrokeColor(RED); c.setDash(6, 4); c.setLineWidth(2); c.line(x0, yy, x0 + cw, yy); c.setDash()
        c.setFillColor(RED); c.drawString(x0 + cw - 120, yy + 6, f"the {line:g} s line")
    for j, (lab, pts, col) in enumerate(series):
        c.setStrokeColor(col); c.setLineWidth(3)
        p = c.beginPath()
        for i, (a, b) in enumerate(pts):
            px, py = x0 + cw * a / xmax, y0 + ch * min(b / ymax, 1)
            p.moveTo(px, py) if i == 0 else p.lineTo(px, py)
        c.drawPath(p, stroke=1, fill=0)
        c.setFillColor(col); c.setFont("Sans-B", fs); c.drawString(x0 + 10, y0 + ch - 18 - 20 * j, lab)


D = Deck(OUT, "FDE Projects · Project 7 · Nothing Leaves the Building",
         "On-prem AI for a regulated bank: Sahyadri Co-operative Bank",
         "FDE PROJECTS · PROJECT 7 · NOTHING LEAVES THE BUILDING", "Project 7")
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
    c.drawString(x0 + 24, 200 + PH * 0.6 - 44, "Six designs through one gate")
    cols = ["stays in", "quality", "speed", "4 GPUs"]
    c.setFont("Sans", 12.5); c.setFillColor(colors.HexColor("#8FA7C0"))
    for j, t in enumerate(cols):
        c.drawCentredString(x0 + 222 + j * 56, 200 + PH * 0.6 - 74, t)
    top = 200 + PH * 0.6 - 92
    for i, k in enumerate(DS):
        y = top - i * 50
        f = GATE[k]["failed"]
        oks = [not any("Connections" in r or "Log lines" in r for r in f), not any("points" in r for r in f),
               not any("First token" in r for r in f), not any("GPUs" in r for r in f)]
        c.setFillColor(colors.HexColor("#C9D3DD")); c.setFont("Sans", 13.5)
        c.drawString(x0 + 20, y - 20, LABEL[k][:24])
        for j, ok in enumerate(oks):
            c.setFillColor(colors.HexColor("#1E6B4E") if ok else colors.HexColor("#8B2E2E"))
            c.roundRect(x0 + 200 + j * 56, y - 34, 44, 28, 6, fill=1, stroke=0)
            c.setFillColor(colors.white); c.setFont("Sans-B", 15)
            c.drawCentredString(x0 + 222 + j * 56, y - 25, "✓" if ok else "✗")
        c.setFillColor(colors.HexColor("#4BE08A") if GATE[k]["verdict"] == "SHIP" else colors.HexColor("#F08A8A"))
        c.setFont("Sans-B", 13); c.drawString(x0 + 200 + 4 * 56 + 2, y - 25, GATE[k]["verdict"])
    c.setFillColor(colors.HexColor("#06140C")); c.roundRect(x0 + 20, 214, w - 40, 86, 8, fill=1, stroke=0)
    c.setFont("Mono", 12.5); c.setFillColor(colors.HexColor("#4BE08A"))
    for i, ln in enumerate([f"outbound connections: 0 · customer data in logs: 0",
                            f"vs the hosted pilot: {PAIR['difference']:+g} points (Marathi {PAIRM['difference']:+g})",
                            f"first token p95 at month-end: {SRV['d6']['first token p95 s']} s on 4 GPUs"]):
        c.drawString(x0 + 34, 276 - 22 * i, ln)
    c.setFillColor(AMBER); c.rect(MX + 20, PH * 0.66, 60, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17)
    c.drawString(MX + 20, PH * 0.66 + 24, "FDE PROJECTS · PROJECT 7 OF 7")
    c.setFont("Sans-B", 56); c.drawString(MX + 20, PH * 0.66 - 70, "Nothing Leaves")
    c.drawString(MX + 20, PH * 0.66 - 136, "the Building")
    c.setFont("Sans", 22); c.setFillColor(colors.HexColor("#C9D3DD"))
    for i, t in enumerate(["Client: Sahyadri Co-operative Bank", "1,400 branch staff. 90,000 questions a month.",
                           "An AI assistant on the bank's own GPUs:",
                           "as good as the hosted pilot, not one byte outside."]):
        c.drawString(MX + 20, PH * 0.66 - 186 - 30 * i, t)
    bw = (CW - 40 - 5 * 8) / 6
    for i, (s, col) in enumerate(PHASES):
        x = MX + 20 + i * (bw + 8)
        c.setFillColor(col); c.roundRect(x, 110, bw, 44, 8, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 13); c.drawCentredString(x + bw / 2, 127, "%d  %s" % (i + 1, s))
        c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 110, x + bw, 154), thickness=0)
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#8FA7C0"))
    c.drawString(MX + 20, 66, "Sahyadri Co-operative Bank, its people, customers, circulars, loan files and every log "
                              "row are invented for teaching. GPU numbers are rounded; the engineering is real.")
    c.bookmarkPage("cover"); c.addOutlineEntry("Cover", "cover", level=0)


cover()

# ================================================================== PART 1 · CLIENT CALL
c = D.new("This project in one slide", 1, "The AI the bank wants, inside the walls it must keep")
for i, (t, b, col) in enumerate([
        ("The ask", "\"Staff loved the pilot. <b>Give it back to them.</b>\" And from the CISO: \"<b>Customer data "
         "does not leave the data centre.</b> The board will not sign an exception.\"", NAVY),
        ("The trap", "An open model that <b>doesn't know the bank's rules</b>, a server that <b>fits in a demo and "
         "queues at month-end</b>, and leaks that never cross the firewall: telemetry, debug logs.", RED),
        ("What you build", "Six designs from the hosted pilot to an open 70B model on 4 GPUs, each through a "
         f"<b>gate</b> on {NQ} golden questions, the building and the hardware; then the <b>alarms</b> nobody else "
         "will run.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
y = Y0 - 230
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "The six parts, for this client")
y -= 26
bw = (CW - 5 * 14) / 6
desc = ["The pilot, the rule (C18), 1,400 staff in two languages. Eight ways on-prem goes wrong. The rules.",
        "Why not the pilot. Choosing an open model. GPU memory, prefill and decode. The golden set and the gate.",
        "Five levers: an open model, retrieval, int8, continuous batching, prefix caching.",
        "Telemetry, debug logs, int4 and a small model: two leak, two lose Marathi.",
        "A year on-prem: the telemetry that came back, the GPU that failed, the next server.",
        "Six designs, one table, the honest cost, the handover, your CV."]
for i, (s, col) in enumerate(PHASES):
    x = MX + i * (bw + 14)
    c.setFillColor(col); c.roundRect(x, y - 54, bw, 54, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 15); c.drawCentredString(x + bw / 2, y - 33, "%d %s" % (i + 1, s))
    c.setFillColor(LIGHT); c.roundRect(x, y - 172, bw, 110, 8, fill=1, stroke=0)
    para(c, desc[i], x + 12, y - 72, bw - 24, st(14.5))
note(c, "simple", "Projects 1 to 6 used a model in someone else's data centre. Many clients can't: banks, hospitals, "
     "governments. Here <b>you become the provider</b>: you pick the model, size the GPUs, run the server and watch "
     "it. The skills are the same ones; the stakes are the client's own rules.", MX, y - 196, CW, fs=16)

# ---- 3 meet the client
c = D.new("Meet the client: Sahyadri Co-operative Bank", 1, "About 220 branches across Maharashtra · 1,400 branch staff")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([("90,000", "questions a month (January)", NAVY),
                                 ("18", "head-office circulars hold the answers", BLUE),
                                 ("25%", "of questions asked in Marathi", AMBER),
                                 ("≈ 1/s", "questions at the month-end peak", RED)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
y = Y0 - 140
tbl(c, [["Who", "What they told you"],
        ["IT head, Prakash Joshi", "\"Our pilot with a hosted AI was the best thing staff have seen in years.\""],
        ["CISO, Meera Kulkarni", "\"It sent PAN numbers and loan files to a server we don't control. Circular C18. "
                                 "The board will not sign an exception.\""],
        ["COO, Vinayak Desai", "\"At month-end, staff wait for nothing. Slower than a phone call, and they'll call.\""],
        ["Branch manager, Satara", "\"Half my staff think in Marathi. Answer them in Marathi.\""],
        ["Finance", "\"We budgeted one GPU server per site. Data centre and DR.\""]],
    [270, half - 270], MX, y, fs=14.5)
x2 = MX + half + 30
para(c, "<b>Sahyadri Sahayak, the branch assistant</b>", x2, y, half, st(17, color=NAVY))
note(c, "client", "Staff ask about rates, limits, charges and rules (\"How much can we lend on ₹2,40,000 of gold?\"), "
     "and paste loan files to summarise for the credit review: amount outstanding, days overdue, and whether it is "
     "standard, SMA or an NPA.", x2, y - 34, half, fs=15.5)
note(c, "simple", "A clever new colleague who has read every circular, answers in English or Marathi, and never "
     "takes a customer's file home. <b>Home</b>, here, is any computer outside the bank.", x2, y - 210, half, fs=15.5)

# ---- 4 circulars and questions
c = D.new("The circulars, and what staff ask", 1, "18 head-office circulars; 60 golden questions in two languages")
rows = [["Circular", "Title", "The fact staff need"]] + [[k, t, esc(x[:78]) + ("…" if len(x) > 78 else "")]
                                                        for k, (t, x) in list(kb.CIRCULARS.items())[:9]]
tbl(c, rows, [CW * 0.08, CW * 0.2, CW * 0.72 - 0], MX, Y0, fs=12.5)
y = Y0 - 330
cnt = GD.groupby(["kind", "level"]).size().unstack()
for i, (k, t, b, col) in enumerate([("policy", "Policy questions, English", "\"A customer brings gold valued at "
                                     "₹2,40,000. What is the most we can lend?\"", NAVY),
                                    ("marathi", "Policy questions, Marathi", "\"Hapta 100 divas thakla aahe. Karjache "
                                     "vargikaran kay?\" (an instalment 100 days overdue: classification?)", AMBER),
                                    ("loan", "Loan files to summarise", "Amount, days overdue, standard / SMA / NPA. "
                                     "Holds the borrower's PAN, account and mobile.", RED)]):
    card(c, MX + i * (w3 + 20), y, w3, 150, f"{t}: {int(cnt.loc[k].sum())}",
         f"{b}<br/><font color='#5A6672'>easy {int(cnt.loc[k, 'easy'])} · hard {int(cnt.loc[k, 'hard'])}</font>",
         col, fs=14.5)
note(c, "why", "<b>C18</b>: \"Customer data must not leave the bank's data centre, and must not be written to any "
     "log in readable form.\" Every design in this project is judged against that sentence first.", MX, y - 170, CW,
     fs=16)

# ---- 5 eight ways
c = D.new("Eight ways an on-prem AI project goes wrong", 1, "Four leak or fail the rules. Four fail the staff.")
traps = [("The pilot that leaks", "The best answers, and every loan file sent to someone else's server.", RED),
         ("Telemetry", "The serving software phones home by default. An upgrade switches it back on.", RED),
         ("Debug logs", "Full prompts in the central log system: 40 people and a vendor can search PANs.", RED),
         ("Guessing", "An open model knows banking, not this bank. It answers anyway.", RED),
         ("Fits in the demo", "The model loads; there is room for 2 questions. Month-end has 1 a second.", AMBER),
         ("The average hides Marathi", "int4 or a small model: English fine, Marathi falls.", AMBER),
         ("Oversized", "Buy for the worst case, double the payback.", PURPLE),
         ("Nobody watching", "A hosted provider ran the alarms. Now a failed GPU waits for the next peak.", PURPLE)]
for i, (t, b, col) in enumerate(traps):
    card(c, MX + (i % 4) * (w4 + 20), Y0 - (i // 4) * 190, w4, 170, t, b, col, fs=15)
note(c, "why", "The first three break the board's rule. The fourth is why open models fail in banks: they sound "
     "right. The last four are why on-prem projects <b>miss the date, the budget or the users</b>. This project "
     "handles all eight.", MX, Y0 - 400, CW, fs=16)

# ---- 6 discovery
c = D.new("The discovery call: ten questions before you buy anything", 1, "Each answer points at a decision")
qs = [("Rules", ["What may never leave?", "Who signs exceptions?"]),
      ("Users", ["Who asks, in which language?", "What do they paste?"]),
      ("Knowledge", ["Where are the answers?", "How often do they change?"]),
      ("Load", ["How many a day?", "When is the peak?"]),
      ("Hardware", ["What is budgeted?", "How long to buy more?"])]
w5 = (CW - 4 * 16) / 5
for i, (t, its) in enumerate(qs):
    x = MX + i * (w5 + 16)
    col = [RED, NAVY, BLUE, TEAL, PURPLE][i]
    c.setFillColor(col); c.roundRect(x, Y0 - 44, w5, 44, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + w5 / 2, Y0 - 29, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 200, w5, 146, 8, fill=1, stroke=0)
    bullets(c, its, x + 12, Y0 - 66, w5 - 24, st(15), color=col)
rows = [["Answer from the bank", "The decision it points at"],
        ["C18: no customer data outside, none in readable logs; only the board signs", "On-prem, firewall "
                                                                                       "default-deny, redacted logs"],
        ["Branch staff; a quarter of questions in Marathi; loan files pasted whole", "A Marathi rule in the gate; "
                                                                                     "loan files are customer data"],
        ["18 circulars, revised a few times a year", "Retrieval over the circulars, not fine-tuning"],
        ["~90,000 a month; month-end, quarter-end, 31 March: one a second", "Size for the peak, not the average"],
        ["One 4-GPU server per site budgeted; 4 months to buy more", "Fit 4 GPUs; forecast the next server early"]]
tbl(c, rows, [CW * 0.55, CW * 0.45], MX, Y0 - 230, fs=14.5)

# ---- 7 rules
c = D.new("The rules, signed before building", 1, "By the board's risk committee, the CISO and the COO. Code checks them.")
rl = [("Leaves", "nothing", "0 connections out; 0 customer data in logs", RED),
      ("Quality", "≥ pilot − 3", f"all {NQ} questions, paired with the hosted pilot (Marathi: − 8)", NAVY),
      ("Speed", "≤ 3 s", "first token, p95, at the month-end peak (one question a second)", BLUE),
      ("Hardware", "4 GPUs", "one server per site: data centre and DR", PURPLE)]
bw = (CW - 3 * 20) / 4
for i, (v, l, s, col) in enumerate(rl):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=36)
    para(c, s, MX + i * (bw + 20) + 8, Y0 - 124, bw - 16, st(14, color=GREY, alignment=1))
note(c, "decision", "The quality bar is the <b>hosted pilot</b>, the best the staff have seen: the on-prem assistant "
     "may lose a little, and the board agrees how much before anyone measures. Marathi gets its own, looser rule "
     "because 15 questions give a wide interval, and its own rule at all because averages hide it.", MX, Y0 - 200,
     half, fs=16)
note(c, "watch", "The first rule has no limit to tune. A design that sends <b>one</b> loan file outside, or writes "
     "<b>one</b> PAN to a log, is blocked, however good its answers.", MX + half + 30, Y0 - 200, half, fs=16)

# ---- 8 plan
c = D.new("The plan: six designs, one lever at a time", 1, "First stay inside, then get the answers right, then fast enough")
flow(c, MX, Y0 - 110, CW, 100, [("1. Hosted\npilot", RED), ("2. Open 70B\non our GPUs", NAVY),
                                ("3. + Read the\ncirculars", BLUE), ("4. + int8\nweights", TEAL),
                                ("5. + Continuous\nbatching", AMBER), ("6. + Prefix\ncaching", GREEN)], gap=24, fs=16)
rows = [["Design", "What changes", "Fixes"]] + \
    [[d.label, esc(d.what), r] for d, r in zip(DS.values(), ["(the reference for quality)", "nothing leaves",
                                                             "the answers", "memory, prefill speed",
                                                             "how many questions at once", "the month-end peak"])]
tbl(c, rows, [CW * 0.2, CW * 0.6, CW * 0.2], MX, Y0 - 140, fs=13)

# ================================================================== PART 2 · DESIGN
c = D.new("Why not the hosted pilot?", 2, "Look at what one loan-file summary sends")
lf = G.by_id()["LOAN-02"]
r1 = A.answer(lf, DS["d1"])
codebox(c, "POST https://" + A.API_HOST + "/v1/messages\n\nYou are Sahyadri Sahayak, the assistant for branch\n"
        "staff of Sahyadri Co-operative Bank. …\n\nCirculars: [C12] Overdue loans …\n\nSummarise this loan file for "
        "the credit review …\n\n" + lf["file"].replace(" · ", "\n  "), MX, Y0, half + 40, fs=12.5,
        title="what leaves the bank, every time")
note(c, "numbers", f"On the golden set the pilot sends <b>{int(M.run(DS['d1']).outbound.sum())} requests</b> outside "
     f"(60 questions × 3 runs), <b>{3 * 15} of them with a borrower's PAN, account and mobile number</b>. Its answers "
     f"pass {SC['d1']['pass %']:g}%: the best of every design.", MX + half + 70, Y0, half - 70, fs=16)
note(c, "decision", "Some rules are not trade-offs. Find them in the first meeting; they decide the architecture "
     "<b>before</b> any model comparison. Here C18 rules out every hosted API, however it is contracted, and the "
     "pilot becomes the <b>quality bar</b> instead.", MX + half + 70, Y0 - 210, half - 70, fs=16)
note(c, "simple", "A brilliant consultant in another city. To help, they need the customer's file. The bank's rule "
     "says the file doesn't leave the building. So you hire someone to sit <b>inside</b>, and train them on the "
     "circulars.", MX, Y0 - 390, half + 40, fs=16)

# ---- 10 what on-prem means
c = D.new("What \"on-prem\" means", 2, "Everything that touches customer data runs inside the bank's data centre")
flow(c, MX, Y0 - 70, CW, 70, [("Branch staff", NAVY), ("Gateway\n(SSO, limits)", BLUE),
                              ("Search over\ncirculars", TEAL), ("Open model\non 4 GPUs", GREEN),
                              ("Answer +\ncircular", PURPLE)], gap=26, fs=15)
for i, (t, b, col) in enumerate([
        ("The model", "Open weights you download once, check and run yourself. No API key, no outside call: the "
         "weights are just a file on the bank's disks.", GREEN),
        ("The search", "Questions hold customer data too (\"Rajesh Pawar's gold loan…\"), so the search index runs "
         "inside as well.", TEAL),
        ("The walls", "Firewall default-deny outbound; vendor telemetry off; logs without customer data; a nightly "
         "scan to prove it.", RED)]):
    card(c, MX + i * (w3 + 20), Y0 - 110, w3, 170, t, b, col, fs=15.5)
note(c, "fde", "Draw this on the CISO's whiteboard in the first week: every box, every arrow, and <b>where each "
     "could reach the outside</b>. The ones you can't answer for (the serving software's own settings, the log "
     "shipper) are your Part 4.", MX, Y0 - 310, half, fs=16)
note(c, "watch", "On-prem also means the bank runs the hardware: two sites (data centre and disaster recovery), "
     "patches, GPU spares, capacity. Price it in from day one.", MX + half + 30, Y0 - 310, half, fs=16)

# ---- 11 choosing an open model
c = D.new("Choosing an open model", 2, "Quality with the circulars, by kind of question (simulated, typical of open models)")
rows = [["Model", "Policy", "Marathi", "Loan files", "Weights at 16-bit", "At 8-bit"]]
for k in ("hosted", "70b", "32b", "8b"):
    q = A.WITH_CIRCULARS[k]
    name = "Hosted pilot (reference)" if k == "hosted" else S.OPEN[k].label
    wt = "" if k == "hosted" else f"{S.weights_gb(S.OPEN[k], 'fp16'):g} GB"
    w8 = "" if k == "hosted" else f"{S.weights_gb(S.OPEN[k], 'int8'):g} GB"
    rows.append([name, f"{100 * q['policy']:g}%", f"{100 * q['marathi']:g}%", f"{100 * q['loan']:g}%", wt, w8])
tbl(c, rows, [CW * 0.26, CW * 0.12, CW * 0.12, CW * 0.14, CW * 0.18, CW * 0.18], MX, Y0, fs=16,
    colours={2: LGREEN})
note(c, "decision", "Start with the 70B model: it is the only one within reach of the pilot on Marathi. Then make it "
     "fit and fast. Going smaller first saves GPUs and loses the users the bank cares about (Part 4 shows by how "
     "much).", MX, Y0 - 230, half, fs=16)
note(c, "watch", "Check the licence (commercial use, any user limits), where the weights came from (a checksum from "
     "the publisher), and that nothing in the serving stack downloads anything at run time.", MX + half + 30,
     Y0 - 230, half, fs=16)

# ---- 12 memory
c = D.new("Will it fit? Weights and the KV cache", 2, "A generic 80 GB GPU; rounded numbers, as on a whiteboard")
codebox(c, f"""weights   = parameters × bytes per parameter
            70B × 2 bytes (16-bit) = 140 GB
            70B × 1 byte  (int8)   =  70 GB

KV cache  = 2 (K and V) × layers × KV heads × head size × 2 bytes
            2 × 80 × 8 × 128 × 2   = {KV:,} bytes a token
            × 5,000 tokens         ≈ {KV * 5000 / 1e9:.1f} GB per question in flight

usable    = GPUs × 80 GB × 90%  (10% for the framework)""", MX, Y0, half + 60, fs=13.5, title="the arithmetic")
rows = [["Weights", "GPUs", "Weights GB", "Free for KV", "At once"]]
for q, g in (("fp16", 2), ("fp16", 4), ("int8", 4), ("int4", 4)):
    m = MEM[(q, g)]
    rows.append([q, g, f"{m['weights GB']:g}", f"{m['free for KV cache GB']:g}", m["requests in flight"]])
tbl(c, rows, [80, 60, 100, 110, 110], MX + half + 90, Y0, fs=13.5, colours={1: LRED, 3: LGREEN})
note(c, "simple", "The weights are the textbook: loaded once. The KV cache is the notes the model keeps for <b>each "
     "question it is working on</b>. Room for the textbook and no room for notes means one student at a time.",
     MX, Y0 - 300, half + 60, fs=16)
note(c, "watch", "On 2 GPUs the 70B model <b>loads</b>, answers a demo question, and has room for 2 questions. "
     "\"It works\" in the pilot, and queues on the first busy morning.", MX + half + 90, Y0 - 260, CW - half - 90,
     fs=16)

# ---- 13 prefill and decode
c = D.new("Will it be fast? Prefill and decode", 2, "Two phases, two different limits")
for i, (t, b, col) in enumerate([
        ("Prefill: read the prompt", f"About 2 × parameters operations a token: <b>compute-bound</b>. 4,500 tokens on "
         f"4 GPUs at 16-bit: <b>{PF:.2f} s</b> before the first word.", BLUE),
        ("Decode: write the answer", f"Each new token reads <b>all the weights</b> once: <b>memory-bandwidth-bound</b>. "
         f"One step on 4 GPUs: <b>{STEP * 1000:.0f} ms</b>; 250 tokens ≈ {250 * STEP:.1f} s.", PURPLE),
        ("The queue", f"One question alone: about {PF + 250 * STEP:.0f} s start to finish. At the peak a new one "
         "arrives <b>every second</b>. One at a time, the queue never empties.", RED)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=15.5)
note(c, "fde", "Two levers follow from this. Decode is limited by reading the weights, so <b>share each read</b> "
     "across many questions (batching). Prefill is limited by compute, so <b>don't recompute</b> what is the same on "
     "every question (prefix caching). int8 helps both: half the bytes to read, faster maths.", MX, Y0 - 220, half,
     fs=16)
note(c, "simple", "Prefill is reading the question paper; decode is writing the answer one word at a time, and for "
     "each word the model flips through its whole textbook. Flip once, write a word for every student in the room.",
     MX + half + 30, Y0 - 220, half, fs=16)

# ---- 14 golden set
c = D.new(f"The golden set: {NQ} questions", 2, "Facts from the circulars, the staff's own arithmetic, loan files with customer data")
rows = [["Kind", "easy", "hard", "What a right answer must contain"],
        ["Policy, English", int(cnt.loc["policy", "easy"]), int(cnt.loc["policy", "hard"]), "every number and word "
                                                                                            "from the circular"],
        ["Policy, Marathi", int(cnt.loc["marathi", "easy"]), int(cnt.loc["marathi", "hard"]), "the same; "
                                                                                              "Devanagari digits count"],
        ["Loan files", int(cnt.loc["loan", "easy"]), int(cnt.loc["loan", "hard"]), "amount, days overdue, and the one "
                                                                                   "right classification"]]
tbl(c, rows, [170, 70, 70, half + 40 - 310], MX, Y0, fs=14.5)
h = G.by_id()["POL-03"]
codebox(c, f"""id:        {h['id']}  (policy, hard)
question:  {h['question'][:29]}
           {h['question'][30:60]}
           {h['question'][60:]}
needs:     the number {h['numbers'][0]}
           (₹1,80,000 · Rs 180000 · Devanagari digits count)
right:     {G.ANSWER_TEXT[h['id']]}""", MX + half + 70, Y0, half - 70, fs=12.5, title="one golden question")
note(c, "fde", "Hard questions apply a circular to the customer's numbers (75% of ₹2,40,000; 7.00% + 0.50%; 95 days "
     "→ NPA). Write them from real branch questions: that's where a model that only <b>quotes</b> the circular fails.",
     MX, Y0 - 210, half, fs=16)
note(c, "watch", "Loan files must say <b>only</b> the right classification. \"Standard, though it may become an NPA\" "
     "fails: a credit officer reads the first word.", MX + half + 70, Y0 - 250, half - 70, fs=16)

# ---- 15 gate
c = D.new("The gate: six rules, run by code", 2, f"Every design, {NQ} questions × 3 runs; the peak simulated for an hour")
how = ["every request's outbound connections, from the audit", "the nightly scan's patterns over every log line",
       "paired with the hosted pilot, all questions", "paired with the hosted pilot, Marathi only",
       "an hour at one question a second, simulated", "fewest GPUs that meet 3 s"]
rows = [["Rule", "Measured how", "Limit"]] + [[r.rule, how[i], r.limit] for i, r in GATE["d6"]["table"].iterrows()]
tbl(c, rows, [CW * 0.4, CW * 0.4, CW * 0.2], MX, Y0, fs=15.5)
note(c, "decision", "Quality rules compare the <b>point estimate</b> with the limit and show the interval beside it. "
     "With 15 Marathi questions the interval is about ±8 points wide: the limit is set with that in mind, and the "
     "golden set grows every month (every reported wrong answer becomes a question).", MX, Y0 - 330, half, fs=16)
note(c, "simple", "A new branch officer's probation: no customer papers taken home, ever; answers checked against "
     "the senior officer's on the same questions; fast enough at month-end; and no second desk needed.",
     MX + half + 30, Y0 - 330, half, fs=16)

# ================================================================== PART 3 · BUILD
c = D.new("Design 2: an open 70B model on our GPUs", 3, "Nothing leaves. And it doesn't know the bank.")
r2 = A.answer(G.by_id()["POL-03"], DS["d2"])
codebox(c, f"""Q: {G.by_id()['POL-03']['question'][:44]}
   {G.by_id()['POL-03']['question'][44:]}

design 2 (no circulars):
  "{r2.text[:48]}
   {r2.text[48:]}"

right answer:
  "{G.ANSWER_TEXT['POL-03']}\"""", MX, Y0, half + 60, fs=13, title="POL-03")
rows = [["", "1. Pilot", "2. Open 70B"], ["Leaves the bank", int(M.run(DS["d1"]).outbound.sum()), 0],
        ["Policy pass %", SC["d1"]["policy pass %"], SC["d2"]["policy pass %"]],
        ["Marathi pass %", SC["d1"]["marathi pass %"], SC["d2"]["marathi pass %"]],
        ["Loan files pass %", SC["d1"]["loan pass %"], SC["d2"]["loan pass %"]]]
tbl(c, rows, [200, 110, 120], MX + half + 90, Y0, fs=16)
note(c, "numbers", f"<b>{SC['d2']['policy pass %']:g}%</b> on policy questions: the bank's rates and limits were never "
     "in any model's training data. Loan files are fine: the numbers are in the file, and the NPA rule (90 days) is "
     "well known.", MX + half + 90, Y0 - 190, CW - half - 90, fs=16)
note(c, "watch", "It doesn't say \"I don't know\". It says something general and plausible. In a bank, a confident "
     "wrong rate is worse than no answer.", MX, Y0 - 250, half + 60, fs=16)

# ---- 17 retrieval
c = D.new("Design 3: read the circulars", 3, "Retrieval puts the three matching circulars in the prompt")
qs3 = [("A customer brings gold valued at ₹2,40,000…", "POL-03"), ("(Marathi) Grahakache sone ₹1,20,000 kimtiche aahe…", "MAR-02"),
       ("Can I, as branch manager, sanction a ₹12 lakh loan?", "POL-27"), ("(Marathi) Hapta 100 divas thakla aahe…", "MAR-10")]
rows = [["Question", "Retrieved (first = used)"]] + [[q, ", ".join(kb.retrieve(G.by_id()[i]["question"]))]
                                                     for q, i in qs3]
tbl(c, rows, [half * 0.66, half * 0.34], MX, Y0, fs=14)
rows = [["", "2. No circulars", "3. With circulars"],
        ["Policy pass %", SC["d2"]["policy pass %"], SC["d3"]["policy pass %"]],
        ["Marathi pass %", SC["d2"]["marathi pass %"], SC["d3"]["marathi pass %"]],
        ["All questions", SC["d2"]["pass %"], SC["d3"]["pass %"]],
        ["Prompt tokens (policy)", f"{S.TOKENS['policy']['bare']:,}", f"{S.TOKENS['policy']['input']:,}"]]
tbl(c, rows, [200, 150, 160], MX + half + 30, Y0, fs=16, colours={3: LGREEN})
note(c, "decision", "Retrieval, not fine-tuning: the rates change by circular, retrieval reads the current one and "
     "the answer names it (C01), so staff can check. The circulars are English; a list of <b>staff words and Marathi "
     "terms</b> per circular (sone → gold → C01) lets Marathi questions find them.", MX, Y0 - 230, half, fs=16)
note(c, "watch", f"Quality is fixed, speed is broken: prompts are 3 times longer, and on one server one question at "
     f"a time the month-end queue <b>never empties</b> (first token p95: {secs(SRV['d3']['first token p95 s'])}).",
     MX + half + 30, Y0 - 230, half, fs=16)

# ---- 18 int8
c = D.new("Design 4: int8 weights", 3, "Half the memory, faster prefill, quality you can't measure the difference in")
rows = [["", "fp16 (design 3)", "int8 (design 4)"],
        ["Weights", f"{MEM[('fp16', 4)]['weights GB']:g} GB", f"{MEM[('int8', 4)]['weights GB']:g} GB"],
        ["Questions in flight (4 GPUs)", MEM[("fp16", 4)]["requests in flight"], MEM[("int8", 4)]["requests in flight"]],
        ["Prefill, 4,500 tokens", f"{S.prefill_seconds(M70, 'fp16', 4, 4500):.2f} s",
         f"{S.prefill_seconds(M70, 'int8', 4, 4500):.2f} s"],
        ["One decode step", f"{S.step_seconds(M70, 'fp16', 4) * 1000:.0f} ms", f"{S.step_seconds(M70, 'int8', 4) * 1000:.0f} ms"],
        ["Pass % (golden set)", SC["d3"]["pass %"], SC["d4"]["pass %"]],
        ["GPUs to meet 3 s, one at a time", gpus(SRV["d3"]["GPUs needed"]), gpus(SRV["d4"]["GPUs needed"])]]
tbl(c, rows, [half * 0.5, half * 0.25, half * 0.25], MX, Y0, fs=16, colours={6: LRED})
note(c, "simple", "Writing every number in the textbook with 8 digits instead of 16. For this model, nobody notices "
     "the rounding; the book is half the weight, and flipping through it is twice as fast.", MX + half + 30, Y0,
     half, fs=16)
note(c, "numbers", f"Still <b>{gpus(SRV['d4']['GPUs needed'])} GPUs</b> to meet the peak one question at a time. int8 "
     "is a good step and not the answer: the server is still doing one thing at once.", MX + half + 30, Y0 - 190,
     half, fs=16)

# ---- 19 batching
c = D.new("Design 5: continuous batching", 3, "Every decode step writes a token for every question in flight")
codebox(c, """one at a time                     continuous batching
step 1: read weights → Q1 tok 1   step 1: read weights → Q1..Q40, 1 token each
step 2: read weights → Q1 tok 2   step 2: read weights → Q1..Q41 (Q41 joined)
…250 steps, then Q2 starts        Q7 finished → its KV freed, Q42 takes the slot""", MX, Y0, CW, fs=13.5,
        title="the same weight read, shared")
rows = [["", "4. int8, one at a time", "5. + Continuous batching"],
        ["First token p50 at the peak", secs(SRV["d4"]["first token p50 s"]), secs(SRV["d5"]["first token p50 s"])],
        ["First token p95 at the peak", secs(SRV["d4"]["first token p95 s"]), secs(SRV["d5"]["first token p95 s"])],
        ["GPUs needed for 3 s", gpus(SRV["d4"]["GPUs needed"]), gpus(SRV["d5"]["GPUs needed"])]]
tbl(c, rows, [half * 0.5, half * 0.25, half * 0.25], MX, Y0 - 150, fs=16)
note(c, "numbers", f"From {gpus(SRV['d4']['GPUs needed'])} GPUs to <b>{SRV['d5']['GPUs needed']}</b>. Still over the "
     f"budget, and p95 {secs(SRV['d5']['first token p95 s'])}: the questions now wait for <b>prefill</b>, which runs "
     "one prompt at a time and competes with the decode steps.", MX + half + 30, Y0 - 150, half, fs=16)
note(c, "fde", "Every serious serving engine does continuous batching; your job is to <b>check it is on</b>, size "
     "its KV-cache memory, and measure the peak with your own prompt lengths.", MX, Y0 - 330, half, fs=16)

# ---- 20 prefix caching
c = D.new("Design 6: prefix caching", 3, "The same instructions on every question: keep their KV, skip that prefill")
hbars(c, MX, Y0, half - 20, [("Persona, rules, instructions", S.TOKENS["policy"]["shared"], GREEN,
                              f"{S.TOKENS['policy']['shared']:,} kept"),
                             ("Three circulars + the question", S.TOKENS["policy"]["input"] - S.TOKENS["policy"]["shared"],
                              BLUE, f"{S.TOKENS['policy']['input'] - S.TOKENS['policy']['shared']:,} computed")],
      labw=250, fs=14, bh=34, gap=16)
rows = [["", "5. Batching", "6. + Prefix caching"],
        ["First token p50 at the peak", secs(SRV["d5"]["first token p50 s"]), secs(SRV["d6"]["first token p50 s"])],
        ["First token p95 at the peak", secs(SRV["d5"]["first token p95 s"]), secs(SRV["d6"]["first token p95 s"])],
        ["GPUs needed for 3 s", gpus(SRV["d5"]["GPUs needed"]), gpus(SRV["d6"]["GPUs needed"])],
        ["Gate", GATE["d5"]["verdict"], GATE["d6"]["verdict"]]]
tbl(c, rows, [half * 0.5, half * 0.25, half * 0.25], MX + half + 70, Y0, fs=16, colours={4: LGREEN})
note(c, "simple", "Project 6's prompt caching, on your own server: the model has already read the rule book this "
     "morning, so for each new question it reads only the question and the three circulars.", MX, Y0 - 160,
     half + 40, fs=16)
note(c, "decision", f"<b>p95 {SRV['d6']['first token p95 s']} s on 4 GPUs.</b> Every rule passes. The order matters "
     "for the board: the expensive alternative (8 GPUs a site) was <b>measured and avoided</b>, not guessed.",
     MX + half + 70, Y0 - 230, half - 40, fs=16)
note(c, "watch", "Put the shared part <b>first</b> and keep it byte-identical: the same rule as Project 6. A date or "
     "a branch name at the top and every prefix is new.", MX, Y0 - 340, half + 40, fs=16)

# ---- 21 the walls
c = D.new("The walls: what leaves and what is written", 3, "Firewall default-deny, telemetry off, logs without customer data")
codebox(c, A.answer(G.by_id()["LOAN-02"], D6).log, MX, Y0, CW, fs=13.5, title="design 6's log line for a loan file")
for i, (t, b, col) in enumerate([
        ("Firewall", "Outbound default-deny for the GPU servers and the search index. Any blocked attempt is an "
         "alarm, not a statistic.", RED),
        ("The serving software", "Telemetry, update checks, model downloads: off in the build, checked after every "
         "upgrade.", AMBER),
        ("Logs", "Request id, kind, circulars used, timings. No prompt, no answer. A nightly scan for PAN, account "
         "and phone patterns proves it.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0 - 110, w3, 170, t, b, col, fs=15.5)
note(c, "fde", "The log line is enough to debug most things: which circulars were used, how long it took. When you "
     "need the text, read it <b>on the server, with the CISO's approval</b>, and don't ship it anywhere.", MX,
     Y0 - 310, CW, fs=16)

# ---- 22 architecture
c = D.new("The architecture we ship", 3, "Inside the data centre; the same build at the DR site")
flow(c, MX, Y0 - 70, CW, 70, [("Branch staff\nEnglish · Marathi", NAVY), ("Gateway\nSSO · limits", BLUE),
                              ("Retrieval\n18 circulars", TEAL), ("70B int8 · 4 GPUs\nbatching · prefix cache", GREEN),
                              ("Answer with\nthe circular", PURPLE)], gap=22, fs=14)
para(c, "<b>Around it</b>: the golden set and gate on every change; firewall default-deny with an alarm; redacted "
     "logs with a nightly scan; GPU health, latency and capacity alarms; the DR site.", MX, Y0 - 100, CW,
     st(16, color=PURPLE))
for i, (t, b, col) in enumerate([
        ("Memory budget (4 × 80 GB)", f"Weights {MEM[('int8', 4)]['weights GB']:g} GB · KV cache "
         f"{MEM[('int8', 4)]['free for KV cache GB']:g} GB ≈ {MEM[('int8', 4)]['requests in flight']} questions in "
         "flight · 10% for the framework.", BLUE),
        ("Peak performance", f"One question a second: first token p50 {SRV['d6']['first token p50 s']} s, p95 "
         f"{SRV['d6']['first token p95 s']} s; whole answer p95 {SRV['d6']['answer p95 s']} s.", GREEN),
        ("Quality", f"{SC['d6']['pass %']:g}% vs the pilot's {SC['d1']['pass %']:g}% ({PAIR['difference']:+g} points); "
         f"Marathi {SC['d6']['marathi pass %']:g}% ({PAIRM['difference']:+g}).", NAVY)]):
    card(c, MX + i * (w3 + 20), Y0 - 160, w3, 170, t, b, col, fs=15)
note(c, "why", "Nothing here is exotic. An open model, a search index, a serving engine with two settings turned on, "
     "a firewall and good logs. What makes it work is that <b>each choice was measured against the bank's own "
     "rules</b>.", MX, Y0 - 360, CW, fs=17)

# ================================================================== PART 4 · REAL-WORLD MESS
c = D.new("Break 1: the vendor's telemetry", 4, "\"Send anonymous usage statistics\": on by default")
b = "telemetry_on"
rows = [["", "Design 6", "+ telemetry on"],
        ["Connections out (golden set)", 0, int(M.run(BAD[b]).outbound.sum())],
        ["Where to", "nowhere", A.TELEMETRY_HOST],
        ["What", "", "usage statistics and the last error trace"],
        ["Pass %", SC["d6"]["pass %"], BSC[b]["pass %"]],
        ["Gate", "SHIP", BG[b]["verdict"]]]
tbl(c, rows, [half * 0.4, half * 0.2, half * 0.4], MX, Y0, fs=15.5, colours={1: LRED})
note(c, "watch", "Error traces can hold the prompt that caused the error: a loan file, a PAN. \"Anonymous\" is the "
     "vendor's word, not the CISO's.", MX + half + 30, Y0, half, fs=16)
note(c, "fde", "Three habits: firewall default-deny for the servers (so a setting can't leak, only try); "
     "<b>alarm on any blocked attempt</b>; and a release checklist line: \"telemetry, update checks and downloads "
     "off\" after every upgrade. Part 5 shows the day an upgrade switched it back on.", MX + half + 30, Y0 - 150,
     half, fs=16)
note(c, "simple", "A new photocopier that emails usage reports to its maker. Harmless, until the report includes "
     "the last page it jammed on.", MX, Y0 - 260, half, fs=16)

# ---- 24 debug logs
c = D.new("Break 2: \"log full prompts for debugging\"", 4, "Never crosses the firewall; breaks C18 anyway")
b = "log_prompts"
lg = A.answer(G.by_id()["LOAN-02"], BAD[b]).log
codebox(c, lg[:118] + "\n  " + lg[118:236] + "\n  " + lg[236:354] + "…", MX, Y0, CW, fs=12.5,
        title="the same loan file, with full prompt logging")
rows = [["", "Design 6", "+ full prompt logging"],
        ["Log lines with PAN, account or phone", 0, int(M.run(BAD[b])["pii in log"].sum())],
        ["Connections out", 0, int(M.run(BAD[b]).outbound.sum())],
        ["Gate", "SHIP", BG[b]["verdict"]]]
tbl(c, rows, [half * 0.5, half * 0.2, half * 0.3], MX, Y0 - 150, fs=15.5)
note(c, "watch", "The central log system is searchable by 40 people and a vendor's support team, and it keeps logs "
     "for a year. C18 says \"not in any log in readable form\": this is that.", MX + half + 30, Y0 - 150, half, fs=16)
note(c, "fde", "You wrote <b>redact()</b> in the notebook: PAN, account and phone patterns replaced, amounts and "
     "days kept. Run it in the logger as a safety net, and as a <b>nightly scan</b> over everything as the proof.",
     MX, Y0 - 340, CW, fs=16)

# ---- 25 int4
c = D.new("Break 3: int4 to save memory", 4, "English barely moves. Marathi falls.")
b = "int4_everywhere"
rows = [["", "Design 6 (int8)", "int4"], ["Weights", f"{MEM[('int8', 4)]['weights GB']:g} GB",
                                          f"{MEM[('int4', 4)]['weights GB']:g} GB"],
        ["Policy (English) pass %", SC["d6"]["policy pass %"], BSC[b]["policy pass %"]],
        ["Marathi pass %", SC["d6"]["marathi pass %"], BSC[b]["marathi pass %"]],
        ["Marathi vs the pilot", f"{PAIRM['difference']:+g}", f"{PAIR4['difference']:+g}"],
        ["First token p95 at the peak", f"{SRV['d6']['first token p95 s']} s", f"{M.serving(BAD[b])['first token p95 s']} s"],
        ["Gate", "SHIP", BG[b]["verdict"]]]
tbl(c, rows, [half * 0.5, half * 0.25, half * 0.25], MX, Y0, fs=16, colours={3: LRED})
note(c, "why", "Less of what a model learned was in Marathi. Squeezing the weights to 4 bits costs the parts it "
     "knows least well the most. On the average of all 60 questions it looks like a 2-point loss.",
     MX + half + 30, Y0, half, fs=16)
note(c, "watch", "And it isn't even faster here: 4-bit weights are unpacked to 16-bit for the maths, so prefill is "
     "slower than int8. Memory you didn't need, quality you did.", MX + half + 30, Y0 - 170, half, fs=16)

# ---- 26 small model
c = D.new("Break 4: \"a small 8B model, it's fast\"", 4, "Fast is not the rule that's failing")
b = "small_model"
rows = [["", "70B int8 (design 6)", "8B int8"],
        ["Weights", f"{S.weights_gb(M70, 'int8'):g} GB", f"{S.weights_gb(S.OPEN['8b'], 'int8'):g} GB"],
        ["First token p95 at the peak", f"{SRV['d6']['first token p95 s']} s", f"{M.serving(BAD[b])['first token p95 s']} s"],
        ["Pass % all", SC["d6"]["pass %"], BSC[b]["pass %"]],
        ["Marathi pass %", SC["d6"]["marathi pass %"], BSC[b]["marathi pass %"]],
        ["Loan files pass %", SC["d6"]["loan pass %"], BSC[b]["loan pass %"]],
        ["Gate", "SHIP", BG[b]["verdict"]]]
tbl(c, rows, [half * 0.5, half * 0.25, half * 0.25], MX, Y0, fs=16, colours={4: LRED})
note(c, "decision", "When the hardware rule passes easily, it's tempting to trade it for quality nobody measured. "
     "The gate measured it: a smaller model is a different product. If the bank ever needs one (a branch "
     "laptop?), it gets its own golden-set run.", MX + half + 30, Y0, half, fs=16)
note(c, "simple", "A trainee who answers instantly and gets every third Marathi question wrong. Quick, and the "
     "staff stop asking.", MX + half + 30, Y0 - 200, half, fs=16)

# ---- 27 is it worse
c = D.new("Is −1.7 points worse than the pilot?", 4, "Paired question by question, three runs each")
rows = [["Comparison", "Difference (points)", "95% interval", "Questions better / worse / same", "Limit", "OK"]]
for name, p, lim in (("All questions", PAIR, 3), ("Marathi", PAIRM, 8)):
    rows.append([name, f"{p['difference']:+g}", f"{p['low']:+g} to {p['high']:+g}",
                 f"{p['better']} / {p['worse']} / {p['same']}", f"≥ −{lim}", "✓" if p["difference"] >= -lim else "✗"])
rows.append(["Marathi, int4", f"{PAIR4['difference']:+g}", f"{PAIR4['low']:+g} to {PAIR4['high']:+g}",
             f"{PAIR4['better']} / {PAIR4['worse']} / {PAIR4['same']}", "≥ −8", "✗"])
tbl(c, rows, [CW * 0.18, CW * 0.16, CW * 0.16, CW * 0.26, CW * 0.12, CW * 0.12], MX, Y0, fs=16, colours={3: LRED})
note(c, "numbers", f"Design 6 is a little worse than the pilot: {PAIR['worse']} questions out of {NQ} sometimes "
     "wrong where the pilot was right, none the other way. Inside the limit the board signed. The int4 interval sits "
     "<b>entirely below zero</b>: clearly worse, not noise.", MX, Y0 - 200, half, fs=16)
note(c, "interview", "\"Your on-prem model is worse than the API.\" Yes, by about 2 points, measured, inside a limit "
     "the board set before seeing results; and it is the only design their own rule allows. Say all three parts.",
     MX + half + 30, Y0 - 200, half, fs=16)

# ================================================================== PART 5 · SCALE IT UP
c = D.new("A year on-prem", 5, "2027, simulated: one row per branch hour at the primary site")
rows = [["Month", "Questions", "Marathi", "Loan files", "Busiest hour (q/s)", "Worst p95 s"]]
for _, r in MONTHLY.iterrows():
    rows.append([int(r.month), f"{int(r.questions):,}", f"{int(r.marathi):,}", f"{int(r.loan_files):,}",
                 f"{r.peak_per_second:.2f}", f"{r.worst_p95_s:g}"])
tbl(c, rows, [70, 120, 110, 110, 160, 120], MX, Y0, fs=13)
note(c, "client", "\"With the hosted pilot, who watched the servers?\" The provider did. Patching, scaling, a failed "
     "GPU at 9 am: someone else's problem. <b>On-prem, it's yours.</b>", MX + 730, Y0, CW - 730, fs=16)
note(c, "numbers", f"{int(YEAR.questions.sum()):,} questions in the year, 3% more each month. The peaks are "
     "month-ends, quarter-ends and the 31 March close. September's worst hour is the GPU failure (slide 30).",
     MX + 730, Y0 - 180, CW - 730, fs=16)

# ---- 29 telemetry came back
c = D.new("12 June: the telemetry came back", 5, "An upgrade of the serving software, on a Saturday")
rows = [["Date", "Hours", "Blocked connections"]] + [[str(r.date)[:10], int(r.hours), int(r.blocked_connections)]
                                                     for r in EGRESS.itertuples()]
tbl(c, rows, [180, 100, 220], MX, Y0, fs=16)
a = ALARMS.loc["Egress: any blocked connection out"]
note(c, "numbers", f"The upgrade reset \"send usage statistics\" to its default. The firewall blocked every attempt, "
     f"and the egress alarm paged the CISO at <b>{a['first fired'][11:16]} on {a['first fired'][:10]}</b>: "
     f"{a['hours to notice']} hours after it started. Fixed Monday morning; the checklist gained a line.",
     MX + 540, Y0, CW - 540, fs=16)
note(c, "why", "Without default-deny, nothing would have blocked it and nothing would have alarmed: the data would "
     "have left, quietly, every few minutes, all weekend. <b>Block first, alarm on the block.</b>", MX, Y0 - 210,
     CW, fs=17)
note(c, "simple", "A burglar alarm that rings when someone tries the door, not only when they get in.", MX,
     Y0 - 330, CW, fs=16)

# ---- 30 GPU failure
c = D.new("28 September: a GPU failed", 5, "Two GPUs down to keep pairs; the quarter-end peak the next morning")
wk = YEAR[(YEAR.ts >= "2027-09-27") & (YEAR.ts < "2027-10-02") & (YEAR.questions > 0)].reset_index(drop=True)
linechart(c, MX, Y0, half + 80, 330, [("first token p95", [(i, v) for i, v in enumerate(wk.p95_s)], RED),
                                      ("questions a second", [(i, 5 * v) for i, v in enumerate(wk.per_second)], BLUE)],
          "branch hours from 27 September", "seconds (load × 5)", 8, xmax=len(wk), line=3)
lat = ALARMS.loc["Latency: first-token p95 over 3 s for an hour"]
hw = ALARMS.loc["Hardware: fewer than 4 GPUs up"]
note(c, "numbers", f"<b>{len(SLOW)} hours over 3 s</b>, all at the quarter-end peak on 2 GPUs (worst "
     f"{SLOW.p95_s.max():g} s). The latency alarm fired {lat['hours to notice']} hours after the failure. The "
     f"hardware alarm fired at once: {hw['first fired'][:16]}.", MX + half + 110, Y0, half - 110, fs=16)
note(c, "fde", "Alarm on the <b>cause</b> (GPUs up, temperatures, errors), not only the symptom (slow answers). The "
     "symptom waits for a busy hour; the cause gives you a day to move load to the DR site or get the part.",
     MX + half + 110, Y0 - 190, half - 110, fs=16)

# ---- 31 forecast
c = D.new("When to buy the next server", 5, "Design 6's first-token p95 as load grows, on 4 GPUs and on 2")
xs, y4 = scale.curve(4)
_, y2 = scale.curve(2)
linechart(c, MX, Y0, half + 80, 330, [("4 GPUs", [(a, b) for a, b in zip(xs, y4) if a <= 2.7], GREEN),
                                      ("2 GPUs", [(a, b) for a, b in zip(xs, y2) if a <= 2.7], RED)],
          "questions a second", "first token p95 (s)", 8, xmax=2.8, line=3)
rows = [["", ""], ["Busiest hour of 2027", f"{FC['busiest hour in 2027 (questions a second)']} q/s (month "
                                           f"{FC['month']})"],
        ["One 4-GPU server holds", f"{FC['one 4-GPU server holds up to']} q/s"], ["Headroom", FC["headroom"]],
        ["At 3% growth a month, full in", FC["the server is full in"]],
        ["Order the second server by", list(FC.values())[-2]]]
tbl(c, rows, [220, half - 330], MX + half + 110, Y0, fs=15, head=False)
note(c, "decision", "Buying takes months (approval, procurement, racking, the golden set on the new server). The "
     "forecast goes to finance <b>with the lead time already subtracted</b>, and is re-run every quarter from the "
     "logs.", MX + half + 110, Y0 - 220, half - 110, fs=16)

# ---- 32 what to watch
c = D.new("What to watch, every hour and every night", 5, "The alarms a hosted provider used to run for you")
rows = [["Alarm", "Normal", "Fires when", "Caught in 2027"],
        ["Egress", "0 blocked connections", "any blocked attempt", f"telemetry after an upgrade: "
                                                                   f"{ALARMS.loc['Egress: any blocked connection out', 'hours to notice']} h"],
        ["Log scan (nightly)", "0 lines with PAN / account / phone", "any line", "debug logging left on: "
         f"{ALARMS.loc['Logs: nightly scan for PAN, account and phone numbers', 'hours to notice']} h"],
        ["Hardware", "4 GPUs up, temperatures normal", "fewer than 4, or errors", "GPU failure: 0 h"],
        ["Latency", f"p95 ≈ {SRV['d6']['first token p95 s']} s at the peak", "p95 over 3 s for an hour",
         f"GPU failure at the peak: {ALARMS.loc['Latency: first-token p95 over 3 s for an hour', 'hours to notice']} h"],
        ["Capacity (quarterly)", f"headroom {FC['headroom']}", "headroom under 1.3×", "order by " + list(FC.values())[-2]],
        ["Quality (monthly)", f"golden set {SC['d6']['pass %']:g}%", "a rule fails", "every model or prompt change"]]
tbl(c, rows, [CW * 0.18, CW * 0.27, CW * 0.22, CW * 0.33], MX, Y0, fs=14.5)
note(c, "simple", "A hospital's own generator: it works for years, as long as someone tests it every month, checks "
     "the fuel, and orders a bigger one before the new wing opens.", MX, Y0 - 340, CW, fs=16)

# ================================================================== PART 6 · PROVE & HAND OVER
c = D.new("Six designs, one table", 6, "The slide the board's risk committee, the CISO and the COO sign")
rows = [["Design", "Leaves", "Pass %", "Policy", "Marathi", "Loans", "First token p95", "GPUs", "Gate"]]
for _, r in LAD.iterrows():
    rows.append([r.design, int(r["leaves the bank"]), r["pass %"], r["policy pass %"], r["marathi pass %"],
                 r["loan pass %"], r["first token p95 s"].replace(" (the queue keeps growing)", ""),
                 r["GPUs needed"], r.gate])
tbl(c, rows, [CW * 0.22, CW * 0.07, CW * 0.08, CW * 0.08, CW * 0.09, CW * 0.08, CW * 0.14, CW * 0.12, CW * 0.12],
    MX, Y0, fs=15, colours={6: LGREEN})
note(c, "decision", "Ship design 6. Each block is a different rule: the pilot leaks, the bare model guesses, three "
     "designs are too slow for the hardware. The table is also <b>the order to build in</b> at the next bank.", MX,
     Y0 - 330, half, fs=16)
note(c, "numbers", f"Nothing leaves; {SC['d6']['pass %']:g}% vs the pilot's {SC['d1']['pass %']:g}% "
     f"({PAIR['difference']:+g} points, Marathi {PAIRM['difference']:+g}); first token p95 "
     f"{SRV['d6']['first token p95 s']} s at the peak on the 4 GPUs budgeted.", MX + half + 30, Y0 - 330, half,
     fs=16)

# ---- 34 business case
c = D.new("The business case, honestly", 6, "On-prem is not the cheap option. It is the allowed one, and it pays.")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(lakh(CASE["staff time saved ₹ a year"]), "staff time saved a year", GREEN),
                                 (f"{CASE['payback (months)']} months", f"payback on {lakh(CASE['cash up front ₹ (servers + build)'])} "
                                                                       "up front", BLUE),
                                 (f"{CASE['on-prem ÷ hosted']}×", "what the hosted API would cost", RED),
                                 (f"{OVER['payback (months)']} months", "payback if oversized (8 GPUs a site)", AMBER)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col, fs=34)
rows = [["", "₹"]] + [[k, rs(v) if "₹" in k and "per question" not in k else v] for k, v in CASE.items()
                      if k not in ("payback (months)", "on-prem ÷ hosted")]
tbl(c, rows, [half * 0.62, half * 0.38], MX, Y0 - 150, fs=14.5)
rows = [["Assumption", "Value", "Why"]] + [[a["assumption"], a["value"], a["why"]] for a in roi.assumptions_table()]
tbl(c, rows, [half * 0.42, half * 0.2, half * 0.38], MX + half + 30, Y0 - 150, fs=12.5)

# ---- 35 hand over
c = D.new("Hand over: who owns what", 6, "On-prem, the bank is the provider")
rows = [["What", "Owner", "How often"],
        ["The rules (C18, quality limits, 3 s, 4 GPUs)", "Board risk committee, CISO, COO", "Signed once; changed in "
                                                                                           "writing"],
        ["The golden set (60, growing; every reported wrong answer)", "Training team + a credit officer", "Monthly"],
        ["Circulars in the index, staff and Marathi terms", "Head-office policy team", "Every new circular, same day"],
        ["Model, quantisation, serving settings (batching, prefix cache)", "Bank IT (AI platform)", "Gate on every "
                                                                                                    "change"],
        ["Firewall, telemetry checklist, log scan", "CISO's team", "Every upgrade; scan nightly"],
        ["GPU health, latency, DR failover drill", "Bank IT operations", "Hourly alarms; drill quarterly"],
        ["Capacity forecast", "Bank IT + finance", "Quarterly, from the logs"]]
tbl(c, rows, [CW * 0.46, CW * 0.28, CW * 0.26], MX, Y0, fs=14.5)
note(c, "fde", "One line in the change process: <b>\"No gate report, no change\"</b>, and the gate includes the "
     "egress and log rules, so a serving-software upgrade goes through it like a new model would.", MX, Y0 - 360,
     CW, fs=16)

# ---- 36 demo
c = D.new("The three-minute demo", 6, "What you show the CISO, the IT head and the COO (use the playground)")
bullets(c, ["<b>Overview, Compare every design:</b> six rows, five blocked, each for a different reason.",
            "<b>Ask the assistant, LOAN-02 on design 1:</b> the whole loan file listed under \"what left\".",
            "<b>POL-03 on design 2:</b> a polite, general guess. <b>Design 6:</b> ₹1,80,000, circular C01, nothing "
            "left, a clean log line.",
            "<b>Hardware & serving:</b> 70B fp16 on 2 GPUs: room for 2 questions. Then int8, 4 GPUs, batching, "
            "prefix caching: 0.8 s at the peak.",
            "<b>Break it, 'Log full prompts':</b> PANs in the log, BLOCK. <b>'int4':</b> Marathi falls.",
            "<b>A year on-prem, Run the alarms:</b> 12 June's telemetry, the GPU caught at the cause."],
        MX, Y0, CW * 0.6, st(16.5), num=True, gap=12)
note(c, "watch", "Let the CISO pick the loan file and read the log line themselves. The point is not that the model "
     "is clever: it is that <b>you can show where every byte goes</b>.", MX + CW * 0.63, Y0, CW * 0.37, fs=16)

# ---- 37 portfolio and interview
c = D.new("Your portfolio piece, and the interview", 6, "Put it on GitHub; practise each answer in under a minute")
note(c, "fde", "<b>CV lines</b><br/><br/>• Moved a bank's AI assistant for 1,400 branch staff from a hosted API to an "
     "open-weights 70B model on the bank's own GPUs, zero customer data outside, within "
     f"{abs(PAIR['difference']):g} points of the hosted pilot on a {NQ}-question golden set in English and Marathi, "
     "using retrieval over the bank's circulars.<br/><br/>• Met a 3-second first-token p95 at month-end peak on one "
     f"4-GPU server (int8, continuous batching, prefix caching), instead of {SRV['d5']['GPUs needed']} GPUs with "
     f"batching alone or {SRV['d4']['GPUs needed']} without; payback {CASE['payback (months)']} months.<br/><br/>• "
     "Built egress, log-scan, latency and hardware alarms and a capacity forecast.", MX, Y0, half, fs=15,
     title="Put this on your CV (with your own numbers)")
qs = ["The hosted pilot was better. Why not ask for an exception?", "Retrieval or fine-tuning, and why?",
      "Walk me through the KV-cache maths.", "Why does batching help decode so much?",
      "int4 halves memory again. Why not?", "Is on-prem cheaper?", "What changes when you run it yourself?",
      "How do you know nothing leaves?"]
for i, q in enumerate(qs):
    y = Y0 - i * 62
    c.setFillColor(LIGHT); c.roundRect(MX + half + 30, y - 52, half, 52, 8, fill=1, stroke=0)
    c.setFillColor(ROSE); c.setFont("Sans-B", 20); c.drawString(MX + half + 44, y - 34, f"{i + 1}")
    para(c, q, MX + half + 80, y - 12, half - 70, st(15.5))

# ---- 38 now build it
c = D.new("Now build it", 6, "Three ways in, and the track is complete")
for i, (t, b, col) in enumerate([
        ("The notebook", "Ten parts, every code line explained. Work out the KV cache and how many questions fit, "
         "write the redaction for the logs, and find the GPU failure in a year of on-prem logs.", BLUE),
        ("The playground", "Buttons instead of code: compare every design, search the circulars, ask the assistant "
         "and see what left the building, do the GPU maths, break it, and a year on-prem.", TEAL),
        ("With your key", "Run the hosted pilot for real, on the invented data only: the real bank's data may not "
         "leave, and that is the point.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
para(c, "<b>The seven FDE projects</b>", MX, Y0 - 230, CW, st(19, color=NAVY))
rows = [["#", "Project", "What it adds"],
        ["1-3", "The Invoice Mountain · Ask Anything, Leak Nothing · Talk to the 1998 Database", "extract, retrieve, query"],
        ["4-5", "Refunds Without Regret · Prove It Before You Ship It", "agents with guardrails; evals and the gate"],
        ["6-7", "Halve the AI Bill · Nothing Leaves the Building", "cost and latency; on-prem for a regulated client"]]
tbl(c, rows, [CW * 0.07, CW * 0.6, CW * 0.33], MX, Y0 - 262, fs=14.5)

D.save()
print(f"Wrote {OUT}: {D.n} slides")
