"""Narrated animations for the Project 1 deck ("Explain simply" mode), written into the site's public/visuals/fde/.

    python deck/visuals_p01.py ../aibuilderlabs-site/public/visuals/fde

Each animation belongs to one slide: p1-s<slide>.html. They use the site's shared Kit (rows of boxes + narrated steps).
"""
import html
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "../aibuilderlabs-site/public/visuals/fde")

def row(lab, items, arrows=False, cols=None):
    r = {"lab": lab, "items": [dict(zip(("id", "t", "s"), it)) for it in items], "arrows": arrows}
    if cols:
        r["cols"] = cols
    return r

V = {
9: ("The pipeline: one invoice, six steps", "What happens behind the scenes when a bill arrives",
    [row("", [("a", "Ingest", "PDF or photo → pages"), ("b", "Extract", "Claude fills the form"), ("c", "Check", "maths, GST, vendor"),
              ("d", "Score", "confidence 0-1"), ("e", "Route", "who needs a person?"), ("f", "Export", "CSV to the ERP")], arrows=True),
     row("Invoice INV-045 · Deccan Spice & Masala", [("x1", "3 pages? no · 1 page", "sharpness 1.00"), ("x2", "total ₹5,928.00", "copied as printed"),
                                                      ("x3", "lines + tax = ₹5,837.54", "₹90 short of the total")], cols=3)],
    [{"say": "A bill arrives by email: invoice forty-five from Deccan Spice and Masala.", "on": "a x1", "hot": "a"},
     {"say": "Ingest turns it into a page image and measures how sharp it is. This one is a clean PDF.", "good": "x1"},
     {"say": "Extract: Claude reads the picture and fills the fifteen boxes of the form, copying exactly what is printed.", "on": "b x2", "hot": "b"},
     {"say": "Check: plain code adds up the lines and the tax. They come to ninety rupees less than the printed total.", "on": "c x3", "hot": "c", "bad": "x3"},
     {"say": "Score: a failed check caps the confidence at zero point four five.", "on": "d", "hot": "d"},
     {"say": "Route: below the bar, so it goes to review. A person will look at it.", "on": "e", "bad": "e"},
     {"say": "Only approved bills are exported to the accounting system. This one waits for Rafiq.", "on": "f", "set": {"knote": "The model only reads. Code checks and decides, so every decision can be explained."}}]),
12: ("The GSTIN check digit", "How one character proves the other fourteen",
     [row("", [("s", "29", "state: Karnataka"), ("p", "AADCK7314Q", "PAN"), ("e", "1", "entity"), ("z", "Z", "always Z"), ("k", "X", "check digit")], arrows=False, cols=5),
      row("", [("m", "Each character → a number", "0-9 stay, A=10 … Z=35"), ("w", "Odd positions × 2", "then add both base-36 digits"), ("r", "Check = what makes it divisible by 36", "the 15th character")], arrows=True),
      row("A misread", [("ok", "29AADCK7314Q1ZX", "valid"), ("bad", "29AADCK7814Q1ZX", "3 read as 8 → invalid")], cols=2)],
     [{"say": "A GST number has fifteen characters: a state code, the business's PAN, an entity number, a Z, and a check digit.", "on": "s p e z k"},
      {"say": "Every character becomes a number. Digits stay as they are, and letters A to Z become ten to thirty-five.", "on": "m", "hot": "m"},
      {"say": "Characters in odd positions are doubled, and each result adds its two base thirty-six digits to a running total.", "on": "w", "hot": "w"},
      {"say": "The check digit is the character that makes the total a multiple of thirty-six.", "on": "r", "good": "k r"},
      {"say": "Here is the real GST number: the maths works, so it is valid.", "on": "ok", "good": "ok"},
      {"say": "Now one character is misread: a three becomes an eight. The maths no longer works, so the check fails, with no lookup at all.", "on": "bad", "bad": "bad", "set": {"knote": "A free, exact test for misreads and typos, on every invoice."}}]),
21: ("A trap caught: the supplier added wrong", "What the checks see on invoice 45",
     [row("Lines", [("l1", "48 × 45.90 = 2,203.20", "✓"), ("l2", "12 × 58.50 = 702.00", "✓"), ("l3", "20 × 118.12 = 2,362.40", "✓"), ("l4", "6 × 48.66 = 291.96", "✓")], cols=4),
      row("Totals", [("st", "Sub-total 5,559.56", "lines add up"), ("tx", "IGST 277.98", "5% of the sub-total"), ("ro", "Round off 0.46", ""), ("gt", "GRAND TOTAL 5,928.00", "as printed")], cols=4)],
     [{"say": "The checks start with each line: quantity times rate. All four lines multiply out correctly.", "on": "l1 l2 l3 l4", "good": "l1 l2 l3 l4"},
      {"say": "The lines add up to the sub-total, five thousand five hundred and fifty-nine rupees fifty-six.", "on": "st", "good": "st"},
      {"say": "The tax is exactly five percent of the sub-total. Correct.", "on": "tx", "good": "tx"},
      {"say": "Sub-total plus tax plus round-off should be five thousand eight hundred and thirty-eight rupees.", "on": "ro"},
      {"say": "But the printed grand total is five thousand nine hundred and twenty-eight: ninety rupees too much.", "on": "gt", "bad": "gt"},
      {"say": "Because the model copied the total exactly, the check caught it. The invoice goes to review, not to payment.", "set": {"knote": "Copy, never compute: the checks can only catch what the model copies faithfully."}}]),
23: ("The confidence score", "How one hand-written bill loses points",
     [row("Invoice INV-039 · hand-written kachha bill, phone photo", [("s0", "Start: 1.00", "")], cols=1),
      row("Doubts", [("d1", "6 hand-written fields", "−0.30 (capped)"), ("d2", "Phone photo", "−0.06"), ("d3", "All checks pass", "no cap")], cols=3),
      row("Route", [("ra", "auto ≥ 0.90", ""), ("rc", "confirm 0.60-0.90", ""), ("rr", "review < 0.60", "")], cols=3)],
     [{"say": "Every invoice starts with a confidence of one.", "on": "s0", "good": "s0"},
      {"say": "The model honestly listed six fields as hand-written. Hand-writing is misread more often, so the score drops, up to a cap.", "on": "d1", "hot": "d1", "set": {"s0": "Score: 0.70"}},
      {"say": "It's a phone photo, which costs a little more.", "on": "d2", "hot": "d2", "set": {"s0": "Score: 0.64"}},
      {"say": "But every check passes, so nothing caps the score at review.", "on": "d3", "good": "d3"},
      {"say": "Zero point six four is between zero point six and zero point nine, so the route is confirm: a thirty-second glance by a person.", "on": "ra rc rr", "good": "rc"},
      {"say": "No answer key was used: only evidence the pipeline really has.", "set": {"knote": "High score: nobody looks. Low score: a person checks. The reasons are always shown."}}]),
26: ("The cascade", "Cheap readings first, a stronger model only when unsure",
     [row("", [("h1", "Haiku reading 1", ""), ("h2", "Haiku reading 2", ""), ("cmp", "Agree? Checks pass?", "")], arrows=True),
      row("Easy invoice (35 of 60)", [("e1", "Both readings agree", "checks pass"), ("e2", "AUTO", "cost ₹0.09")], cols=2),
      row("Doubtful invoice (25 of 60)", [("q1", "Readings disagree on the date", "score drops"), ("q2", "Sonnet reads it", "and decides"), ("q3", "REVIEW, if still unsure", "a person checks")], cols=3)],
     [{"say": "The small, cheap model, Haiku, reads the invoice twice, independently.", "on": "h1 h2", "hot": "h1 h2"},
      {"say": "Then we compare: do the two readings agree, and do the checks pass?", "on": "cmp", "hot": "cmp"},
      {"say": "For an easy invoice they agree and every check passes. It's approved automatically, for a few paise.", "on": "e1 e2", "good": "e1 e2"},
      {"say": "For a doubtful one, the readings disagree on a field. That's a new clue that something is wrong.", "on": "q1", "bad": "q1"},
      {"say": "So the stronger model, Sonnet, reads it again and decides.", "on": "q2", "hot": "q2"},
      {"say": "If it's still unsure, a person checks. In the test set, twenty-five of sixty invoices went to Sonnet.", "on": "q3", "set": {"knote": "73% need nobody · 0 escaped errors · ₹0.49 an invoice"}}]),
31: ("Never pay twice", "Duplicate check and idempotency keys",
     [row("Already received", [("o1", "INV-003 · Doon Valley", "DVPM/0406")], cols=1),
      row("Arrives today", [("n1", "INV-059 · same GSTIN, same number", "emailed again")], cols=1),
      row("ERP export", [("k1", "key = hash(GSTIN | number)", "1e909073…"), ("k2", "Export runs again", "same key"), ("k3", "ERP skips it", "no double payment")], arrows=True)],
     [{"say": "Invoice three from Doon Valley was received and approved last week.", "on": "o1", "good": "o1"},
      {"say": "Today the same invoice arrives again, emailed a second time.", "on": "n1", "hot": "n1"},
      {"say": "The check remembers every supplier GST number and invoice number it has seen. A match means a duplicate: rejected.", "bad": "n1"},
      {"say": "A second layer: every row sent to the accounting system carries a key made from the GST number and invoice number.", "on": "k1", "hot": "k1"},
      {"say": "If the export accidentally runs twice, the same keys come again.", "on": "k2"},
      {"say": "The accounting system ignores rows whose key it already has. Running it twice is always safe.", "on": "k3", "good": "k3", "set": {"knote": "Duplicates are the classic payables loss. Two cheap layers stop them."}}]),
36: ("A million invoices: live or batch?", "Planning the backlog",
     [row("Live calls", [("l1", "64 requests in flight", ""), ("l2", "~610 invoices a minute", ""), ("l3", "≈ 27 hours · $5,600", "")], arrows=True),
      row("Message Batches API", [("b1", "Up to 100,000 per batch", ""), ("b2", "Results within 24 h", ""), ("b3", "$2,800 · half price", "")], arrows=True)],
     [{"say": "Live calls send one invoice at a time. Here, sixty-four are in flight at once.", "on": "l1", "hot": "l1"},
      {"say": "Each takes about six seconds, so that's about six hundred and ten invoices a minute.", "on": "l2"},
      {"say": "A million invoices would take about twenty-seven hours, at full price.", "on": "l3", "bad": "l3"},
      {"say": "The batch API takes up to a hundred thousand requests in one go.", "on": "b1", "hot": "b1"},
      {"say": "Results come back within a day, not instantly.", "on": "b2"},
      {"say": "And it costs half. So today's invoices go live, and the archive goes batch.", "on": "b3", "good": "b3", "set": {"knote": "Someone waiting? Live. Nobody waiting? Batch, at half the price."}}]),
39: ("The drift alarm", "Each supplier compared with its own history",
     [row("Doon Valley Paper Mills · auto-approved %", [("j", "Jan-Aug", "≈ 73%"), ("s", "September", "14.7%"), ("o", "October", "14.4%")], cols=3),
      row("", [("w", "Alarm: drop of 59 points", "fires in week 1"), ("f", "Look at the new layout", "fix a rule, retest")], cols=2)],
     [{"say": "Every month, the system works out each supplier's usual automation rate from its own history.", "on": "j", "good": "j"},
      {"say": "Doon Valley's invoices were about seventy-three percent automatic for eight months.", "hot": "j"},
      {"say": "In September it suddenly falls to under fifteen percent. The supplier changed its invoice design.", "on": "s", "bad": "s"},
      {"say": "The fall is far more than the usual ups and downs, so the alarm fires in the first week.", "on": "w", "hot": "w"},
      {"say": "Without it, nobody notices until the review queue is overflowing in November.", "on": "o", "bad": "o"},
      {"say": "The fix is small: look at the new layout, adjust a rule, and retest that supplier's invoices.", "on": "f", "good": "f", "set": {"knote": "Monitor each supplier against itself, not against the average."}}]),
}

OUT.mkdir(parents=True, exist_ok=True)
for n, (title, sub, rows, steps) in V.items():
    scene = json.dumps({"rows": rows, "steps": steps}, ensure_ascii=False)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><link rel="stylesheet" href="../viz.css">\n'
            f'<title>{html.escape(title)}</title></head><body><div class="card"><h1>{html.escape(title)}</h1><div class="sub">'
            f'{html.escape(sub)}</div><div class="stage"></div></div>\n<script src="../viz.js"></script><script src="../kit.js">'
            f'</script><script>Kit.run({scene});</script></body></html>\n')
    (OUT / f"p1-s{n}.html").write_text(page, encoding="utf-8")
print("Wrote", len(V), "animations to", OUT, ":", sorted(V))
