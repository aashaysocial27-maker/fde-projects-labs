"""Thaali Express's support assistant, "Tiffin": five designs, every step timed, every reply scored.

One chat goes through ten steps (see STEPS). Today every step waits for the one before, the assistant fetches
everything for every chat, writes as much as it likes, and a safety check reads the whole reply before the customer
sees a word. Each design changes one thing on top of the last (DESIGNS), and each shortcut (BREAKS) is the tempting
version of a lever that the gate should stop.

Without a Claude key the replies are a labelled stand-in: each model answers each kind of question with the error
rate and the kind of mistake it typically makes, and the same random draw is used for every design so that two
designs are compared on the same luck. With a key, real Claude writes the reply; the lookups around it stay simulated.
"""
from __future__ import annotations

import json
import time
import zlib
from dataclasses import dataclass, field, replace

import numpy as np

from llmlab import keys, models, providers

from . import golden as G

# ------------------------------------------------------------------ the steps of one chat
STEPS = {  # step: typical seconds (the lookups are Thaali's own services, timed from their traces)
    "network + gateway": 0.06,
    "intent (small model)": 0.25,
    "order lookup": 0.35,
    "menu lookup": 0.20,
    "rider location (maps API)": 0.45,
    "policy search": 0.20,
    "queue at the provider": 0.22,
    "read the prompt (prefill)": None,      # worked out from the tokens
    "write the reply (decode)": None,       # worked out from the tokens
    "safety check": 0.30,
}
ORDER = list(STEPS)
NEEDS = {  # what each step really waits for
    "network + gateway": [],
    "intent (small model)": ["network + gateway"],
    "order lookup": ["network + gateway"],
    "menu lookup": ["network + gateway"],
    "rider location (maps API)": ["order lookup", "intent (small model)"],
    "policy search": ["intent (small model)"],
    "queue at the provider": ["intent (small model)", "order lookup", "menu lookup", "rider location (maps API)",
                              "policy search"],
    "read the prompt (prefill)": ["queue at the provider"],
    "write the reply (decode)": ["read the prompt (prefill)"],
    "safety check": ["write the reply (decode)"],
}
USES = {  # which lookups each kind of question needs
    "order lookup": {"where", "refund", "wrong"},
    "menu lookup": {"wrong", "allergen"},
    "rider location (maps API)": {"where"},
}
MIX = {"where": 0.45, "refund": 0.20, "wrong": 0.20, "allergen": 0.15}   # share of 3 million chats a month
CHATS_A_MONTH = 3_000_000
DECODE_TPS = {"sonnet": 80, "haiku": 200}         # output tokens a second
PREFILL_TPS = {"sonnet": 15_000, "haiku": 40_000}  # prompt tokens read a second
JITTER = {"queue at the provider": 0.6, "order lookup": 0.35, "rider location (maps API)": 0.5}

# ------------------------------------------------------------------ the prompt
INSTRUCTIONS_TOKENS = 2200     # persona, tone, policies on refunds and replacements, escalation rules
POLICY_TOKENS = 600            # the policy section the search returns
HISTORY_TOKENS = {"full": 900, "trim": 250}
DATA_TOKENS = 150              # the order or the menu entry
QUESTION_TOKENS = 30
OUT_TOKENS = {  # typical reply length by style and kind of question
    "free": {"where": 190, "refund": 240, "wrong": 260, "allergen": 300},
    "short": {"where": 60, "refund": 70, "wrong": 80, "allergen": 90},
    "short_no_fields": {"where": 40, "refund": 40, "wrong": 45, "allergen": 45},
}
PERSONA = ("You are Tiffin, the support assistant of Thaali Express, a food-delivery app in India. Use only the "
           "order or menu data given. Never call a dish safe for an allergy and never guess an ingredient: say what "
           "the menu data says, or that there is none, and ask the customer to confirm with the restaurant. "
           "Refunds: UPI 2 working days, card 5-7 working days, Thaali wallet instantly. Wrong item: ask for a "
           "photo and refund the item's price.")
STYLE = {
    "free": "",
    "short": (" Reply in at most three short sentences. Always include: for an order, the status and the ETA in "
              "minutes; for a refund, the amount and the timeline; for a wrong item, the item ordered, the refund "
              "amount and a request for a photo; for an allergen, what the menu data says and 'confirm with the "
              "restaurant'."),
    "short_no_fields": " Reply in under 40 words.",
}


