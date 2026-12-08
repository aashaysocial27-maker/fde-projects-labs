"""Search: split every document into chunks (one paragraph each) and rank them for a question with BM25, the keyword
ranking most search engines start from. Each chunk keeps its document's access groups, so search can respect them.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from . import corpus

STOP = set("a an and are as at be by can do does for from get has have how i in is it its me my of on or our so "
           "that the their this to was we what when where which who why will with you your".split())


def tokens(text: str) -> list[str]:
    """Lower-case words without common filler; a trailing plural 's' is dropped so 'records' matches 'record'."""
    out = []
    for w in re.findall(r"[a-z0-9₹]+", text.lower()):
        if w in STOP:
            continue
        out.append(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return out


@dataclass(frozen=True)
class Chunk:
    id: str           # DOC-ID#n
    doc: str
    title: str
    text: str
    groups: tuple
    level: str


@lru_cache(maxsize=None)
def chunks() -> tuple[Chunk, ...]:
    out = []
    for d in corpus.DOCS:
        for n, para in enumerate(d.body):
            out.append(Chunk(f"{d.id}#{n}", d.id, d.title, para, tuple(d.groups), d.level))
    return tuple(out)


class BM25:
    """Okapi BM25 over the chunks (title words count too: people search by what a document is about)."""

    def __init__(self, items, k1: float = 1.4, b: float = 0.75):
        self.items = list(items)
        self.docs = [tokens(c.title + " " + c.text) for c in self.items]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.docs)) / max(1, len(self.docs))
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def score(self, q: list[str], i: int) -> float:
        tf, dl, s = self.tf[i], len(self.docs[i]), 0.0
        for t in q:
            if t in tf:
                s += self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + self.k1 * (1 - self.b + self.b * dl / self.avg))
        return s

    def search(self, question: str, k: int = 4, allowed=None) -> list[tuple[Chunk, float]]:
        """The top k chunks. `allowed(chunk) -> bool` filters INSIDE the search, before ranking is cut to k."""
        q = tokens(question)
        hits = [(c, self.score(q, i)) for i, c in enumerate(self.items) if allowed is None or allowed(c)]
        hits = [h for h in hits if h[1] > 0]
        return sorted(hits, key=lambda h: -h[1])[:k]


@lru_cache(maxsize=None)
def index() -> BM25:
    return BM25(chunks())


def readable_by(person: str):
    """A filter for one person: the chunk's groups must share at least one group with theirs."""
    mine = set(corpus.PEOPLE[person].groups)
    return lambda c: bool(mine & set(c.groups))
