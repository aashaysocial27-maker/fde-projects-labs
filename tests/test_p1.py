"""Project 1: the facts the notebook, deck and playground rely on (simulated model, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

import pytest  # noqa: E402

from fdelab import quiz  # noqa: E402
from fdelab.p1 import baseline, checks as C, domain, erp, extract as X, ingest, measure, roi, scale, schema  # noqa: E402
from fdelab.p1 import exercises, pipeline as P  # noqa: E402


def test_gstin_checksum_known_value():
    assert domain.gstin_checksum("27AAPFU0939F1Z") == "V"
    assert domain.gstin_valid(domain.BUYER_GSTIN)
    assert all(domain.gstin_valid(s.gstin) for s in domain.SUPPLIERS)


def test_inbox_mix():
    m = ingest.meta()
    assert len(m) == 60
    fmts = [v["format"] for v in m.values()]
    assert fmts.count("digital PDF") == 29 and fmts.count("scanned PDF") == 25 and fmts.count("phone photo") == 6
    assert sum(1 for d in ingest.ids() if not ingest.text_layer(d)) == 31


def test_truth_fits_schema():
    for d, t in ingest.truth().items():
        inv, err = schema.parse(t)
        assert inv is not None, (d, err)


def test_regex_baseline():
    rows = baseline.score_all()
    assert sum(r["usable"] for r in rows if r["format"] == "digital PDF") == 13
    assert sum(r["usable"] for r in rows if r["format"] != "digital PDF") == 0


def test_checks_catch_traps():
    T = ingest.truth()
    assert not C.total_matches(T["INV-045"]).ok
    assert not C.gstin_ok(T["INV-047"]).ok
    assert not C.tax_type(T["INV-048"]).ok
    assert not C.is_invoice(T["INV-057"]).ok
    assert all(c.ok for c in C.run_all(T["INV-001"]))


@pytest.fixture(scope="module")
def cascade():
    return P.run_inbox("haiku", "cascade", real=False)


def test_cascade_meets_targets(cascade):
    s = measure.summary(cascade)
    assert s["auto (no person) %"] >= 70
    assert s["escaped errors"] == 0
    assert s["model cost per invoice $"] * roi.USD_INR <= 1.0


def test_haiku_one_reading_escapes():
    s = measure.summary(P.run_inbox("haiku", real=False))
    assert s["escaped errors"] > 0


def test_duplicates_rejected(cascade):
    routes = {r.doc_id: r.route for r in cascade}
    assert routes["INV-059"] == routes["INV-060"] == "reject"


def test_roi(cascade):
    case = roi.from_summary(measure.summary(cascade))
    assert case["saving a month ₹"] > 0 and case["payback (months)"] < 12


def test_erp_idempotent(cascade):
    csv = erp.export(cascade + cascade)
    keys = [line.split(",")[0] for line in csv.strip().splitlines()[1:]]
    assert len(keys) == len(set(keys)) == sum(r.route == "auto" for r in cascade)


def test_scale():
    y = scale.production(200_000)
    alarm = scale.drift_alarm(y)
    assert set(alarm["supplier"]) == {"V-1006"} and alarm["month"].min() == 9
    lo, hi = scale.wilson(1, 1000)
    assert 0 < lo < 0.001 < hi
    assert len(scale.plan(1_000_000)) == 2


def test_exercise_markers():
    assert exercises.check_choice(measure.summary(P.run_inbox("haiku", "cascade", real=False)),
                                  {"auto_pct": 70, "escaped": 0, "rupees": 1.0})


def test_estimate_and_price():
    tin, tout = X.estimate_tokens("INV-001")
    assert tin > 1000 and tout > 200
    assert X.price("haiku", tin, tout, batch=True) == pytest.approx(X.price("haiku", tin, tout) / 2)


def test_quiz():
    assert quiz.check(1, quiz.answers(1)) == 7
    assert len(set(quiz.answers(1).split())) > 1


def test_playground_builds_and_views():
    from fdelab import playground as G
    assert G.build_ui() is not None
    head, *_ = G.route_view("haiku", "cascade", 0.9)
    assert "meets every target" in head
    assert G.inr(112913) == "₹1,12,913"
    q, ids = G.queue_view("haiku", "cascade", 0.9)
    assert ids and G.queue_item(ids[0], "haiku", "cascade")[1]
