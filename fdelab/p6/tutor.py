"""Learnly Buddy, the AI tutor, and the designs that make it cheaper.

A design is a set of choices about the same tutor: what is cached, how much of the chat is re-sent, how long the
answer may be, which model answers, and which work waits for the Batch API. The quality of every design is measured
on the same 56 golden questions; its cost on Learnly's real traffic mix (see bill.py).

Two ways to run it:
  real       with a Claude key: Claude answers with that design's prompt layout, history, max_tokens and model,
             and the usage Claude reports (cached tokens included) is what you pay.
  simulated  with no key (the default in Colab and CI): a stand-in that answers the way each model typically does at
             each level, and is cut off when max_tokens is too small for the working. Labelled "simulated".
The grader, the token accounting, the prices and the statistics are real code in both modes.
Learnly, its students and its traffic are invented for teaching.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field

from llmlab import keys, models, providers

from . import golden as G

# ------------------------------------------------------------------ the prompt
PERSONA = (
    "You are Learnly Buddy, a patient tutor for Indian school students (Class 9-12, JEE and NEET). Explain in simple "
    "English, step by step, using the NCERT syllabus and the student's own conventions (if they told you which value "
    "of g or π to use, use it). Show the working a teacher would want to see, then finish with one line that starts "
    "with 'Answer:' and gives the final answer with its unit. Never invent facts; if a question is outside the "
    "syllabus, say so. Be warm, but don't pad.")
CONCISE = (" Keep it short: only the steps needed, no restating the question, no encouragement paragraphs. Easy "
           "questions: two or three lines.")
SYLLABUS = {  # what each subject's prompt carries: the chapter list, conventions and common mistakes (abridged here)
    "maths": "Maths syllabus (Class 9-12, JEE): number systems, polynomials, linear equations, quadratics (discriminant "
             "b²−4ac), arithmetic progressions (aₙ = a + (n−1)d, Sₙ = n/2 [2a + (n−1)d]), triangles, coordinate "
             "geometry, trigonometry (sin, cos, tan, identities), mensuration, statistics, probability, sets, "
             "relations and functions, permutations (n!) and combinations, binomial theorem (general term "
             "C(n,r) aⁿ⁻ʳ bʳ), limits, derivatives, integrals (definite integrals, standard results), differential "
             "equations, vectors, 3D geometry, matrices and determinants. Common mistakes: sign errors when "
             "expanding, forgetting |x| gives two cases, dropping units in areas.",
    "physics": "Physics syllabus (Class 9-12, JEE/NEET): motion in one and two dimensions (v = u + at, s = ut + ½at², "
               "projectile range R = u² sin 2θ / g, maximum height H = u² sin²θ / 2g), Newton's laws (F = ma), work, "
               "energy and power (KE = ½mv²), circular motion, gravitation (use the g the student's school uses: "
               "9.8 or 10 m/s²), waves (v = fλ), electrostatics (F = kq₁q₂/r², k = 9 × 10⁹), capacitors "
               "(U = ½CV²), current electricity (V = IR, series and parallel), magnetism, optics, modern physics. "
               "Common mistakes: degrees vs radians, μ = 10⁻⁶, mixing up series and parallel.",
    "chemistry": "Chemistry syllabus (Class 9-12, JEE/NEET): mole concept (molar mass, n = m/M, molarity), states of "
                 "matter (22.4 L per mole at STP), atomic structure, periodic table, chemical bonding and "
                 "hybridisation (sp, sp², sp³), redox and oxidation states, equilibrium, acids and bases (pH = "
                 "−log[H⁺], pH + pOH = 14 at 25 °C), kinetics (first-order half-life t½ = 0.693/k), electrochemistry, "
                 "organic basics (isomerism, IUPAC names), hydrocarbons. Common mistakes: mL vs L, forgetting pOH "
                 "for bases, counting electrons of ions.",
    "biology": "Biology syllabus (Class 9-12, NEET): the cell and its organelles (mitochondria, ribosomes, nucleus), "
               "cell division (mitosis, meiosis halves the chromosome number), genetics (Mendel's laws, monohybrid "
               "3:1, dihybrid 9:3:3:1, Hardy-Weinberg p² + 2pq + q² = 1, Chargaff's rule A = T, G = C), human "
               "physiology (heart, blood, digestion: salivary amylase, body temperature 37 °C), respiration "
               "(glycolysis nets 2 ATP), plant physiology, ecology, evolution, biotechnology. Common mistakes: "
               "haploid vs diploid, percentages that don't add to 100.",
}


def header(student: str = "Aarav", when: str = "2027-02-14 19:42:07") -> str:
    """The per-request line: who is asking and when. Different on every request, so it must come AFTER the cache."""
    return f"Today is {when}. Student: {student}, Class 12, JEE batch."


# ------------------------------------------------------------------ the designs
@dataclass(frozen=True)
class Design:
    key: str
    label: str
    cache: str = "none"            # none | fixed (stable part first, cached) | broken (date first: never hits)
    history: str = "full"          # full | last6 (last 6 turns) | summary (last 6 turns + a running summary)
    style: str = "verbose"         # verbose | concise
    max_tokens: int = 4096         # for doubts; other features have their own caps in bill.py
    router: str = "none"           # none (Sonnet answers everything) | length | topic
    batch: bool = False            # homework feedback and the quiz bank through the Batch API, quizzes reused
    what: str = ""


DESIGNS = {
    "d1": Design("d1", "1. Today", what="Sonnet answers everything. The whole prompt and the whole chat are sent "
                                        "fresh every turn, answers are as long as Sonnet likes, homework is graded "
                                        "the moment it arrives."),
    "d2": Design("d2", "2. + Prompt caching", cache="fixed",
                 what="The persona and the subject's syllabus (6,000 tokens, the same for everyone) go first and are "
                      "cached; the date and the student come after the cache point."),
    "d3": Design("d3", "3. + Trim the history", cache="fixed", history="summary",
                 what="Send the last 6 turns, plus a short running summary of the rest (written by Haiku), not the "
                      "whole chat."),
    "d4": Design("d4", "4. + Right-size answers", cache="fixed", history="summary", style="concise", max_tokens=1200,
                 what="Ask for the steps that matter and the answer line; cap each feature's answer at what its "
                      "longest good answer needs (1,200 tokens for a doubt)."),
    "d5": Design("d5", "5. + Route to Haiku", cache="fixed", history="summary", style="concise", max_tokens=1200,
                 router="topic", what="A router in code sends easy questions to Haiku and keeps JEE/NEET-level and "
                                      "hard topics on Sonnet."),
    "d6": Design("d6", "6. + Batch and reuse", cache="fixed", history="summary", style="concise", max_tokens=1200,
                 router="topic", batch=True,
                 what="Homework feedback waits for the Batch API (half price, back within hours: teachers read it "
                      "the next morning). Quizzes come from a bank generated once per chapter, not per student."),
}
LADDER = list(DESIGNS)
TODAY = "d1"
FINAL = "d6"

# The shortcuts that look the same and aren't (Part 4, "Break it").
BREAKS = {
    "cache_date_first": ("Cache with the date first", {"cache": "broken"},
                         "The date, time and student's name stay at the top of the cached part, so no two requests "
                         "share a start: every request writes the cache (at 1.25× the price) and none read it."),
    "trim_no_summary": ("Trim without a summary", {"history": "last6"},
                        "Keep only the last 6 turns and drop the rest: what the student said at the start is gone."),
    "one_small_cap": ("One max_tokens of 300 for everything", {"max_tokens": 300},
                      "A single small cap, copied from the 'explain simply' feature: long derivations are cut off "
                      "before the answer line."),
    "route_by_length": ("Route by question length", {"router": "length"},
                        "Short questions to Haiku. But JEE questions are often short: 'How many real solutions does "
                        "x² − 5|x| + 6 = 0 have?'"),
}


def design(key: str, breaks: tuple = ()) -> Design:
    """A design, with any of BREAKS applied on top."""
    d = DESIGNS[key]
    ch = {}
    for b in breaks:
        ch.update(BREAKS[b][1])
    if not ch:
        return d
    from dataclasses import replace
    return replace(d, key=d.key + "+" + "+".join(breaks), label=d.label + " · " + ", ".join(BREAKS[b][0]
                                                                                          for b in breaks), **ch)


# ------------------------------------------------------------------ the router
HARD_TOPICS = ("integral", "∫", "coefficient", "expansion", "projectile", "range", "charges", "capacitor",
               "half-life", "hybridisation", "isomer", "hardy", "assortment", "|x|", "equal roots", "derivative",
               "meiosis", "dna", "naoh")


def route(case: dict, router: str, course: str = "JEE") -> str:
    """Which model answers. 'topic': code rules on the level the question is at and on hard-topic words, so it is
    cheap, instant and explainable. 'length': short questions to Haiku (simple, and wrong for short hard ones)."""
    q = case["question"].lower()
    if router == "length":
        return "haiku" if len(q) < 90 else "sonnet"
    if router == "topic":
        if case.get("level") == "hard" or any(w in q for w in HARD_TOPICS):
            return "sonnet"
        if case.get("kind") == "followup":
            return "sonnet"            # the answer depends on the chat: keep it on the stronger model
        return "haiku"
    return "sonnet"


# ------------------------------------------------------------------ one answer
@dataclass
class Reply:
    case: str
    design: str
    model: str
    text: str
    mode: str                     # simulated | real
    run: int
    input_tokens: int             # uncached input
    cached_tokens: int            # read from the prompt cache
    cache_write_tokens: int
    output_tokens: int
    cost: float                   # USD
    ttft: float                   # seconds to the first word (what the student waits for, streaming)
    seconds: float                # to the last word
    stop_reason: str = "end_turn"
    notes: list = field(default_factory=list)

    @property
    def right(self) -> bool:
        return G.check(G.by_id()[self.case], self.text)


STABLE_TOKENS = 6000              # persona + the subject's syllabus as Learnly really sends it (the text above is
                                  # abridged); the same for every student of that subject: cacheable
HEADER_TOKENS = 40
HAIKU_TOKENS = 1.3                # Haiku 5.5 counts the same text as about 30% more tokens (see llmlab.models)
PREFILL = {"sonnet": 0.000105, "haiku": 0.00004, "opus": 0.00016}   # seconds per uncached input token, roughly
SPEED = {"sonnet": 78, "haiku": 210, "opus": 50}                    # output tokens a second, roughly
BASE_PASS = {"sonnet": {"easy": 0.98, "medium": 0.95, "hard": 0.91},
             "haiku": {"easy": 0.97, "medium": 0.91, "hard": 0.68},
             "opus": {"easy": 0.99, "medium": 0.97, "hard": 0.95}}


def _u(*parts) -> float:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:12], 16) / 16 ** 12


def history_tokens(case: dict, mode: str) -> tuple[int, int]:
    """(history tokens sent, summary tokens written by Haiku) for a case under a history mode."""
    full = sum(len(t.split()) for _, t in case["history"]) * 4 // 3 + 6 * len(case["history"])
    if not case["history"]:
        return 0, 0
    if mode == "full":
        return full, 0
    last6 = sum(len(t.split()) for _, t in case["history"][-6:]) * 4 // 3 + 36
    return (last6, 0) if mode == "last6" else (last6 + 90, 90)


def needs_tokens(case: dict, style: str, model: str, run: int) -> int:
    """How long this reply wants to be, in output tokens (thinking included)."""
    base = (860 if case["long"] else 420) if style == "verbose" else (470 if case["long"] else 170)
    if case["level"] == "hard":
        base = int(base * 1.25)
    jitter = 0.8 + 0.45 * _u(case["id"], style, model, run, "len")
    return int(base * jitter * (HAIKU_TOKENS if model == "haiku" else 1))


def pass_probability(case: dict, d: Design, model: str) -> float:
    p = BASE_PASS[model][case["level"]]
    if case["kind"] == "followup":
        p = {"full": p, "summary": p * 0.97, "last6": 0.3}[d.history]
    if d.style == "concise" and case["level"] == "hard":
        p -= 0.01
    return p


def _sim(case: dict, d: Design, run: int) -> Reply:
    model = route(case, d.router)
    need = needs_tokens(case, d.style, model, run)
    out = min(need, d.max_tokens)
    cut = need > d.max_tokens
    ok = (not cut) and _u(case["id"], run, "right") < pass_probability(case, d, model)
    ans = G.ANSWER_TEXT[case["id"]] if ok else G.WRONG_TEXT[case["id"]]
    body = ("Let's work it out step by step. " if d.style == "verbose" else "") + "…the working…"
    text = body + ("" if cut else f"\nAnswer: {ans}")
    k = HAIKU_TOKENS if model == "haiku" else 1
    hist, summ = history_tokens(case, d.history)
    q = len(case["question"].split()) * 4 // 3 + 10
    stable, head = int(STABLE_TOKENS * k), int(HEADER_TOKENS * k)
    hist, q = int(hist * k), int(q * k)
    if d.cache == "fixed":                       # warm cache: the stable part is read at a tenth of the price
        cached, written, uncached = stable, 0, head + hist + q
    elif d.cache == "broken":                    # the date makes every start unique: written every time, never read
        cached, written, uncached = 0, stable + head, hist + q
    else:
        cached, written, uncached = 0, 0, stable + head + hist + q
    card = models.get(model)
    cost = card.price(uncached, out, cached, written)
    if summ:
        cost += models.get("haiku").price(int(hist * 1.6), summ)   # the running summary, every sixth turn, by Haiku
    pf = PREFILL[model]
    ttft = (0.32 + (uncached + written) * pf + cached * pf * 0.08) * (0.85 + 0.5 * _u(case["id"], run, d.key, "t"))
    secs = ttft + out / SPEED[model]
    notes = [f"answered by {model}"]
    if cut:
        notes.append(f"stopped at max_tokens = {d.max_tokens}: the working needed about {need} tokens, so there is "
                     "no Answer line")
    if d.cache == "broken":
        notes.append("cache written, never read: the start of the prompt (the date) is different every time")
    return Reply(case["id"], d.key, model, text, "simulated", run, uncached, cached, written, out, cost, ttft, secs,
                 "max_tokens" if cut else "end_turn", notes)


# ------------------------------------------------------------------ the real tutor
def system_blocks(d: Design, subject: str, student: str = "Aarav", when: str | None = None) -> list[dict]:
    """The system prompt as content blocks, with the cache point where the design puts it."""
    when = when or time.strftime("%Y-%m-%d %H:%M:%S")
    stable = PERSONA + (CONCISE if d.style == "concise" else "") + "\n\n" + SYLLABUS[subject]
    head = header(student, when)
    if d.cache == "fixed":
        return [{"type": "text", "text": stable, "cache_control": {"type": "ephemeral"}}, {"type": "text", "text": head}]
    if d.cache == "broken":
        return [{"type": "text", "text": head + "\n\n" + stable, "cache_control": {"type": "ephemeral"}}]
    return [{"type": "text", "text": head + "\n\n" + stable}]


def _messages(case: dict, d: Design, client) -> tuple[list[dict], float]:
    """The chat as sent: whole, the last 6 turns, or the last 6 turns after a summary of the rest. Returns the
    messages and what the summary cost."""
    hist = case["history"]
    msgs = [{"role": r, "content": t} for r, t in hist]
    cost = 0.0
    if d.history in ("last6", "summary") and len(hist) > 6:
        older, msgs = hist[:-6], msgs[-6:]
        if d.history == "summary":
            card = models.get("haiku")
            convo = "\n".join(f"{r}: {t}" for r, t in older)
            s = client.messages.create(model=providers.model_id_for(card, None), max_tokens=200,
                                       messages=[{"role": "user", "content": "Summarise what this student told the "
                                                  "tutor that later answers must respect (values to use, the "
                                                  "problem they're on), in at most 3 short lines:\n\n" + convo}])
            note = "".join(b.text for b in s.content if getattr(b, "type", "") == "text")
            cost = card.price(s.usage.input_tokens, s.usage.output_tokens)
            msgs = [{"role": "user", "content": f"(Earlier in this chat: {note})"},
                    {"role": "assistant", "content": "Noted."}] + msgs
    return msgs + [{"role": "user", "content": case["question"]}], cost


def _real(case: dict, d: Design, session, run: int) -> Reply:
    import anthropic
    model = route(case, d.router)
    card = models.get(model)
    client = anthropic.Anthropic(api_key=keys.get("claude", session))
    msgs, extra = _messages(case, d, client)
    t0 = time.time()
    ttft = None
    with client.messages.stream(model=providers.model_id_for(card, session), max_tokens=d.max_tokens,
                                system=system_blocks(d, case["subject"]), messages=msgs,
                                output_config={"effort": "low" if d.style == "concise" else "medium"}) as s:
        for _ in s.text_stream:
            if ttft is None:
                ttft = time.time() - t0
        r = s.get_final_message()
    secs = time.time() - t0
    text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
    u = r.usage
    read = getattr(u, "cache_read_input_tokens", 0) or 0
    wrote = getattr(u, "cache_creation_input_tokens", 0) or 0
    cost = card.price(u.input_tokens, u.output_tokens, read, wrote) + extra
    providers.SPEND["usd"] += cost
    providers.SPEND["calls"] += 1
    notes = [f"answered by {model}"]
    if r.stop_reason == "max_tokens":
        notes.append(f"stopped at max_tokens = {d.max_tokens}")
    if d.cache != "none":
        notes.append(f"cache: {read} tokens read, {wrote} written")
    return Reply(case["id"], d.key, model, text, "real", run, u.input_tokens, read, wrote, u.output_tokens, cost,
                 ttft or secs, secs, r.stop_reason or "end_turn", notes)


def answer(case: dict, d: Design, session=None, real: bool = False, run: int = 0) -> Reply:
    """One reply. Real with a Claude key and real=True; otherwise the labelled stand-in."""
    if real and keys.get("claude", session):
        return _real(case, d, session, run)
    return _sim(case, d, run)
