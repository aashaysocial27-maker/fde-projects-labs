"""The checks: the client's own rules, written as code, run on every extraction.

A model can misread. The checks don't trust it: they recompute what the invoice must satisfy (lines add up, tax
matches the rate and the state rule, the GSTIN's checksum, a sane date, a known supplier, not paid before) and
say exactly which field looks wrong. A failed BLOCK check stops auto-approval; a WARN lowers confidence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date

from . import domain as D

TOL = 1.0          # rupees: round-off on Indian invoices is up to ₹0.50 each way, plus line rounding


@dataclass
class Check:
    name: str
    ok: bool
    severity: str        # block | warn | reject
    detail: str
    fields: tuple = ()

    def as_dict(self):
        return asdict(self)


def _num(x):
    return x if isinstance(x, (int, float)) else None


def _parse_date(s):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def line_math(inv: dict) -> Check:
    bad = []
    for i, it in enumerate(inv.get("line_items") or [], 1):
        q, u, a = _num(it.get("quantity")), _num(it.get("unit_price")), _num(it.get("amount"))
        if None in (q, u, a):
            continue
        if abs(q * u - a) > max(TOL, 0.005 * a):
            bad.append(f"line {i}: {q:g} x {u:,.2f} = {q * u:,.2f}, printed {a:,.2f}")
    return Check("Each line: qty x rate = amount", not bad, "block", "; ".join(bad) or "all lines add up",
                 tuple(f"line_items[{b.split(':')[0][5:]}]" for b in bad))


def subtotal_matches(inv: dict) -> Check:
    amounts = [_num(it.get("amount")) for it in inv.get("line_items") or []]
    sub = _num(inv.get("subtotal"))
    if sub is None or not amounts or None in amounts:
        return Check("Lines add up to the sub-total", False, "block", "sub-total or a line amount is missing",
                     ("subtotal",))
    s = round(sum(amounts), 2)
    ok = abs(s - sub) <= TOL
    return Check("Lines add up to the sub-total", ok, "block",
                 f"lines sum to {s:,.2f}, sub-total says {sub:,.2f}" + ("" if ok else " (a line is missing or misread?)"),
                 () if ok else ("subtotal", "line_items"))


def tax_matches(inv: dict) -> Check:
    items = inv.get("line_items") or []
    if not items or any(_num(it.get("amount")) is None or _num(it.get("gst_rate")) is None for it in items):
        return Check("Tax = sum of line amount x GST rate", False, "warn", "a line has no amount or rate", ())
    expected = round(sum(it["amount"] * it["gst_rate"] / 100 for it in items), 2)
    charged = sum(_num(inv.get(k)) or 0 for k in ("cgst", "sgst", "igst"))
    ok = abs(expected - charged) <= TOL + 0.002 * expected
    return Check("Tax = sum of line amount x GST rate", ok, "block",
                 f"rates give {expected:,.2f}, invoice charges {charged:,.2f}", () if ok else ("cgst", "sgst", "igst"))


def tax_type(inv: dict) -> Check:
    g = inv.get("supplier_gstin") or ""
    inter = D.inter_state(g)
    has_igst = bool(_num(inv.get("igst")))
    has_split = bool(_num(inv.get("cgst")) or _num(inv.get("sgst")))
    if not g:
        return Check("Right tax type for the supplier's state", False, "warn", "no supplier GSTIN to tell", ())
    if inter and has_split:
        return Check("Right tax type for the supplier's state", False, "block",
                     f"supplier is in {D.STATES.get(g[:2], g[:2])}, outside Maharashtra: IGST is due, not CGST + SGST. "
                     "The input tax credit would be refused.", ("cgst", "sgst", "igst"))
    if not inter and has_igst:
        return Check("Right tax type for the supplier's state", False, "block",
                     "supplier is in Maharashtra: CGST + SGST are due, not IGST", ("igst",))
    if has_split and abs((_num(inv.get("cgst")) or 0) - (_num(inv.get("sgst")) or 0)) > TOL:
        return Check("Right tax type for the supplier's state", False, "block", "CGST and SGST must be equal",
                     ("cgst", "sgst"))
    return Check("Right tax type for the supplier's state", True, "block",
                 "IGST for an inter-state sale" if inter else "CGST + SGST inside Maharashtra", ())


def total_matches(inv: dict) -> Check:
    sub, total = _num(inv.get("subtotal")), _num(inv.get("total"))
    if sub is None or total is None:
        return Check("Sub-total + tax = grand total", False, "block", "sub-total or total missing", ("total",))
    expected = sub + sum(_num(inv.get(k)) or 0 for k in ("cgst", "sgst", "igst"))
    ok = abs(expected - total) <= TOL
    return Check("Sub-total + tax = grand total", ok, "block",
                 f"{expected:,.2f} expected, {total:,.2f} on the invoice" + ("" if ok else f" (off by {total - expected:+,.2f})"),
                 () if ok else ("total",))


def gstin_ok(inv: dict) -> Check:
    g = inv.get("supplier_gstin")
    ok = D.gstin_valid(g)
    return Check("Supplier GSTIN is valid (checksum)", ok, "block",
                 f"{g} passes the checksum" if ok else f"{g!r} fails: misread, or printed wrong", () if ok else ("supplier_gstin",))


def buyer_ok(inv: dict) -> Check:
    ok = inv.get("buyer_gstin") == D.BUYER_GSTIN
    return Check("Billed to us (our GSTIN)", ok, "block",
                 "billed to Saraswati" if ok else f"buyer GSTIN {inv.get('buyer_gstin')!r} is not ours", () if ok else ("buyer_gstin",))


def vendor_known(inv: dict) -> Check:
    v = D.VENDORS.get(inv.get("supplier_gstin") or "")
    if v:
        return Check("Supplier is in the vendor master", True, "block", f"{v.code} {v.name}", ())
    return Check("Supplier is in the vendor master", False, "block",
                 "not in the vendor master: new supplier, or a misread GSTIN. Purchase team must onboard it first.",
                 ("supplier_gstin",))


def date_ok(inv: dict, today: date = date(2026, 12, 8)) -> Check:
    d = _parse_date(inv.get("invoice_date"))
    if d is None:
        return Check("Invoice date is sensible", False, "block", "no readable date", ("invoice_date",))
    age = (today - d).days
    if age < 0:
        return Check("Invoice date is sensible", False, "block", f"{d} is in the future (day and month swapped?)", ("invoice_date",))
    if age > 180:
        return Check("Invoice date is sensible", False, "block", f"{d} is {age} days old: GST credit may have lapsed", ("invoice_date",))
    due = _parse_date(inv.get("due_date"))
    if due and due < d:
        return Check("Invoice date is sensible", False, "warn", "due date before invoice date", ("due_date",))
    return Check("Invoice date is sensible", True, "block", f"{d}, {age} days ago", ())


def is_invoice(inv: dict) -> Check:
    t = inv.get("document_type")
    ok = t == "tax_invoice"
    return Check("It is a tax invoice", ok, "reject",
                 "tax invoice" if ok else f"a {str(t).replace('_', ' ')}: goes to its own process, not to payment", ())


def not_duplicate(inv: dict, seen: dict) -> Check:
    key = (inv.get("supplier_gstin"), (inv.get("invoice_number") or "").upper())
    first = seen.get(key)
    if first:
        return Check("Not already received", False, "reject", f"same supplier and number as {first}: paying twice?", ("invoice_number",))
    return Check("Not already received", True, "reject", "new", ())


def run_all(inv: dict, seen: dict | None = None) -> list[Check]:
    """Every check on one extracted invoice. `seen` maps (GSTIN, number) to the document that came first."""
    seen = seen if seen is not None else {}
    out = [is_invoice(inv), not_duplicate(inv, seen)]
    if inv.get("document_type") == "delivery_challan":
        return out
    return out + [gstin_ok(inv), buyer_ok(inv), vendor_known(inv), date_ok(inv), line_math(inv),
                  subtotal_matches(inv), tax_matches(inv), tax_type(inv), total_matches(inv)]


def failed(checks: list[Check]) -> list[Check]:
    return [c for c in checks if not c.ok]


def table(checks: list[Check]) -> list[dict]:
    return [{"check": c.name, "result": "✅" if c.ok else ("⛔" if c.severity in ("block", "reject") else "⚠️"),
             "severity": c.severity, "detail": c.detail} for c in checks]