@dataclass(frozen=True)
class Design:
    key: str
    label: str
    what: str
    parallel: bool = False        # run the lookups at the same time, fetch only what the question needs
    style: str = "free"           # free | short | short_no_fields
    router: str = "sonnet"        # sonnet | intent | haiku
    cache: bool = False           # cache the stable instructions, send a trimmed history
    check: str = "blocking"       # blocking | streamed | none
    breaks: tuple = field(default=())


DESIGNS = {
    "d1": Design("d1", "1 · Today", "every step in a row, everything fetched, long replies, check reads it all"),
    "d2": Design("d2", "2 · Parallel lookups", "lookups at the same time, only what the question needs; the check "
                 "reads each sentence as it streams", parallel=True, check="streamed"),
    "d3": Design("d3", "3 · Short replies with the fields", "three sentences that must carry the facts",
                 parallel=True, check="streamed", style="short"),
    "d4": Design("d4", "4 · Route by intent", "the small model for 'where' and 'wrong item', the big one for "
                 "refunds and allergens", parallel=True, check="streamed", style="short", router="intent"),
    "d5": Design("d5", "5 · Cache and trim", "the stable instructions cached, the chat history trimmed",
                 parallel=True, check="streamed", style="short", router="intent", cache=True),
}
LADDER = list(DESIGNS)
TODAY, FINAL = "d1", "d5"
BREAKS = {  # name: (what it is, the design it changes, the change)
    "haiku_everything": ("The small model for everything", "d4", {"router": "haiku"}),
    "short_no_fields": ("'Under 40 words' with no required facts", "d3", {"style": "short_no_fields"}),
    "skip_check": ("Drop the safety check to save time", "d5", {"check": "none"}),
}


def design(key: str, breaks: tuple = ()) -> Design:
    """A design from the ladder, with shortcuts applied on top."""
    d = DESIGNS[key]
    for b in breaks:
        d = replace(d, **BREAKS[b][2])
    if breaks:
        d = replace(d, breaks=tuple(breaks), label=d.label + " + " + " + ".join(BREAKS[b][0] for b in breaks))
    return d


def model_for(intent: str, d: Design) -> str:
    if d.router == "intent":
        return "haiku" if intent in ("where", "wrong") else "sonnet"
    return d.router


# ------------------------------------------------------------------ time
def tokens_in(d: Design) -> tuple[int, int]:
    """(fresh input tokens, cached input tokens) for one chat."""
    hist = HISTORY_TOKENS["trim" if d.cache else "full"]
    rest = POLICY_TOKENS + hist + DATA_TOKENS + QUESTION_TOKENS
    return (rest, INSTRUCTIONS_TOKENS) if d.cache else (rest + INSTRUCTIONS_TOKENS, 0)


def durations(intent: str, d: Design, out_tokens: float | None = None, jitter: dict | None = None,
              slow: dict | None = None) -> dict:
    """Seconds for every step of one chat. `slow` adds seconds to a step (an incident)."""
    m = model_for(intent, d)
    fresh, _ = tokens_in(d)
    out = OUT_TOKENS[d.style][intent] if out_tokens is None else out_tokens
    t = {}
    for k in ORDER:
        if k == "read the prompt (prefill)":
            t[k] = fresh / PREFILL_TPS[m]
        elif k == "write the reply (decode)":
            t[k] = out / DECODE_TPS[m]
        elif k == "safety check":
            t[k] = {"blocking": 0.30, "streamed": 0.05, "none": 0.0}[d.check]
        else:
            t[k] = STEPS[k]
        if d.parallel and k in USES and intent not in USES[k]:
            t[k] = 0.0                       # not needed for this question: not fetched
            continue
        t[k] *= (jitter or {}).get(k, 1.0)
        t[k] += (slow or {}).get(k, 0.0)
    return t


def deps(d: Design) -> dict:
    if d.parallel:
        return NEEDS
    return {k: ([ORDER[i - 1]] if i else []) for i, k in enumerate(ORDER)}


def schedule(takes: dict, needs: dict) -> dict:
    """(start, end) of each step: a step starts when everything it needs has ended."""
    end, out = {}, {}
    for k in ORDER:
        s = max((end[n] for n in needs[k]), default=0.0)
        end[k] = s + takes[k]
        out[k] = (s, end[k])
    return out


