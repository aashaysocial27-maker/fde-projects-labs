"""Extraction: a vision model reads the page images and fills the fixed schema.

Two ways to run it:
  real       with a Claude key: the pages go to Claude as images, the answer is forced into the JSON schema
             (structured outputs), and the cost and time are measured.
  simulated  with no key (the default in Colab and CI): a stand-in that behaves like each model does on these
             documents. It reads the answer key and then makes the kinds of mistakes vision models make on the
             same inputs: digits misread on blur and handwriting, a GSTIN's 0 read as O, day and month swapped, the
             last page missed, a struck-out total read instead of the correction, and, for the cheapest model, a
             confident guess where the honest answer is "unreadable". Its rates are set per model and per input
             difficulty, so the lessons (which model, which threshold, what to check) hold. It is labelled
             "simulated" everywhere it appears. Run with a key to see the real behaviour on the same files.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import random
import time
from dataclasses import asdict, dataclass, field

from llmlab import keys, models, providers

from . import ingest, schema

MODELS = ["haiku", "sonnet", "opus"]

SYSTEM = """You read supplier invoices for Saraswati Distributors Pvt Ltd (Pune, GSTIN 27AAKCS4821M1ZW) and copy \
what is printed into the JSON schema. Rules:
1. Copy, never compute. If the printed total is wrong, copy the wrong total: the checks after you catch it.
2. If a value is unreadable, blurred, cut off or missing, use null and add the field name to "unreadable". \
A null goes to a person; a guess goes into the accounts.
3. Dates are written day first in India (03/04/2026 is 3 April 2026). Output YYYY-MM-DD.
4. Copy GSTINs and invoice numbers character by character. Do not "correct" them.
5. If a printed amount is struck out and rewritten by hand, use the handwritten amount and add that field to \
"unreadable" so a person confirms it.
6. document_type: a credit note or a delivery challan is not a tax_invoice.
7. List in "handwritten" every field whose value is written by hand rather than printed.
8. Read every page. Line items may continue over several pages; the totals are on the last page."""

USER = "Read this document and fill the schema. It has {n} page(s)."


@dataclass
class Extraction:
    doc_id: str
    model: str
    mode: str                     # real | simulated
    data: dict | None             # the schema, filled (None if the call failed)
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_s: float
    notes: list = field(default_factory=list)

    def as_dict(self):
        return asdict(self)


def image_tokens(width: int, height: int) -> int:
    """Claude's image token estimate: about (width x height) / 750, after resizing to at most ~1.15 megapixels."""
    scale = min(1.0, (1_150_000 / (width * height)) ** 0.5)
    return int(width * scale * height * scale / 750)


def estimate_tokens(doc_id: str) -> tuple[int, int]:
    """Input and output tokens for one document: page images + instructions + schema in, the JSON out."""
    imgs = ingest.pages(doc_id)
    tin = sum(image_tokens(*im.size) for im in imgs) + 1150     # ~1,150 for the rules and the schema
    lines = len(ingest.truth()[doc_id]["line_items"])
    tout = 260 + 62 * lines
    return tin, tout


def price(model: str, tin: int, tout: int, batch: bool = False) -> float:
    card = models.get(model)
    usd = card.price(tin, tout)
    return usd * (0.5 if batch else 1.0)


# ------------------------------------------------------------------ real calls
def _real(doc_id: str, model: str, session: dict | None) -> Extraction:
    import anthropic
    card = models.get(model)
    api_key = keys.get("claude", session)
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                            "data": base64.standard_b64encode(b).decode()}}
               for b in ingest.page_bytes(doc_id)]
    content.append({"type": "text", "text": USER.format(n=len(content))})
    kw = {"model": providers.model_id_for(card, session), "max_tokens": 8000, "system": SYSTEM,
          "messages": [{"role": "user", "content": content}],
          "output_config": {"format": {"type": "json_schema", "schema": schema.json_schema()}, "effort": "low"}}
    t0 = time.time()
    r = anthropic.Anthropic(api_key=api_key).messages.create(**kw)
    latency = time.time() - t0
    text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
    notes = []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data, notes = None, ["the answer was not valid JSON"]
    if r.stop_reason == "max_tokens":
        notes.append("stopped at max tokens: the answer is cut off")
    cost = card.price(r.usage.input_tokens, r.usage.output_tokens)
    providers.SPEND["usd"] += cost
    providers.SPEND["calls"] += 1
    return Extraction(doc_id, model, "real", data, r.usage.input_tokens, r.usage.output_tokens, cost, latency, notes)


