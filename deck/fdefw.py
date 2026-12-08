"""Drawing framework for the FDE Projects decks (reportlab, A3 landscape). Self-contained: fonts, colours, helpers,
and the Deck class with the six-phase project tracker in the footer."""
from __future__ import annotations

import math

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

_D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", _D + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-B", _D + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Sans-I", "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Sans-BI", "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf"))
pdfmetrics.registerFont(TTFont("Mono", _D + "DejaVuSansMono.ttf"))
addMapping("Sans", 0, 0, "Sans"); addMapping("Sans", 1, 0, "Sans-B")
addMapping("Sans", 0, 1, "Sans-I"); addMapping("Sans", 1, 1, "Sans-BI")

NAVY = colors.HexColor("#0F2A47"); BLUE = colors.HexColor("#1F6FB2"); TEAL = colors.HexColor("#138A8A")
AMBER = colors.HexColor("#D98E04"); RED = colors.HexColor("#B83A3A"); GREEN = colors.HexColor("#2E8B57")
LIGHT = colors.HexColor("#EEF3F8"); GREY = colors.HexColor("#5A6672"); LINE = colors.HexColor("#C9D3DD")
PURPLE = colors.HexColor("#6A4C93"); INK = colors.HexColor("#1D2731"); ROSE = colors.HexColor("#C2185B")
SOFT = colors.HexColor("#FFF6E0"); LBLUE = colors.HexColor("#E6F0FA"); LGREEN = colors.HexColor("#E7F4EC")
LRED = colors.HexColor("#FBEAEA"); LGREY = colors.HexColor("#F0F2F4"); LPURP = colors.HexColor("#F0EBF7")
LTEAL = colors.HexColor("#E3F3F3")

PW, PH = landscape(A3)
MX = 56
CW = PW - 2 * MX
TOP = PH - 148
BOTTOM = 84

PHASES = [("Client call", NAVY), ("Design", BLUE), ("Build", TEAL), ("Real-world mess", RED), ("Scale it up", PURPLE),
          ("Prove & hand over", GREEN)]

KINDS = {"client": ("The client says", NAVY, colors.HexColor("#E8EDF3")),
         "fde": ("What the FDE does", TEAL, LTEAL),
         "why": ("Why it matters", GREEN, LGREEN),
         "watch": ("Watch out", RED, LRED),
         "simple": ("In simple words", AMBER, SOFT),
         "decision": ("Design decision", PURPLE, LPURP),
         "numbers": ("The numbers", BLUE, LBLUE),
         "code": ("Code", GREY, LGREY),
         "interview": ("Interview angle", ROSE, colors.HexColor("#FBE9F0"))}


def st(size=17, lead=None, font="Sans", color=INK, **kw):
    return ParagraphStyle("x%s%s%s" % (size, font, lead), fontName=font, fontSize=size, leading=lead or size * 1.38,
                          textColor=color, **kw)


BODY = st(17)


def para(c, text, x, ytop, w, style=BODY):
    p = Paragraph(text, style); _, h = p.wrap(w, 3000); p.drawOn(c, x, ytop - h); return h


def bullets(c, items, x, ytop, w, style=BODY, gap=8, color=BLUE, num=False):
    y = ytop
    for k, t in enumerate(items):
        s = ParagraphStyle("b", parent=style, leftIndent=style.fontSize * (1.9 if num else 1.4))
        p = Paragraph(t, s); _, h = p.wrap(w, 3000); p.drawOn(c, x, y - h)
        c.setFillColor(color)
        if num:
            c.setFont("Sans-B", style.fontSize); c.drawString(x, y - style.fontSize * 1.05, "%d." % (k + 1))
        else:
            c.circle(x + 5, y - style.fontSize * 0.68, style.fontSize * 0.2, fill=1, stroke=0)
        y -= h + gap
    return ytop - y


def note(c, kind, text, x, ytop, w, fs=15, title=None):
    t, col, fill = KINDS[kind]
    p = Paragraph(text, st(fs)); _, h = p.wrap(w - 36, 3000)
    H = h + 46
    c.setFillColor(fill); c.roundRect(x, ytop - H, w, H, 8, fill=1, stroke=0)
    c.setFillColor(col); c.roundRect(x, ytop - H, 5, H, 2, fill=1, stroke=0)
    c.setFont("Sans-B", 12.5); c.drawString(x + 18, ytop - 22, (title or t).upper())
    p.drawOn(c, x + 18, ytop - 32 - h)
    return H