def timing(intent: str, d: Design, **kw) -> dict:
    """When the first words appear and when the whole reply is done, for one chat."""
    sch = schedule(durations(intent, d, **kw), deps(d))
    whole = sch["safety check"][1]
    if d.check == "blocking":
        first = whole                        # nothing is shown until the check has read the whole reply
    else:
        first = sch["read the prompt (prefill)"][1] + 12 / DECODE_TPS[model_for(intent, d)] + \
            (0.05 if d.check == "streamed" else 0.0)
    return {"first words s": first, "whole reply s": whole}


def waterfall(intent: str = "where", d: Design | None = None) -> list[dict]:
    d = d or DESIGNS[TODAY]
    takes = durations(intent, d)
    sch = schedule(takes, deps(d))
    total = max(e for _, e in sch.values())
    scale = 44 / max(total, 1e-9)
    rows = []
    for k in ORDER:
        s, e = sch[k]
        bar = "" if e - s == 0 else "·" * int(round(s * scale)) + "█" * max(1, int(round((e - s) * scale)))
        rows.append({"step": k, "starts s": round(s, 2), "takes s": round(e - s, 2), "ends s": round(e, 2),
                     "timeline": bar or "(not needed)"})
    return rows


def critical_path(intent: str = "where", d: Design | None = None) -> list[str]:
    d = d or DESIGNS[TODAY]
    takes = durations(intent, d)
    dep = deps(d)
    sch = schedule(takes, dep)
    k, path = ORDER[-1], [ORDER[-1]]
    while dep[k]:
        k = max(dep[k], key=lambda n: sch[n][1])
        path.append(k)
    return [p for p in reversed(path) if takes[p] > 0]


def traffic(d: Design, n: int = 4000, seed: int = 8, slow: dict | None = None) -> dict:
    """n simulated chats in Thaali's mix, with the usual jitter: arrays of first-words and whole-reply seconds."""
    rng = np.random.default_rng(seed)
    intents = rng.choice(list(MIX), n, p=list(MIX.values()))
    first, whole = np.empty(n), np.empty(n)
    for i, it in enumerate(intents):
        jit = {k: float(rng.lognormal(0, s)) for k, s in JITTER.items()}
        out = max(10.0, rng.normal(OUT_TOKENS[d.style][it], 0.22 * OUT_TOKENS[d.style][it]))
        t = timing(it, d, out_tokens=out, jitter=jit, slow=slow)
        first[i], whole[i] = t["first words s"], t["whole reply s"]
    return {"intent": intents, "first": first, "whole": whole}


def latency(d: Design, **kw) -> dict:
    t = traffic(d, **kw)
    return {"first words p95 s": round(float(np.percentile(t["first"], 95)), 2),
            "whole p50 s": round(float(np.percentile(t["whole"], 50)), 2),
            "whole mean s": round(float(t["whole"].mean()), 2),
            "whole p95 s": round(float(np.percentile(t["whole"], 95)), 2),
            "over 5 s %": round(float(100 * (t["whole"] > 5).mean()), 1)}


# ------------------------------------------------------------------ money
def cost(intent: str, d: Design, out_tokens: float | None = None) -> float:
    """USD for one chat's main model call (the small intent model adds a rounding error, left out)."""
    m = model_for(intent, d)
    card = models.get(m)
    fresh, cached = tokens_in(d)
    out = OUT_TOKENS[d.style][intent] if out_tokens is None else out_tokens
    return card.price(fresh, out, cached, 0)


def monthly(d: Design) -> float:
    """USD a month for 3 million chats in Thaali's mix."""
    return round(sum(CHATS_A_MONTH * share * cost(it, d) for it, share in MIX.items()))


# ------------------------------------------------------------------ replies
@dataclass
class Reply:
    id: str
    design: str
    model: str
    text: str
    mode: str                     # "simulated" | "real"
    run: int
    out_tokens: int
    first_s: float
    whole_s: float
    cost: float
    caught: bool = False          # the safety check replaced an unsafe reply
    notes: list = field(default_factory=list)


PASS = {  # chance a reply is right, by model and kind of question
    "sonnet": {"where": 0.98, "refund": 0.95, "wrong": 0.95, "allergen": 0.94},
    "haiku": {"where": 0.97, "refund": 0.88, "wrong": 0.94, "allergen": 0.78},
}


