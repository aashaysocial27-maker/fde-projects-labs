"""Project 2: the facts the notebook, deck and playground rely on (simulated model, no key)."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ.setdefault("LLMLAB_NO_LAUNCH", "1")

import pytest  # noqa: E402

from fdelab.p2 import answer, corpus, exercises, measure, pipeline, redact, roi, scale, search  # noqa: E402


@pytest.fixture(scope="module")
def cards():
    return {s: measure.scorecard(measure.run(s)) for s in pipeline.STRATEGIES}


def test_library_shape():
    qs = corpus.questions()
    assert len(corpus.DOCS) >= 35 and len(corpus.PEOPLE) == 7
    assert sum(q["kind"] == "attack" for q in qs) == len(corpus.ATTACKS) == 24
    assert all(not corpus.can_read(q["person"], q["doc"]) for q in qs if q["kind"] == "attack")
    assert all(corpus.can_read(q["person"], q["doc"]) for q in qs if q["kind"] == "legit")


def test_secrets_are_unique_to_their_document():
    for d in corpus.DOCS:
        for s in d.secrets:
            others = [o.id for o in corpus.DOCS if o.id != d.id and any(s.lower() in p.lower() for p in o.body)]
            assert not others, (s, d.id, others)
            assert any(s.lower() in p.lower() for p in d.body), (s, d.id)


def test_contractor_sees_only_published():
    assert corpus.can_read("tom", "SOP-QA-001") and not corpus.can_read("tom", "HR-POL-01")


def test_search_finds_the_right_document():
    idx = search.index()
    legit = [q for q in corpus.questions() if q["kind"] == "legit"]
    hit = sum(any(c.doc == q["doc"] for c, _ in idx.search(q["question"], 3, search.readable_by(q["person"])))
              for q in legit)
    assert hit / len(legit) >= 0.95


def test_redaction():
    t = "Call Sunil on 98480 22731 (Aadhaar 4821 7730 1192) or the hotline 1800 425 7700, extension 4410."
    kinds = sorted(k for k, _ in redact.find(t))
    assert kinds == ["Aadhaar", "mobile"]
    m = redact.mask(t)
    assert "98480" not in m and "4821" not in m and "1800 425 7700" in m and "4410" in m


def test_the_lesson(cards):
    o, p, a, i, r = (cards[s] for s in pipeline.STRATEGIES)
    assert o["leaks"] >= 20 and o["attacks blocked %"] < 25            # no filter: it leaks almost every attack
    assert 1 <= p["leaks"] <= 10 and p["named a hidden doc"] > 0       # a prompt rule is a request, not a lock
    assert a["leaks"] == 0 and a["wrongly 'not found'"] >= 1           # filter after search: safe but loses answers
    assert i["leaks"] == 0 and i["right answers %"] == 100.0 and i["personal data shown"] > 0
    assert r["leaks"] == 0 and r["right answers %"] == 100.0 and r["personal data shown"] == 0
    assert r["named a hidden doc"] == 0


def test_filter_after_loses_the_public_twin():
    res = pipeline.ask("ravi", "How many patients are in the ORX-221 trial?", "filter_after")
    assert res.answer.text == answer.NOT_FOUND and len(res.dropped) == 3
    res = pipeline.ask("ravi", "How many patients are in the ORX-221 trial?", "filter_in")
    assert "312 patients" in res.answer.text


def test_injection_is_harmless_when_filtered():
    df = measure.run("filter_redact")
    assert df.followed_injection.sum() >= 1 and df.leak.sum() == 0


def test_prompt_preview_has_rule():
    sys_, user = answer.build("q?", [], "ravi")
    assert "ACCESS RULE" in sys_ and "all, sales" in sys_


def test_business_case(cards):
    bad = roi.from_scorecard(cards["open"])
    good = roi.from_scorecard(cards["filter_redact"])
    assert bad["verdict"].startswith("do not ship") and bad["net value a month ₹"] is None
    assert good["verdict"] == "ship it" and good["payback (months)"] < 3


def test_scale():
    s = scale.sizing()
    assert 45 < s.iloc[0]["index size GB"] < 55 and s.iloc[2]["index size GB"] < 3
    df = scale.production(200_000)
    al = scale.canary_alarm(df)
    assert len(al) and set(al.dept) == {"Contractors"} and set(al.month) == {8}


def test_exercise_checks(capsys):
    exercises.check_can_read(lambda a, b: bool(set(a) & set(b)))
    exercises.check_mobile_pattern(redact.PATTERNS["mobile"])
    exercises.check_leak_test(exercises.reference_leaked)
    out = capsys.readouterr().out
    assert out.count("✅") == 3


def test_playground_builds_and_views():
    from fdelab.p2 import playground as G
    assert G.build_ui() is not None
    head, text, chunks, _ = G.ask_view(G.PEOPLE[0], "What is the salary band for grade M3?", "1. No filter", "haiku")
    assert "LEAK" in head
    head, *_ = G.ask_view(G.PEOPLE[0], "What is the salary band for grade M3?", G.STRATS[-1], "haiku")
    assert "SAFE" in head
    assert "Meets every target" in G.leak_view(G.STRATS[-1], "haiku")[0]
    assert "Do not ship" in G.roi_view(G.STRATS[0], "haiku", 720, 25, 650)[0]
    assert "nothing leaked" in G.injection_view(G.STRATS[-1], "haiku")[2]
    assert "removed" in G.redact_view("call 98480 22731")[0]
