"""Hardware and serving: will an open model on the bank's own GPUs answer fast enough at the month-end peak?

All on paper, with the numbers an FDE uses on a whiteboard (rounded, and labelled as such):
  * a GPU here is a generic 80 GB data-centre card: 2 TB/s memory bandwidth, about 400 TFLOP/s of fp16 compute;
  * weights take parameters × bytes per parameter (fp16 2, int8 1, int4 0.5);
  * the KV cache takes 2 (K and V) × layers × KV heads × head size × 2 bytes for every token of every request in flight;
  * writing a token (decode) reads all the weights once per step, so it is limited by memory bandwidth; reading the
    prompt (prefill) is limited by compute: about 2 × parameters FLOPs per token.
The queue is a small event simulation of an hour at the month-end peak (one question a second on average).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

GPU_GB = 80
GPU_BW = 2.0e12          # bytes a second
GPU_FLOPS = 400e12       # fp16, dense
BW_EFF = 0.6             # share of the bandwidth a real server gets
FLOP_EFF = 0.5           # share of the compute prefill really gets
RESERVED = 0.10          # memory kept back for activations and the framework
BYTES = {"fp16": 2.0, "int8": 1.0, "int4": 0.5}
PREFILL_SPEEDUP = {"fp16": 1.0, "int8": 1.6, "int4": 1.0}    # int8 runs on int8 tensor cores; int4 is unpacked to fp16


@dataclass(frozen=True)
class OpenModel:
    key: str
    label: str
    params: float
    layers: int
    kv_heads: int = 8
    head_dim: int = 128


OPEN = {
    "8b": OpenModel("8b", "Open 8B", 8e9, 32),
    "32b": OpenModel("32b", "Open 32B", 32e9, 64),
    "70b": OpenModel("70b", "Open 70B", 70e9, 80),
}

# The traffic: a question mix and how many tokens each kind reads and writes.
#   input   with retrieval: the persona and rules, three circulars, the question (a loan file is long by itself)
#   bare    without retrieval: no circulars
#   shared  the part that is the same on every request of that kind (system prompt and instructions): what prefix
#           caching keeps
MIX = {"policy": 0.60, "marathi": 0.25, "loan": 0.15}
TOKENS = {"policy": {"input": 4500, "bare": 1500, "shared": 2600, "output": 250},
          "marathi": {"input": 4800, "bare": 1700, "shared": 2600, "output": 300},
          "loan": {"input": 7000, "bare": 6000, "shared": 3900, "output": 400}}
PEAK_PER_SECOND = 1.0    # the last working day of the month, 11:00-12:00: about 3,600 questions in the hour
NORMAL_PER_SECOND = 0.35


def weights_gb(m: OpenModel, quant: str) -> float:
    return m.params * BYTES[quant] / 1e9


def kv_bytes_per_token(m: OpenModel, kv_bytes: float = 2.0) -> int:
    """K and V, for every layer, for every KV head: what one token of context costs in GPU memory."""
    return int(2 * m.layers * m.kv_heads * m.head_dim * kv_bytes)


def memory(m: OpenModel, quant: str, gpus: int) -> dict:
    total = gpus * GPU_GB
    w = weights_gb(m, quant)
    free = total * (1 - RESERVED) - w
    per_req = kv_bytes_per_token(m) * avg_context() / 1e9
    return {"GPU memory GB": total, "weights GB": round(w, 1), "free for KV cache GB": round(max(free, 0), 1),
            "KV per request GB": round(per_req, 2), "requests in flight": max(int(free / per_req), 0) if free > 0 else 0,
            "fits": free > per_req}


def avg_context() -> float:
    return sum(MIX[k] * (TOKENS[k]["input"] + TOKENS[k]["output"]) for k in MIX)


def step_seconds(m: OpenModel, quant: str, gpus: int, batch: int = 1, context: float | None = None) -> float:
    """One decode step: read every weight once, plus the KV cache of every request in the batch."""
    context = context or avg_context()
    bytes_read = m.params * BYTES[quant] + batch * kv_bytes_per_token(m) * context
    return bytes_read / (gpus * GPU_BW * BW_EFF)


def prefill_seconds(m: OpenModel, quant: str, gpus: int, tokens: float) -> float:
    return tokens * 2 * m.params / (gpus * GPU_FLOPS * FLOP_EFF * PREFILL_SPEEDUP[quant])


def simulate(m: OpenModel, quant: str, gpus: int, retrieval: bool = True, batching: bool = False,
             prefix_cache: bool = False, per_second: float = PEAK_PER_SECOND, seconds: int = 3600,
             seed: int = 7) -> pd.DataFrame:
    """An hour of questions. Returns one row per request: kind, wait, first-token time, total time.

    Without continuous batching the server takes one request at a time (prefill, then every output token).
    With it, prefill runs one request at a time and decoding requests share each step, up to the KV-cache limit.
    """
    rng = np.random.default_rng(seed)
    n = rng.poisson(per_second * seconds)
    arrive = np.sort(rng.uniform(0, seconds, n))
    kinds = rng.choice(list(MIX), n, p=list(MIX.values()))
    mem = memory(m, quant, gpus)
    slots = max(mem["requests in flight"], 1)
    rows = []
    if not mem["fits"]:
        return pd.DataFrame([{"kind": k, "arrive": a, "ttft": math.inf, "total": math.inf}
                             for k, a in zip(kinds, arrive)])
    free_at = 0.0                                    # when the prefill line (or the whole server) is next free
    in_flight: list[float] = []                      # finish times of requests decoding
    for a, k in zip(arrive, kinds):
        t = TOKENS[k]
        tok = t["input"] if retrieval else t["bare"]
        if prefix_cache:
            tok -= t["shared"] if retrieval else min(t["shared"], tok * 0.5)
        pf = prefill_seconds(m, quant, gpus, tok)
        if not batching:
            start = max(a, free_at)
            first = start + pf + step_seconds(m, quant, gpus, 1)
            done = first + t["output"] * step_seconds(m, quant, gpus, 1)
            free_at = done
        else:
            start = max(a, free_at)
            in_flight = [f for f in in_flight if f > start]
            if len(in_flight) >= slots:              # no room in the KV cache: wait for one to finish
                start = max(start, sorted(in_flight)[len(in_flight) - slots])
                in_flight = [f for f in in_flight if f > start]
            busy = len(in_flight)
            pf *= 1 + 0.6 * min(busy / 8, 1)        # prefill shares the GPUs with the decode steps
            first = start + pf
            free_at = first
            done = first + t["output"] * step_seconds(m, quant, gpus, busy + 1)
            in_flight.append(done)
        rows.append({"kind": k, "arrive": a, "ttft": first - a, "total": done - a})
    return pd.DataFrame(rows)


def latency(m: OpenModel, quant: str, gpus: int, **kw) -> dict:
    df = simulate(m, quant, gpus, **kw)
    ttft = df["ttft"]
    if not np.isfinite(ttft).all():
        return {"first token p50 s": math.inf, "first token p95 s": math.inf, "answer p95 s": math.inf,
                "questions": len(df)}
    return {"first token p50 s": round(float(ttft.quantile(0.5)), 2),
            "first token p95 s": round(float(ttft.quantile(0.95)), 2),
            "answer p95 s": round(float(df["total"].quantile(0.95)), 1), "questions": len(df)}


def gpus_needed(m: OpenModel, quant: str, target_p95: float = 3.0, most: int = 160, **kw) -> int | None:
    """The fewest GPUs that keep first-token p95 at the peak under target (whole servers of tensor parallelism are
    replaced by more copies past 8 GPUs: copies × 8)."""
    for g in (1, 2, 4, 8):
        if latency(m, quant, g, **kw)["first token p95 s"] <= target_p95:
            return g
    per_second = kw.pop("per_second", PEAK_PER_SECOND)
    for copies in range(2, most // 8 + 1):
        if latency(m, quant, 8, per_second=per_second / copies, **kw)["first token p95 s"] <= target_p95:
            return 8 * copies
    return None
