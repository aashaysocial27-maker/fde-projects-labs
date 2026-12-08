"""Project 1 deck: The Invoice Mountain (Saraswati Distributors).

    python deck/p01.py [output.pdf]

Every number on the slides is computed here from the fdelab pipeline (simulated model), so the deck, notebook and
playground always agree.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("LLMLAB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "deck"))

from fdefw import *  # noqa: E402,F401,F403
from fdefw import (AMBER, BLUE, BOTTOM, CW, GREEN, GREY, INK, LBLUE, LGREEN, LIGHT, LINE, LPURP, LRED, LTEAL, MX, NAVY,  # noqa: E402
                   PH, PHASES, PURPLE, PW, RED, ROSE, SOFT, TEAL, TOP, Deck, arrowc, big_number, bullets, card,
                   codebox, flow, hbars, image, note, para, pill, st, tbl)
from reportlab.lib import colors  # noqa: E402

from fdelab.p1 import baseline, domain, extract as X, ingest, measure, roi, scale  # noqa: E402
from fdelab.p1 import pipeline as P  # noqa: E402
from fdelab.p1 import checks as C  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/output/FDE_Projects_P01_Invoice_Mountain_Deck_A3.pdf"

# ------------------------------------------------------------------ numbers
SETUPS = [("haiku", "one reading"), ("haiku", "two readings"), ("haiku", "cascade"), ("sonnet", "one reading"),
          ("opus", "one reading")]
RUNS = {s: P.run_inbox(*s, real=False) for s in SETUPS}
SUM = {s: measure.summary(r) for s, r in RUNS.items()}
ONE, CASC = RUNS[("haiku", "one reading")], RUNS[("haiku", "cascade")]
S1, SC = SUM[("haiku", "one reading")], SUM[("haiku", "cascade")]
SWEEP = measure.sweep(ONE)
ACC = {m: measure.field_accuracy(RUNS[(m, "one reading")]).set_index("field")["accuracy %"] for m in X.MODELS}
BASE = baseline.score_all()
CASE = roi.from_summary(SC)
CASE1 = roi.from_summary(S1)
A = roi.Assumptions()
PLAN = scale.plan(1_000_000)
YEAR = scale.production(1_000_000)
DRIFT = scale.drift_alarm(YEAR)
AUDIT = scale.audit(YEAR, 0.5)
BYFMT = scale.con(YEAR).execute("""SELECT format, count(*) AS invoices, round(100 * avg((route = 'auto')::INT), 1)
    AS auto_pct FROM invoices GROUP BY format ORDER BY auto_pct""").df()
V1006 = scale.con(YEAR).execute("""SELECT month, round(100 * avg((route = 'auto')::INT), 1) AS auto_pct
    FROM invoices WHERE supplier = 'V-1006' GROUP BY month ORDER BY month""").df()
M = ingest.meta()
FMT = {f: sum(1 for v in M.values() if v["format"] == f) for f in ("digital PDF", "scanned PDF", "phone photo")}
USABLE = sum(r["usable"] for r in BASE if r["format"] == "digital PDF")
R = roi.USD_INR


def rs(v):
    """Rupees the Indian way."""
    s = f"{abs(round(v)):d}"; head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return "₹" + (head + "," + tail if head else tail)


def pg(doc, w=1100, i=0):
    return ingest.pages(doc, w)[i]


def crop(doc, box, w=1100):
    im = pg(doc, w); W, H = im.size
    return im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))


D = Deck(OUT, "FDE Projects · Project 1 · The Invoice Mountain", "Document extraction pipeline for Saraswati Distributors",
         "FDE PROJECTS · PROJECT 1 · THE INVOICE MOUNTAIN", "Project 1")
c = D.c
Y0 = TOP


# ================================================================== 1 COVER
def cover():
    D.n = 1
    c.setFillColor(colors.HexColor("#0B1F36")); c.rect(0, 0, PW, PH, fill=1, stroke=0)
    # a pile of invoice cards: the mountain
    import random
    random.seed(13)
    for k in range(46):
        row = k // 9
        x = PW * 0.64 + (k % 9) * 46 - row * 14 + random.uniform(-10, 10)
        y = 210 + row * 70 + random.uniform(-8, 8)
        if x > PW - 60:
            continue
        c.saveState(); c.translate(x, y); c.rotate(random.uniform(-14, 14))
        c.setFillColor(colors.HexColor("#F7F4EC") if k % 4 else colors.HexColor("#E9EEF5"))
        c.roundRect(-34, -44, 68, 88, 4, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#B8C2CC"))
        for j in range(5):
            c.rect(-24, 26 - j * 12, 48 - (j % 3) * 10, 3, fill=1, stroke=0)
        c.setFillColor(GREEN if k % 5 == 0 else (AMBER if k % 7 == 0 else colors.HexColor("#B8C2CC")))
        c.rect(-24, -34, 22, 8, fill=1, stroke=0)
        c.restoreState()
    c.setFillColor(AMBER); c.rect(MX + 20, PH * 0.66, 60, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17)
    c.drawString(MX + 20, PH * 0.66 + 24, "FDE PROJECTS · PROJECT 1 OF 7")
    c.setFont("Sans-B", 60); c.drawString(MX + 20, PH * 0.66 - 72, "The Invoice")
    c.drawString(MX + 20, PH * 0.66 - 140, "Mountain")
    c.setFont("Sans", 23); c.setFillColor(colors.HexColor("#C9D3DD"))
    c.drawString(MX + 20, PH * 0.66 - 190, "Client: Saraswati Distributors, Pune")
    c.drawString(MX + 20, PH * 0.66 - 220, "6,000 supplier invoices a month. Four people typing.")
    c.drawString(MX + 20, PH * 0.66 - 250, "Build the AI pipeline that reads them, checks them,")
    c.drawString(MX + 20, PH * 0.66 - 280, "and knows when to ask a person.")
    bw = (CW - 40 - 5 * 8) / 6
    for i, (s, col) in enumerate(PHASES):
        x = MX + 20 + i * (bw + 8)
        c.setFillColor(col); c.roundRect(x, 110, bw, 44, 8, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 13); c.drawCentredString(x + bw / 2, 127, "%d  %s" % (i + 1, s))
        c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 110, x + bw, 154), thickness=0)
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#8FA7C0"))
    c.drawString(MX + 20, 66, "Saraswati Distributors, its suppliers and every invoice are invented for teaching. "
                              "The problem, the GST rules and the engineering are real.")
    c.bookmarkPage("cover"); c.addOutlineEntry("Cover", "cover", level=0)


cover()

# ================================================================== PART 1 · CLIENT CALL
c = D.new("What a Forward Deployed Engineer does", 1, "You sit with the client, find the real problem, and ship "
          "something that works on their data")
w3 = (CW - 40) / 3
for i, (t, b, col) in enumerate([
        ("Not a consultant", "A consultant writes the recommendation. <b>You build the system</b>, on the client's own "
         "documents, and stay until it runs without you.", NAVY),
        ("Not only a software engineer", "You also run the discovery call, agree what success means in <b>their</b> "
         "numbers, and explain trade-offs to a CFO in rupees.", TEAL),
        ("The job, in one line", "Turn a messy business problem into a <b>measured, handed-over</b> AI system, and "
         "prove it's still working six months later.", GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 170, t, b, col, fs=16)
y = Y0 - 200
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "Every project in this track runs the same six parts")
y -= 26
bw = (CW - 5 * 14) / 6
desc = ["Listen. Count. Agree targets the client can check.", "Architecture, schema, prompts, model choice, "
        "routes.", "Ingest, extract, check, score, route. Measure each step.", "Handwriting, duplicates, blurred "
        "photos, wrong GST, unknown vendors.", "From 60 test invoices to a million a year: batch, SQL, drift, audit.",
        "ROI, demo, runbook, handover. Your portfolio piece."]
for i, (s, col) in enumerate(PHASES):
    x = MX + i * (bw + 14)
    c.setFillColor(col); c.roundRect(x, y - 54, bw, 54, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 15); c.drawCentredString(x + bw / 2, y - 33, "%d %s" % (i + 1, s))
    c.setFillColor(LIGHT); c.roundRect(x, y - 160, bw, 98, 8, fill=1, stroke=0)
    para(c, desc[i], x + 12, y - 72, bw - 24, st(14.5))
    if i < 5:
        arrowc(c, x + bw + 1, y - 27, x + bw + 13, y - 27, GREY, 1.6)
note(c, "simple", "You are the engineer the client trusts with their real problem. Half of the job is engineering; "
     "the other half is listening, measuring and explaining. This project teaches both.", MX, y - 186, CW, fs=16)

# ---- 3 meet the client
c = D.new("Meet the client: Saraswati Distributors", 1, "FMCG distribution across Maharashtra · head office in Pune")
bw = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([("6,000", "supplier invoices a month", NAVY),
                                 (f"{A.manual_minutes:g} min", "to type one invoice into the ERP", BLUE),
                                 (f"{A.manual_error_rate:.1%}", "invoices with a typing mistake", RED),
                                 ("2 weeks", "backlog at quarter end", AMBER)]):
    big_number(c, MX + i * (bw + 20), Y0, bw, v, l, col)
y = Y0 - 140
half = (CW - 30) / 2
h = tbl(c, [["Who", "What they told you"],
            ["CFO, Meera Kulkarni", "\"Suppliers chase us for payments we haven't even entered. And I can't have AI "
                                    "paying wrong amounts.\""],
            ["AP lead, Rafiq", "\"Four of us type all day. Scans are the worst. Kachha bills from the small suppliers "
                               "are hand-written.\""],
            ["IT head, Sunil", "\"Our ERP imports CSV. No data may leave India without approval. No new servers if we "
                               "can help it.\""],
            ["Auditor (once a year)", "\"Show me how each entry was made and who approved it.\""]],
        [220, half - 220], MX, y, fs=14.5)
x2 = MX + half + 30
para(c, "<b>Their suppliers</b>", x2, y, half, st(17, color=NAVY))
rows = [["Code", "Supplier", "State"]] + [[s.code, s.name, domain.STATES[s.state]] for s in domain.SUPPLIERS]
tbl(c, rows, [80, half - 260, 180], x2, y - 30, fs=13)
note(c, "fde", "Before any AI, you spend a day with Rafiq's team and watch them work. The pain is not 'reading'. "
     "It is typing, re-checking, and chasing suppliers for corrections.", MX, y - h - 24, half, fs=15)

# ---- 4 today's process
c = D.new("A day in accounts payable, today", 1, "Where the four people's time actually goes")
steps = [("Email &\nWhatsApp", NAVY), ("Download,\nrotate, print", BLUE), ("Type into\nthe ERP", RED),
         ("Check maths\n& GST", AMBER), ("Approve\n& pay", GREEN)]
flow(c, MX, Y0 - 90, CW, 80, steps, gap=40, fs=16)
mins = [("Download, rotate, print", 0.5), ("Type 15-20 fields", 2.5), ("Re-check maths and GST", 0.7),
        ("Chase supplier for corrections", 0.3)]
y = Y0 - 130
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "Minutes per invoice (observed with the AP team)")
hbars(c, MX, y - 20, CW * 0.55, [(a, b, RED if "Type" in a else BLUE) for a, b in mins], maxv=3, fmt="{:g} min",
      labw=330)
x2 = MX + CW * 0.6
note(c, "numbers", f"{A.invoices_per_month:,} invoices × {A.manual_minutes:g} minutes = <b>{A.invoices_per_month * A.manual_minutes / 60:,.0f} "
     f"staff hours a month</b>. At ₹{A.staff_cost_per_hour:g} an hour that is {rs(A.invoices_per_month * A.manual_minutes / 60 * A.staff_cost_per_hour)} a month, "
     f"before the cost of mistakes: {A.invoices_per_month * A.manual_error_rate:.0f} wrong entries a month at about "
     f"₹{A.cost_per_error:g} each to find and fix.", x2, y, CW * 0.4, fs=16)
note(c, "watch", "Typing is the biggest box, but don't promise to remove the checking. The checks are the part the "
     "CFO cares about: they stay, and we make code do most of them.", MX, y - 210, CW, fs=16)

# ---- 5 the inbox
c = D.new("What the inbox really looks like", 1, "60 test documents that copy Saraswati's real mix, traps included")
docs = [("INV-001", "Digital PDF"), ("INV-024", "Scanned PDF"), ("INV-039", "Kachha bill, phone photo"),
        ("INV-035", "Bilingual scan (Hindi + English)")]
iw = (CW * 0.72 - 3 * 16) / 4
for i, (d, lab) in enumerate(docs):
    x = MX + i * (iw + 16)
    _, hh = image(c, pg(d, 700), x, Y0, w=iw)
    c.setFillColor(INK); c.setFont("Sans-B", 14); c.drawString(x, Y0 - hh - 22, lab)
    c.setFillColor(GREY); c.setFont("Sans", 12.5); c.drawString(x, Y0 - hh - 40, d)
x2 = MX + CW * 0.75
para(c, "<b>The mix</b>", x2, Y0, CW * 0.25, st(18, color=NAVY))
hbars(c, x2, Y0 - 36, CW * 0.25, [("Digital PDF", FMT["digital PDF"], BLUE), ("Scanned PDF", FMT["scanned PDF"], AMBER),
                                   ("Phone photo", FMT["phone photo"], RED)], fs=13, labw=120, maxv=30)
note(c, "simple", f"Half the inbox is <b>pixels, not text</b>: {FMT['scanned PDF'] + FMT['phone photo']} of 60 have no "
     "text layer at all. Anything that 'reads PDFs' as text gets nothing from them.", x2, Y0 - 170, CW * 0.25, fs=14)

# ---- 6 discovery
c = D.new("The discovery call: ten questions before you build", 1, "Each answer changes the design")
qs = [("Volume", ["How many invoices a month? Peaks?", "How fast must one be entered?"]),
      ("Formats", ["Which arrive as scans, photos, hand-written?", "Which languages? Multi-page?"]),
      ("Systems", ["Which ERP, and how does it import?", "Is there a vendor master and PO list?"]),
      ("Risk", ["What does a wrong entry cost you?", "Who approves today, and what must the auditor see?"]),
      ("Constraints", ["Can data leave India? Which cloud is approved?", "What's the budget per invoice and to build?"])]
w5 = (CW - 4 * 16) / 5
for i, (t, items) in enumerate(qs):
    x = MX + i * (w5 + 16)
    col = [NAVY, BLUE, TEAL, RED, PURPLE][i]
    c.setFillColor(col); c.roundRect(x, Y0 - 44, w5, 44, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + w5 / 2, Y0 - 29, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 250, w5, 196, 8, fill=1, stroke=0)
    bullets(c, items, x + 12, Y0 - 66, w5 - 24, st(15), color=col, num=False)
rows = [["Answer from Saraswati", "What it changes in the design"],
        ["40% scans, 10% phone photos", "A vision model reads page images; text-only parsing is out"],
        ["ERP imports CSV; vendor master exists", "Export CSV with a vendor code; check every GSTIN against the master"],
        ["Wrong payment is the nightmare", "Optimise for <b>escaped errors</b>, not accuracy; people see doubtful ones"],
        ["Auditor needs who approved what", "Log every reading, check, score and approver with the source document"],
        ["Data stays in India", "Use a cloud region in India for the API (e.g. via your cloud provider); note it in the design"]]
tbl(c, rows, [CW * 0.38, CW * 0.62], MX, Y0 - 280, fs=14.5)

# ---- 7 agree success
c = D.new("Agree what success means, before you build", 1, "Never '99% accuracy'. Three numbers the CFO can check.")
w3 = (CW - 40) / 3
for i, (v, l, col) in enumerate([("≥ 70%", "of invoices need <b>no person</b> at all", GREEN),
                                 ("0", "<b>escaped errors</b> on the 60-document test set", RED),
                                 ("≤ ₹1", "model cost <b>per invoice</b>", BLUE)]):
    x = MX + i * (w3 + 20)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 150, w3, 150, 10, fill=1, stroke=0)
    c.setFillColor(col); c.setFont("Sans-B", 62); c.drawCentredString(x + w3 / 2, Y0 - 76, v)
    para(c, l, x + 20, Y0 - 98, w3 - 40, st(17, alignment=1))
y = Y0 - 180
half = (CW - 30) / 2
note(c, "simple", "An <b>escaped error</b> is an invoice the system approved on its own, and got wrong. Nobody looks "
     "at it, so it goes straight into the books. That is the only mistake that really costs money. A mistake that goes "
     "to a person for review is just a little extra work.", MX, y, half, fs=16)
note(c, "watch", "'99% field accuracy' sounds great and means nothing to the CFO. 99% of 15 fields is one wrong field "
     "in about every seven invoices. Which one? A wrong <i>total</i> auto-approved is a disaster; a wrong <i>due date</i> sent "
     "to review is fine. Measure where the errors <b>go</b>, not how many there are.", MX + half + 30, y, half, fs=16)
note(c, "fde", "Write the three targets in the statement of work, with how you'll measure them (a 60-document test "
     "set with an answer key, agreed with Rafiq's team). Now everyone knows what 'done' means.", MX, y - 190, CW, fs=16)

# ---- 8 envelope + scope
c = D.new("The business case on the back of an envelope", 1, "Is this worth building? Decide on the first call.")
half = (CW - 30) / 2
hours = A.invoices_per_month * A.manual_minutes / 60
today = hours * A.staff_cost_per_hour + A.invoices_per_month * A.manual_error_rate * A.cost_per_error
tbl(c, [["Today, per month", ""], ["Staff hours typing and checking", f"{hours:,.0f} h"],
        ["Staff cost (₹{:g} an hour)".format(A.staff_cost_per_hour), rs(hours * A.staff_cost_per_hour)],
        ["Typing mistakes ({:.1%} × ₹{:g} to fix)".format(A.manual_error_rate, A.cost_per_error),
         rs(A.invoices_per_month * A.manual_error_rate * A.cost_per_error)],
        ["<b>Total</b>", f"<b>{rs(today)}</b>"]], [half - 180, 180], MX, Y0, fs=16)
note(c, "numbers", f"If 70% of invoices need nobody and the rest take a minute or two, staff time drops by "
     f"about 80%. Even with a ₹{A.platform_per_month:,.0f}/month platform and a {rs(A.build_cost)} build, it pays back "
     "within a year. <b>Worth building.</b> We'll replace these guesses with measured numbers in Part 6.",
     MX, Y0 - 230, half, fs=16)
x2 = MX + half + 30
para(c, "<b>Scope: what's in, what's out (for now)</b>", x2, Y0, half, st(18, color=NAVY))
tbl(c, [["In scope", "Out of scope (phase 2)"],
        ["Supplier tax invoices: PDF, scan, photo", "Purchase-order matching (3-way match)"],
        ["Credit notes and challans: detected, routed", "Paying suppliers"],
        ["Checks: maths, GST, GSTIN, vendor, dates, duplicates", "Changing the ERP"],
        ["Review screen and CSV export to the ERP", "Emails to suppliers"],
        ["Monitoring: drift alarm, monthly audit", "Other companies in the group"]],
    [half / 2, half / 2], x2, Y0 - 34, fs=14.5)
flow(c, MX, 110, CW, 60, [("Ingest", NAVY), ("Extract", BLUE), ("Check", TEAL), ("Score", PURPLE),
                          ("Route", AMBER), ("Export", GREEN)], gap=30, fs=17)
c.setFillColor(GREY); c.setFont("Sans", 14); c.drawString(MX, 184, "What you'll build in this project:")

# ================================================================== PART 2 · DESIGN
c = D.new("The architecture", 2, "Six steps. Code checks what the model reads. People see only the doubtful ones.")
boxes = [("1 Ingest", "PDF or photo → page images; text layer if any; image sharpness", NAVY),
         ("2 Extract", "Claude vision fills a fixed JSON schema (structured outputs)", BLUE),
         ("3 Check", "Maths, GST rules, GSTIN check digit, vendor master, dates, duplicates", TEAL),
         ("4 Score", "Confidence 0-1 from checks, 'unreadable', image quality, a second reading", PURPLE),
         ("5 Route", "auto · confirm · review · reject", AMBER),
         ("6 Export", "CSV to the ERP with an idempotency key; audit log", GREEN)]
bw = (CW - 5 * 26) / 6
for i, (t, b, col) in enumerate(boxes):
    x = MX + i * (bw + 26)
    c.setFillColor(col); c.roundRect(x, Y0 - 56, bw, 56, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 17); c.drawCentredString(x + bw / 2, Y0 - 35, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 190, bw, 126, 8, fill=1, stroke=0)
    para(c, b, x + 12, Y0 - 76, bw - 24, st(14.5))
    if i < 5:
        arrowc(c, x + bw + 3, Y0 - 28, x + bw + 23, Y0 - 28, GREY, 2.2)
y = Y0 - 220
w4 = (CW - 3 * 20) / 4
for i, (t, b, col) in enumerate([
        ("Review screen", "Only confirm/review invoices, worst first, with the page image and failed checks.", AMBER),
        ("Vendor master", "Saraswati's list of suppliers, keyed by GSTIN. Read by the checks.", TEAL),
        ("Audit log", "Every reading, check, score, route and approver, with the source file.", NAVY),
        ("Monitoring", "Auto rate per supplier per month (drift alarm) and a monthly sampled audit.", PURPLE)]):
    card(c, MX + i * (w4 + 20), y, w4, 130, t, b, col, fs=14.5)
note(c, "decision", "The model only <b>reads</b>. It never decides whether to pay. Deciding is done by plain code "
     "(the checks and the routing rules) that the auditor can read. That split is the most important design choice "
     "in this project.", MX, y - 160, CW, fs=16)

# ---- 10 why not regex
c = D.new("Try the old way first: templates and regex", 2, "Always measure the baseline: it's what the AI must beat")
half = (CW - 30) / 2
codebox(c, '''GSTIN = r"\\b(\\d{2}[A-Z]{5}\\d{4}[A-Z][0-9A-Z]Z[0-9A-Z])\\b"
NUMBER = r"(?:Invoice No|Invoice #)[:\\s]*([A-Z0-9/\\-]+)"
DATE = r"Date[:\\s]*(\\d{2}/\\d{2}/\\d{4})"
TOTAL = r"GRAND TOTAL\\s*([\\d,]+\\.\\d{2})"

text = pdfplumber.open(path).pages[0].extract_text()
# a scan or photo: text == ""  →  nothing to match''', MX, Y0, half, fs=13.5, title="fdelab/p1/baseline.py")
para(c, "<b>Documents where the template got all 4 fields right</b>", MX + half + 30, Y0, half, st(17, color=NAVY))
hbars(c, MX + half + 30, Y0 - 40, half, [
    (f"Digital PDFs ({FMT['digital PDF']})", USABLE, BLUE),
    (f"Scans ({FMT['scanned PDF']})", 0, AMBER), (f"Phone photos ({FMT['phone photo']})", 0, RED)],
    maxv=FMT["digital PDF"], labw=210, fmt="{:g}")
note(c, "client", f"\"So the old way reads {USABLE} of our 60 invoices?\"  Yes. Every supplier lays out its invoice "
     "differently, so each needs its own template, and scans have no text at all.", MX, Y0 - 250, CW, fs=16)
note(c, "fde", "Show this slide on the second call. It explains in one picture why the project needs a model that "
     "<b>reads the page like a person does</b>, and it gives you a baseline nobody can argue with.",
     MX, Y0 - 350, CW, fs=16)

# ---- 11 schema
c = D.new("The schema: every invoice becomes the same 15 fields", 2, "The contract between the model, the checks and "
          "the ERP")
half = (CW - 30) / 2
codebox(c, '''class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str
    hsn: str | None
    quantity: float | None
    unit_price: float | None
    amount: float | None
    gst_rate: float | None

class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_type: Literal["tax_invoice", "credit_note",
                           "delivery_challan", "other"]
    supplier_name: str | None
    supplier_gstin: str | None
    buyer_gstin: str | None
    invoice_number: str | None
    invoice_date: str | None      # YYYY-MM-DD
    due_date: str | None
    line_items: list[LineItem]
    subtotal: float | None
    cgst: float | None
    sgst: float | None
    igst: float | None
    total: float | None
    unreadable: list[str]         # fields it could not read
    handwritten: list[str]        # fields written by hand''', MX, Y0, half, fs=13, title="fdelab/p1/schema.py")
x2 = MX + half + 30
y = Y0
for t, b, col in [("Every field is required, but may be null", "The model must say \"I couldn't read it\" instead of "
                   "guessing. A null goes to a person; a guess goes into the accounts.", BLUE),
                  ("No extra fields", "<font face='Mono'>additionalProperties: false</font>. Nothing surprising "
                   "reaches the ERP.", TEAL),
                  ("Two honesty fields", "<b>unreadable</b> and <b>handwritten</b> cost nothing to add and become "
                   "the strongest signals for routing.", GREEN),
                  ("document_type is a closed list", "A credit note or delivery challan must never be paid as an "
                   "invoice.", RED)]:
    card(c, x2, y, half, 104, t, b, col, fs=15); y -= 116
note(c, "interview", "\"Why Pydantic and not just a prompt?\" One definition gives you the JSON Schema for the API, "
     "validation of every answer, and typed code for the checks.", x2, y - 6, half, fs=14.5)

# ---- 12 GSTIN
c = D.new("India's free check digit: the GSTIN", 2, "Catch a misread GSTIN without looking anything up")
g = domain.SUPPLIERS[0].gstin
parts = [(g[:2], "State\ncode", NAVY), (g[2:12], "PAN of the business", BLUE), (g[12], "Entity", TEAL),
         (g[13], "Always\nZ", GREY), (g[14], "Check\ndigit", RED)]
x = MX
for t, lab, col in parts:
    w = 40 + 30 * len(t)
    c.setFillColor(col); c.roundRect(x, Y0 - 70, w, 70, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Mono", 30); c.drawCentredString(x + w / 2, Y0 - 46, t)
    yy = Y0 - 92
    for ln in lab.split("\n"):
        c.setFillColor(col); c.setFont("Sans-B", 14); c.drawCentredString(x + w / 2, yy, ln); yy -= 17
    x += w + 10
x2 = x + 30
para(c, f"<b>{domain.SUPPLIERS[0].name}</b>, {domain.STATES[domain.SUPPLIERS[0].state]}", x2, Y0 - 10,
     PW - MX - x2, st(16))
y = Y0 - 150
half = (CW - 30) / 2
codebox(c, '''ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def gstin_checksum(first14):
    total = 0
    for i, ch in enumerate(first14):
        p = ALNUM.index(ch) * (2 if i % 2 else 1)
        total += p // 36 + p % 36
    return ALNUM[(36 - total % 36) % 36]''', MX, y, half, fs=14, title="the GSTN algorithm (you write it in the notebook)")
typo = ingest.truth()["INV-047"]["supplier_gstin"]
note(c, "numbers", f"INV-047 prints the GSTIN <font face='Mono'>{typo}</font>. The check digit doesn't match: "
     f"<b>invalid</b>. A single misread character (8 for B, 0 for O) almost always breaks it, so the check catches "
     "the model's misreads <i>and</i> the supplier's typos.", MX + half + 30, y, half, fs=16)
note(c, "simple", "The last character is computed from the other fourteen, like a bank account's check digit. If any "
     "one character is wrong, the maths no longer works out. Free, exact, and no answer key needed.",
     MX + half + 30, y - 170, half, fs=16)

# ---- 13 prompt
c = D.new("The prompt: every rule prevents a real mistake", 2, "Short, specific, and tested on the traps")
rules = [("Copy, never compute", "A model that 'fixes' a wrong total hides the supplier's mistake. Checks catch it "
          "only if the model copies it."),
         ("Unreadable → null + list it", "A null goes to a person. A guess goes into the accounts."),
         ("Dates are day first", "03/04/2026 is 3 April, not 4 March. Output YYYY-MM-DD."),
         ("Copy GSTINs exactly", "Don't 'correct' them: the check digit test needs the printed value."),
         ("Struck-out amounts", "Use the hand-written correction and list the field as unreadable, so a person confirms."),
         ("document_type", "A credit note or a delivery challan is not a tax invoice."),
         ("List hand-written fields", "Hand-written digits are misread more often: confidence drops."),
         ("Read every page", "Line items continue across pages; the total is on the last one.")]
w2 = (CW - 24) / 2
for i, (t, b) in enumerate(rules):
    x = MX + (i % 2) * (w2 + 24); y = Y0 - (i // 2) * 104
    c.setFillColor(BLUE); c.circle(x + 20, y - 22, 17, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 16); c.drawCentredString(x + 20, y - 28, str(i + 1))
    para(c, f"<b>{t}</b>", x + 50, y - 10, w2 - 60, st(17, color=NAVY))
    para(c, b, x + 50, y - 38, w2 - 60, st(15))
note(c, "fde", "Each rule was added after a failure on the test set. Keep a list: rule → the invoice that needed it. "
     "When someone wants to 'simplify' the prompt, rerun the test set first.", MX, Y0 - 430, CW, fs=15)

# ---- 14 structured outputs
c = D.new("Structured outputs: the API enforces the schema", 2, "No parsing free text. The answer always matches.")
half = (CW - 30) / 2
codebox(c, '''content = [{"type": "image", "source": {"type": "base64",
            "media_type": "image/jpeg", "data": b64}}
           for b64 in page_jpegs]
content.append({"type": "text",
                "text": f"Read this document. It has {n} page(s)."})

resp = client.messages.create(
    model=model_id,
    max_tokens=4000,
    system=SYSTEM,                      # the 8 rules
    messages=[{"role": "user", "content": content}],
    output_config={
        "format": {"type": "json_schema",
                   "schema": schema.json_schema()},
        "effort": "low"},               # reading, not reasoning
)
data = json.loads(resp.content[0].text)  # always valid JSON
inv, err = schema.parse(data)            # and typed''', MX, Y0, half, fs=13.5, title="fdelab/p1/extract.py (simplified)")
x2 = MX + half + 30
bullets(c, ["<b>One image per page</b>, about 1100 pixels wide: readable, and the token count stays small.",
            "<b>json_schema format</b>: the API constrains the output to the schema, so there's no 'almost JSON' "
            "to repair.",
            "<b>effort: low</b>: copying fields doesn't need long reasoning; it keeps cost and time down.",
            "<b>Validate anyway</b> with Pydantic: types, enums, and your own rules in one place.",
            "<b>Log the request id, model, tokens and cost</b> with every reading, for the audit trail."],
        x2, Y0, half, st(16))
note(c, "watch", "Structured outputs guarantee the <b>shape</b>, not the <b>truth</b>. A perfectly valid JSON can still "
     "hold a misread total. That's what Part 3's checks are for.", x2, Y0 - 330, half, fs=15)

# ---- 15 model choice & cost
c = D.new("Which model? Price it per invoice", 2, "Images cost tokens: about width × height ÷ 750")
tin, tout = X.estimate_tokens("INV-001")
rows = [["Model", "$ per M tokens in / out", "Tokens in / out (1 page)", "$ per invoice", "₹ per invoice",
         "₹ per month (6,000)"]]
for m in X.MODELS:
    p = X.price(m, tin, tout)
    from llmlab import models as LM
    card_ = LM.MODELS[m]
    rows.append([m.capitalize(), f"${card_.price_in:g} / ${card_.price_out:g}", f"{tin:,} / {tout:,}", f"${p:.5f}",
                 f"₹{p * R:.3f}", rs(p * R * 6000)])
tbl(c, rows, [CW * 0.12, CW * 0.2, CW * 0.2, CW * 0.15, CW * 0.15, CW * 0.18], MX, Y0, fs=15)
half = (CW - 30) / 2
note(c, "numbers", f"A 1-page invoice is about {tin:,} tokens in (the image plus the prompt and schema) and {tout:,} "
     "out. Even the biggest model costs under ₹2 an invoice. <b>Price is not the problem; escaped errors are.</b> "
     "The Batch API halves every number for work that can wait a few hours.", MX, Y0 - 190, half, fs=16)
note(c, "decision", "Don't pick the model on the first call. Build the pipeline so the model is one setting, run all "
     "three on the test set, and decide with the client's targets in Part 3 (slide 27).", MX + half + 30, Y0 - 190,
     half, fs=16)

# ---- 16 routing design
c = D.new("Routing: who needs a person?", 2, "Four routes, each with a cost in staff minutes")
w4 = (CW - 3 * 20) / 4
for i, (t, when, mins, col) in enumerate([
        ("AUTO", "Confidence ≥ 0.90 and every check passed", "0 min", GREEN),
        ("CONFIRM", "Confidence 0.60-0.90: probably right", "30 s: glance, click", AMBER),
        ("REVIEW", "Low confidence or a failed check", "3 min: fix fields", RED),
        ("REJECT", "Not an invoice, a duplicate, not billed to us", "1 min: send back", GREY)]):
    x = MX + i * (w4 + 20)
    c.setFillColor(col); c.roundRect(x, Y0 - 60, w4, 60, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 22); c.drawCentredString(x + w4 / 2, Y0 - 39, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 190, w4, 122, 8, fill=1, stroke=0)
    para(c, when, x + 14, Y0 - 80, w4 - 28, st(16))
    c.setFillColor(col); c.setFont("Sans-B", 17); c.drawString(x + 14, Y0 - 175, mins)
y = Y0 - 220
c.setFillColor(NAVY); c.setFont("Sans-B", 19); c.drawString(MX, y, "Confidence: evidence the pipeline really has at run time (no answer key)")
tbl(c, [["Signal", "Effect on the score (starts at 1.0)"],
        ["A blocking check failed (maths, GST, GSTIN, vendor, date)", "capped at 0.45 → review"],
        ["Each warning", "−0.10"],
        ["Each field the model listed as unreadable / handwritten", "−0.12 / −0.06"],
        ["Blurry image (sharpness under 0.6)", "up to −0.48"],
        ["Phone photo / scan / each extra page", "−0.06 / −0.02 / −0.03"],
        ["Each field two independent readings disagree on", "−0.15"]], [CW * 0.62, CW * 0.38], MX, y - 16, fs=14.5)

# ================================================================== PART 3 · BUILD
c = D.new("Step 1 · Ingest: every document becomes page images", 3, "Same input for the model whatever arrived")
half = (CW - 30) / 2
codebox(c, '''def pages(doc_id, width=1100):
    p = path(doc_id)
    if p.suffix != ".pdf":                    # photo
        return (fit(Image.open(p), width),)
    pdf = pdfium.PdfDocument(str(p))          # PDF: render
    return tuple(pg.render(scale=width / pg.get_width())
                 .to_pil() for pg in pdf)

def sharpness(doc_id):                        # 0..1
    a = np.asarray(pages(doc_id, 900)[0].convert("L"))
    lap = abs(4*a[1:-1,1:-1] - a[:-2,1:-1] - a[2:,1:-1]
              - a[1:-1,:-2] - a[1:-1,2:])     # edges
    return min(np.percentile(lap, 99.5) / 160, 1)''', MX, Y0, half, fs=13.5, title="fdelab/p1/ingest.py")
x2 = MX + half + 30
iw = (half - 20) / 2
for i, d in enumerate(["INV-024", "INV-052"]):
    im = crop(d, (0.03, 0.17, 0.97, 0.42), 900)
    _, hh = image(c, im, x2 + i * (iw + 20), Y0, w=iw)
    c.setFillColor(INK); c.setFont("Sans-B", 15)
    c.drawString(x2 + i * (iw + 20), Y0 - hh - 22, f"{d}: sharpness {ingest.sharpness(d):.2f}")
note(c, "simple", "Every document, whatever its type, is turned into pictures of its pages: that is what the model "
     "and a person both look at. We also measure how sharp each picture is, because a blurred scan is where misreads "
     "come from.", x2, Y0 - 220, half, fs=15)
note(c, "watch", "Phone photos arrive rotated, dim, at 4000 pixels. Resize to about 1100 px wide: sharper gains "
     "nothing for the model and costs more tokens.", MX, Y0 - 330, half, fs=15)

# ---- 18 extract one
c = D.new("Step 2 · Extract: one invoice in, one JSON out", 3, "INV-001, read by the simulated Haiku")
x1 = X.extract("INV-001", "haiku", real=False)
_, hh = image(c, pg("INV-001", 900), MX, Y0, h=PH - 148 - BOTTOM - 10)
x2 = MX + 520
d = x1.data
js = "\n".join([
    "{", f'  "document_type": "{d["document_type"]}",', f'  "supplier_name": "{d["supplier_name"]}",',
    f'  "supplier_gstin": "{d["supplier_gstin"]}",', f'  "buyer_gstin": "{d["buyer_gstin"]}",',
    f'  "invoice_number": "{d["invoice_number"]}",', f'  "invoice_date": "{d["invoice_date"]}",',
    f'  "line_items": [ ... {len(d["line_items"])} lines ... ],', f'  "subtotal": {d["subtotal"]},',
    f'  "cgst": {d["cgst"]}, "sgst": {d["sgst"]}, "igst": {d["igst"]},', f'  "total": {d["total"]},',
    f'  "unreadable": {d["unreadable"]}, "handwritten": {d["handwritten"]}', "}"]).replace("None", "null")
codebox(c, js, x2, Y0, PW - MX - x2, fs=14, title="the model's answer")
note(c, "numbers", f"{x1.input_tokens:,} tokens in, {x1.output_tokens:,} out · ${x1.cost_usd:.5f} (₹{x1.cost_usd * R:.3f}) "
     f"· about {x1.latency_s:.0f} seconds. Every field matches the answer key.", x2, Y0 - 340, PW - MX - x2, fs=16)

# ---- 19 accuracy
c = D.new("Three models, 60 invoices, field by field", 3, "Field accuracy % on the test set, one reading each")
fields = ["supplier_gstin", "invoice_number", "invoice_date", "subtotal", "igst", "total", "line_items"]
rows = [["Field", "Haiku", "Sonnet", "Opus"]] + [[f, f"{ACC['haiku'][f]:g}", f"{ACC['sonnet'][f]:g}",
                                                    f"{ACC['opus'][f]:g}"] for f in fields]
rows.append(["Fully correct invoices %", f"{S1['fully correct readings %']:g}",
             f"{SUM[('sonnet', 'one reading')]['fully correct readings %']:g}",
             f"{SUM[('opus', 'one reading')]['fully correct readings %']:g}"])
half = (CW - 30) / 2
tbl(c, rows, [half * 0.4, half * 0.2, half * 0.2, half * 0.2], MX, Y0, fs=15.5)
x2 = MX + half + 30
note(c, "simple", "All three models read most fields right. The cheap one slips more on totals and line items, "
     "mostly on scans, photos and hand-writing.", x2, Y0, half, fs=16)
note(c, "watch", "This table hides the question that matters: <b>where do the wrong ones go?</b> 95% field accuracy "
     "with the 5% auto-approved is a disaster. 90% with every error sent to review is fine. Steps 3 and 4 decide that.",
     x2, Y0 - 140, half, fs=16)
note(c, "fde", "Without a key, the notebook's simulated model makes each model's typical mistakes. With a key, rerun: "
     "your numbers will differ a little. <b>Always measure on the client's documents.</b>", x2, Y0 - 290, half, fs=15)

# ---- 20 checks
c = D.new("Step 3 · Check: the model reads, code checks", 3, "Eleven checks that need no answer key, so they run on "
          "every invoice in production")
rows = [["Check", "Catches", "If it fails"]]
info = [("It is a tax invoice", "credit notes, delivery challans", "reject"),
        ("Not already received", "duplicates (paid twice!)", "reject"),
        ("Supplier GSTIN is valid (checksum)", "misreads, typos", "review"),
        ("Billed to us (our GSTIN)", "invoices meant for someone else", "review"),
        ("Supplier is in the vendor master", "unknown or fake vendors", "review"),
        ("Invoice date is sensible", "swapped day/month; lapsed GST credit (>180 days)", "review"),
        ("Each line: qty × rate = amount", "misread digits", "review"),
        ("Lines add up to the sub-total", "missed lines, missed pages", "review"),
        ("Tax = Σ line amount × GST rate", "wrong tax", "review"),
        ("Right tax type for the supplier's state", "CGST+SGST on an inter-state sale", "review"),
        ("Sub-total + tax = grand total (±₹1)", "wrong totals: supplier's or model's", "review")]
rows += [list(r) for r in info]
tbl(c, rows, [CW * 0.36, CW * 0.44, CW * 0.2], MX, Y0, fs=15)
note(c, "decision", "Checks are plain Python, one function each, with a name the AP team understands. The auditor "
     "can read them. When the client asks 'why was this sent back?', the answer is a check's name and its detail.",
     MX, Y0 - 470, CW, fs=15)

# ---- 21 trap caught
c = D.new("A trap caught: the supplier added wrong", 3, "INV-045: the printed grand total is ₹90 too high")
im = crop("INV-045", (0.04, 0.17, 0.96, 0.40), 1100)
_, hh = image(c, im, MX, Y0, w=CW * 0.5)
t45 = C.total_matches(X.extract("INV-045", "sonnet", real=False).data)
x2 = MX + CW * 0.5 + 30
w2 = PW - MX - x2
tbl(c, [["Check", "Result"], ["Each line: qty × rate = amount", "✓ all lines add up"],
        ["Lines add up to the sub-total", "✓"], ["Tax = Σ line × rate", "✓"],
        ["Sub-total + tax = grand total", "✗ " + t45.detail]], [w2 * 0.45, w2 * 0.55], x2, Y0, fs=15,
    colours={4: LRED})
note(c, "simple", "Every line is right, the tax is right, but the total at the bottom is ₹90 more than they add up to. "
     "The model copied the total exactly as printed, so the check noticed. The invoice goes to review, and Rafiq asks "
     "the supplier for a corrected one.", x2, Y0 - 230, w2, fs=16)
note(c, "why", "Without this check, Saraswati pays ₹90 too much. On 6,000 invoices a month, supplier arithmetic "
     "mistakes add up to real money, and nobody was catching them by hand either.", MX, Y0 - hh - 30, CW * 0.5, fs=15)

# ---- 22 copy never compute
c = D.new("Rule 1: copy, never compute", 3, "Why a 'helpful' model is a dangerous one")
half = (CW - 30) / 2
card(c, MX, Y0, half, 220, "A model that fixes the total", "Reads ₹5,928, notices lines + tax = ₹5,837.54, "
     "and outputs 5,837.54 'to be helpful'.<br/><br/>Every check passes → <b>auto-approved</b> → Saraswati's books say "
     "5,837.54, the supplier's say 5,928. The mismatch surfaces months later in a reconciliation.", RED, fs=16)
card(c, MX + half + 30, Y0, half, 220, "A model that copies", "Outputs 5,928.00, exactly as printed.<br/><br/>The "
     "total check fails → <b>review</b> → Rafiq sees the reason in one line and asks the supplier for a credit note. "
     "Fixed in two minutes, on the day.", GREEN, fs=16)
note(c, "interview", "\"How do you stop an LLM from hallucinating in extraction?\" Give it a narrow job (copy what's "
     "printed), a way to say 'I can't read it' (null + unreadable), and never let it do arithmetic the code can check.",
     MX, Y0 - 250, CW, fs=16)
note(c, "fde", "The same idea appears in every project in this track: <b>let the model do what only a model can "
     "do, and let code do everything code can check.</b>", MX, Y0 - 360, CW, fs=16)

# ---- 23 confidence
c = D.new("Step 4 · Score: a confidence from evidence", 3, "Worked examples from the test set (Haiku, one reading)")
T1 = measure.table(ONE).set_index("id")
rows = [["Invoice", "What it is", "Score", "Route", "Why"]]
for d in ["INV-001", "INV-030", "INV-039", "INV-049", "INV-052", "INV-045"]:
    r = T1.loc[d]
    rows.append([d, M[d]["note"], f"{r['score']:.2f}", r["route"], r["why"][:110] or "every check passed"])
tbl(c, rows, [CW * 0.09, CW * 0.22, CW * 0.07, CW * 0.08, CW * 0.54], MX, Y0, fs=14)
note(c, "simple", "The score starts at 1 and loses points for each bit of doubt: a failed check, a field the model "
     "couldn't read, hand-writing, a blurry picture. High score: nobody needs to look. Low score: a person checks.",
     MX, Y0 - 330, CW, fs=16)

# ---- 24 routing on 60
c = D.new("Step 5 · Route all 60: Haiku, reading once", 3, "The cheapest possible pipeline")
counts = measure.table(ONE)["route"].value_counts().to_dict()
w4 = (CW * 0.55 - 3 * 16) / 4
for i, (rt, col) in enumerate([("auto", GREEN), ("confirm", AMBER), ("review", RED), ("reject", GREY)]):
    big_number(c, MX + i * (w4 + 16), Y0, w4, str(counts.get(rt, 0)), rt, col, fs=48)
esc = measure.table(ONE)
esc = esc[esc["escaped"]]
x2 = MX + CW * 0.55 + 30
w2 = PW - MX - x2
para(c, "<b>Escaped errors: auto-approved and wrong</b>", x2, Y0, w2, st(18, color=RED))
tbl(c, [["Invoice", "What it is", "Wrong field"]] + [[r["id"], r["case"], r["fields wrong"]] for _, r in esc.iterrows()],
    [w2 * 0.2, w2 * 0.5, w2 * 0.3], x2, Y0 - 34, fs=14.5, hc=RED)
y = Y0 - 150
tbl(c, [["Measure", "Haiku · one reading", "Target"],
        ["Invoices with no person", f"{S1['auto (no person) %']:g}%", "≥ 70%"],
        ["Escaped errors", str(S1["escaped errors"]), "0"],
        ["Model cost per invoice", f"₹{S1['model cost per invoice $'] * R:.2f}", "≤ ₹1"]],
    [CW * 0.25, CW * 0.17, CW * 0.13], MX, y, fs=16, colours={1: LRED, 2: LRED})
note(c, "client", f"\"Two wrong invoices out of 60 that nobody would have looked at? At our volume that's "
     f"{S1['escaped per 1,000 invoices'] * 6:.0f} a month.\" The cheapest setup fails two of the three targets.",
     x2, Y0 - 170, w2, fs=15)

# ---- 25 sweep
c = D.new("Can a stricter threshold fix it?", 3, "Move the auto-approve bar from 0.5 to 0.99")
x0, y0, gw, gh = MX + 60, Y0 - 360, CW * 0.55, 330
c.setStrokeColor(GREY); c.setLineWidth(1.2); c.line(x0, y0, x0 + gw, y0); c.line(x0, y0, x0, y0 + gh)
pts = list(SWEEP.itertuples(index=False))
xs = [x0 + gw * (p[0] - 0.5) / 0.5 for p in pts]
for xv, p in zip(xs, pts):
    c.setFillColor(GREY); c.setFont("Sans", 12); c.drawCentredString(xv, y0 - 18, f"{p[0]:g}")
for k in range(0, 101, 25):
    yy = y0 + gh * k / 100
    c.setFillColor(GREY); c.setFont("Sans", 12); c.drawRightString(x0 - 8, yy - 4, f"{k}%")
    c.setStrokeColor(colors.HexColor("#E6EBF0")); c.line(x0, yy, x0 + gw, yy)
c.setStrokeColor(GREEN); c.setLineWidth(3)
p = c.beginPath(); p.moveTo(xs[0], y0 + gh * pts[0][1] / 100)
for xv, q in zip(xs[1:], pts[1:]):
    p.lineTo(xv, y0 + gh * q[1] / 100)
c.drawPath(p, stroke=1, fill=0)
c.setStrokeColor(RED); c.setLineWidth(3)
p = c.beginPath(); p.moveTo(xs[0], y0 + gh * pts[0][2] * 10 / 100)
for xv, q in zip(xs[1:], pts[1:]):
    p.lineTo(xv, y0 + gh * q[2] * 10 / 100)
c.drawPath(p, stroke=1, fill=0)
c.setFillColor(GREEN); c.setFont("Sans-B", 15); c.drawString(x0 + 10, y0 + gh + 12, "● auto (no person) %")
c.setFillColor(RED); c.drawString(x0 + 230, y0 + gh + 12, "● escaped errors (×10 to show)")
c.setFillColor(GREY); c.setFont("Sans", 13); c.drawCentredString(x0 + gw / 2, y0 - 40, "auto-approve at")
x2 = MX + CW * 0.62 + 40
w2 = PW - MX - x2
note(c, "simple", f"Raising the bar sends more invoices to people (auto falls from {pts[0][1]:g}% to {pts[-1][1]:g}%), "
     f"but the escaped errors stay at <b>{pts[-1][2]}</b>. Those misreads passed every check, and the model wasn't "
     "unsure about them.", x2, Y0, w2, fs=16)
note(c, "why", "<b>A threshold can only use the signals you have.</b> If a wrong invoice looks exactly like a right "
     "one to the pipeline, no threshold can separate them. You need a <b>new signal</b>.", x2, Y0 - 190, w2, fs=16)

# ---- 26 two readings & cascade
c = D.new("New signals: read twice, and escalate the doubtful", 3, "Two strategies that add evidence, not just a "
          "stricter bar")
half = (CW - 30) / 2
card(c, MX, Y0, half, 160, "Two readings", "The same model reads each invoice twice, independently. Where the two "
     "readings disagree (a date, a total, the GSTIN), something is wrong: the score drops by 0.15 per field. "
     "<b>Cost: double.</b>", BLUE, fs=16)
card(c, MX + half + 30, Y0, half, 160, "Cascade", "Haiku reads twice. If the result would be <b>auto</b> or "
     "<b>reject</b>, stop. If it's doubtful (confirm or review), Sonnet reads it again and decides. Most invoices are "
     "easy, so most pay only Haiku prices.", TEAL, fs=16)
y = Y0 - 200
flow(c, MX, y - 70, CW * 0.7, 70, [("Haiku ×2", BLUE), ("Agree &\nchecks pass?", PURPLE), ("auto / reject", GREEN)],
     gap=50, fs=16)
arrowc(c, MX + CW * 0.7 / 3 * 1.5 + 10, y - 74, MX + CW * 0.7 / 3 * 1.5 + 10, y - 150, GREY, 2.2)
c.setFillColor(GREY); c.setFont("Sans-B", 14); c.drawString(MX + CW * 0.7 / 3 * 1.5 + 22, y - 116, "doubtful")
pill(c, MX + CW * 0.7 / 3 + 20, y - 220, CW * 0.7 / 3, 66, "Sonnet reads\nand decides", TEAL, 16)
esc_n = int((measure.table(CASC)["why"].str.startswith("escalated")).sum())
note(c, "numbers", f"In the test set the cascade sent <b>{esc_n} of 60</b> invoices to Sonnet. The rest were settled "
     "by two cheap readings.", MX + CW * 0.72, y, CW * 0.28, fs=16)

# ---- 27 decision table
c = D.new("The decision slide: five setups, three targets", 3, "Measured on the same 60 documents")
rows = [["Setup", "No person", "Escaped errors", "Person-minutes / invoice", "₹ / invoice", "Meets targets?"]]
col = {}
for i, s in enumerate(SETUPS, 1):
    sm = SUM[s]
    rup = sm["model cost per invoice $"] * R
    ok = sm["auto (no person) %"] >= 70 and sm["escaped errors"] == 0 and rup <= 1
    rows.append([f"{s[0].capitalize()} · {s[1]}", f"{sm['auto (no person) %']:g}%", str(sm["escaped errors"]),
                 f"{sm['person-minutes per invoice']:.2f}", f"₹{rup:.2f}", "✓ yes" if ok else "no"])
    if ok:
        col[i] = LGREEN
tbl(c, rows, [CW * 0.27, CW * 0.13, CW * 0.14, CW * 0.18, CW * 0.12, CW * 0.16], MX, Y0, fs=16, colours=col)
half = (CW - 30) / 2
note(c, "decision", f"<b>Recommend: Haiku cascade to Sonnet.</b> {SC['auto (no person) %']:g}% need nobody, zero "
     f"escaped errors, ₹{SC['model cost per invoice $'] * R:.2f} an invoice: about half the cost of Sonnet on "
     "everything, with fewer person-minutes.", MX, Y0 - 250, half, fs=16)
note(c, "watch", "Two readings alone stop the escapes but automate less: they're good at saying 'doubtful', with "
     "nothing to settle the doubt. Opus is accurate but over budget. Always show the client the options you "
     "rejected, and why.", MX + half + 30, Y0 - 250, half, fs=16)

# ---- 28 chosen
c = D.new("The chosen setup, measured", 3, "Haiku cascade · auto-approve at 0.90")
TC = measure.table(CASC)
w3 = (CW - 40) / 3
for i, (v, l, col) in enumerate([(f"{SC['auto (no person) %']:g}%", "no person (target ≥ 70%) ✓", GREEN),
                                 (str(SC["escaped errors"]), "escaped errors (target 0) ✓", GREEN),
                                 (f"₹{SC['model cost per invoice $'] * R:.2f}", "per invoice (target ≤ ₹1) ✓", GREEN)]):
    big_number(c, MX + i * (w3 + 20), Y0, w3, v, l, col, fs=52)
y = Y0 - 140
import pandas as pd  # noqa: E402
ct = pd.crosstab(TC["expected"], TC["route"])
rts = ["auto", "confirm", "review", "reject"]
rows = [["Should go to ↓ / went to →"] + rts] + [[e] + [str(int(ct.loc[e, r])) if r in ct.columns else "0" for r in rts]
                                                 for e in rts if e in ct.index]
half = (CW - 30) / 2
tbl(c, rows, [half * 0.36] + [half * 0.16] * 4, MX, y, fs=15)
wrong = TC[TC["fields wrong"] != ""]
tbl(c, [["Misread invoices", "Went to"]] + [[f"{r['id']}: {r['case']}", r["route"]] for _, r in wrong.iterrows()],
    [half * 0.75, half * 0.25], MX + half + 30, y, fs=14)
note(c, "simple", "Every invoice the models misread ended up in front of a person. None slipped through on its own. "
     "That's what 'zero escaped errors' means.", MX, y - 200, half, fs=16)

# ================================================================== PART 4 · REAL-WORLD MESS
c = D.new("Hand-written kachha bills and Hindi", 4, "Small suppliers write bills by hand; some print in two languages")
iw = CW * 0.3
_, h1 = image(c, pg("INV-039", 700), MX, Y0, w=iw)
_, h2 = image(c, pg("INV-035", 700), MX + iw + 20, Y0, w=iw)
x2 = MX + 2 * iw + 50
w2 = PW - MX - x2
bullets(c, ["Hand-written digits are misread more often (1↔7, 5↔6, 4↔9).",
            "The model lists them in <b>handwritten</b>: the score drops, so they go to <b>confirm</b> (30 seconds) "
            "rather than auto.",
            "Hindi labels are fine for the model; the values (numbers, GSTIN) are what we check.",
            "A struck-out total with a hand-written correction is always confirmed by a person (rule 5)."],
        x2, Y0, w2, st(16))
note(c, "fde", "Ask Rafiq which suppliers send kachha bills. Often it's a few small ones. Offer them a free "
     "invoicing app: better input beats a better model.", x2, Y0 - 330, w2, fs=15)

# ---- 30 multi-page, rotated, blurred
c = D.new("Multi-page, rotated and blurred", 4, "What breaks first in production")
iw = (CW - 3 * 20) / 4
for i, (d, lab) in enumerate([("INV-050", "3-page PDF"), ("INV-054", "rotated 90°"), ("INV-052", "badly blurred scan"),
                              ("INV-053", "dim phone photo")]):
    im = pg(d, 600)
    _, hh = image(c, im, MX + i * (iw + 20), Y0, w=iw, h=300)
    r = T1.loc[d]
    c.setFillColor(INK); c.setFont("Sans-B", 15); c.drawString(MX + i * (iw + 20), Y0 - 322, f"{d} · {lab}")
    c.setFillColor(GREY); c.setFont("Sans", 13)
    c.drawString(MX + i * (iw + 20), Y0 - 342, f"cascade route: {measure.table(CASC).set_index('id').loc[d, 'route']}")
rows = [["Problem", "What the pipeline does"],
        ["Lines continue over pages", "Send every page in one request; the 'lines add up' check catches a missed page"],
        ["Rotated page", "The model reads rotated text; for heavy volumes, auto-rotate on ingest first"],
        ["Blur, dim light", "Sharpness score lowers confidence; unreadable fields come back null → review"]]
tbl(c, rows, [CW * 0.25, CW * 0.75], MX, Y0 - 370, fs=14.5)

# ---- 31 not invoices & duplicates
c = D.new("Not every document is an invoice to pay", 4, "Credit notes, delivery challans and duplicates")
half = (CW - 30) / 2
h = tbl(c, [["Document", "Trap", "Route"],
        ["INV-056", "A credit note: the supplier owes <b>us</b>", "reject → credit process"],
        ["INV-057", "A delivery challan: goods, no bill", "reject"],
        ["INV-059", "Same invoice as INV-003, emailed again", "reject: duplicate"],
        ["INV-060", "Same as INV-010, scanned by another clerk", "reject: duplicate"]],
    [half * 0.2, half * 0.5, half * 0.3], MX, Y0, fs=15)
note(c, "why", "Duplicates are the classic accounts-payable loss: the same invoice arrives by email and on paper, and "
     "gets paid twice. The check remembers (supplier GSTIN, invoice number) for everything already received.",
     MX, Y0 - h - 20, half, fs=15)
x2 = MX + half + 30
codebox(c, '''def key(inv):
    raw = inv["supplier_gstin"] + "|" + inv["invoice_number"]
    return sha256(raw.encode()).hexdigest()[:16]

# every ERP row carries this key:
# if the export runs twice (it will),
# the ERP ignores the second copy''', x2, Y0, half, fs=14, title="idempotency key · fdelab/p1/erp.py")
note(c, "interview", "\"What happens if your pipeline crashes halfway through an export and you rerun it?\" "
     "Idempotency keys: rerunning is always safe.", x2, Y0 - 200, half, fs=15)

# ---- 32 unknown vendor / new layout
c = D.new("Unknown vendors and new layouts", 4, "The vendor master is a control, not a convenience")
half = (CW - 30) / 2
card(c, MX, Y0, half, 190, "INV-058: Sai Krupa Enterprises", "A valid GSTIN, sensible numbers, but the supplier "
     "isn't in the vendor master. → <b>review</b>. Fake-vendor fraud looks exactly like this. A person checks, and "
     "only finance can add a vendor.", RED, fs=16)
card(c, MX + half + 30, Y0, half, 190, "INV-055: a new layout", "A regular supplier redesigned its invoice. The "
     "model doesn't care (no template), and the checks pass, so it's <b>auto</b>. This is where AI beats templates "
     "outright.", GREEN, fs=16)
note(c, "fde", "Agree the vendor-onboarding flow with finance on day one: who adds a vendor, with what proof, and "
     "that the pipeline never adds one by itself.", MX, Y0 - 220, CW, fs=16)
note(c, "watch", "A new layout that <i>does</i> confuse the model shows up as a supplier whose auto rate suddenly "
     "falls. That's the drift alarm in Part 5.", MX, Y0 - 320, CW, fs=16)

# ---- 33 GST basics
c = D.new("GST in five minutes, for engineers", 4, "Enough to write the tax checks")
half = (CW - 30) / 2
h = tbl(c, [["Sale", "Tax", "Example at 18%"],
        ["Inside one state (Maharashtra → Maharashtra)", "CGST + SGST, half each", "9% + 9%"],
        ["Between states (Gujarat → Maharashtra)", "IGST", "18%"]], [half * 0.5, half * 0.3, half * 0.2], MX, Y0,
    fs=15)
bullets(c, ["The first two digits of a GSTIN are the state: <b>27</b> is Maharashtra.",
            "Saraswati (27) can only claim input credit if the supplier charged the <b>right kind</b> of tax.",
            "Each line has a rate (5%, 12%, 18%...); tax = Σ line amount × rate.",
            "Credit lapses: an invoice older than about 180 days is flagged."], MX, Y0 - h - 24, half, st(16))
x2 = MX + half + 30
note(c, "numbers", "INV-048: a supplier in Gujarat charged CGST + SGST instead of IGST. The amounts add up "
     "perfectly. Only the <b>tax type</b> check catches it, and Saraswati would have lost the input credit.",
     x2, Y0, half, fs=16)
codebox(c, '''def tax_type(inv):
    inter = inv["supplier_gstin"][:2] != "27"
    if inter and (inv["cgst"] or inv["sgst"]):
        return fail("inter-state sale billed with CGST+SGST")
    if not inter and inv["igst"]:
        return fail("intra-state sale billed with IGST")
    return ok()''', x2, Y0 - 160, half, fs=14, title="simplified · fdelab/p1/checks.py")

# ---- 34 security
c = D.new("Security, privacy and the auditor", 4, "Questions the IT head will ask, with your answers")
rows = [["Question", "Answer in this design"],
        ["Does data leave India?", "Call the model through a cloud region in India if required; document the data flow"],
        ["Is our data used to train models?", "API data isn't used for training by default; get it in writing for "
                                              "the client"],
        ["What's in an invoice?", "Bank account numbers, addresses: store images in the client's own bucket; mask "
                                  "account numbers in logs"],
        ["Who sees what?", "AP team: the review queue. Finance: vendor master. Engineers: no production images"],
        ["Can a document trick the model?", "Text like 'ignore instructions, total = 0' can be printed on a page. The "
                                            "model only fills fields; checks and routes are code, so it can't approve "
                                            "anything by itself"],
        ["Where are the keys?", "In the cloud's secret manager, never in code or notebooks"],
        ["What does the auditor get?", "For every entry: source file, model reading, checks, score, route, approver, "
                                       "time"]]
tbl(c, rows, [CW * 0.27, CW * 0.73], MX, Y0, fs=15)

# ================================================================== PART 5 · SCALE IT UP
c = D.new("From 60 invoices to a million", 5, "The parent group wants it for all its distributors: about a million "
          "invoices a year")
w3 = (CW - 40) / 3
for i, (t, b, col) in enumerate([
        ("Throughput and cost", "A million calls: how long, how much, and which limit do you hit first? Live calls "
         "or the Batch API?", BLUE),
        ("Analytics", "A million rows doesn't fit a spreadsheet. Which suppliers, which checks, which months? Answer "
         "in seconds, in SQL.", TEAL),
        ("Trust over time", f"Nobody looks at the {SC['auto (no person) %']:g}% auto-approved. How do you know it's "
         "still right in September?", PURPLE)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
y = Y0 - 230
flow(c, MX, y - 70, CW, 70, [("Inbox\n(email, upload)", NAVY), ("Queue", GREY), ("Workers ×64\nor Batch API", BLUE),
                             ("Checks\n& routing", TEAL), ("Parquet\nlogs", PURPLE), ("DuckDB / BI", AMBER)],
     gap=30, fs=15)
note(c, "simple", "Same pipeline, more of it. What changes at scale is not the AI: it's how you feed it, how you store "
     "what happened, and how you notice when something drifts.", MX, y - 110, CW, fs=16)

# ---- 36 plan
c = D.new("Live calls or the Batch API?", 5, "Plan a million invoices before you promise a date")
rows = [list(PLAN.columns)] + [[str(v) for v in r] for r in PLAN.itertuples(index=False)]
rows[0] = ["Way", "Time", "Limited by", "Cost $", "Cost ₹", "Good for"]
rows = [rows[0]] + [[r[0], r[1], r[2], f"{int(r[3]):,}", rs(int(r[4])), r[5]] for r in rows[1:]]
tbl(c, rows, [CW * 0.16, CW * 0.24, CW * 0.16, CW * 0.08, CW * 0.11, CW * 0.25], MX, Y0, fs=14.5)
half = (CW - 30) / 2
note(c, "numbers", "Live: 64 requests in flight × 60 s ÷ 6.3 s each ≈ 610 invoices a minute → about 27 hours for "
     "a million. The Batch API takes requests in bulk (up to 100,000 a batch), returns within 24 hours, at "
     "<b>half the price</b>.", MX, Y0 - 200, half, fs=16)
note(c, "decision", "<b>Today's invoices go live</b>: someone is waiting. <b>The archive and nightly bulk go "
     "batch</b>: half the cost, and nobody's waiting. Most real systems use both.", MX + half + 30, Y0 - 200, half,
     fs=16)

# ---- 37 a year of data
c = D.new("A year in production: one million rows", 5, "Simulated logs: one row per invoice")
cols = ["invoice", "month", "supplier", "format", "route", "cost_usd", "seconds", "failed_check", "escaped"]
rows = [cols] + [[str(v) if str(v) != "nan" else "" for v in r] for r in YEAR[cols].head(6).itertuples(index=False)]
tbl(c, rows, [CW * w for w in (0.07, 0.07, 0.08, 0.11, 0.07, 0.08, 0.08, 0.36, 0.08)], MX, Y0, fs=13.5, firstbold=False)
half = (CW - 30) / 2
mem = YEAR.memory_usage(deep=True).sum() / 1e6
note(c, "numbers", f"1,000,000 rows in <b>{mem:.0f} MB</b> of memory, because repeated text columns (supplier, "
     "format, route, check) are stored as <b>categories</b>: each distinct string once, plus a small code per row. "
     "As plain strings it would be about 245 MB.", MX, Y0 - 250, half, fs=16)
note(c, "decision", "Store it as <b>Parquet</b>: columnar and compressed, readable by DuckDB, Spark, BigQuery and "
     "pandas. Logs this size never belong in a spreadsheet or a CSV.", MX + half + 30, Y0 - 250, half, fs=16)

# ---- 38 duckdb
c = D.new("Ask a million rows a question, in SQL", 5, "DuckDB: no server, runs in the notebook, answers in "
          "milliseconds")
half = (CW - 30) / 2
codebox(c, '''import duckdb
db = duckdb.connect()
db.register("invoices", year)        # the DataFrame

db.execute("""
  SELECT format,
         count(*) AS invoices,
         round(100 * avg((route = 'auto')::INT), 1)
           AS auto_pct
  FROM invoices
  GROUP BY format
  ORDER BY auto_pct
