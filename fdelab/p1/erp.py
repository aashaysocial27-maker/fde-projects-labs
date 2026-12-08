"""Handover to the ERP: one posting row per approved invoice, safe to send twice.

The idempotency key (supplier GSTIN + invoice number) means a retry, a re-run or a duplicate upload can never
create a second payable. The ERP rejects a key it has already seen.
"""
from __future__ import annotations

import csv
import hashlib
import io

from . import domain as D

COLUMNS = ["idempotency_key", "vendor_code", "supplier_gstin", "invoice_number", "invoice_date", "due_date",
           "taxable_value", "cgst", "sgst", "igst", "total", "source_document", "approved_by"]


def key(inv: dict) -> str:
    raw = f"{inv.get('supplier_gstin')}|{(inv.get('invoice_number') or '').upper()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def row(doc_id: str, inv: dict, approved_by: str) -> dict:
    v = D.VENDORS.get(inv.get("supplier_gstin") or "")
    return {"idempotency_key": key(inv), "vendor_code": v.code if v else "", "supplier_gstin": inv.get("supplier_gstin"),
            "invoice_number": inv.get("invoice_number"), "invoice_date": inv.get("invoice_date"),
            "due_date": inv.get("due_date") or "", "taxable_value": inv.get("subtotal"), "cgst": inv.get("cgst") or 0,
            "sgst": inv.get("sgst") or 0, "igst": inv.get("igst") or 0, "total": inv.get("total"),
            "source_document": doc_id, "approved_by": approved_by}


def export(records, approved: dict | None = None) -> str:
    """CSV for the ERP's import: auto-approved invoices, plus any a person approved (`approved`: id -> fixed data)."""
    approved = approved or {}
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS)
    w.writeheader()
    posted = set()
    for r in records:
        if r.route == "auto":
            data, who = r.extraction.data, "pipeline"
        elif r.doc_id in approved:
            data, who = approved[r.doc_id], "ops team"
        else:
            continue
        k = key(data)
        if k in posted:
            continue
        posted.add(k)
        w.writerow(row(r.doc_id, data, who))
    return buf.getvalue()