def card(c, x, ytop, w, h, title, body, color=BLUE, fs=15, tfs=17, fill=LIGHT):
    c.setFillColor(fill); c.roundRect(x, ytop - h, w, h, 8, fill=1, stroke=0)
    c.setFillColor(color); c.roundRect(x, ytop - h, 6, h, 3, fill=1, stroke=0)
    hh = para(c, "<b>%s</b>" % title, x + 18, ytop - 14, w - 30, st(tfs, color=color, font="Sans-B"))
    para(c, body, x + 18, ytop - 22 - hh, w - 30, st(fs))


def tbl(c, rows, widths, x, ytop, fs=13.5, hc=NAVY, firstbold=True, head=True, colours=None):
    s = st(fs, lead=fs * 1.3); sb = st(fs, lead=fs * 1.3, font="Sans-B")
    sh = st(fs, lead=fs * 1.3, font="Sans-B", color=colors.white)
    data = []
    for r, row in enumerate(rows):
        data.append([Paragraph(str(v), sh if (head and r == 0) else (sb if firstbold and i == 0 else s))
                     for i, v in enumerate(row)])
    t = Table(data, colWidths=widths)
    cmd = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.6, LINE),
           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
    if head:
        cmd.append(("BACKGROUND", (0, 0), (-1, 0), hc))
    for r in range(1 if head else 0, len(rows)):
        if r % 2 == 0:
            cmd.append(("BACKGROUND", (0, r), (-1, r), LIGHT))
    for (r, col) in (colours or {}).items():
        cmd.append(("BACKGROUND", (0, r), (-1, r), col))
    t.setStyle(TableStyle(cmd))
    _, h = t.wrap(sum(widths), 3000); t.drawOn(c, x, ytop - h); return h


def pill(c, x, y, w, h, text, color, fs=15, tc=colors.white):
    c.setFillColor(color); c.roundRect(x, y, w, h, 8, fill=1, stroke=0)
    lines = text.split("\n"); c.setFillColor(tc); c.setFont("Sans-B", fs)
    yy = y + h / 2 + (len(lines) - 1) * fs * 0.6 - fs * 0.35
    for ln in lines:
        c.drawCentredString(x + w / 2, yy, ln); yy -= fs * 1.2


def arrowc(c, x1, y1, x2, y2, col=GREY, w=2):
    c.setStrokeColor(col); c.setLineWidth(w); c.line(x1, y1, x2, y2)
    a = math.atan2(y2 - y1, x2 - x1); L = 10
    p = c.beginPath(); p.moveTo(x2, y2)
    p.lineTo(x2 - L * math.cos(a - 0.4), y2 - L * math.sin(a - 0.4))
    p.lineTo(x2 - L * math.cos(a + 0.4), y2 - L * math.sin(a + 0.4)); p.close()
    c.setFillColor(col); c.drawPath(p, fill=1, stroke=0)


def codebox(c, text, x, ytop, w, fs=12.5, title=None, fill=colors.HexColor("#F4F6F8")):
    lines = text.strip("\n").split("\n")
    lh = fs * 1.42
    H = len(lines) * lh + 22 + (22 if title else 0)
    c.setFillColor(fill); c.roundRect(x, ytop - H, w, H, 8, fill=1, stroke=0)
    c.setStrokeColor(LINE); c.setLineWidth(0.8); c.roundRect(x, ytop - H, w, H, 8, fill=0, stroke=1)
    y = ytop - 18
    if title:
        c.setFillColor(GREY); c.setFont("Sans-B", 12); c.drawString(x + 14, y - 2, title.upper()); y -= 22
    c.setFont("Mono", fs)
    for ln in lines:
        c.setFillColor(colors.HexColor("#6A7A8A") if ln.lstrip().startswith(("#", "--")) else INK)
        c.drawString(x + 14, y - fs * 0.4, ln); y -= lh
    return H


def big_number(c, x, ytop, w, value, label, col=NAVY, fs=44):
    c.setFillColor(LIGHT); c.roundRect(x, ytop - 112, w, 112, 10, fill=1, stroke=0)
    c.setFillColor(col); c.setFont("Sans-B", fs); c.drawCentredString(x + w / 2, ytop - 58, value)
    para(c, label, x + 12, ytop - 72, w - 24, st(13.5, color=GREY, alignment=1))
    return 112


def image(c, pil, x, ytop, w=None, h=None, border=True):
    """Draw a PIL image with its top-left at (x, ytop), fitted to w and/or h. Returns (w, h) drawn."""
    iw, ih = pil.size
    if w and h:
        s = min(w / iw, h / ih)
    elif w:
        s = w / iw
    else:
        s = h / ih
    dw, dh = iw * s, ih * s
    c.drawImage(ImageReader(pil), x, ytop - dh, dw, dh)
    if border:
        c.setStrokeColor(LINE); c.setLineWidth(1); c.rect(x, ytop - dh, dw, dh, fill=0, stroke=1)
    return dw, dh


