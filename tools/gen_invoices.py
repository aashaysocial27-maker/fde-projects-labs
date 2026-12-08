"""Generate Project 1's 60 supplier invoices, their correct readings and their scenario notes.

    python tools/gen_invoices.py          # writes fdelab/p1/data/{invoices/, truth.jsonl, meta.jsonl}

Every company and number is invented. The mix copies what an FMCG distributor really receives: clean PDFs from
the big suppliers, scanned PDFs (no text layer), phone photos, handwritten "kachha" bills, Hindi lines, and the
traps: wrong totals, a bad GSTIN, duplicates, the wrong tax type, a credit note, a delivery challan, blur.
Deterministic: the same seed gives byte-identical truth and meta files.
"""
from __future__ import annotations

import io
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fdelab.p1 import domain as D  # noqa: E402

OUT = ROOT / "fdelab" / "p1" / "data"
PW, PH = A4
DPI = 130
FREE = "/usr/share/fonts/truetype/freefont/"


@dataclass
class Doc:
    n: int
    supplier: D.Supplier
    number: str
    day: date
    items: list            # (desc, hsn, qty, unit, rate, hindi or None)
    fmt: str = "pdf"       # pdf (text layer) | scan (image-only PDF) | photo (JPEG)
    layout: str = ""
    doc_type: str = "tax_invoice"
    issues: list = field(default_factory=list)
    route: str = "auto"    # what a good pipeline should do: auto | confirm | review | reject
    printed_total_delta: float = 0.0      # supplier's arithmetic mistake
    bad_gstin: str | None = None          # GSTIN printed with a typo
    wrong_tax_type: bool = False          # CGST+SGST on an inter-state sale
    handwritten_total: bool = False       # total struck through and rewritten by hand
    blur: float = 0.0
    rotate: float = 0.0
    hindi: bool = False
    unknown_vendor: bool = False
    new_layout: bool = False
    note: str = ""


def money(x: float) -> str:
    """Indian digit grouping: 1,23,456.00"""
    neg = x < 0
    x = abs(x)
    whole, frac = f"{x:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return ("-" if neg else "") + whole + "." + frac


def totals(doc: Doc) -> dict:
    lines = [(d, h, q, u, round(q * u, 2), r) for d, h, q, u, r, _ in doc.items]
    sub = round(sum(a for *_, a, _ in lines), 2)
    tax = round(sum(a * r / 100 for *_, a, r in lines), 2)
    gstin = doc.bad_gstin or doc.supplier.gstin
    inter = D.inter_state(doc.supplier.gstin) and not doc.wrong_tax_type
    if inter:
        cgst = sgst = None
        igst = tax
    else:
        cgst = sgst = round(tax / 2, 2)
        igst = None
    exact = sub + tax
    total = float(round(exact)) + doc.printed_total_delta
    return {"lines": lines, "subtotal": sub, "cgst": cgst, "sgst": sgst, "igst": igst, "round_off": round(round(exact) - exact, 2),
            "total": total, "gstin": gstin}


def truth_of(doc: Doc) -> dict:
    t = totals(doc)
    due = doc.day + timedelta(days=doc.supplier.pays_in_days)
    priced = doc.doc_type != "delivery_challan"
    return {
        "document_type": doc.doc_type,
        "supplier_name": doc.supplier.name,
        "supplier_gstin": t["gstin"],
        "buyer_gstin": D.BUYER_GSTIN,
        "invoice_number": doc.number,
        "invoice_date": doc.day.isoformat(),
        "due_date": due.isoformat() if priced and doc.supplier.layout != "kachha" else None,
        "line_items": [{"description": d, "hsn": h, "quantity": q, "unit_price": u if priced else None,
                        "amount": a if priced else None, "gst_rate": float(r) if priced else None}
                       for d, h, q, u, a, r in t["lines"]],
        "subtotal": t["subtotal"] if priced else None,
        "cgst": t["cgst"] if priced else None,
        "sgst": t["sgst"] if priced else None,
        "igst": t["igst"] if priced else None,
        "total": t["total"] if priced else None,
        "unreadable": [],
        "handwritten": ([] if not (doc.handwritten_total or (doc.layout or doc.supplier.layout) == "kachha") else
                        ["total"] if doc.handwritten_total else
                        ["invoice_number", "invoice_date", "subtotal", "igst" if t["igst"] is not None else "cgst",
                         "total", "line_items"]),
    }


