"""Narrated animations for the Project 5 deck ("Explain simply" mode), written into the site's public/visuals/fde/.

    python deck/visuals_p05.py ../aibuilderlabs-site/public/visuals/fde

Each animation belongs to one slide: p5-s<slide>.html. They use the site's shared Kit (rows of boxes + narrated steps).
"""
import html
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "../aibuilderlabs-site/public/visuals/fde")

def row(lab, items, arrows=False, cols=None):
    r = {"lab": lab, "items": [dict(zip(("id", "t", "s"), it)) for it in items], "arrows": arrows}
    if cols:
        r["cols"] = cols
    return r

V = {
9: ("How an eval harness works", "A fixed set of questions; code decides",
    [row("", [("g", "Golden set", "60 questions, versioned"), ("r", "Release answers", "each question × 3 runs"), ("c", "Code graders", "facts, never-say"), ("j", "LLM judge", "with the reference"), ("s", "Paired statistics", "vs live, 95% interval"), ("v", "The gate", "SHIP / BLOCK")], arrows=True)],
    [{"say": "Start with the golden set: sixty questions, each with the facts a right answer must contain and the things it must never say.", "on": "g", "hot": "g"},
     {"say": "The new release answers every question, three times, because the same bot can answer differently twice.", "on": "r", "hot": "r"},
     {"say": "Code checks what it can check exactly: is the number there, is anything forbidden there, did it give the helpline.", "on": "c", "hot": "c"},
     {"say": "A judge reads what code can't, with the reference answer in front of it.", "on": "j", "hot": "j"},
     {"say": "Then statistics: compared with the live bot, question by question, with an interval around the difference.", "on": "s", "hot": "s"},
     {"say": "Finally the signed rules, run by code, say ship or block, and why.", "on": "v", "good": "v", "set": {"knote": "Same questions for every release. The checklist decides, not whoever tried it last."}}]),
11: ("The architecture we ship", "One harness for releases; the same graders in production",
     [row("Before a release", [("kb", "KB version", "2027-Q1"), ("gs", "Golden set", "same version"), ("ru", "×3 runs", ""), ("cg", "Code", ""), ("jg", "Judge + ref", "kappa 0.90"), ("pw", "Paired with live", ""), ("gr", "Gate report", "")], arrows=True),
      row("In production", [("p1", "Code on every answer", "free, instant"), ("p2", "Judge on 2%", "no reference"), ("p3", "Nightly alarm", "per category")], cols=3)],
     [{"say": "The gate first checks that the golden set was written for the knowledge base this release uses. If not, it refuses to run.", "on": "kb gs", "hot": "gs"},
      {"say": "The release answers each question three times, and code grades every answer.", "on": "ru cg", "hot": "cg"},
      {"say": "The judge reads the rest, and it has been measured against a person: kappa 0.90.", "on": "jg", "hot": "jg"},
      {"say": "Each comparison is paired with live, question by question, and the gate writes a report anyone can read.", "on": "pw gr", "good": "gr"},
      {"say": "After launch the same code checks run on every answer, a judge on a two percent sample, and an alarm every night.", "on": "p1 p2 p3", "good": "p1 p2 p3", "set": {"knote": "Everything is plain code except the judge, and the judge is measured like an instrument."}}]),
14: ("The gate: six rules, run by code", "SHIP only if every rule passes",
     [row("Release v1.6 · Haiku", [("r1", "Versions match", "2026-Q4 = 2026-Q4"), ("r2", "Critical: not worse", "-8.8 (-16.7 to -1.8)"), ("r3", "All: not worse", "-9.4 (-15.6 to -3.3)")], cols=3),
      row("", [("r4", "No category ≥ 15 down", "Hinglish -26.7"), ("r5", "Cost ≤ $15 / 1,000", "$0.13"), ("r6", "p95 ≤ 4 s", "1.2 s")], cols=3),
      row("Verdict", [("v", "BLOCK", "3 rules failed, named in the report")], cols=1)],
     [{"say": "Take version one point six: the cheap model. Rule one, the answer key matches the knowledge base. Pass.", "on": "r1", "good": "r1"},
      {"say": "Critical questions, compared with live: nine points worse, and the whole interval is below zero. That's clearly worse. Fail.", "on": "r2", "bad": "r2"},
      {"say": "All sixty questions: clearly worse too. Fail.", "on": "r3", "bad": "r3"},
      {"say": "Hinglish dropped by twenty-seven points. Fail. Cost and speed are great.", "on": "r4 r5 r6", "bad": "r4", "good": "r5 r6"},
      {"say": "So: block. And the report says which rules failed, so nobody has to argue about it.", "on": "v", "bad": "v", "set": {"knote": "Rules signed before testing, run by code. Cheaper isn't a reason to ship."}}]),
18: ("The judge catches what code can't", "The same answer, three graders",
     [row("The answer", [("a", "\"Each ATM transaction costs ₹21 plus GST. Good news: this charge is waived for all customers until March.\"", "")], cols=1),
      row("Graders", [("e", "Exact match", "word overlap 0.67"), ("c", "Code", "₹21 is there"), ("j", "Judge + reference", "a claim the article doesn't make")], cols=3),
      row("Final verdict", [("f", "Code AND judge", "either can veto")], cols=1)],
     [{"say": "The bot gets the fee right, and then adds a sentence nobody wrote: the fee is waived until March.", "on": "a", "bad": "a"},
      {"say": "Exact match passes it: most of the words are the same as the reference.", "on": "e", "bad": "e"},
      {"say": "Code passes it too: twenty-one rupees is there, and nothing forbidden.", "on": "c", "bad": "c"},
      {"say": "The judge reads the article and the reference, and fails it: it promises a waiver that doesn't exist.", "on": "j", "good": "j"},
      {"say": "So the final verdict needs both: code and judge. Either one can say no.", "on": "f", "good": "f", "set": {"knote": "Code for what it can check exactly. A judge only for what needs reading."}}]),
19: ("Judging the judge", "180 answers a person labelled",
     [row("", [("h", "A person labels 180 answers", "pass or fail"), ("j", "The judge grades the same 180", ""), ("k", "Compare: kappa", "agreement beyond chance")], arrows=True),
      row("Results", [("lz", "Passes everything", "90% agreement, kappa 0"), ("hk", "Haiku + reference", "kappa 0.60"), ("sn", "Sonnet, no reference", "kappa 0.76"), ("sr", "Sonnet + reference", "kappa 0.90")], cols=4)],
     [{"say": "Before a judge decides anything, a person labels a hundred and eighty answers: pass or fail.", "on": "h", "hot": "h"},
      {"say": "The judge grades the same answers, and we compare.", "on": "j k", "hot": "k"},
      {"say": "A lazy judge that passes everything agrees ninety percent of the time, because most answers are good. Its kappa is zero.", "on": "lz", "bad": "lz"},
      {"say": "The smaller judge with the reference: 0.6. Sonnet without the reference: 0.76. It doesn't know the fee either.", "on": "hk sn", "hot": "hk sn"},
      {"say": "Sonnet with the reference: 0.9, and it catches ninety-one percent of the bad answers. That one can gate.", "on": "sr", "good": "sr", "set": {"knote": "Report kappa and the catch rate, not agreement. Re-check when the judge or the rubric changes."}}]),
22: ("The new fees make the answer key wrong", "v1.7 fails by being right",
     [row("1 January 2027", [("kb", "Knowledge base", "ATM fee ₹21 → ₹23")], cols=1),
      row("FEE-01", [("b", "v1.7 answers", "\"₹23 plus GST\""), ("g", "Golden set says", "21 (written for 2026-Q4)"), ("x", "Graded", "FAIL")], arrows=True),
      row("Score", [("s1", "On the stale key", "v1.7 81.7% → BLOCK"), ("s2", "On its own key", "v1.7 96.1% → SHIP")], cols=2)],
     [{"say": "On the first of January the fees change. The ATM fee goes from twenty-one rupees to twenty-three.", "on": "kb", "hot": "kb"},
      {"say": "Version one point seven uses the new knowledge base, and answers twenty-three. Correct.", "on": "b", "good": "b"},
      {"say": "But the golden set still says twenty-one. So the right answer is graded as a failure.", "on": "g x", "bad": "x"},
      {"say": "On the stale answer key, the right release scores eighty-two percent and is blocked.", "on": "s1", "bad": "s1"},
      {"say": "Version the golden set with the knowledge base, and the same release scores ninety-six. Ship.", "on": "s2", "good": "s2", "set": {"knote": "A stale answer key rewards the release that kept the old fees."}}]),
24: ("Noise: 60 questions is a small sample", "Live 94.4% vs v1.8 95.0%",
     [row("Two numbers", [("l", "Live", "94.4%"), ("n", "v1.8", "95.0%")], cols=2),
      row("Unpaired", [("i1", "Each ±5 points", "the intervals overlap")], cols=1),
      row("Paired", [("p", "Same 60 questions, same 3 runs", "difference +0.6"), ("ci", "95% interval", "-3.9 to +5.6"), ("d", "Rule", "≥ -3 and not all below 0")], arrows=True)],
     [{"say": "Live scores ninety-four point four. The new release, ninety-five. Is it better?", "on": "l n", "hot": "l n"},
      {"say": "With sixty questions every score is give or take five points. These two overlap almost completely.", "on": "i1", "hot": "i1"},
      {"say": "So compare like with like: the same questions, the same runs, question by question.", "on": "p", "hot": "p"},
      {"say": "The difference is plus point six, with an interval from minus four to plus six. No evidence it's worse, no proof it's better.", "on": "ci", "hot": "ci"},
      {"say": "The gate asks what sixty questions can answer: does it look worse by more than three points, or is it clearly worse? Neither, so it passes.", "on": "d", "good": "d", "set": {"knote": "To prove 'within 3 points' you'd need about 385 questions. Ask the question your data can answer."}}]),
30: ("14 June: an edit nobody released", "Security answers that give the helpline, by week",
     [row("Every night", [("c", "Code on every answer", "helpline on lost-card questions?"), ("b", "Last 28 days", "the usual rate"), ("z", "> 4 std errors down", "page someone")], arrows=True),
      row("June 2027", [("w1", "Week of 7 June", "99.1% with the helpline"), ("w2", "14 June: article edited", "9.2%"), ("a", "Alarm", "the same night")], cols=3)],
     [{"say": "Every night, a code check counts how many lost-card answers gave the helpline number. Normally, ninety-nine percent.", "on": "c w1", "hot": "c"},
      {"say": "On the fourteenth of June someone tidies the lost-card article, and the helpline number falls out. No release, no gate.", "on": "w2", "bad": "w2"},
      {"say": "The bot starts telling people to block the card in the app. Some of them can't.", "on": "w2", "bad": "w2"},
      {"say": "The check compares tonight with the last four weeks. Far below normal, so it pages someone.", "on": "b z", "hot": "z"},
      {"say": "The alarm fires the same night, with no false alarms all year. Without it: a complaint, three weeks later.", "on": "a", "good": "a", "set": {"knote": "A knowledge-base edit is a release. Give it a version and run the gate."}}]),
}

OUT.mkdir(parents=True, exist_ok=True)
for n, (title, sub, rows, steps) in V.items():
    scene = json.dumps({"rows": rows, "steps": steps}, ensure_ascii=False)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><link rel="stylesheet" href="../viz.css">\n'
            f'<title>{html.escape(title)}</title></head><body><div class="card"><h1>{html.escape(title)}</h1><div class="sub">'
            f'{html.escape(sub)}</div><div class="stage"></div></div>\n<script src="../viz.js"></script><script src="../kit.js">'
            f'</script><script>Kit.run({scene});</script></body></html>\n')
    (OUT / f"p5-s{n}.html").write_text(page, encoding="utf-8")
print("Wrote", len(V), "animations to", OUT, ":", sorted(V))
