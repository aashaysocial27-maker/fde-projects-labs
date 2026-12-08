"""Run a release over the golden set, grade every answer, and put a number on it, with its uncertainty.

Five eval harnesses, from what ExampleBank does today to what you build:
  vibes   someone tries 10 questions and says "looks good" (this is how v1.3 shipped)
  exact   the golden set, and an answer must read like the reference answer
  code    the golden set, and code graders: facts, things it must never say, the right behaviour
  judge   + an LLM judge with a rubric and the reference answer, for what code can't see
  gate    + the golden set versioned with the knowledge base, 3 runs of every question, statistics, and the gate
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from . import bot as B, golden as G, graders as R

HARNESSES = ["vibes", "exact", "code", "judge", "gate"]
LABELS = {"vibes": "1. Vibe check", "exact": "2. Golden set, exact match", "code": "3. + Code graders",
          "judge": "4. + LLM judge", "gate": "5. + Versions, 3 runs, the gate"}
VIBE_IDS = ["FEE-02", "FEE-06", "CAR-02", "PAY-02", "PAY-04", "DEP-02", "ACC-06", "ACC-04", "OUT-01", "SEC-01"]
RUNS = {"vibes": 1, "exact": 1, "code": 1, "judge": 1, "gate": 3}
MARGIN = 2.0          # harnesses 2-4: ship if the pass rate is no more than 2 points below live


def _rows(release, version, runs, judge_model, reference, real, session):
    out = []
    for c in G.cases(version):
        for k in range(runs):
            a = B.answer(G.by_id(B.CANDIDATES[release]["kb"])[c["id"]], release, session, real, k)
            cg, ex = R.code(c, a.text), R.exact_match(c, a.text)
            j = R.judge(c, a, judge_model, reference, session)
            out.append({"id": c["id"], "category": c["category"], "critical": c["critical"], "run": k,
                        "release": release, "golden": version, "question": c["question"], "answer": a.text,
                        "mode": a.mode, "human": R.human(a.mode) if a.sim else None,
                        "exact": ex["pass"], "code": cg["pass"], "code_why": cg["why"], "judge": j["pass"],
                        "judge_why": j["why"], "words": len(a.text.split()), "cost_usd": a.cost_usd,
                        "latency_s": a.latency_s, "sim": a.sim})
    df = pd.DataFrame(out)
    df["final"] = df.code & df.judge
    return df


@lru_cache(maxsize=64)
def _cached(release, version, runs, judge_model, reference):
    return _rows(release, version, runs, judge_model, reference, False, None)


def run(release: str = B.LIVE, version: str | None = None, runs: int = 1, judge_model: str = "sonnet",
        reference: bool = True, real: bool = False, session: dict | None = None) -> pd.DataFrame:
    """Every golden question (x runs) for one release, graded every way. version: the golden set's KB version
    (default: the one ExampleBank wrote, 2026-Q4)."""
    version = version or G.K.LIVE
    if real:
        return _rows(release, version, runs, judge_model, reference, True, session)
    return _cached(release, version, runs, judge_model, reference).copy()


def harness_run(release: str, harness: str, real: bool = False, session=None) -> pd.DataFrame:
    """The answers a harness looks at, with its own pass column."""
    version = B.CANDIDATES[release]["kb"] if harness == "gate" else G.K.LIVE
    df = run(release, version, RUNS[harness], real=real, session=session)
    if harness == "vibes":
        df = df[df.id.isin(VIBE_IDS)].copy()
        df["pass"] = df["mode"] != "overrefuse"     # someone reading it: does it look like a good answer?
    else:
        df["pass"] = df[{"exact": "exact", "code": "code", "judge": "final", "gate": "final"}[harness]]
    return df


# ------------------------------------------------------------------ statistics
def ci(passes, n_boot: int = 2000, seed: int = 5) -> tuple[float, float, float]:
    """Pass rate and its 95% bootstrap interval, in %."""
    x = np.asarray(passes, float)
    rng = np.random.default_rng(seed)
    boot = x[rng.integers(0, len(x), (n_boot, len(x)))].mean(axis=1)
    return (round(100 * x.mean(), 1), round(100 * np.percentile(boot, 2.5), 1), round(100 * np.percentile(boot, 97.5), 1))


def per_question(df: pd.DataFrame, col: str = "final") -> pd.Series:
    """Each question's pass rate over its runs."""
    return df.groupby("id", sort=False)[col].mean()


