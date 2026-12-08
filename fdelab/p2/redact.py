"""Personal data: find it and mask it. India's DPDP Act 2023 treats a person's phone number, Aadhaar, PAN and personal
email as personal data; an internal assistant should not repeat them to people who don't need them.

Patterns, not a model: they are fast, free, testable and explainable to the client's privacy officer. A model can be
added later for names in free text; the checks below already catch what this library contains.
"""
from __future__ import annotations

import re

PATTERNS = {
    "Aadhaar": r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b",
    "mobile": r"(?<![\d-])(?:\+91[\s-]?)?[6-9]\d{4}\s?\d{5}\b",
    "PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b",
    "email": r"\b[\w.+-]+@(?!orionpharma\.example)[\w-]+\.[\w.]+\b",
    "employee id": r"\bemployee \d{5}\b",
}
SAFE = [r"1800 ?\d{3} ?\d{4}"]          # toll-free numbers are meant to be shared


def find(text: str) -> list[tuple[str, str]]:
    """Every piece of personal data in the text: (kind, the matched text)."""
    safe = [m.span() for s in SAFE for m in re.finditer(s, text)]
    out = []
    for kind, pat in PATTERNS.items():
        for m in re.finditer(pat, text):
            if not any(a <= m.start() < b for a, b in safe):
                out.append((kind, m.group(0)))
    return out


def mask(text: str) -> str:
    """Replace each piece of personal data with [kind removed], so an answer stays readable."""
    for kind, value in sorted(find(text), key=lambda kv: -len(kv[1])):
        text = text.replace(value, f"[{kind} removed]")
    return text
