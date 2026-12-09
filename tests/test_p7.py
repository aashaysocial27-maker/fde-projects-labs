"""Project 7: the facts the notebook, deck and playground rely on (simulated assistant, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

from fdelab.p7 import assistant as A, exercises as E, golden as G, kb, measure as M, roi, scale, serve as S  # noqa: E402


def test_golden_set():
    cs = G.cases()
    assert len(cs) == 60 and len({c["id"] for c in cs}) == 60
    assert [sum(c["kind"] == k for c in cs) for k in G.KINDS] == [30, 15, 15]
    for c in cs:
        assert G.check(c, G.ANSWER_TEXT[c["id"]]), c["id"]
        assert not G.check(c, G.WRONG_TEXT[c["id"]]), c["id"]
    assert G.check(G.by_id()["MAR-02"], "₹९०,०००")              # Devanagari digits count
    assert G.classify(90) == "SMA" and G.classify(91) == "NPA" and G.classify(30) == "standard"


def test_retrieval_finds_the_circular():
    for c in G.cases():
        assert kb.retrieve(c["question"])[0] == c["circulars"][0], c["id"]


def test_the_ladder():
    t = M.ladder()
    assert list(t["gate"]) == ["BLOCK"] * 5 + ["SHIP"]
    assert t["leaves the bank"].iloc[0] == 180 and t["leaves the bank"].iloc[1:].sum() == 0
    fails = {k: M.gate(A.DESIGNS[k])["failed"] for k in A.LADDER}
    assert fails["d1"] == ["Connections out of the data centre"]
    assert any("points" in f for f in fails["d2"])
    assert all(not any("points" in f for f in fails[k]) for k in ("d3", "d4", "d5", "d6"))
    assert M.serving(A.DESIGNS["d5"])["GPUs needed"] == 8 and M.serving(A.DESIGNS["d6"])["GPUs needed"] == 4


def test_the_breaks_fail_the_gate():
    for b in A.BREAKS:
        assert M.gate(A.design("d6", (b,)))["verdict"] == "BLOCK", b
    assert M.run(A.design("d6", ("log_prompts",)))["pii in log"].sum() == 45     # 15 loan files × 3 runs


def test_serving_maths():
    m = S.OPEN["70b"]
    assert S.kv_bytes_per_token(m) == 327_680
    assert S.memory(m, "fp16", 1)["fits"] is False and S.memory(m, "int8", 4)["requests in flight"] > 100


def test_year_and_business_case():
    y = scale.logs()
    al = scale.alarms(y).set_index("alarm")
    assert al.loc["Egress: any blocked connection out", "hours to notice"] == 0
    assert al.loc["Hardware: fewer than 4 GPUs up", "hours to notice"] == 0
    assert (y[y.p95_s > 3].gpus_up == 2).all()
    c = roi.business_case()
    assert 10 < c["payback (months)"] < 18 and c["on-prem ÷ hosted"] > 5
    assert roi.oversized()["payback (months)"] > c["payback (months)"]


def test_exercise_references():
    assert "✓" in E.check_kv.__wrapped__(E.reference_kv)
    assert "✓" in E.check_slots.__wrapped__(E.reference_slots)
    assert "✓" in E.check_redact.__wrapped__(E.reference_redact)


def test_playground_views():
    from fdelab.p7 import playground as P
    assert len(P.ladder_view()) == 6
    h, ans, ctx, out, log, want = P.ask_view(P.DESIGNS[0], P.QUESTIONS[45])
    assert "api.hosted-ai" in out.to_string()
    h, ans, ctx, out, log, want = P.ask_view(P.DESIGNS[-1], P.QUESTIONS[45], ["Log full prompts for debugging"])
    assert "customer data" in log and "nothing left" in out.to_string()
    assert "SHIP" in P.gate_view(P.DESIGNS[-1], 3, 8, 3, 4)[0]
    assert "BLOCK" in P.break_view(P.SHORTCUTS[0])[0]
    assert "First token" in P.hardware_view(P.MODELS[-1], "int8", 4, True, True, 1.0)[0]
    assert "payback" in P.roi_view(4, 450, 180, 36)[0]
    assert len(P.alarms_view()[1]) == 4
    P.build_ui()
