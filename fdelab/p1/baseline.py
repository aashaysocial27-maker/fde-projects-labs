"""The baseline every client already has in mind: 'can't we just use templates / regex / OCR?'

This reads the PDF's text layer with regular expressions. It works on clean digital PDFs it was written for,
and gets nothing from a scan or a photo (no text layer), nor from a supplier who changes their design.
"""
from __future__ import annotations

import re
from datetime import datetime

from . import ingest

GSTIN = re.compile(r"\b(\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]Z[0-9A-Z])\b")
NUMBER = re.compile(r"(?:Invoice No|Invoice #|INVOICE #)[:\s]*([A-Z0-9/\-]+)", re.I)
DATE = re.compile(r"Date[:\s]*(\d{2}/\d{2}/\d{4})")
TOTAL = re.compile(r"GRAND TOTAL\s*([\d,]+\.\d{2})")


def read(doc_id: str) -> dict:
    """What a regex template gets out of the text layer (None where it finds nothing)."""
    text = ingest.text_layer(doc_id)
    out = {"supplier_gstin": None, "invoice_number": None, "invoice_date": None, "total": None}
    if not text:
        return out
    gs = [g for g in GSTIN.findall(text) if not g.startswith("27AAKCS")]       # skip our own GSTIN
    out["supplier_gstin"] = gs[0] if gs else None
    if m := NUMBER.search(text):
        out["invoice_number"] = m.group(1)
    if m := DATE.search(text):
        out["invoice_date"] = datetime.strptime(m.group(1), "%d/%m/%Y").date().isoformat()
    if m := TOTAL.search(text):
        out["total"] = float(m.group(1).replace(",", ""))
    return out


def score_all() -> list[dict]:
    """For each document: how many of the 4 header fields the regex got right."""
    T, M = ingest.truth(), ingest.meta()
    rows = []
    for doc_id in ingest.ids():
        got = read(doc_id)
        right = sum(1 for k, v in got.items() if v is not None and (abs(v - T[doc_id][k]) < 0.5 if isinstance(v, float)
                                                                     else v == T[doc_id][k]))
        rows.append({"id": doc_id, "format": M[doc_id]["format"], "fields right (of 4)": right,
                     "usable": right == 4})
    return rows
