"""Files in: find each document, turn it into page images, and read its text layer if it has one.

A digital PDF carries its words as text. A scanned PDF or a phone photo is only pixels: no text layer, so a
template or regex has nothing to read. That is the first fact of this project.
"""
from __future__ import annotations

import io
import json
from functools import lru_cache
from pathlib import Path

from PIL import Image

DATA = Path(__file__).resolve().parent / "data"
FILES = DATA / "invoices"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@lru_cache(maxsize=None)
def meta() -> dict[str, dict]:
    """What we know about each file before reading it: format, pages, and (for teaching) its scenario."""
    return {m["id"]: m for m in _jsonl(DATA / "meta.jsonl")}


@lru_cache(maxsize=None)
def truth() -> dict[str, dict]:
    """The correct reading of every document, typed in by the client's ops team: the answer key for measuring."""
    return {t["id"]: {k: v for k, v in t.items() if k not in ("id", "file")} for t in _jsonl(DATA / "truth.jsonl")}


def ids() -> list[str]:
    return list(meta())


def path(doc_id: str) -> Path:
    return FILES / meta()[doc_id]["file"]


@lru_cache(maxsize=None)
def text_layer(doc_id: str) -> str:
    """The words a PDF carries as text ('' for scans and photos: they are only pixels)."""
    p = path(doc_id)
    if p.suffix != ".pdf":
        return ""
    import pdfplumber
    with pdfplumber.open(p) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages).strip()


@lru_cache(maxsize=256)
def pages(doc_id: str, width: int = 1100) -> tuple[Image.Image, ...]:
    """Every page as an image, `width` pixels wide: what a vision model (and a person) looks at."""
    p = path(doc_id)
    if p.suffix != ".pdf":
        im = Image.open(p).convert("RGB")
        return (_fit(im, width),)
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(str(p))
    out = []
    for i in range(len(pdf)):
        page = pdf[i]
        scale = width / page.get_width()
        out.append(page.render(scale=scale).to_pil().convert("RGB"))
    pdf.close()
    return tuple(out)


def _fit(im: Image.Image, width: int) -> Image.Image:
    if im.width <= width:
        return im
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def page_bytes(doc_id: str, width: int = 1100) -> list[bytes]:
    """The pages as JPEG bytes, ready to send to a model."""
    out = []
    for im in pages(doc_id, width):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        out.append(buf.getvalue())
    return out


@lru_cache(maxsize=None)
def sharpness(doc_id: str) -> float:
    """A 0-1 image-quality score from edge strength: blurred or dim scans score low. Needs no answer key."""
    import numpy as np
    im = pages(doc_id, 900)[0].convert("L")
    a = np.asarray(im, dtype=float)
    lap = np.abs(4 * a[1:-1, 1:-1] - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:])
    edges = np.percentile(lap, 99.5)
    return round(float(min(edges / 160.0, 1.0)), 2)


def summary() -> list[dict]:
    """One row per document: what arrived in the inbox."""
    rows = []
    for doc_id, m in meta().items():
        rows.append({"id": doc_id, "file": m["file"], "format": m["format"], "pages": m["pages"],
                     "text layer": "yes" if text_layer(doc_id) else "no (pixels only)",
                     "supplier": truth()[doc_id]["supplier_name"]})
    return rows
