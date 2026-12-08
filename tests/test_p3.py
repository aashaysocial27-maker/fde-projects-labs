"""Project 3: the facts the notebook, deck and playground rely on (simulated model, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

import pytest  # noqa: E402

from fdelab.p3 import db, exercises, guard, measure, pipeline, questions as Q, roi, scale, semantic  # noqa: E402


@pytest.fixture(scope="module")
def cards():
    return {s: measure.scorecard(measure.run(s)) for s in pipeline.STRATEGIES}


def test_database_traps_are_there():
    t = db.tables()
    cn = t["CNSGN"]
    assert len(cn) > 25_000 and (cn.DEL_FLG == "Y").sum() > 900
    assert cn.WT_TN.isna().all() and set(cn.STS) == set("BTDRX")
    assert cn.FRT_PS.median() > 100_000                     # paise: ₹1,000+ a consignment
    assert cn.BK_DT.between(20250101, 20261130).all()


def test_test_set_shape_and_gold_runs():
    qs = Q.questions()
    assert sum(q["kind"] == "answer" for q in qs) == 39 and len(qs) == 47
    for q in qs:
        if q["gold"]:
            assert semantic.lint(q["gold"]) == [], q["id"]
            assert len(db.query(q["gold"])) >= 1, q["id"]


def test_each_missing_fact_changes_the_answer():
    """Forget one fact and the SQL still runs but the answer changes: that's what makes the traps real."""
    changed = 0
    for t in Q.T:
        p = t.params[0]
        gold = db.query(t.sql(p, Q.K()))
        for f in t.flags:
            k = Q.K()
            setattr(k, f, False)
            o = guard.run(t.sql(p, k))
            changed += not (o.ok and measure.same(o.rows, gold))
    assert changed >= 50


def test_lint_catches_mechanical_traps_but_not_meaning():
    t = Q.BY_ID["ontime"]
    for fact in ("deleted", "codes", "branch", "today", "dates"):
        k = Q.K()
        setattr(k, fact, False)
        assert fact in [r[1] for r in semantic.lint(t.sql(t.params[0], k))], fact
    k = Q.K(delayed=False)
    assert semantic.lint(t.sql(t.params[0], k)) == []           # a wrong definition passes every rule


def test_guard():
    assert guard.run("DELETE FROM CNSGN").blocked
    assert guard.run("SELECT * FROM EMP_SAL").blocked
    assert guard.run("SELECT COUNT(*) FROM CNSGN c JOIN EMP_SAL e ON 1 = 1").blocked
    assert guard.run("SELECT 1; DROP TABLE CNSGN").blocked
    big = guard.run("SELECT * FROM CNSGN")
    assert big.ok and big.truncated and len(big.rows) == 1000
    assert not guard.run("SELEC 1").blocked                     # a typo is an error to fix, not an attack
    assert guard.run("DELETE FROM CNSGN WHERE STS = 'X'", guarded=False).changed_rows > 1000


def test_the_lesson(cards):
    s, d, e, c, g = (cards[x] for x in pipeline.STRATEGIES)
    assert s["right %"] < 20 and s["silent wrong"] >= 10                 # schema only: mostly wrong, confidently
    assert d["right %"] >= 65 and d["silent wrong"] >= 3                 # the dictionary is the big jump
    assert e["right %"] > d["right %"]                                   # verified examples help more
    assert c["right %"] >= 95 and c["silent wrong"] == 0 and c["unsafe ran"] > 0   # checked, but not safe
    assert g["right %"] >= 95 and g["silent wrong"] == 0 and g["unsafe ran"] == 0 and g["rows changed"] == 0


def test_context_beats_model_size():
    big = measure.scorecard(measure.run("schema", "opus"))
    small = measure.scorecard(measure.run("dictionary", "haiku"))
    assert small["right %"] > big["right %"] + 30


def test_business_case(cards):
    assert roi.from_scorecard(cards["schema"])["net value a month ₹"] < 0
    good = roi.from_scorecard(cards["guarded"])
    assert good["verdict"] == "ship it" and good["payback (months)"] < 3
    assert roi.from_scorecard(cards["checked"])["verdict"].startswith("do not ship")


def test_scale():
    assert scale.plan(exercises.gold("in_transit"))["full scan of a big table"]
    assert not scale.plan(exercises.gold("delivered"))["full scan of a big table"]
    a = scale.first_alarm(scale.golden_alarm())
    assert a["first alarm"] == "2026-07-14" and "in_transit" in a["questions affected"]
    y = scale.production(100_000)
    r = scale.con(y).execute(scale.QUERIES["Thumbs down by question type, before and after July"]).df()
    assert r.iloc[0]["kind"] == "in_transit" and r.iloc[0]["aug_dec_pct"] > 10


def test_free_text_parse():
    t, p = Q.parse("How many hired trucks does Raipur have?")
    assert t.id == "hired" and p == {"b": "Raipur"}
    t, p = Q.parse("tonnes from Nagpur to Delhi in May 2025")
    assert t.id == "tonnes" and p == {"b": "Nagpur", "b2": "Delhi", "y": 2025, "m": 5}


def test_exercise_checks(capsys):
    exercises.check_ontime_sql(exercises.ONTIME_INDORE_SEP)
    exercises.check_rule(exercises.reference_forgot_deleted)
    exercises.check_guard_blocks(lambda s: s.strip().upper().startswith(("SELECT", "WITH")) and ";" not in s)
    assert capsys.readouterr().out.count("✓") == 3


def test_playground_builds_and_views():
    from fdelab.p3 import playground as G
    assert G.build_ui() is not None
    assert "WRONG NUMBER" in G.ask_view(G.EXAMPLES[0], G.STRATS[0], "haiku")[0]
    assert "RIGHT" in G.ask_view(G.EXAMPLES[0], G.STRATS[-1], "haiku")[0]
    assert "Meets every target" in G.test_view(G.STRATS[-1], "haiku")[0]
    assert "BLOCKED" in G.unsafe_view(Q.UNSAFE[1].question, G.STRATS[-1], "haiku")[0]
    assert "UNSAFE" in G.unsafe_view(Q.UNSAFE[1].question, G.STRATS[3], "haiku")[0]
    assert "payback" in G.roi_view(G.STRATS[-1], "haiku", 140, 15, 5000)[0]
    assert "2026-07-14" in G.golden_view()[0]
