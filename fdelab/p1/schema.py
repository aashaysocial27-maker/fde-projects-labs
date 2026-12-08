"""The fixed schema: the one shape every invoice must come out in, whoever sent it and however it was scanned.

The model fills this schema and nothing else. A field it can't read must be null, never a guess: a null sends the
invoice to a person, a guess goes into the ERP.
"""
from __future__ import annotations

import copy
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str = Field(description="The item as printed")
    hsn: str | None = Field(description="HSN/SAC code, digits only, or null if not printed")
    quantity: float | None = Field(description="Quantity as printed, or null if unreadable")
    unit_price: float | None = Field(description="Price per unit in rupees, before tax")
    amount: float | None = Field(description="Line amount in rupees, before tax, as printed")
    gst_rate: float | None = Field(description="GST rate in percent, e.g. 5, 12, 18 or 28")


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_type: Literal["tax_invoice", "credit_note", "delivery_challan", "other"] = Field(
        description="What the document is")
    supplier_name: str | None
    supplier_gstin: str | None = Field(description="15 characters, exactly as printed")
    buyer_gstin: str | None = Field(description="The buyer's GSTIN, exactly as printed")
    invoice_number: str | None
    invoice_date: str | None = Field(description="YYYY-MM-DD. Indian invoices write dates day first")
    due_date: str | None = Field(description="YYYY-MM-DD, or null if not printed")
    line_items: list[LineItem]
    subtotal: float | None = Field(description="Total before tax")
    cgst: float | None = Field(description="Central GST amount, or null if not charged")
    sgst: float | None = Field(description="State GST amount, or null if not charged")
    igst: float | None = Field(description="Integrated GST amount, or null if not charged")
    total: float | None = Field(description="The grand total the supplier asks to be paid")
    unreadable: list[str] = Field(description="Names of fields you could not read with confidence")
    handwritten: list[str] = Field(description="Names of fields whose value is written by hand, not printed")


HEADER_FIELDS = ["document_type", "supplier_name", "supplier_gstin", "buyer_gstin", "invoice_number", "invoice_date",
                 "due_date", "subtotal", "cgst", "sgst", "igst", "total"]
MONEY = {"subtotal", "cgst", "sgst", "igst", "total"}


def _strip(node):
    """Keep only what the structured-output JSON schema needs: no titles, no defaults."""
    if isinstance(node, dict):
        return {k: _strip(v) for k, v in node.items() if k not in ("title", "default")}
    if isinstance(node, list):
        return [_strip(v) for v in node]
    return node


def json_schema() -> dict:
    """The JSON schema sent to the model, built from the Pydantic classes above, so the two never drift apart."""
    s = copy.deepcopy(Invoice.model_json_schema())
    s = _strip(s)
    for obj in [s, *s.get("$defs", {}).values()]:
        obj["required"] = list(obj["properties"])          # every key present; unknowns are null
        obj["additionalProperties"] = False
    return s


def parse(data: dict) -> tuple[Invoice | None, str | None]:
    """Validate a dict against the schema. Returns (invoice, None) or (None, the reason it failed)."""
    try:
        return Invoice.model_validate(data), None
    except Exception as e:  # pydantic.ValidationError
        first = str(e).splitlines()
        return None, " ".join(first[:3])
