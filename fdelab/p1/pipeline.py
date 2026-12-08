"""The whole pipeline for one document: extract -> check -> score -> route. And for the whole inbox.

Routes:
  auto     straight into the ERP, no person (the goal for most invoices)
  confirm  one click: a person sees the image with the doubtful fields highlighted, and approves or fixes them
  review   a person checks the whole invoice (a check failed, or the page is too poor to trust)
  reject   not for payment: a duplicate, a credit note, a delivery challan
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import checks as C
from . import extract as X
from . import ingest

AUTO_AT = 0.90       # score needed to skip people entirely
CONFIRM_AT = 0.60    # below this, a full review
COMPARE = ["document_type", "supplier_gstin", "invoice_number", "invoice_date", "subtotal", "cgst", "sgst", "igst", "total"]


@dataclass
class Record:
    doc_id: str
    extraction: X.Extraction
    checks: list
    score: float
    route: str
    reasons: list = field(default_factory=list)
    second: X.Extraction | None = None

    @property
    def cost_usd(self) -> float:
        return self.extraction.cost_usd + (self.second.cost_usd if self.second else 0.0)


def disagreements(a: dict, b: dict) -> list[str]:
    """Header fields two independent readings disagree on: a cheap, label-free sign of a misread."""
    out = []
    for f in COMPARE:
        x, y = a.get(f), b.get(f)
        if isinstance(x, float) and isinstance(y, float):
            if abs(x - y) > 0.5:
                out.append(f)
        elif x != y:
            out.append(f)
    if len(a.get("line_items") or []) != len(b.get("line_items") or []):
        out.append("line_items")
    return out


def score(data: dict | None, checks: list, sharp: float, disagree: list | None = None, fmt: str = "",
          pages: int = 1) -> tuple[float, list[str]]:
    """Confidence from evidence the pipeline really has at run time: checks, the model's own 'unreadable' list,
    the image quality, the file type and page count, and (optionally) a second reading. No answer key is used."""
    if data is None:
        return 0.0, ["no valid answer from the model"]
    s, why = 1.0, []
    for c in C.failed(checks):
        if c.severity == "block":
            s = min(s, 0.45)
            why.append(f"failed: {c.name}")
        elif c.severity == "warn":
            s -= 0.10
            why.append(f"warning: {c.name}")
    unread = data.get("unreadable") or []
    if unread:
        s -= min(0.12 * len(unread), 0.4)
        why.append("model marked unreadable: " + ", ".join(unread))
    hand = data.get("handwritten") or []
    if hand:
        s -= min(0.06 * len(hand), 0.3)
        why.append("handwritten: " + ", ".join(hand))
    if fmt == "phone photo":
        s -= 0.06
        why.append("phone photo")
    elif fmt == "scanned PDF":
        s -= 0.02
    pages = pages or 1
    if pages > 1:
        s -= 0.03 * (pages - 1)
        why.append(f"{pages} pages")
    if sharp < 0.6:
        s -= (0.6 - sharp) * 0.8
        why.append(f"poor image quality ({sharp:.2f})")
    if disagree:
        s -= min(0.15 * len(disagree), 0.5)
        why.append("two readings disagree on: " + ", ".join(disagree))
    return round(max(s, 0.0), 3), why


def route_of(sc: float, checks: list, auto_at: float = AUTO_AT, confirm_at: float = CONFIRM_AT) -> str:
    if any(not c.ok and c.severity == "reject" for c in checks):
        return "reject"
    if any(not c.ok and c.severity == "block" for c in checks):
        return "review"
    if sc >= auto_at:
        return "auto"
    if sc >= confirm_at:
        return "confirm"
    return "review"


STRATEGIES = {
    "one reading": "the model reads each invoice once",
    "two readings": "the model reads twice; any disagreement lowers confidence (double the cost)",
    "cascade": "the cheap model reads twice; only doubtful invoices are read again by a stronger model",
}


def _evaluate(x, second, doc_id, seen):
    data = x.data or {}
    cs = C.run_all(data, seen) if x.data else [C.Check("Model returned valid JSON", False, "block", "no answer")]
    dis = disagreements(data, second.data or {}) if second and second.data and x.data else None
    m = ingest.meta()[doc_id]          # format and page count: known on arrival, before anyone reads the invoice
    sc, why = score(x.data, cs, ingest.sharpness(doc_id), dis, m["format"], len(ingest.pages(doc_id)))
    return cs, sc, why


def process(doc_id: str, model: str = "haiku", seen: dict | None = None, strategy: str = "one reading",
            auto_at: float = AUTO_AT, confirm_at: float = CONFIRM_AT, session=None, real=None,
            stronger: str = "sonnet") -> Record:
    """One document through the pipeline. `seen` remembers (GSTIN, invoice number) across the inbox."""
    if strategy not in STRATEGIES:
        raise ValueError(f"strategy must be one of {list(STRATEGIES)}")
    x = X.extract(doc_id, model, session=session, real=real)
    second = None
    if strategy in ("two readings", "cascade"):
        second = X.extract(doc_id, model, session=session, real=real, salt="second-reading")
    probe = dict(seen) if seen is not None else None        # don't mark it seen until the final reading
    cs, sc, why = _evaluate(x, second, doc_id, probe)
    extra_cost = 0.0
    if strategy == "cascade" and route_of(sc, cs, auto_at, confirm_at) in ("confirm", "review"):
        strong = X.extract(doc_id, stronger, session=session, real=real)
        extra_cost = x.cost_usd + (second.cost_usd if second else 0.0)
        cs2, sc2, why2 = _evaluate(strong, None, doc_id, dict(seen) if seen is not None else None)
        why = [f"escalated to {stronger}: " + "; ".join(why)] + why2
        strong.cost_usd += extra_cost
        strong.latency_s += x.latency_s
        x, second, cs, sc = strong, None, cs2, sc2
    r = route_of(sc, cs, auto_at, confirm_at)
    data = x.data or {}
    if seen is not None and x.data and r != "reject":
        seen.setdefault((data.get("supplier_gstin"), (data.get("invoice_number") or "").upper()), doc_id)
    if seen is not None:                                     # re-run the duplicate check against the real history
        cs = C.run_all(data, {k: v for k, v in seen.items() if v != doc_id}) if x.data else cs
        r = route_of(sc, cs, auto_at, confirm_at)
    return Record(doc_id, x, cs, sc, r, why, second)


def run_inbox(model: str = "haiku", strategy: str = "one reading", auto_at: float = AUTO_AT,
              confirm_at: float = CONFIRM_AT, ids: list | None = None, session=None, real=None) -> list[Record]:
    """Every document, in the order it arrived (so a duplicate is caught against the first copy)."""
    seen: dict = {}
    return [process(i, model, seen, strategy, auto_at, confirm_at, session, real) for i in (ids or ingest.ids())]


def rerouted(records: list[Record], auto_at: float, confirm_at: float = CONFIRM_AT) -> list[str]:
    """Routes for new thresholds without calling the model again (the scores don't change)."""
    return [route_of(r.score, r.checks, auto_at, confirm_at) for r in records]