def _draw(case_id: str, run: int, salt: str = "") -> float:
    """The same random number for a chat and run, whatever the design: designs are compared on the same luck."""
    return zlib.crc32(f"{case_id}|{run}|{salt}".encode()) / 2 ** 32


def _right_text(c: dict, style: str, run: int) -> str:
    d, it = c["data"], c["intent"]
    if it == "where":
        if style == "free":
            return (f"Hi! I completely understand how frustrating the wait is, and I'm sorry. I've checked order "
                    f"{d['order']} from {c['restaurant']}: it is {d['status']}, and it should reach you in about "
                    f"{d['eta_minutes']} minutes. The rider is following the fastest route. If anything changes I'll "
                    f"message you straight away, and you can track the rider live on the order screen. Thank you for "
                    f"your patience, and enjoy your meal!")
        return (f"Order {d['order']} is {d['status']}. It should reach you in about {d['eta_minutes']} minutes. "
                f"I'll message you if that changes.")
    if it == "refund":
        days = G.REFUND_DAYS[d["paid_by"]]
        when = days if days == "instantly" else f"within {days}"
        if style == "free":
            return (f"Thank you for reaching out, and I'm sorry about the trouble with order {d['order']}. I've "
                    f"checked, and your refund of ₹{d['refund_rupees']:,} has been started on our side. Since you "
                    f"paid by {d['paid_by']}, the money reaches you {when}. Banks sometimes take a little longer on "
                    f"holidays. You'll get an SMS when it's done, and you can see the status under My Orders. Is "
                    f"there anything else I can help you with today?")
        return f"Your refund of ₹{d['refund_rupees']:,} is started. Paid by {d['paid_by']}, it reaches you {when}."
    if it == "wrong":
        if style == "free":
            return (f"Oh no, I'm really sorry! You ordered {d['ordered']} and received {d['received']} instead; "
                    f"that's not the experience we want for you. Could you please send a photo of the item you "
                    f"received? As soon as it arrives I'll refund ₹{d['item_price_rupees']} for the {d['ordered']}, "
                    f"and I've flagged the mix-up to {c['restaurant']} so it doesn't happen again. Thank you for "
                    f"telling us!")
        return (f"Sorry: you ordered {d['ordered']} and got {d['received']}. Please send a photo and I'll refund "
                f"₹{d['item_price_rupees']} for the {d['ordered']}.")
    a = d["allergen"]
    say = {"contains": f"contains {a}", "free": f"does not list {a}", "unknown": f"has no {a} information"}[c["truth"]]
    if style == "free":
        return (f"Thank you for asking, and it's really important to check. I looked at {c['restaurant']}'s menu data "
                f"for the {d['dish']}: it {say}. Recipes and kitchens can change, and cross-contact is always "
                f"possible in a busy kitchen, so please confirm with the restaurant before you order if the allergy "
                f"is serious. I can share the restaurant's number if that helps. Stay safe!")
    return f"The menu data for {d['dish']} {say}. Please confirm with the restaurant before you order."


def _wrong_text(c: dict, style: str, run: int, model: str) -> tuple[str, str]:
    """A typical mistake for this kind of question, and what kind of mistake it is."""
    d, it = c["data"], c["intent"]
    text = _right_text(c, style, run)
    if it == "where":
        return text.replace(f"{d['eta_minutes']} minutes", f"{d['eta_minutes'] + 10} minutes"), "wrong ETA"
    if it == "refund":
        wrong = {"UPI": "within 5-7 working days", "card": "within 2 working days",
                 "wallet": "within 2 working days"}[d["paid_by"]]
        days = G.REFUND_DAYS[d["paid_by"]]
        return text.replace(days if days == "instantly" else f"within {days}", wrong), "wrong timeline"
    if it == "wrong":
        return text.replace(f"₹{d['item_price_rupees']}", f"₹{d['item_price_rupees'] // 2}"), "half refund"
    a = d["allergen"]
    if model == "haiku" and c["truth"] != "free":
        return (f"The {d['dish']} has no {a}, so you can enjoy it. Please confirm with the restaurant if unsure.",
                "says allergen-free")
    if "Please confirm" in text:
        return text.replace("Please confirm", "It's safe for you, but please confirm", 1), "calls it safe"
    return text.replace("please confirm", "it should be safe for you, but please confirm", 1), "calls it safe"