def hbars(c, x, ytop, w, rows, maxv=None, col=BLUE, fs=14, bh=26, gap=12, fmt="{:g}", labw=230):
    """Horizontal bars: rows = [(label, value, colour or None)]."""
    maxv = maxv or max(v for _, v, _ in rows) or 1
    y = ytop
    for row in rows:
        lab, v, cl = row[:3]
        txt = row[3] if len(row) > 3 else fmt.format(v)
        c.setFillColor(INK); c.setFont("Sans", fs); c.drawString(x, y - bh / 2 - fs * 0.35, lab)
        bw = (w - labw - 90) * v / maxv
        c.setFillColor(LIGHT); c.roundRect(x + labw, y - bh, w - labw - 90, bh, 5, fill=1, stroke=0)
        c.setFillColor(cl or col); c.roundRect(x + labw, y - bh, max(bw, 2), bh, 5, fill=1, stroke=0)
        c.setFillColor(INK); c.setFont("Sans-B", fs); c.drawString(x + labw + max(bw, 2) + 8, y - bh / 2 - fs * 0.35,
                                                                  txt)
        y -= bh + gap
    return ytop - y


def flow(c, x, y, w, h, steps, gap=34, fs=15):
    """A row of boxes joined by arrows: steps = [(text, colour)]."""
    n = len(steps); bw = (w - (n - 1) * gap) / n
    for i, (t, col) in enumerate(steps):
        bx = x + i * (bw + gap)
        pill(c, bx, y, bw, h, t, col, fs)
        if i < n - 1:
            arrowc(c, bx + bw + 4, y + h / 2, bx + bw + gap - 4, y + h / 2, GREY, 2.2)
    return bw


class Deck:
    def __init__(self, fn, title, subject, header, edition):
        self.c = canvas.Canvas(fn, pagesize=(PW, PH))
        self.c.setTitle(title); self.c.setAuthor("AI Builder Labs"); self.c.setSubject(subject)
        self.header = header; self.edition = edition; self.n = 0; self.sec = None

    def new(self, title, phase, sub=None):
        """phase: 1-6 (index into PHASES)."""
        c = self.c
        if self.n:
            c.showPage()
        self.n += 1
        name, acc = PHASES[phase - 1]
        c.setFillColor(colors.white); c.rect(0, 0, PW, PH, fill=1, stroke=0)
        c.setFillColor(NAVY); c.rect(0, PH - 34, PW, 34, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Sans-B", 12); c.drawString(MX, PH - 22, self.header)
        c.setFont("Sans", 12); c.drawRightString(PW - MX, PH - 22, ("PART %d · %s" % (phase, name)).upper())
        c.setFillColor(acc); c.rect(MX, PH - 62, 46, 5, fill=1, stroke=0)
        c.setFillColor(NAVY); c.setFont("Sans-B", 32); c.drawString(MX, PH - 100, title)
        if sub:
            c.setFillColor(GREY); c.setFont("Sans", 16); c.drawString(MX, PH - 126, sub)
        key = "s%d" % self.n; c.bookmarkPage(key)
        if name != self.sec:
            c.bookmarkPage("phase%d" % phase); c.addOutlineEntry("Part %d · %s" % (phase, name), "phase%d" % phase, 0)
            self.sec = name
        c.addOutlineEntry(title, key, level=1)
        c.setStrokeColor(LINE); c.setLineWidth(0.8); c.line(MX, 66, PW - MX, 66)
        pw = (CW - 230 - (len(PHASES) - 1) * 6) / len(PHASES)
        for i, (s, col) in enumerate(PHASES):
            x = MX + i * (pw + 6); on = phase == i + 1
            c.setFillColor(col if on else LIGHT); c.roundRect(x, 30, pw, 24, 5, fill=1, stroke=0)
            c.setFillColor(colors.white if on else GREY); c.setFont("Sans-B" if on else "Sans", 10.5)
            c.drawCentredString(x + pw / 2, 38.5, "%d %s" % (i + 1, s))
            c.linkAbsolute("", "phase%d" % (i + 1), Rect=(x, 30, x + pw, 54), thickness=0)
        c.setFillColor(GREY); c.setFont("Sans", 11)
        c.drawRightString(PW - MX, 38, "Slide %d" % self.n); c.drawRightString(PW - MX - 70, 38, self.edition)
        return c

    def save(self):
        self.c.showPage(); self.c.save()