# ------------------------------------------------------------------ PDF layouts (reportlab)
def _hdr_classic(c, doc, t, y):
    s = doc.supplier
    c.setFont("Helvetica-Bold", 17); c.drawString(40, y, s.name.upper())
    c.setFont("Helvetica", 9.5)
    c.drawString(40, y - 15, f"{s.city}, {D.STATES[s.state]}  ·  GSTIN: {t['gstin']}")
    c.drawString(40, y - 28, "Ph: 0" + str(800000000 + doc.n * 7919)[:10] + "  ·  accounts@" + s.name.split()[0].lower() + ".example")
    c.setFont("Helvetica-Bold", 13)
    title = {"tax_invoice": "TAX INVOICE", "credit_note": "CREDIT NOTE", "delivery_challan": "DELIVERY CHALLAN"}[doc.doc_type]
    c.drawRightString(PW - 40, y, title)
    c.setFont("Helvetica", 9.5)
    label = "Credit Note No" if doc.doc_type == "credit_note" else "Challan No" if doc.doc_type == "delivery_challan" else "Invoice No"
    c.drawRightString(PW - 40, y - 15, f"{label}: {doc.number}")
    c.drawRightString(PW - 40, y - 28, "Date: " + doc.day.strftime("%d/%m/%Y"))
    c.setStrokeColor(colors.black); c.line(40, y - 40, PW - 40, y - 40)
    c.setFont("Helvetica-Bold", 9.5); c.drawString(40, y - 56, "Bill To:")
    c.setFont("Helvetica", 9.5)
    c.drawString(40, y - 69, D.BUYER_NAME + ", Hadapsar Industrial Estate, Pune 411013")
    c.drawString(40, y - 82, "GSTIN: " + D.BUYER_GSTIN + "   ·   Place of supply: 27-Maharashtra")
    if doc.doc_type == "credit_note":
        c.drawString(40, y - 95, "Against invoice " + doc.number.replace("CN", "INV") + " (damaged cartons returned)")
    return y - 110


def _hdr_boxed(c, doc, t, y):
    s = doc.supplier
    c.setFillColor(colors.HexColor("#1F3B5C")); c.rect(30, y - 46, PW - 60, 56, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 18); c.drawString(42, y - 14, s.name)
    c.setFont("Helvetica", 9); c.drawString(42, y - 30, f"Regd. office: {s.city}, {D.STATES[s.state]}")
    c.setFont("Helvetica-Bold", 12); c.drawRightString(PW - 42, y - 14, "TAX INVOICE")
    c.setFillColor(colors.black)
    y -= 64
    c.setFont("Helvetica", 9)
    rows = [("Invoice #", doc.number), ("Invoice Date", doc.day.strftime("%d-%b-%Y")), ("Our GSTIN", t["gstin"]),
            ("Terms", f"Net {s.pays_in_days} days")]
    for i, (k, v) in enumerate(rows):
        x = 30 + i * (PW - 60) / 4
        c.rect(x, y - 30, (PW - 60) / 4, 30)
        c.setFont("Helvetica", 7.5); c.drawString(x + 5, y - 11, k.upper())
        c.setFont("Helvetica-Bold", 9.5); c.drawString(x + 5, y - 24, v)
    y -= 44
    c.rect(30, y - 40, PW - 60, 40)
    c.setFont("Helvetica-Bold", 9); c.drawString(36, y - 13, "CONSIGNEE / BILL TO")
    c.setFont("Helvetica", 9); c.drawString(36, y - 26, D.BUYER_NAME + ", Pune 411013, Maharashtra")
    c.drawString(36, y - 37, "GSTIN/UIN: " + D.BUYER_GSTIN)
    return y - 56


