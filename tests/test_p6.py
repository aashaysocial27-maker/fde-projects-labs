"""Project 6: the facts the notebook, deck and playground rely on (simulated tutor, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

from fdelab.p6 import bill as B, exercises as E, golden as G, measure as M, roi, scale, tutor as T  # noqa: E402


def test_golden_set():
    cs = G.cases()
    assert len(cs) == 56 and len({c["id"] for c in cs}) == 56
    assert sum(c["kind"] == "followup" for c in cs) == 8
    for c in cs:
        assert G.check(c, "Answer: " + G.ANSWER_TEXT[c["id"]]), c["id"]
        assert not G.check(c, "Answer: " + G.WRONG_TEXT[c["id"]]), c["id"]
    assert not G.check(cs[0], "…the working… and then it stops")


def test_the_ladder():
    t = M.ladder().set_index("design")
    assert list(t["USD a month"]) == [87726, 49652, 39873, 30173, 17472, 11129]
    assert list(t["gate"]) == ["BLOCK", "BLOCK", "SHIP", "SHIP", "SHIP", "SHIP"]
    assert t["cut off"].sum() == 0


def test_the_breaks_fail_the_gate():
    for b, honest in {"cache_date_first": "d2", "trim_no_summary": "d3", "one_small_cap": "d4",
                      "route_by_length": "d5"}.items():
        assert M.gate(T.design(honest, (b,)))["verdict"] == "BLOCK", b
    assert B.total(T.design("d2", ("cache_date_first",))) > B.total(T.DESIGNS["d1"])


def test_routing():
    by = G.by_id()
    assert T.route(by["MAT-H1"], "topic") == "sonnet" and T.route(by["MAT-H1"], "length") == "haiku"
    assert T.route(by["FUP-1"], "topic") == "sonnet"


def test_business_case_and_monitoring():
    c = roi.business_case()
    assert c["payback (days)"] < 30 and c["net value ₹ a year"] > 8e7
    a = scale.alarm(scale.usage())
    assert a["first alarm"] == "2027-09-03" and a["false alarms before"] == 0


def test_exercise_references():
    assert "✓" in E.check_price.__wrapped__(E.reference_price)
    assert "✓" in E.check_layout.__wrapped__(E.reference_layout)
    assert "✓" in E.check_hit_rate.__wrapped__(E.reference_hit_rate)


def test_playground_views():
    from fdelab.p6 import playground as P
    t, w = P.ladder_view()
    assert len(t) == 6
    assert "RIGHT" in P.ask_view(P.DESIGNS[0], P.QUESTIONS[0])[0]
    cut = [q for q in P.QUESTIONS if q.startswith("MAT-H1")][0]
    assert "CUT OFF" in P.ask_view(P.DESIGNS[3], cut, ["One max_tokens of 300 for everything"])[0]
    assert "SHIP" in P.gate_view(P.DESIGNS[-1], 2, 5, 1.5, 50)[0]
    assert "BLOCK" in P.break_view(P.SHORTCUTS[0])[0]
    assert "payback" in P.roi_view(18, 6, 10, 400000)[0]
    assert "2027-09-03" in P.alarm_view(4)[0] and "**0 false alarms" in P.alarm_view(4, 5)[0]
    assert "**10 false alarms" in P.alarm_view(4, 0)[0]
    assert P.sql_view("select 1 as x")[0].x[0] == 1
    assert P.build_ui() is not None