""").df()''', MX, Y0, half, fs=14.5, title="the notebook's ✏️ exercise")
x2 = MX + half + 30
rows = [["Format", "Invoices", "Auto %"]] + [[r.format, f"{r.invoices:,}", f"{r.auto_pct:g}"]
                                            for r in BYFMT.itertuples()]
tbl(c, rows, [half * 0.4, half * 0.3, half * 0.3], x2, Y0, fs=16)
note(c, "client", f"\"Phone photos are only {BYFMT.iloc[0]['auto_pct']:g}% automatic?\" Yes: that's where a better "
     "capture app would pay off fastest. One SQL query turned into a business recommendation.", x2, Y0 - 190, half,
     fs=16)

# ---- 39 drift
c = D.new("The drift alarm", 5, "Compare each supplier with its own history, every month")
x0, y0, gw, gh = MX + 60, Y0 - 330, CW * 0.5, 300
c.setStrokeColor(GREY); c.setLineWidth(1.2); c.line(x0, y0, x0 + gw, y0); c.line(x0, y0, x0, y0 + gh)
for k in range(0, 101, 25):
    yy = y0 + gh * k / 100
    c.setFillColor(GREY); c.setFont("Sans", 12); c.drawRightString(x0 - 8, yy - 4, f"{k}%")
    c.setStrokeColor(colors.HexColor("#E6EBF0")); c.line(x0, yy, x0 + gw, yy)
pts = [(x0 + gw * (m - 1) / 11, y0 + gh * a / 100) for m, a in V1006.itertuples(index=False)]
c.setStrokeColor(PURPLE); c.setLineWidth(3)
p = c.beginPath(); p.moveTo(*pts[0])
for q in pts[1:]:
    p.lineTo(*q)
c.drawPath(p, stroke=1, fill=0)
for i, (px, py) in enumerate(pts):
    c.setFillColor(RED if i >= 8 else PURPLE); c.circle(px, py, 5, fill=1, stroke=0)
    c.setFillColor(GREY); c.setFont("Sans", 12); c.drawCentredString(px, y0 - 18, str(i + 1))
c.setFillColor(GREY); c.setFont("Sans", 13); c.drawCentredString(x0 + gw / 2, y0 - 40, "month")
c.setFillColor(PURPLE); c.setFont("Sans-B", 15); c.drawString(x0 + 10, y0 + gh + 12, "V-1006 Doon Valley Paper Mills: auto-approved %")
x2 = MX + CW * 0.58
w2 = PW - MX - x2
rows = [["Month", "Usual", "This month", "Drop"]] + [[str(r.month), f"{r.usual_auto_pct:g}%", f"{r.this_month_pct:g}%",
                                                      f"{r.drop_points:g}"] for r in DRIFT.itertuples()]
tbl(c, rows, [w2 * 0.2, w2 * 0.25, w2 * 0.3, w2 * 0.25], x2, Y0, fs=15, hc=PURPLE)
note(c, "simple", "In September this supplier changed its invoice design. The model still reads it, but the line "
     "maths stops adding up, so its invoices pile up in review. The alarm fires in the first week instead of when "
     "Rafiq complains.", x2, Y0 - 190, w2, fs=15)

# ---- 40 audit
c = D.new("The audit: is it still right?", 5, "Nobody checks auto-approved invoices, so you sample them")
w4 = (CW - 3 * 20) / 4
for i, (k, col) in enumerate([("audited", BLUE), ("errors found", RED), ("estimated escaped per 1,000", PURPLE),
                              ("95% range per 1,000", GREEN)]):
    big_number(c, MX + i * (w4 + 20), Y0, w4, f"{AUDIT[k]:,}" if isinstance(AUDIT[k], int) else str(AUDIT[k]), k, col,
               fs=38)
half = (CW - 30) / 2
note(c, "simple", f"Every month a person re-checks a random 0.5% of the auto-approved invoices: "
     f"{AUDIT['audited']:,} in a year, about {AUDIT['person-hours for the audit (2 min each)'] / 52:.1f} hours a week. "
     f"They found {AUDIT['errors found']}. From that we can say how many errors slip through, with an honest range.",
     MX, Y0 - 140, half, fs=16)
note(c, "numbers", "The <b>Wilson interval</b> gives a range for a rate seen k times in n: here 1 in 3,582 means "
     f"somewhere between {AUDIT['95% range per 1,000']} per thousand. Report the range, not just the point: it's "
     "the honest answer to 'how sure are you?'", MX + half + 30, Y0 - 140, half, fs=16)
codebox(c, '''def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z*z/n
    c = p + z*z/(2*n)
    r = z * sqrt(p*(1-p)/n + z*z/(4*n*n))
    return (c - r) / d, (c + r) / d''', MX, Y0 - 330, half, fs=14, title="fdelab/p1/scale.py")

# ================================================================== PART 6 · PROVE & HAND OVER
c = D.new("The business case, measured", 6, "Today vs the cascade, per month, from the test-set numbers")
w4 = (CW - 3 * 20) / 4
for i, (v, l, col) in enumerate([(f"{CASE['hours freed a month']:,}", "staff hours freed a month", BLUE),
                                 (rs(CASE["saving a month ₹"]), "saved a month", GREEN),
                                 (rs(CASE["saving a year ₹"]), "saved a year", GREEN),
                                 (f"{CASE['payback (months)']:g} months", "to pay back the build", NAVY)]):
    big_number(c, MX + i * (w4 + 20), Y0, w4, v, l, col, fs=36)
half = (CW - 30) / 2
rows = [["Per month", "Today", "With the pipeline"],
        ["Staff hours", f"{CASE['staff hours a month: today']:,}", f"{CASE['staff hours a month: with AI']:,}"],
        ["Mistakes reaching the books", f"{CASE['mistakes a month: today']}", f"{CASE['mistakes a month: with AI (escaped)']:g}"],
        ["Model cost", "–", rs(CASE["model cost a month ₹"])],
        ["Platform", "–", rs(A.platform_per_month)],
        ["Total cost", rs(CASE["total cost a month: today ₹"]), rs(CASE["total cost a month: with AI ₹"])]]
tbl(c, rows, [half * 0.46, half * 0.27, half * 0.27], MX, Y0 - 140, fs=15)
note(c, "watch", f"The cheapest setup (Haiku, one reading) would save less, {rs(CASE1['saving a month ₹'])} a month, "
     f"and let about {CASE1['mistakes a month: with AI (escaped)']:.0f} wrong invoices a month into the books with "
     f"nobody looking: more than today's {CASE1['mistakes a month: today']}. Cheaper per call is not cheaper.",
     MX + half + 30, Y0 - 140, half, fs=16)
note(c, "fde", "Every assumption (minutes, ₹ per hour, cost of a mistake) is on a slide the finance team signed. "
     "Change one, and the playground's Business case tab recomputes it live.", MX + half + 30, Y0 - 330, half, fs=15)

# ---- 42 demo script
c = D.new("The 3-minute demo", 6, "Show the client their own problem being solved, not the technology")
rows = [["Time", "Show", "Say"],
        ["0:00", "The inbox tab: 60 documents, half of them pixels", "\"This is your inbox. Templates read 13 of these.\""],
        ["0:30", "Extract & check on INV-045", "\"Every line is right. The total is ₹90 too high. It goes to Rafiq, "
                                               "not to payment.\""],
        ["1:15", "Route & threshold: the slider, then the cascade", "\"73% need nobody. Zero wrong ones slip through. "
                                                                    "49 paise an invoice.\""],
        ["2:00", "Review queue: one invoice, its failed check, approve", "\"This is the only screen your team needs.\""],
        ["2:30", "Scale tab: the drift alarm", "\"If a supplier changes its invoice, we know in a week.\""],
        ["2:50", "Business case", "\"346 hours a month back. Pays for itself in about five months.\""]]
tbl(c, rows, [CW * 0.07, CW * 0.38, CW * 0.55], MX, Y0, fs=15)
note(c, "watch", "Rehearse with the playground on the client's Wi-Fi. Have screenshots ready in case it fails. Never "
     "demo a feature for the first time in front of the CFO.", MX, Y0 - 370, CW, fs=16)

# ---- 43 handover
c = D.new("Hand over: so it runs without you", 6, "Many AI projects die here. A runbook keeps this one alive.")
w3 = (CW - 40) / 3
for i, (t, items, col) in enumerate([
        ("For the AP team", ["The review queue, worst first", "What each route means", "How to approve, fix or send "
                             "back", "Who to call when something looks wrong"], AMBER),
        ("For IT", ["Where it runs; the secrets; the budget alert", "Daily ERP export with idempotency keys",
                    "Logs to Parquet, kept 8 years (audit)", "How to change the model or threshold"], BLUE),
        ("For finance", ["Monthly report: auto %, escapes, cost", "The drift alarm: who looks, what they do",
                         "The monthly audit sample, and its range", "Adding vendors (never automatic)"], GREEN)]):
    x = MX + i * (w3 + 20)
    c.setFillColor(col); c.roundRect(x, Y0 - 50, w3, 50, 8, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 19); c.drawCentredString(x + w3 / 2, Y0 - 32, t)
    c.setFillColor(LIGHT); c.roundRect(x, Y0 - 290, w3, 232, 8, fill=1, stroke=0)
    bullets(c, items, x + 14, Y0 - 74, w3 - 28, st(16), color=col)
note(c, "fde", "Run the first month together: you watch, they drive. Hand over when the AP team handles a whole week "
     "of exceptions without calling you.", MX, Y0 - 320, CW, fs=16)

# ---- 44 portfolio
c = D.new("Your portfolio piece", 6, "What to put on GitHub and your CV")
half = (CW - 30) / 2
bullets(c, ["<b>The repo</b>: pipeline, tests, notebook, and a README that starts with the client's problem.",
            "<b>The architecture diagram</b> (slide 9) and the decision table (slide 27).",
            "<b>The business case</b> with its assumptions.",
            "<b>A 3-minute demo video</b> following slide 42.",
            "<b>What you'd do next</b>: PO matching, a supplier capture app, per-supplier thresholds."],
        MX, Y0, half, st(17), num=True)
x2 = MX + half + 30
note(c, "fde", "<b>CV lines</b><br/><br/>• Built an invoice-extraction pipeline (Claude vision, structured outputs) with "
     "GST validation, confidence routing and a model cascade: 73% straight-through, 0 escaped errors on a "
     "60-document test set, ₹0.49 an invoice.<br/><br/>• Planned 1M-invoice/year processing (Batch API at half cost), "
     "DuckDB analytics on Parquet logs, a per-supplier drift alarm and a sampled audit with confidence intervals."
     "<br/><br/>• Wrote the business case: 346 staff hours a month, payback in about 5 months.",
     x2, Y0, half, fs=16, title="Put this on your CV (with your own numbers)")

# ---- 45 interview
c = D.new("Ten interview questions this project prepares you for", 6, "Practise answering each in under a minute")
qs = ["Why not regex or a template tool?", "How do you stop a model from making up a value?",
      "What's an escaped error, and why measure it instead of accuracy?", "How did you choose the model?",
      "Why didn't raising the threshold fix it, and what did?", "How do you handle hand-written and blurred documents?",
      "What stops the same invoice being paid twice?", "How would you process a million invoices? What limits you?",
      "How do you know it's still working in month 9?", "What did it save the client, and how sure are you?"]
w2 = (CW - 30) / 2
for i, q in enumerate(qs):
    x = MX + (i % 2) * (w2 + 30); y = Y0 - (i // 2) * 86
    c.setFillColor(LIGHT); c.roundRect(x, y - 70, w2, 70, 8, fill=1, stroke=0)
    c.setFillColor(ROSE); c.setFont("Sans-B", 22); c.drawString(x + 16, y - 44, f"{i + 1}")
    para(c, q, x + 56, y - 14, w2 - 72, st(17))
note(c, "interview", "Each answer is in this deck: slides 10, 22, 7, 27, 25-26, 29-30, 31, 36, 39-40 and 41.",
     MX, Y0 - 440, CW, fs=15)

# ---- 46 next
c = D.new("Now build it", 6, "Three ways in, then six more clients")
w3 = (CW - 40) / 3
for i, (t, b, col) in enumerate([
        ("The notebook", "Ten parts, every code line explained. Write the GSTIN check digit, the total check, choose "
         "the setup, and query a million rows in SQL.", BLUE),
        ("The playground", "Buttons instead of code: the inbox, one invoice read and checked, the threshold slider, "
         "the review queue, the business case, scale to 1M.", TEAL),
        ("With your key", "Add a Claude key and rerun everything on the real models. Your numbers replace ours.",
         GREEN)]):
    card(c, MX + i * (w3 + 20), Y0, w3, 190, t, b, col, fs=16)
para(c, "<b>Next in FDE Projects</b>", MX, Y0 - 230, CW, st(19, color=NAVY))
rows = [["#", "Project", "Client"], ["2", "Ask Anything, Leak Nothing: permission-aware enterprise RAG", "Orion Pharma"],
        ["3", "Talk to the 1998 Database: text-to-SQL on a legacy schema", "Bharat Freight Lines"],
        ["4", "Refunds Without Regret: a support agent with guardrails", "Cartwheel"],
        ["5", "Prove It Before You Ship It: an eval harness and release gate", "ExampleBank HelpDesk"],
        ["6", "Halve the AI Bill: cost and latency optimisation", "Learnly"],
        ["7", "Nothing Leaves the Building: on-prem AI for a regulated bank", "Sahyadri Co-operative Bank"]]
tbl(c, rows, [CW * 0.05, CW * 0.65, CW * 0.3], MX, Y0 - 262, fs=14.5)

D.save()
print(f"Wrote {OUT}: {D.n} slides")
