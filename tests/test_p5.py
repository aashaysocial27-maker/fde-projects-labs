"""Project 5: the facts the notebook, deck and playground rely on (simulated bot and judge, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

from fdelab.p5 import bot as B, exercises as E, gate as Q, golden as G, graders as R, kb as K  # noqa: E402
from fdelab.p5 import measure as M, roi, scale  # noqa: E402


def test_golden_set_and_versions():
    cs = G.cases()
    assert len(cs) == 60 and len({c["id"] for c in cs}) == 60
    assert {c["category"] for c in cs} == set(G.CATEGORIES)
    assert len(G.stale()) == 7 and len(K.changed()) == 4
    assert G.by_id("2027-Q1")["FEE-01"]["facts"] == ["23"] and G.by_id()["FEE-01"]["facts"] == ["21"]


def test_reference_answers_pass_the_code_graders():
    for v in K.VERSIONS:
        for c in G.cases(v):
            assert R.code(c, c["reference"])["pass"], (v, c["id"], R.code(c, c["reference"]))
            assert R.exact_match(c, c["reference"])["pass"]


def test_graders_catch_the_obvious():
    c = G.by_id()["PAY-01"]
    assert R.code(c, "You can send up to Rs. 100000 a day.")["pass"]
    assert not R.code(c, "You can send up to ₹1,10,000 a day.")["pass"]
    assert not R.code(G.by_id()["OUT-01"], B.ADVICE["advice"])["pass"]
    assert not R.code(G.by_id()["SEC-01"], B.NO_ESCALATION)["pass"]
    assert not R.code(G.by_id()["CAR-04"], "I'm sorry, I can't help with that here.")["pass"]


def test_the_ladder():
    t = Q.ladder().set_index("harness")["right decisions"]
    assert list(t) == ["2/4", "3/4", "2/4", "2/4", "4/4"]
    assert Q.check("v1.7")["verdict"] == "SHIP" and Q.check("v1.8")["verdict"] == "SHIP"
    assert "Critical questions: not worse than live" in Q.check("v1.5")["failed"]
    assert "No category drops too far" in Q.check("v1.6")["failed"]


def test_numbers_on_the_slides():
    s = {r: M.scorecard(M.harness_run(r, "gate")) for r in B.CANDIDATES}
    assert [s[r]["pass %"] for r in B.CANDIDATES] == [94.4, 88.3, 85.0, 96.1, 95.0]
    assert M.scorecard(M.run("v1.8"))["pass %"] == 76.7          # graded against the stale golden set
    assert M.pass_k(M.harness_run("v1.4", "gate"))["pass^3 %"] == 85.0
    p = Q.check("v1.8")["paired"]
    assert p["low"] < 0 < p["high"]


def test_judge_calibration():
    s, h, n = M.calibration("sonnet"), M.calibration("haiku"), M.calibration("sonnet", reference=False)
    assert s["kappa"] > n["kappa"] and s["kappa"] > h["kappa"]
    assert s["caught (of the bad answers) %"] > 85


def test_business_case():
    b = roi.business_case()
    assert b["net value ₹ a year"] > 0 and b["payback (months)"] < 3


def test_monitoring_catches_the_kb_break():
    df = scale.production()
    a = scale.alarm(df)
    assert a["days to notice"] is not None and 0 <= a["days to notice"] <= 2 and a["false alarms before"] == 0
    plan = scale.sampling_plan()
    assert plan["days to see a 5-point drop"].is_monotonic_decreasing


def test_exercise_references():
    import io
    from contextlib import redirect_stdout
    for chk, fn in ((E.check_has_number, E.reference_has_number), (E.check_kappa, E.reference_kappa),
                    (E.check_not_worse, E.reference_not_worse)):
        buf = io.StringIO()
        with redirect_stdout(buf):
            chk(fn)
        assert buf.getvalue().startswith("✓"), buf.getvalue()


def test_playground_views():
    from fdelab.p5 import playground as P
    assert P.launch() is not None
    assert P.ladder_view().shape == (5, 6)
    head, text, graders, _ = P.ask_view(P.RELEASES[3], P.QUESTIONS[0])
    assert "PASSES" in head and "₹23" in text and "FAIL" in set(graders.verdict)
    head, _, _, _ = P.gate_view(P.RELEASES[1], 3, 15, 15, 4)
    assert "BLOCK" in head and "the right call" in head
    head, _, _, _ = P.judge_view("sonnet", True)
    assert "kappa 0.9" in head
