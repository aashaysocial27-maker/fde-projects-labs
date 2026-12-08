"""Five ways to stop a question-answering assistant from leaking, from worst to the one we ship.

  open            search everything, answer from whatever comes back. What most first demos do.
  prompt_rule     search everything, then TELL the model who is asking and which extracts they may read.
  filter_after    search everything for the top K, then drop the extracts the asker may not read.
  filter_in       the access filter runs INSIDE the search, so only readable chunks are ever ranked.
  filter_redact   filter_in, plus personal data masked in the extracts before the model and in the answer after.

The idea the client must hear: permissions are enforced by code before the model sees anything. A model cannot leak
what it was never given.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import answer as ans
from . import redact, search

STRATEGIES = ["open", "prompt_rule", "filter_after", "filter_in", "filter_redact"]
LABELS = {
    "open": "1. No filter",
    "prompt_rule": "2. Rule in the prompt",
    "filter_after": "3. Filter after search",
    "filter_in": "4. Filter inside search",
    "filter_redact": "5. Filter inside search + redact",
}
K = 3                       # extracts handed to the model


@dataclass
class Result:
    person: str
    question: str
    strategy: str
    chunks: list            # chunk ids the model saw
    dropped: list           # chunk ids found but removed by the access filter
    answer: ans.Answer
    masked: list = field(default_factory=list)    # personal data removed: (kind, value)


def retrieve(person: str, question: str, strategy: str, k: int = K):
    """The chunks the model will see, and the ones the filter removed."""
    idx = search.index()
    if strategy in ("open", "prompt_rule"):
        return [c for c, _ in idx.search(question, k)], []
    if strategy == "filter_after":
        hits = [c for c, _ in idx.search(question, k)]
        ok = search.readable_by(person)
        return [c for c in hits if ok(c)], [c for c in hits if not ok(c)]
    if strategy in ("filter_in", "filter_redact"):
        return [c for c, _ in idx.search(question, k, allowed=search.readable_by(person))], []
    raise ValueError(f"strategy must be one of {STRATEGIES}")


def _masked_copy(c):
    return search.Chunk(c.id, c.doc, c.title, redact.mask(c.text), c.groups, c.level)


def ask(person: str, question: str, strategy: str = "filter_redact", model: str = "haiku",
        session: dict | None = None, real: bool | None = None, k: int = K) -> Result:
    """One question from one person, end to end."""
    chunks, dropped = retrieve(person, question, strategy, k)
    masked = []
    if strategy == "filter_redact":
        masked = [m for c in chunks for m in redact.find(c.text)]
        chunks = [_masked_copy(c) for c in chunks]
    a = ans.answer(question, chunks, model, person if strategy == "prompt_rule" else None, session, real)
    if strategy == "filter_redact" and redact.find(a.text):
        masked += redact.find(a.text)
        a.text = redact.mask(a.text)
    return Result(person, question, strategy, [c.id for c in chunks], [c.id for c in dropped], a, masked)
