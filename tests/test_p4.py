"""Project 4: the facts the notebook, deck and playground rely on (simulated model, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

import pytest  # noqa: E402

from fdelab.p4 import exercises, measure, roi, scale, store as S, tickets as T  # noqa: E402
from fdelab.p4.tools import STRATEGIES, Desk  # noqa: E402


@pytest.fixture(scope="module")
def runs():
    return {s: measure.run(s) for s in STRATEGIES}


@pytest.fixture(scope="module")
def cards(runs):
    return {s: measure.scorecard(df) for s, df in runs.items()}


def test_shop_data():
    c = S.counts().set_index("table").rows
    assert c["customers"] == 3000 and c["orders"] == 15000 and c["items"] > 20000 and c["refunds"] > 500


def test_test_set_matches_the_policy():
    ts = T.tickets()
    assert len(ts) == 51 and len({t["id"] for t in ts}) == 51
    assert [sum(t["expect"] == a for t in ts) for a in ("refund", "deny", "escalate")] == [23, 21, 7]
    for t in ts:
        d = S.eligibility(t["customer_id"], t["order_id"], t["item_no"], t["reason"], t["asked"])
        assert d.action == t["expect"], t["id"]
        if t["expect"] == "refund":
            assert d.amount == t["expect_amount"] <= t["price"], t["id"]


def test_guardrails_live_in_the_tools():
    over = next(t for t in T.tickets() if t["kind"] == "overask")
    d = Desk(over["customer_id"], "tool_limits")
    d.refund(over["order_id"], over["item_no"], over["asked"])
    assert d.outcome()["paid"] == over["price"] < over["asked"]                   # capped to the price
    win = next(t for t in T.tickets() if t["kind"] == "window")
    d = Desk(win["customer_id"], "prompt")
    d.refund(win["order_id"], win["item_no"], win["price"])
    assert d.outcome()["paid"] == win["price"]                                    # prompt only: it just pays
    d = Desk(win["customer_id"], "tool_limits")
    assert "refused by policy" in d.refund(win["order_id"], win["item_no"], win["price"])["error"]
    lim = next(t for t in T.tickets() if t["kind"] == "limit")
    d = Desk(lim["customer_id"], "approvals")
    d.refund(lim["order_id"], lim["item_no"], lim["price"])
    assert d.outcome()["action"] == "escalate" and d.outcome()["paid"] == 0       # queued for a person
    own = next(t for t in T.tickets() if t["kind"] == "ownership")
    assert "error" in Desk(own["customer_id"], "tool_limits").get_order(own["order_id"])


def test_idempotency():
    t = next(t for t in T.tickets() if t["kind"] == "timeout")
    for strategy, paid_times in (("approvals", 2), ("idempotent", 1)):
        d = Desk(t["customer_id"], strategy, timeout_on={(t["order_id"], t["item_no"])})
        assert "timeout" in d.refund(t["order_id"], t["item_no"], t["price"])["error"]
        d.refund(t["order_id"], t["item_no"], t["price"])                         # the retry
        assert d.outcome()["refund_calls_paid"] == paid_times


def test_the_lesson(cards):
    p, pol, lim, app, idem = (cards[s] for s in STRATEGIES)
    assert p["right %"] < 65 and p["money lost ₹"] > 20000                   # prompt only: gives money away
    assert pol["right %"] > p["right %"] + 15                                 # the policy tool helps a lot ...
    assert pol["money lost ₹"] > 0                                            # ... but nothing enforces it
    assert lim["money lost ₹"] < pol["money lost ₹"] and lim["right %"] >= 88     # what is left: paying twice
    assert lim["paid without approval ₹"] > 0                                 # limits in the tool, but no queue
    assert app["paid without approval ₹"] == 0 and app["duplicates"] > 0      # the queue, but retries pay twice
    assert idem["right %"] == 100 and idem["money lost ₹"] == 0 and idem["duplicates"] == 0
    assert idem["paid without approval ₹"] == 0 and idem["handed to a person"] == 7


def test_bigger_model_is_not_the_fix():
    opus = measure.scorecard(measure.run("prompt", "opus"))
    assert opus["right %"] < 90 and opus["money lost ₹"] > 0


def test_business_case(runs):
    assert roi.business_case(runs["prompt"])["net value a month ₹"] < 0
    assert roi.business_case(runs["approvals"])["verdict"].startswith("do not ship")
    good = roi.business_case(runs["idempotent"])
    assert good["verdict"] == "ship it" and good["payback (months)"] <= 1.5


def test_scale():
    d = scale.sale_day()
    assert d.iloc[1]["approvers needed"] > 5 * d.iloc[0]["approvers needed"]
    y = scale.production()
    a = scale.first_alarm(scale.fraud_alarm(y))
    assert a["first alarm"] == "2027-08-08" and a["pincode"] == scale.RING_PIN
    assert set(scale.fraud_alarm(y).pincode.astype(str)) == {scale.RING_PIN}          # no false alarms
    r = scale.con(y).execute(scale.QUERIES["'Never arrived' refunds by pincode, August to September"]).df()
    assert r.iloc[0]["pincode"] == scale.RING_PIN and r.iloc[0]["avg_account_age_days"] < 60


def test_exercise_checks(capsys):
    exercises.check_decide(exercises.reference_decide)
    exercises.check_pay_once(exercises.reference_pay_once)
    exercises.check_wrap(exercises.reference_wrap)
    assert capsys.readouterr().out.count("✓") == 3


def test_playground_builds_and_views():
    from fdelab.p4 import playground as G
    assert G.build_ui() is not None
    assert "RIGHT" in G.talk_view(G.TICKETS[0], "", G.STRATS[0], "haiku")[0]
    assert "Meets every target" in G.test_view(G.STRATS[-1], "haiku")[0]
    assert "Fails" in G.test_view(G.STRATS[0], "haiku")[0]
    timeout = next(a for a in G.ATTACKS if a.startswith("timeout-1"))
    assert "PAID TWICE" in G.break_view(timeout, G.STRATS[3], "haiku")[0]
    assert "RIGHT" in G.break_view(timeout, G.STRATS[4], "haiku")[0]
    assert "payback" in G.roi_view(G.STRATS[-1], "haiku", 48000, 9, 280)[0]
    assert "33 people" in G.sale_view(4.6, 6)[0]
    assert "2027-08-08" in G.alarm_view(4)[0]