def _hdr_modern(c, doc, t, y):
    s = doc.supplier
    c.setFillColor(colors.HexColor("#0E8A6E")); c.circle(52, y - 8, 14, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 13); c.drawCentredString(52, y - 12, s.name[0])
    c.setFillColor(colors.HexColor("#0E8A6E")); c.setFont("Helvetica-Bold", 16); c.drawString(74, y - 4, s.name)
    c.setFillColor(colors.HexColor("#555555")); c.setFont("Helvetica", 8.5)
    c.drawString(74, y - 17, f"{s.city} · {D.STATES[s.state]} · GST {t['gstin']}")
    c.setFillColor(colors.black); c.setFont("Helvetica-Bold", 22); c.drawRightString(PW - 40, y - 4, "Invoice")
    c.setFont("Helvetica", 9)
    c.drawRightString(PW - 40, y - 20, doc.number + "  |  " + doc.day.strftime("%d %B %Y"))
    due = doc.day + timedelta(days=s.pays_in_days)
    c.drawRightString(PW - 40, y - 32, "Payment due " + due.strftime("%d %B %Y"))
    y -= 56
    c.setFillColor(colors.HexColor("#F1F6F4")); c.roundRect(40, y - 44, PW - 80, 46, 6, fill=1, stroke=0)
    c.setFillColor(colors.black); c.setFont("Helvetica-Bold", 8.5); c.drawString(50, y - 12, "BILLED TO")
    c.setFont("Helvetica", 9.5); c.drawString(50, y - 25, D.BUYER_NAME + ", Pune")
    c.drawString(50, y - 38, "GSTIN " + D.BUYER_GSTIN)
    return y - 62


def _hdr_kachha(c, doc, t, y):
    s = doc.supplier
    c.setFont("Courier-Bold", 16); c.drawCentredString(PW / 2, y, s.name.upper())
    c.setFont("Courier", 9.5); c.drawCentredString(PW / 2, y - 14, f"Market Yard, {s.city}  -  GSTIN {t['gstin']}")
    c.setFont("Courier-Bold", 11); c.drawCentredString(PW / 2, y - 30, "BILL / CASH MEMO")
    c.setFont("Courier", 10)
    c.drawString(40, y - 50, "No. ")
    c.drawString(PW - 200, y - 50, "Date ")
    c.drawString(40, y - 66, "M/s " + D.BUYER_NAME + ", Pune   GSTIN " + D.BUYER_GSTIN)
    c.line(66, y - 52, 200, y - 52); c.line(PW - 165, y - 52, PW - 40, y - 52)
    return y - 84


HEADERS = {"classic": _hdr_classic, "boxed": _hdr_boxed, "modern": _hdr_modern, "kachha": _hdr_kachha,
           "bilingual": _hdr_classic}