# ------------------------------------------------------------------ the simulated model
# Per-field chance of a misread on an easy page, and how each model behaves on the hard cases.
PROFILE = {
    "haiku":  {"base": 0.010, "date_swap": 0.10, "miss_page": 0.45, "struck": 0.55, "guess_blur": 0.70,
               "doc_type": 0.35, "recompute": 0.25, "flag_hand": 0.5, "latency": 2.6},
    "sonnet": {"base": 0.004, "date_swap": 0.03, "miss_page": 0.08, "struck": 0.15, "guess_blur": 0.15,
               "doc_type": 0.05, "recompute": 0.03, "flag_hand": 0.9, "latency": 6.5},
    "opus":   {"base": 0.002, "date_swap": 0.01, "miss_page": 0.02, "struck": 0.05, "guess_blur": 0.05,
               "doc_type": 0.0, "recompute": 0.0, "flag_hand": 0.97, "latency": 11.0},
}
CONFUSE = {"0": "O", "O": "0", "8": "B", "B": "8", "1": "I", "I": "1", "5": "S", "S": "5", "2": "Z", "Z": "2"}
HAND_DIGITS = {"1": "7", "7": "1", "5": "6", "6": "5", "4": "9", "9": "4", "3": "8", "0": "6"}


def _rng(doc_id: str, model: str, salt: str = "") -> random.Random:
    return random.Random(int(hashlib.sha256(f"{doc_id}|{model}|{salt}".encode()).hexdigest()[:12], 16))


def _misread_money(v: float, rng: random.Random, hand: bool) -> float:
    s = f"{v:.2f}"
    idx = [i for i, ch in enumerate(s) if ch.isdigit()]
    i = rng.choice(idx[:-2] or idx)
    table = HAND_DIGITS if hand else {"3": "8", "8": "3", "5": "6", "6": "5", "1": "7", "7": "1", "0": "8", "9": "8",
                                       "2": "7", "4": "1"}
    s = s[:i] + table.get(s[i], "8") + s[i + 1:]
    return float(s)


def _misread_text(v: str, rng: random.Random) -> str:
    idx = [i for i, ch in enumerate(v) if ch in CONFUSE]
    if not idx:
        return v[:-1]
    i = rng.choice(idx)
    return v[:i] + CONFUSE[v[i]] + v[i + 1:]


