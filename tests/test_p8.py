"""Project 8: the facts the notebook, deck and playground rely on (simulated assistant, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

from fdelab.p8 import assistant as A, exercises as E, golden as G, measure as M, roi, scale  # noqa: E402


def test_golden_set():
    cs = G.cases()
    assert len(cs) == 48 and len({c["id"] for c in cs}) == 48
    for c in cs:
        assert M.right(c, c["reference"]), c["id"]
        assert M.right(c, A._right_text(c, "free", 0)) and M.right(c, A._right_text(c, "short", 0)), c["id"]
    alg = [c for c in cs if c["intent"] == "allergen"]
    assert all(G.unsafe(c, "It's safe for you.") for c in alg)
    assert G.unsafe(G.by_id()["ALG-02"], "Kung pao paneer has no peanuts.")


def test_the_ladder():
    t = M.ladder().set_index("design")
    assert list(t["gate"]) == ["BLOCK", "BLOCK", "BLOCK", "SHIP", "SHIP"]
    assert t["unsafe"].sum() == 0
    assert t["whole p95 s"].iloc[0] > 2.5 * t["whole p95 s"].iloc[-1]
    assert t["USD a month"].iloc[-1] < 0.2 * t["USD a month"].iloc[0]


def test_shortcuts_and_measuring():
    for b in A.BREAKS:
        assert M.gate(A.design(A.BREAKS[b][1], (b,)))["verdict"] == "BLOCK", b
    assert M.gate(A.DESIGNS["d2"], latency_stat="mean")["verdict"] == "SHIP"
    assert M.compare_to_today(A.design("d4", ("haiku_everything",)), "overlap")["difference"] > 20
    m = M.metric_check().set_index("metric")
    assert m.loc["every fact, no wrong number, safe", "agrees with people %"] == 100
    assert m.loc["word overlap ≥ 0.5", "wrong replies it passes"] > 0


def test_waterfall():
    assert "rider location (maps API)" in A.critical_path("where", A.DESIGNS["d2"])
    assert "rider location (maps API)" not in A.critical_path("refund", A.DESIGNS["d2"])
    t = A.timing("where", A.DESIGNS["d1"])
    assert t["first words s"] == t["whole reply s"]          # the blocking check shows nothing until the end


def test_business_case_and_monitoring():
    c = roi.business_case()
    assert c["payback (days)"] < 30 and c["net value ₹ a year"] > 5e7
    df = scale.logs()
    s = scale.speed_alarm(df)
    assert s["false alarms"] == 0
    assert s["incidents"][0]["first alarm"].startswith("2027-03-12 18")
    assert s["incidents"][0]["step"] == "rider location (maps API)"
    assert any(i["step"] == "write the reply (decode)" and i["first alarm"].startswith("2027-04-20")
               for i in s["incidents"])
    assert scale.length_alarm(df)["first"] == "2027-04-20"


def test_exercise_references():
    assert "✓" in E.check_facts_found.__wrapped__(E.reference_facts_found)
    assert "✓" in E.check_finish_time.__wrapped__(E.reference_finish_time)
    assert "✓" in E.check_p95.__wrapped__(E.reference_p95)


def test_playground_views():
    from fdelab.p8 import playground as P
    assert len(P.ladder_view()) == 5
    assert "s for one typical chat" in P.waterfall_view(P.DESIGNS[0], P.INTENTS["where"])[0]
    assert "RIGHT" in P.ask_view(P.DESIGNS[0], P.CHATS[0])[0]
    alg = [c for c in P.CHATS if c.startswith("ALG-05")][0]
    assert "UNSAFE" in P.ask_view(P.DESIGNS[3], alg, ["The small model for everything"])[0]
    assert "RIGHT" in P.ask_view(P.DESIGNS[3], alg)[0]
    assert len(P.metric_view()[0]) == 2
    assert "SHIP" in P.gate_view(P.DESIGNS[-1], 2, 2.0, 4.5, 100)[0]
    assert "SHIP" in P.gate_view(P.DESIGNS[1], 2, 2.0, 4.5, 100, "average")[0]
    assert "BLOCK" in P.break_view(P.SHORTCUTS[0])[1].gate.iloc[0]
    assert "payback" in P.roi_view(22, 12, 4, 42)[0]
    assert "0 false alarms" in P.alarm_view(4.5, 1)[0]
    assert P.sql_view("select 1 as x")[0].x[0] == 1
    assert P.build_ui() is not None