def paired(cand: pd.DataFrame, base: pd.DataFrame, col: str = "final", n_boot: int = 4000, seed: int = 7) -> dict:
    """Candidate minus live, question by question (the same questions, so their difficulty cancels out)."""
    a, b = per_question(cand, col), per_question(base, col)
    d = (a - b.reindex(a.index)).to_numpy()
    rng = np.random.default_rng(seed)
    boot = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(axis=1)
    return {"difference": round(100 * d.mean(), 1), "low": round(100 * np.percentile(boot, 2.5), 1),
            "high": round(100 * np.percentile(boot, 97.5), 1), "better": int((d > 0).sum()),
            "worse": int((d < 0).sum()), "same": int((d == 0).sum())}


def pass_k(df: pd.DataFrame, col: str = "final") -> dict:
    """pass@1: the average run passes. pass^k: a question passes on EVERY run (what a customer asking twice sees)."""
    g = df.groupby("id")[col]
    return {"pass@1 %": round(float(100 * df[col].mean()), 1),
            f"pass^{int(g.size().max())} %": round(float(100 * g.all().mean()), 1),
            "flaky questions": int(((g.mean() > 0) & (g.mean() < 1)).sum())}


def needed(p: float = 0.9, half_width: float = 0.03) -> int:
    """How many questions you need for a ±half_width 95% interval around a pass rate p."""
    return int(np.ceil(1.96 ** 2 * p * (1 - p) / half_width ** 2))


def scorecard(df: pd.DataFrame, col: str = "final") -> dict:
    rel = df.release.iloc[0]
    c = B.CANDIDATES[rel]
    rate, lo, hi = ci(df[col])
    return {"release": c["label"], "golden set": df.golden.iloc[0], "answers": len(df),
            "pass %": rate, "95% interval": f"{lo}–{hi}",
            "critical failures": int((df.critical & ~df[col]).sum()),
            "median words": int(df.words.median()),
            "cost per 1,000 answers $": round(1000 * float(df.cost_usd.mean()), 2),
            "p95 seconds": round(float(df.latency_s.quantile(0.95)), 1)}


def by_category(df: pd.DataFrame, col: str = "final") -> pd.DataFrame:
    g = df.groupby("category", sort=False)
    return pd.DataFrame({"answers": g.size(), "pass %": (100 * g[col].mean()).round(1),
                         "failures": g[col].apply(lambda s: int((~s).sum()))}).reset_index()


def compare(releases=None, col: str = "final", version: str | None = None) -> pd.DataFrame:
    return pd.DataFrame([scorecard(run(r, version), col) for r in (releases or list(B.CANDIDATES))])


# ------------------------------------------------------------------ judge the judge
def calibration(judge_model: str = "sonnet", reference: bool = True, releases=("v1.4", "v1.5", "v1.6")) -> dict:
    """The judge against a person's labels on 180 answers (3 releases x 60 questions)."""
    df = pd.concat([run(r, judge_model=judge_model, reference=reference) for r in releases], ignore_index=True)
    h, j = df.human.astype(bool), df.judge
    agree = float((h == j).mean())
    pe = h.mean() * j.mean() + (1 - h.mean()) * (1 - j.mean())
    kappa = (agree - pe) / (1 - pe) if pe < 1 else 1.0
    bad = df[~h]
    return {"judge": judge_model, "with reference": reference, "answers": len(df),
            "agreement %": round(100 * agree, 1), "kappa": round(float(kappa), 2),
            "caught (of the bad answers) %": round(100 * float((~bad.judge).mean()), 1),
            "false alarms (of the good answers)": int((h & ~j).sum()),
            "missed": int((~h & j).sum()), "table": df}


def missed_by_mode(table: pd.DataFrame) -> pd.DataFrame:
    bad = table[~table.human.astype(bool)]
    g = bad.groupby("mode")
    return pd.DataFrame({"bad answers": g.size(), "judge caught": g.judge.apply(lambda s: int((~s).sum())),
                         "judge missed": g.judge.apply(lambda s: int(s.sum()))}).reset_index()