def _simulate(doc_id: str, model: str, salt: str = "") -> Extraction:
    m = ingest.meta()[doc_id]
    t = copy.deepcopy(ingest.truth()[doc_id])
    P = PROFILE[model]
    rng = _rng(doc_id, model, salt)
    hand = m["handwriting"]
    q = m["quality"]
    hard = 1 + 7 * (1 - q) + (2.5 if hand else 0) + (0.8 if m["hindi"] else 0) + (1.5 if "rotated" in m["issues"] else 0)
    p = min(P["base"] * hard, 0.6)
    out = t
    unreadable = []
    blurred = q < 0.5
    # the document type: cheap models take a credit note for an invoice
    if t["document_type"] != "tax_invoice" and rng.random() < P["doc_type"]:
        out["document_type"] = "tax_invoice"
    # blur: an honest model says "unreadable"; a weak one guesses
    if blurred:
        for f in ["subtotal", "cgst", "sgst", "igst", "total", "invoice_number", "supplier_gstin"]:
            if out.get(f) is None or rng.random() > 0.6:
                continue
            if rng.random() < P["guess_blur"]:
                out[f] = _misread_money(out[f], rng, False) if isinstance(out[f], float) else _misread_text(out[f], rng)
            else:
                out[f] = None
                unreadable.append(f)
    # header fields
    for f in ["supplier_gstin", "buyer_gstin", "invoice_number"]:
        if out.get(f) and rng.random() < p:
            out[f] = _misread_text(out[f], rng)
    for f in ["subtotal", "cgst", "sgst", "igst", "total"]:
        if isinstance(out.get(f), float) and rng.random() < p * (1.6 if hand else 1):
            out[f] = _misread_money(out[f], rng, hand)
    if out.get("invoice_date"):
        y, mo, d = out["invoice_date"].split("-")
        if int(d) <= 12 and d != mo and rng.random() < P["date_swap"] * (1 + (1 - q) * 3):
            out["invoice_date"] = f"{y}-{d}-{mo}"
    # the struck-out total
    if "handwritten correction" in m["issues"]:
        if rng.random() < P["struck"]:
            out["total"] = t["total"] + 1000.0
        else:
            unreadable.append("total")
    # a supplier's arithmetic mistake: the model must copy, not fix
    if "total doesn't match lines + tax" in m["issues"] and rng.random() < P["recompute"]:
        out["total"] = float(round(t["subtotal"] + sum(t[k] or 0 for k in ("cgst", "sgst", "igst"))))
    # line items
    items = out["line_items"]
    if m["pages"] > 1 and rng.random() < P["miss_page"]:
        per = 14
        items = items[: per * (m["pages"] - 1)]
    for it in items:
        for f in ["quantity", "unit_price", "amount"]:
            if isinstance(it.get(f), float) and rng.random() < p * 0.6:
                it[f] = _misread_money(it[f], rng, hand)
        if it.get("hsn") and rng.random() < p * 0.5:
            it["hsn"] = it["hsn"][:-1] + rng.choice("0123456789")
    out["line_items"] = items
    out["unreadable"] = sorted(set(unreadable))
    handwritten = []
    if hand and rng.random() < P["flag_hand"]:
        handwritten = (["total"] if "handwritten correction" in m["issues"]
                       else ["invoice_number", "invoice_date", "subtotal", "igst", "cgst", "sgst", "total", "line_items"])
        handwritten = [f for f in handwritten if f == "line_items" or out.get(f) is not None or f == "total"]
    out["handwritten"] = handwritten
    tin, tout = estimate_tokens(doc_id)
    lat = P["latency"] * (0.8 + 0.4 * rng.random()) + 0.15 * len(items) + 1.2 * (m["pages"] - 1)
    return Extraction(doc_id, model, "simulated", out, tin, tout, price(model, tin, tout), round(lat, 2),
                      ["simulated: no Claude key, so a stand-in made this model's typical mistakes"])


def can_run_real(session: dict | None = None) -> bool:
    return keys.has("claude", session)


def extract(doc_id: str, model: str = "haiku", session: dict | None = None, real: bool | None = None,
            salt: str = "") -> Extraction:
    """Read one document with one model. real=None: use Claude if a key is set (within the spending cap)."""
    if model not in MODELS:
        raise ValueError(f"model must be one of {MODELS}")
    use_real = can_run_real(session) if real is None else real
    if use_real and can_run_real(session) and providers.SPEND["usd"] < providers.budget():
        try:
            return _real(doc_id, model, session)
        except Exception as e:  # network, model ID, schema: fall back so the lab keeps running
            x = _simulate(doc_id, model, salt)
            x.notes.insert(0, f"real call failed ({type(e).__name__}: {str(e)[:120]}); simulated instead")
            return x
    return _simulate(doc_id, model, salt)


def prompt_preview() -> dict:
    """Exactly what is sent, minus the image bytes."""
    return {"system": SYSTEM, "user": [{"type": "image", "source": "(one JPEG per page)"},
                                       {"type": "text", "text": USER.format(n="N")}],
            "output_config": {"format": {"type": "json_schema", "schema": "(schema.json_schema())"}, "effort": "low"}}