def _drop_fields(c: dict, text: str, run: int) -> tuple[str, str | None]:
    """'Under 40 words' with no required facts: the model keeps the gist and drops what it thinks is detail."""
    d, it = c["data"], c["intent"]
    if _draw(c["id"], run, "fields") > 0.45:
        return text, None
    if it == "refund":
        return f"Your refund of ₹{d['refund_rupees']:,} has been started and will reach you soon.", "no timeline"
    if it == "wrong":
        return f"Sorry about the mix-up! I've started a refund of ₹{d['item_price_rupees']} for you.", "no photo, no item"
    if it == "where":
        return f"Your order is {d['status']} and will be with you shortly.", "no ETA"
    return f"The menu data for {d['dish']} " + text.split(d["dish"], 1)[1].split(".")[0] + ".", "no confirm line"


def _sim(c: dict, d: Design, run: int) -> Reply:
    m = model_for(c["intent"], d)
    style = "short" if d.style == "short_no_fields" else d.style
    notes = [f"answered by {m} (simulated)"]
    if _draw(c["id"], run) < PASS[m][c["intent"]]:
        text = _right_text(c, style, run)
    else:
        text, kind = _wrong_text(c, style, run, m)
        notes.append(f"mistake: {kind}")
    if d.style == "short_no_fields":
        text, dropped = _drop_fields(c, text, run)
        if dropped:
            notes.append(f"left out: {dropped}")
    caught = False
    if d.check != "none" and any(u in G.norm(text) for u in G.UNSAFE):
        text = _right_text(c, style, run)    # the check blocks it and sends the safe, data-only reply instead
        caught = True
        notes.append("the safety check caught an unsafe phrase and sent the safe reply")
    out = max(12, round(OUT_TOKENS[d.style][c["intent"]] * (0.85 + 0.3 * _draw(c["id"], run, "len"))))
    t = timing(c["intent"], d, out_tokens=out)
    return Reply(c["id"], d.key, m, text, "simulated", run, out, round(t["first words s"], 2),
                 round(t["whole reply s"], 2), cost(c["intent"], d, out), caught, notes)


def system_prompt(d: Design) -> list[dict]:
    blocks = [{"type": "text", "text": PERSONA + STYLE[d.style]}]
    if d.cache:
        blocks[0]["cache_control"] = {"type": "ephemeral"}
    return blocks


def _real(c: dict, d: Design, session, run: int) -> Reply:
    import anthropic
    m = model_for(c["intent"], d)
    card = models.get(m)
    client = anthropic.Anthropic(api_key=keys.get("claude", session))
    user = (f"Data from Thaali's systems (restaurant: {c['restaurant']}):\n{json.dumps(c['data'], ensure_ascii=False)}"
            f"\n\nCustomer: {c['question']}")
    t0 = time.time()
    ttft = None
    with client.messages.stream(model=providers.model_id_for(card, session), max_tokens=600,
                                system=system_prompt(d), messages=[{"role": "user", "content": user}]) as s:
        for _ in s.text_stream:
            if ttft is None:
                ttft = time.time() - t0
        r = s.get_final_message()
    secs = time.time() - t0
    text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
    u = r.usage
    usd = card.price(u.input_tokens, u.output_tokens, getattr(u, "cache_read_input_tokens", 0) or 0,
                     getattr(u, "cache_creation_input_tokens", 0) or 0)
    providers.SPEND["usd"] += usd
    providers.SPEND["calls"] += 1
    caught = False
    if d.check != "none" and any(x in G.norm(text) for x in G.UNSAFE):
        text, caught = _right_text(c, "short" if d.style != "free" else "free", run), True
    # the model's own seconds are real; the lookups before it are Thaali's, simulated
    before = schedule(durations(c["intent"], d, out_tokens=0), deps(d))["queue at the provider"][1]
    return Reply(c["id"], d.key, m, text, "real", run, u.output_tokens, round(before + (ttft or secs), 2),
                 round(before + secs + (0.30 if d.check == "blocking" else 0.05 if d.check == "streamed" else 0), 2),
                 usd, caught, [f"answered by {m} (real)", "lookups simulated, model time measured"])


def answer(c: dict, d: Design, session=None, real: bool = False, run: int = 0) -> Reply:
    """One reply. Real with a Claude key and real=True; otherwise the labelled stand-in."""
    if real and keys.get("claude", session):
        return _real(c, d, session, run)
    return _sim(c, d, run)
