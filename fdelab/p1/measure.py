"""Measure against the answer key: is each field right, where did each invoice go, and what got through wrong.

The number the client cares about most is not accuracy. It is ESCAPED ERRORS: invoices that went straight into
the ERP with a wrong field. Everything a person touched was caught; anything auto-approved was not.
"""
from __future__ import annotations

from collections import Counter

import pandas as pd

from . import ingest
from .pipeline import Record, rerouted

FIELDS = ["document_type", "supplier_gstin", "buyer_gstin", "invoice_number", "invoice_date", "subtotal", "cgst",
          "sgst", "igst", "total"]
MINUTES = {"auto": 0.0, "confirm": 0.5, "review": 3.0, "reject": 1.0}    # a person's time per invoice
MANUAL_MINUTES = 4.0                                                     # typing one invoice by hand today


def same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 0.5
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().upper() == b.strip().upper()
    return a == b


def wrong_fields(data: dict | None, truth: dict) -> list[str]:
    if not data:
        return ["(no answer)"]
    out = [f for f in FIELDS if not same(data.get(f), truth.get(f))]
    li, lt = data.get("line_items") or [], truth.get("line_items") or []
    if len(li) != len(lt) or any(any(not same(a.get(k), b.get(k)) for k in ("amount", "quantity", "unit_price"))
                                 for a, b in zip(li, lt)):
        out.append("line_items")
    return out


def table(records: list[Record], routes: list[str] | None = None) -> pd.DataFrame:
    T, M = ingest.truth(), ingest.meta()
    rows = []
    for k, r in enumerate(records):
        wrong = wrong_fields(r.extraction.data, T[r.doc_id])
        route = routes[k] if routes else r.route
        rows.append({"id": r.doc_id, "format": M[r.doc_id]["format"], "case": M[r.doc_id]["note"],
                     "route": route, "expected": M[r.doc_id]["expected_route"], "score": r.score,
                     "fields wrong": ", ".join(wrong), "escaped": route == "auto" and bool(wrong),
                     "cost $": round(r.cost_usd, 5), "seconds": r.extraction.latency_s,
                     "why": "; ".join(r.reasons)})
    return pd.DataFrame(rows)


def field_accuracy(records: list[Record]) -> pd.DataFrame:
    T = ingest.truth()
    c = Counter()
    for r in records:
        wrong = set(wrong_fields(r.extraction.data, T[r.doc_id]))
        for f in FIELDS + ["line_items"]:
            c[f] += f not in wrong
    n = len(records)
    return pd.DataFrame([{"field": f, "correct": c[f], "accuracy %": round(100 * c[f] / n, 1)} for f in FIELDS + ["line_items"]])


def summary(records: list[Record], routes: list[str] | None = None) -> dict:
    df = table(records, routes)
    n = len(df)
    counts = df["route"].value_counts().to_dict()
    minutes = sum(MINUTES[r] for r in df["route"])
    fully_right = (df["fields wrong"] == "").sum()
    return {
        "invoices": n,
        "fully correct readings %": round(100 * fully_right / n, 1),
        "auto (no person) %": round(100 * counts.get("auto", 0) / n, 1),
        "confirm %": round(100 * counts.get("confirm", 0) / n, 1),
        "review %": round(100 * counts.get("review", 0) / n, 1),
        "reject %": round(100 * counts.get("reject", 0) / n, 1),
        "escaped errors": int(df["escaped"].sum()),
        "escaped per 1,000 invoices": round(1000 * df["escaped"].sum() / n, 1),
        "routed as expected %": round(100 * (df["route"] == df["expected"]).mean(), 1),
        "person-minutes per invoice": round(minutes / n, 2),
        "model cost per invoice $": round(df["cost $"].mean(), 5),
        "avg seconds per invoice": round(df["seconds"].mean(), 1),
    }


def sweep(records: list[Record], points=(0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.99)) -> pd.DataFrame:
    """Move the auto-approve threshold: more automation, or fewer escaped errors. Pick with the client."""
    rows = []
    for t in points:
        s = summary(records, rerouted(records, t, min(t, 0.6)))
        rows.append({"auto-approve at": t, "auto %": s["auto (no person) %"], "escaped errors": s["escaped errors"],
                     "person-minutes / invoice": s["person-minutes per invoice"]})
    return pd.DataFrame(rows)
