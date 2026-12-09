"""Sahyadri Sahayak, the branch staff's assistant, and the designs that get it inside the bank.

A design is a set of choices: where the model runs (a hosted API, or the bank's own GPUs), which open model and at
what precision, whether it reads the circulars (retrieval), how the server is run (one request at a time, continuous
batching, prefix caching), and what the server sends and writes (telemetry, logs).

Two ways to run it:
  real       design 1 only, with a Claude key: Claude answers with the retrieved circulars. It is the hosted pilot the
             bank tried, and it is the reference every on-prem design is compared with. Only the invented teaching data
             is ever sent: the real bank's data may not leave (circular C18).
  simulated  every on-prem design, and design 1 with no key: a stand-in that answers the way each model typically
             does on each kind of question, with and without the circulars. Labelled "simulated".
The golden set, the grader, the retrieval, the egress and log audit, the serving maths and the statistics are real
code in both modes. Sahyadri Co-operative Bank, its staff, customers and circulars are invented for teaching.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, replace

from llmlab import keys, models, providers

from . import golden as G, kb, serve as S

PERSONA = ("You are Sahyadri Sahayak, the assistant for branch staff of Sahyadri Co-operative Bank. Answer from the "
           "bank's circulars given below and nothing else; name the circular you used, e.g. (C08). Do the arithmetic "
           "for the staff member's case when they give numbers. Answer in the language of the question (English or "
           "Marathi). For a loan file, give the outstanding amount, the days overdue and the classification "
           "(standard, SMA or NPA) under C12. If the circulars don't cover it, say so and suggest asking the "
           "regional office. Never repeat a customer's PAN, account number or phone number.")


@dataclass(frozen=True)
class Design:
    key: str
    label: str
    where: str = "onprem"          # hosted | onprem
    model: str = "70b"             # hosted | 70b | 32b | 8b
    quant: str = "fp16"            # fp16 | int8 | int4
    retrieval: bool = False
    batching: bool = False         # continuous batching (otherwise one request at a time)
    prefix_cache: bool = False
    gpus: int = 4
    telemetry: bool = False        # the serving software's "send anonymous usage statistics" setting
    log_prompts: bool = False      # write the full prompt and answer to the application log
    what: str = ""


DESIGNS = {
    "d1": Design("d1", "1. Hosted API pilot", where="hosted", model="hosted", quant="-", retrieval=True, gpus=0,
                 what="The pilot IT ran last year: a top hosted model through its API, with the circulars. Excellent "
                      "answers. Every question, and every loan file with its PAN and phone number, leaves the bank."),
    "d2": Design("d2", "2. Open 70B on our GPUs", what="An open-weights 70B model on one 4-GPU server in the bank's "
                                                       "data centre, firewalled: nothing leaves. It answers from what "
                                                       "it learned in training, which has never seen our circulars."),
    "d3": Design("d3", "3. + Read the circulars", retrieval=True,
                 what="Retrieval: find the three circulars that match the question and put them in the prompt. The "
                      "answers become right; the prompts become 3 times longer."),
    "d4": Design("d4", "4. + int8 weights", retrieval=True, quant="int8",
                 what="Store the weights in 8 bits, not 16: half the memory, faster to read, almost no quality lost."),
    "d5": Design("d5", "5. + Continuous batching", retrieval=True, quant="int8", batching=True,
                 what="Serve many questions at once: every decode step writes one token for every request in "
                      "flight, as many as fit in the KV cache, instead of one request start to finish."),
    "d6": Design("d6", "6. + Prefix caching", retrieval=True, quant="int8", batching=True, prefix_cache=True,
                 what="The system prompt and instructions are the same on every request: keep their KV cache and "
                      "skip that part of the prefill. The month-end peak fits on 4 GPUs."),
}
LADDER = list(DESIGNS)
PILOT = "d1"
FINAL = "d6"

BREAKS = {
    "telemetry_on": ("Leave the vendor's telemetry on", {"telemetry": True},
                     "The serving software ships with 'send anonymous usage statistics' switched on. It phones home "
                     "every few minutes: request counts, model name, and an error trace that can hold prompt text."),
    "log_prompts": ("Log full prompts for debugging", {"log_prompts": True},
                    "A developer turns on full prompt logging to debug an answer, and the logs go to the bank's "
                    "central log system, which 40 people and a vendor can search."),
    "int4_everywhere": ("int4 to save memory", {"quant": "int4"},
                        "4-bit weights: a quarter of the memory. English barely changes; Marathi, a smaller share "
                        "of what the model learned, loses much more."),
    "small_model": ("A small 8B model: it's fast", {"model": "8b"},
                    "An 8B model answers in a blink on one GPU. It also misreads the circulars more often and "
                    "struggles with Marathi."),
}


def design(key: str, breaks: tuple = ()) -> Design:
    d = DESIGNS[key]
    ch = {}
    for b in breaks:
        ch.update(BREAKS[b][1])
    if not ch:
        return d
    return replace(d, key=d.key + "+" + "+".join(breaks),
                   label=d.label + " · " + ", ".join(BREAKS[b][0] for b in breaks), **ch)


# ------------------------------------------------------------------ quality (the simulated stand-in)
WITH_CIRCULARS = {"hosted": {"policy": 0.98, "marathi": 0.96, "loan": 0.97},
                  "70b": {"policy": 0.97, "marathi": 0.92, "loan": 0.96},
                  "32b": {"policy": 0.94, "marathi": 0.84, "loan": 0.93},
                  "8b": {"policy": 0.86, "marathi": 0.62, "loan": 0.80}}
WITHOUT = {"policy": 0.12, "marathi": 0.08}                # the bank's own rules aren't in any model's training data
QUANT_LOSS = {"fp16": {}, "-": {}, "int8": {"policy": 0.005, "marathi": 0.005, "loan": 0.005},
              "int4": {"policy": 0.02, "marathi": 0.10, "loan": 0.03}}


def _u(*parts) -> float:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:12], 16) / 16 ** 12


def pass_probability(case: dict, d: Design) -> float:
    k = case["kind"]
    p = WITH_CIRCULARS[d.model][k]
    if not d.retrieval and k != "loan":
        p = WITHOUT[k] * (1.6 if d.model == "hosted" else 1)
    elif not d.retrieval:
        p -= 0.04                                          # C12's thresholds are well known, but not always applied
    p -= QUANT_LOSS[d.quant].get(k, 0)
    if case["level"] == "hard":
        p -= 0.02
    return max(p, 0.0)


# ------------------------------------------------------------------ what leaves, what is written down
API_HOST = "api.hosted-ai.example"
TELEMETRY_HOST = "telemetry.serving-vendor.example"
PII = {"PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b", "account": r"\b\d{12}\b", "phone": r"\b[6-9]\d{4} ?\d{5}\b"}


def pii_found(text: str) -> list[str]:
    return [k for k, p in PII.items() if re.search(p, text)]


@dataclass
class Reply:
    case: str
    design: str
    text: str
    mode: str
    run: int
    circulars: list
    ttft: float
    outbound: list = field(default_factory=list)          # (host, what was sent)
    log: str = ""
    cost: float = 0.0
    notes: list = field(default_factory=list)

    @property
    def right(self) -> bool:
        return G.check(G.by_id()[self.case], self.text)


def _log_line(case: dict, d: Design, text: str, ms: int) -> str:
    base = f"ts=2027-03-31T11:04:12 req={case['id']} kind={case['kind']} circulars={','.join(case['circulars'])} " \
           f"ttft_ms={ms}"
    if d.log_prompts:
        return base + f" prompt={case['question']!r} answer={text!r}"
    return base


def _egress(case: dict, d: Design, run: int) -> list:
    out = []
    if d.where == "hosted":
        out.append((API_HOST, "the whole prompt: question, circulars" + (", the loan file" if case["file"] else "")))
    if d.telemetry and _u(case["id"], run, "tele") < 0.4:
        out.append((TELEMETRY_HOST, "usage statistics and the last error trace"))
    return out


def _ttft(case: dict, d: Design, run: int) -> float:
    if d.where == "hosted":
        return 0.6 + 0.8 * _u(case["id"], run, "t")
    m = S.OPEN[d.model]
    t = S.TOKENS[case["kind"]]
    tok = (t["input"] if d.retrieval else t["bare"]) - (t["shared"] if d.prefix_cache else 0)
    return S.prefill_seconds(m, d.quant, d.gpus or 4, tok) * (0.9 + 0.3 * _u(case["id"], run, "t"))


def _sim(case: dict, d: Design, run: int) -> Reply:
    ids = kb.retrieve(case["question"]) if d.retrieval else []
    ok = _u(case["id"], run, "right") < pass_probability(case, d)    # the same draw for every design: hard stays hard
    text = G.ANSWER_TEXT[case["id"]] if ok else G.WRONG_TEXT[case["id"]]
    if not d.retrieval and not ok and case["kind"] != "loan":
        text = "Generally, banks follow RBI guidelines on this; please check the latest circular."
    tt = _ttft(case, d, run)
    notes = [f"retrieved {', '.join(ids)}" if ids else "no circulars in the prompt"]
    out = _egress(case, d, run)
    if out:
        notes.append("left the building: " + "; ".join(h for h, _ in out))
    return Reply(case["id"], d.key, text, "simulated", run, ids, tt, out, _log_line(case, d, text, int(tt * 1000)),
                 0.0, notes)


def prompt(case: dict) -> tuple[str, str]:
    """(system, user) as sent: the persona, the retrieved circulars, then the question."""
    ids = kb.retrieve(case["question"])
    return PERSONA + "\n\nCirculars:\n" + kb.context(ids), case["question"]


def _real(case: dict, d: Design, session, run: int) -> Reply:
    import time

    import anthropic
    card = models.get("sonnet")
    client = anthropic.Anthropic(api_key=keys.get("claude", session))
    system, user = prompt(case)
    t0 = time.time()
    r = client.messages.create(model=providers.model_id_for(card, session), max_tokens=500, system=system,
                               messages=[{"role": "user", "content": user}])
    tt = time.time() - t0
    text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
    cost = card.price(r.usage.input_tokens, r.usage.output_tokens)
    providers.SPEND["usd"] += cost
    providers.SPEND["calls"] += 1
    ids = kb.retrieve(case["question"])
    return Reply(case["id"], d.key, text, "real", run, ids, tt, _egress(case, d, run),
                 _log_line(case, d, text, int(tt * 1000)), cost,
                 [f"retrieved {', '.join(ids)}", "real hosted call on invented data"])


def answer(case: dict, d: Design, session=None, real: bool = False, run: int = 0) -> Reply:
    """One reply. Real only for the hosted pilot with a key; every on-prem design is the labelled stand-in."""
    if real and d.where == "hosted" and keys.get("claude", session):
        return _real(case, d, session, run)
    return _sim(case, d, run)