def draw_pdf(doc: Doc, path: Path) -> list:
    """Draw the invoice as a text-layer PDF. Returns overlays (handwriting, Hindi) for the image versions."""
    t = totals(doc)
    lay = doc.layout or doc.supplier.layout
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(f"{doc.supplier.name} {doc.number}")
    overlays = []
    priced = doc.doc_type != "delivery_challan"
    rows = t["lines"]
    per_page = 14 if lay != "kachha" else 10
    pages = [rows[i:i + per_page] for i in range(0, len(rows), per_page)] or [[]]
    mono = lay == "kachha"
    F, FB = ("Courier", "Courier-Bold") if mono else ("Helvetica", "Helvetica-Bold")
    cols = [40, 64, 270, 318, 360, 420, 470] if priced else [40, 64, 330, 400, 470]
    heads = ["#", "Description", "HSN", "Qty", "Rate", "GST%", "Amount (Rs)"] if priced else ["#", "Description", "HSN", "Qty", "Remarks"]
    k = 0
    for pi, chunk in enumerate(pages):
        y = PH - 50
        y = HEADERS[lay](c, doc, t, y)
        if lay == "kachha":
            overlays.append(("hand", pi, 70, PH - 50 - 48, doc.number, 15))
            overlays.append(("hand", pi, PW - 160, PH - 50 - 48, doc.day.strftime("%d/%m/%y"), 15))
        if len(pages) > 1:
            c.setFont(F, 8.5); c.drawRightString(PW - 40, y + 4, f"Page {pi + 1} of {len(pages)}")
        c.setFillColor(colors.HexColor("#E9EEF3") if not mono else colors.white)
        c.rect(36, y - 16, PW - 72, 18, fill=1, stroke=0); c.setFillColor(colors.black)
        c.setFont(FB, 8.5)
        for x, h in zip(cols, heads):
            if h.startswith("Amount") or h in ("Rate", "Qty", "GST%"):
                c.drawRightString(x + 46 if h.startswith("Amount") else x + 34, y - 11, h)
            else:
                c.drawString(x, y - 11, h)
        y -= 30
        for d, h, q, u, a, r in chunk:
            k += 1
            c.setFont(F, 9)
            c.drawString(cols[0], y, str(k)); c.drawString(cols[1], y, d[:40]); c.drawString(cols[2], y, h)
            qs = (f"{q:g}")
            if priced:
                if lay == "kachha":
                    overlays.append(("hand", pi, cols[3] + 4, y, qs, 13))
                    overlays.append(("hand", pi, cols[4] - 2, y, f"{u:g}", 13))
                    overlays.append(("hand", pi, cols[6] - 2, y, money(a), 13))
                    c.drawRightString(cols[5] + 34, y, f"{r:g}")
                else:
                    c.drawRightString(cols[3] + 34, y, qs); c.drawRightString(cols[4] + 34, y, money(u))
                    c.drawRightString(cols[5] + 34, y, f"{r:g}"); c.drawRightString(cols[6] + 46, y, money(a))
            else:
                c.drawRightString(cols[3] + 34, y, qs); c.drawString(cols[4], y, "Sample / sale on approval")
            hindi = doc.items[k - 1][5]
            if hindi:
                overlays.append(("hindi", pi, cols[1], y - 11, hindi, 11))
                y -= 11
            y -= 18
            c.setStrokeColor(colors.HexColor("#DDDDDD")); c.line(36, y + 10, PW - 36, y + 10); c.setStrokeColor(colors.black)
        if pi < len(pages) - 1:
            c.setFont(F, 9); c.drawRightString(PW - 40, 60, "continued on next page ...")
            c.showPage()
            continue
        if not priced:
            c.setFont(F, 9.5); c.drawString(40, y - 20, "Goods sent on approval. Invoice will follow. Not a bill.")
            y -= 40
        else:
            y -= 8
            rows_t = [("Sub-total", t["subtotal"])]
            if t["igst"] is not None:
                rows_t.append(("IGST", t["igst"]))
            else:
                rows_t += [("CGST", t["cgst"]), ("SGST", t["sgst"])]
            rows_t.append(("Round off", t["round_off"]))
            for lbl, v in rows_t:
                c.setFont(F, 9.5); c.drawRightString(cols[6] - 10, y, lbl)
                if lay == "kachha":
                    overlays.append(("hand", pi, cols[6] - 2, y, money(v), 13))
                else:
                    c.drawRightString(cols[6] + 46, y, money(v))
                y -= 16
            c.setFont(FB, 11)
            label = "CREDIT AMOUNT" if doc.doc_type == "credit_note" else "GRAND TOTAL"
            c.drawRightString(cols[6] - 10, y - 4, label)
            if lay == "kachha":
                overlays.append(("hand", pi, cols[6] - 6, y - 4, money(t["total"]), 16))
            elif doc.handwritten_total:
                wrong = money(t["total"] + 1000)
                c.drawRightString(cols[6] + 46, y - 4, wrong)
                tw = c.stringWidth(wrong, FB, 11)
                overlays.append(("strike", pi, cols[6] + 46 - tw, y - 1, tw, 0))
                overlays.append(("hand", pi, cols[6] - 120, y - 26, "corrected: " + money(t["total"]), 15))
                y -= 22
            else:
                c.drawRightString(cols[6] + 46, y - 4, money(t["total"]))
            y -= 30
            c.setFont(F, 8.5)
            c.drawString(40, y, "Bank: " + ["SBI", "HDFC", "Canara", "BoB"][doc.n % 4] + " Bank  A/c ****" + str(4000 + doc.n * 37)[-4:] + "  IFSC ****0" + str(doc.n % 9))
            c.drawString(40, y - 12, "E. & O.E.  Subject to " + doc.supplier.city + " jurisdiction.")
        c.setFont(F, 9); c.drawRightString(PW - 40, 70, "For " + doc.supplier.name)
        c.drawRightString(PW - 40, 46, "Authorised Signatory")
        overlays.append(("sign", pi, PW - 150, 58, "", 0))
        c.showPage()
    c.save()
    return overlays


# ------------------------------------------------------------------ image versions: scans and phone photos
def _font(path, size):
    return ImageFont.truetype(path, size)


def apply_overlays(img: Image.Image, overlays, page: int, rng: random.Random) -> None:
    s = img.width / PW
    d = ImageDraw.Draw(img)
    for kind, pi, x, y, text, size in overlays:
        if pi != page:
            continue
        X, Y = x * s, (PH - y) * s
        if kind == "hand":
            f = _font(FREE + "FreeSansOblique.ttf", int(size * s * 1.05))
            cx = X
            for ch in text:
                dy = rng.uniform(-2.5, 2.5) * s / 1.8
                d.text((cx, Y - size * s * 0.85 + dy), ch, font=f, fill=(25, 45, 140))
                cx += f.getlength(ch) * rng.uniform(0.92, 1.12)
        elif kind == "hindi":
            f = _font(FREE + "FreeSans.ttf", int(size * s))
            d.text((X, Y - size * s * 0.9), text, font=f, fill=(40, 40, 40))
        elif kind == "strike":
            d.line([(X - 2, Y - 4 * s), (X + text * s + 2, Y - 2 * s)], fill=(25, 45, 140), width=max(2, int(1.6 * s)))
        elif kind == "sign":
            pts = [(X + i * 4 * s, Y + math.sin(i / 1.7 + rng.random()) * 7 * s) for i in range(18)]
            d.line(pts, fill=(25, 45, 140), width=max(2, int(1.3 * s)))


def raster(pdf: Path) -> list[Image.Image]:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", str(pdf), f"{tmp}/p"], check=True)
        return [Image.open(p).convert("RGB").copy() for p in sorted(Path(tmp).glob("p-*.png"))]


def scanify(img: Image.Image, doc: Doc, rng: random.Random) -> Image.Image:
    g = ImageOps.grayscale(img)
    g = ImageEnhance.Contrast(g).enhance(rng.uniform(0.75, 0.9))
    g = ImageEnhance.Brightness(g).enhance(rng.uniform(0.95, 1.04))
    angle = doc.rotate or rng.uniform(-1.4, 1.4)
    g = g.rotate(angle, resample=Image.BICUBIC, expand=abs(angle) > 45, fillcolor=245)
    if doc.blur:
        g = g.filter(ImageFilter.GaussianBlur(doc.blur))
    noise = Image.effect_noise(g.size, 18).point(lambda v: 128 + (v - 128) // 3)
    g = Image.blend(g, noise.convert("L"), 0.10)
    return g.convert("RGB")


def photoify(img: Image.Image, doc: Doc, rng: random.Random) -> Image.Image:
    w, h = img.size
    bg = Image.new("RGB", (int(w * 1.18), int(h * 1.12)), (rng.randint(90, 120), rng.randint(70, 90), rng.randint(50, 65)))
    tilt = [rng.uniform(-0.035, 0.035) * w for _ in range(4)]
    paper = img.transform((w, h), Image.QUAD, (tilt[0], tilt[1], tilt[2], h - tilt[3], w - tilt[1], h + tilt[0], w + tilt[3], -tilt[2]),
                          resample=Image.BICUBIC, fillcolor=(235, 232, 225))
    bg.paste(paper, (int(w * 0.09), int(h * 0.06)))
    shade = Image.linear_gradient("L").resize(bg.size).rotate(rng.choice([0, 90, 180, 270]))
    shade = shade.point(lambda v: 255 - v // 4)
    out = Image.composite(bg, Image.new("RGB", bg.size, (0, 0, 0)), shade)
    out = ImageEnhance.Color(out).enhance(0.85)
    if doc.blur:
        out = out.filter(ImageFilter.GaussianBlur(doc.blur))
    return out.filter(ImageFilter.GaussianBlur(0.6))


# ------------------------------------------------------------------ the 60 documents
HINDI = {
    "Neem Bath Soap 100g (4 pack)": "नीम साबुन 100 ग्राम", "Detergent Bar 250g": "कपड़े धोने का साबुन",
    "Dishwash Liquid 500ml": "बर्तन धोने का तरल", "Wheat Atta 10kg": "गेहूं का आटा 10 किलो", "Besan 1kg": "बेसन 1 किलो",
    "Sooji 500g": "सूजी 500 ग्राम", "Maida 1kg (branded)": "मैदा 1 किलो",
}


def plan(rng: random.Random) -> list[Doc]:
    docs = []
    start = date(2026, 10, 1)
    seq = {s.code: rng.randint(300, 900) for s in D.SUPPLIERS}

    def new(sup, **kw):
        n = len(docs) + 1
        seq[sup.code] = seq.get(sup.code, 140) + rng.randint(1, 9)
        prefix = {"V-1001": "KF/26-27/", "V-1002": "SGP-", "V-1003": "NHB/INV/", "V-1004": "DSM", "V-1005": "",
                  "V-1006": "DVPM/", "V-1007": "KCC-26-", "V-1008": "ISW/", "V-1009": "BTE/26/", "V-1010": "MFM-"}.get(sup.code, "SKE/")
        number = f"{prefix}{seq[sup.code]:04d}" if prefix else str(seq[sup.code])
        cat = D.CATALOGUE.get(sup.code, [("Plastic Crates 52L", "3923", 18, 315.0)])
        nlines = kw.pop("nlines", rng.randint(2, min(5, len(cat) + 1)))
        items = []
        for i in range(nlines):
            desc, hsn, rate, price = cat[i % len(cat)]
            q = rng.choice([6, 10, 12, 20, 24, 25, 40, 48, 50, 60, 100, 120]) if price < 500 else rng.choice([1, 2, 3, 4, 5, 8, 10])
            unit = round(price * rng.uniform(0.97, 1.03), 2)
            label = desc if i < len(cat) else desc + " (free sample)" if False else desc
            items.append((label, hsn, float(q), unit, rate, None))
        # merge duplicate descriptions (long invoices repeat the catalogue with batch numbers)
        items = [(d if j < len(cat) else f"{d} - batch {j // len(cat) + 1}", h, q, u, r, hi) for j, (d, h, q, u, r, hi) in enumerate(items)]
        day = start + timedelta(days=rng.randint(0, 60))
        doc = Doc(n, sup, number, day, items, **kw)
        if doc.hindi:
            doc.items = [(d, h, q, u, r, HINDI.get(d.split(" - batch")[0])) for d, h, q, u, r, _ in doc.items]
        docs.append(doc)
        return doc

    S = {s.code: s for s in D.SUPPLIERS}
    big = ["V-1001", "V-1003", "V-1006", "V-1007", "V-1009", "V-1004", "V-1002"]
    for i in range(22):                                   # clean PDFs from organised suppliers
        new(S[big[i % len(big)]], fmt="pdf", note="clean digital PDF")
    for i in range(12):                                   # everyday scans
        new(S[["V-1002", "V-1004", "V-1006", "V-1009", "V-1001", "V-1007"][i % 6]], fmt="scan", note="everyday scan")
    for code in ["V-1008", "V-1010", "V-1008", "V-1010"]:  # bilingual suppliers: Hindi lines, scanned
        new(S[code], fmt="scan", hindi=True, note="English + Hindi lines")
    for i in range(3):                                   # kachha bills: handwritten values
        d = new(S["V-1005"], fmt="photo" if i < 2 else "scan", nlines=3, note="handwritten kachha bill")
        d.route = "confirm"; d.issues.append("handwritten amounts")
    for code in ["V-1003", "V-1007", "V-1001"]:          # phone photos
        new(S[code], fmt="photo", note="phone photo")
    # ---- the traps
    d = new(S["V-1004"], fmt="pdf", printed_total_delta=90.0, note="supplier added wrong: total is ₹90 too high")
    d.route = "review"; d.issues.append("total doesn't match lines + tax")
    d = new(S["V-1006"], fmt="scan", printed_total_delta=-450.0, note="supplier added wrong: total is ₹450 short")
    d.route = "review"; d.issues.append("total doesn't match lines + tax")
    d = new(S["V-1009"], fmt="pdf", note="GSTIN printed with a typo")
    d.bad_gstin = d.supplier.gstin[:9] + ("8" if d.supplier.gstin[9] != "8" else "3") + d.supplier.gstin[10:]
    d.route = "review"; d.issues.append("GSTIN checksum fails")
    d = new(S["V-1003"], fmt="pdf", wrong_tax_type=True, note="inter-state sale billed with CGST + SGST")
    d.route = "review"; d.issues.append("wrong tax type for an inter-state sale")
    d = new(S["V-1002"], fmt="scan", handwritten_total=True, note="printed total struck out, corrected by hand")
    d.route = "confirm"; d.issues.append("handwritten correction")
    d = new(S["V-1006"], fmt="pdf", nlines=36, note="3-page invoice: lines continue over pages")
    d.issues.append("multi-page")
    d = new(S["V-1001"], fmt="scan", nlines=20, note="2-page scanned invoice")
    d.issues.append("multi-page")
    d = new(S["V-1009"], fmt="scan", blur=2.4, note="badly blurred scan")
    d.route = "review"; d.issues.append("blurry")
    d = new(S["V-1010"], fmt="photo", blur=1.8, hindi=True, note="dim, blurred phone photo")
    d.route = "review"; d.issues.append("blurry")
    d = new(S["V-1007"], fmt="scan", rotate=90.0, note="scanned sideways")
    d.issues.append("rotated")
    d = new(S["V-1001"], fmt="pdf", layout="modern", new_layout=True, note="supplier switched to a new invoice design")
    d.issues.append("new layout")
    d = new(S["V-1003"], fmt="pdf", doc_type="credit_note", note="a credit note, not an invoice")
    d.number = d.number.replace("INV", "CN"); d.route = "reject"; d.issues.append("not an invoice")
    d = new(S["V-1002"], fmt="scan", doc_type="delivery_challan", note="a delivery challan: no prices, not a bill")
    d.route = "reject"; d.issues.append("not an invoice")
    unknown = D.Supplier("V-????", "Sai Krupa Enterprises", "Nashik", "27", D.make_gstin("27", "BQXPS5512N"), "classic", 30)
    d = new(unknown, fmt="pdf", unknown_vendor=True, note="supplier not in the vendor master")
    d.items = [("Plastic Crates 52L", "3923", 20.0, 315.0, 18, None), ("Pallet Wrap Labour", "9985", 1.0, 1200.0, 18, None)]
    d.route = "review"; d.issues.append("unknown supplier")
    # duplicates: the same invoice arrives twice (a scan of a PDF already paid)
    for src_i in (2, 9):
        src = docs[src_i]
        d = Doc(len(docs) + 1, src.supplier, src.number, src.day, list(src.items), fmt="scan",
                note=f"duplicate of INV-{src.n:03d}: resent as a scan")
        d.route = "reject"; d.issues.append("duplicate")
        docs.append(d)
    assert len(docs) == 60, len(docs)
    return docs


def main():
    rng = random.Random(1308)
    docs = plan(rng)
    inv = OUT / "invoices"
    if inv.exists():
        shutil.rmtree(inv)
    inv.mkdir(parents=True)
    truth, meta = [], []
    for doc in docs:
        doc_id = f"INV-{doc.n:03d}"
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "x.pdf"
            overlays = draw_pdf(doc, pdf)
            if doc.fmt == "pdf":
                name = f"{doc_id}.pdf"
                shutil.copy(pdf, inv / name)
            else:
                pages = raster(pdf)
                r2 = random.Random(doc.n)
                for i, p in enumerate(pages):
                    apply_overlays(p, overlays, i, r2)
                if doc.fmt == "scan":
                    imgs = [scanify(p, doc, r2) for p in pages]
                    name = f"{doc_id}.pdf"
                    buf = io.BytesIO()
                    imgs[0].save(buf, "PDF", resolution=DPI, save_all=True, append_images=imgs[1:], quality=55)
                    (inv / name).write_bytes(buf.getvalue())
                else:
                    name = f"{doc_id}.jpg"
                    photoify(pages[0], doc, r2).save(inv / name, "JPEG", quality=62, optimize=True)
        t = truth_of(doc)
        truth.append({"id": doc_id, "file": name, **t})
        meta.append({"id": doc_id, "file": name, "format": {"pdf": "digital PDF", "scan": "scanned PDF", "photo": "phone photo"}[doc.fmt],
                     "supplier_code": doc.supplier.code, "pages": math.ceil(len(doc.items) / (10 if (doc.layout or doc.supplier.layout) == "kachha" else 14)),
                     "issues": doc.issues, "expected_route": doc.route, "note": doc.note,
                     "quality": round(1.0 - min(doc.blur / 3, 0.8) - (0.15 if doc.fmt == "photo" else 0.05 if doc.fmt == "scan" else 0), 2),
                     "handwriting": bool(doc.handwritten_total or (doc.layout or doc.supplier.layout) == "kachha"),
                     "hindi": doc.hindi})
    (OUT / "truth.jsonl").write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in truth), encoding="utf-8")
    (OUT / "meta.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in meta), encoding="utf-8")
    size = sum(p.stat().st_size for p in inv.iterdir()) / 1e6
    print(f"{len(docs)} documents, {size:.1f} MB in {inv}")


if __name__ == "__main__":
    main()
