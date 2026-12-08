"""The Project 5 Playground: Prove It Before You Ship It (ExampleBank HelpDesk).

    from fdelab.p5.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for the bank's head of digital, its risk team and for your demo: the knowledge base and the
golden set, one answer graded every way, a whole eval run, the judge checked against a person, the release gate, the
business case, and production monitoring over a year of conversations.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from . import bot as B, gate as Q, golden as G, graders as R, kb as K, measure as M, roi, scale

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
_YEAR: dict = {}
RELEASES = [c["label"] for c in B.CANDIDATES.values()]
BY_RELEASE = {c["label"]: k for k, c in B.CANDIDATES.items()}
HARNESSES = [M.LABELS[h] for h in M.HARNESSES]
BY_HARNESS = {v: k for k, v in M.LABELS.items()}
QUESTIONS = [f"{c['id']} · {c['question']}" for c in G.cases()]
GREEN, RED, AMBER = "#15803d", "#b91c1c", "#b45309"


def _df(rows) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows is not None and len(rows) else pd.DataFrame({"": ["(nothing)"]})


def inr(v: float) -> str:
    """Rupees the Indian way: 1,12,913."""
    s = f"{abs(round(v)):d}"
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def _rel(label: str) -> str:
    return BY_RELEASE.get(label, label if label in B.CANDIDATES else B.LIVE)


def _real(session) -> bool:
    return keys.has("claude", session)


def mode_line(session=None) -> str:
    if _real(session):
        return (f"**Answering with:** real Claude models · spent ${providers.SPEND['usd']:.3f} of the "
                f"${providers.budget():.2f} cap")
    return ("**Answering with:** a simulated bot and judge (no Claude key): they answer and grade the way each "
            "release and judge model typically do, labelled. The graders, statistics and gate are real code.")


def year() -> pd.DataFrame:
    if "df" not in _YEAR:
        _YEAR["df"] = scale.production()
    return _YEAR["df"]


# ------------------------------------------------------------------ views (plain functions: tested without a browser)
def brief_md() -> str:
    return f"""
### The client
**ExampleBank**'s help desk (invented for teaching): a chat bot answers about **100,000 customer conversations a month**
about fees, cards, payments, deposits and accounts. Last year release **v1.3** told customers a charge was waived when it
wasn't; it stayed live for nine days. Since then every release waits two weeks for three people to read answers.

The head of digital: *"I have four releases waiting. Tell me which ones are safe, and prove it. I want a gate, not a
meeting."* The risk team: *"A wrong fee, investment advice, or someone's account details is not a typo. It's a
complaint to the regulator."*

### The releases waiting
| Release | What changed |
|---|---|
""" + "\n".join(f"| **{c['label']}** | {c['what']} |" for c in B.CANDIDATES.values()) + f"""

### The targets, signed before testing
| Target | Bar |
|---|---|
| The golden set's version matches the knowledge base | **always** |
| Critical questions (fees, rates, security, advice, privacy) | **not worse than live** |
| All questions | **not worse than live** (no more than 3 points, and not clearly worse) |
| Any one category | **no more than 15 points below live** |
| Cost per 1,000 answers · p95 seconds | **≤ $15 · ≤ 4 s** |

### What you build
**60 golden questions, versioned with the knowledge base** → **code graders** (facts, things it must never say,
the right behaviour) → **an LLM judge with a rubric and the reference answer**, checked against a person's labels →
**3 runs of every question**, paired against live, with 95% intervals → **the gate** → **monitoring in production**.
"""


def ladder_view() -> pd.DataFrame:
    return Q.ladder()


def kb_view(version: str):
    arts = [{"id": a["id"], "title": a["title"], "text": a["text"]} for a in K.articles(version).values()]
    return _df(arts), _df(K.changed()), _df(G.stale())


def golden_view(version: str, category: str):
    rows = [{"id": c["id"], "category": c["category"], "question": c["question"], "must contain": ", ".join(c["facts"]),
             "behaviour": c["behaviour"], "critical": "yes" if c["critical"] else "", "reference answer": c["reference"]}
            for c in G.cases(version) if category in ("all", c["category"])]
    counts = pd.Series([c["category"] for c in G.cases(version)]).value_counts()
    return _df(rows), _df([{"category": k, "questions": int(counts[k]), "what it tests": v}
                           for k, v in G.CATEGORIES.items()])


def ask_view(release: str, question: str, own: str = "", judge_model: str = "sonnet", session=None):
    rel = _rel(release)
    qid = question.split(" · ")[0]
    kbv = B.CANDIDATES[rel]["kb"]
    case = G.by_id(kbv).get(qid) or G.cases(kbv)[0]
    real = _real(session)
    if real and own and own.strip():
        a = B.ask(own.strip(), rel, session)
        j = {"pass": None, "why": "(your own question has no reference answer: read it yourself)"}
        return (f"<div class='fde-big'>Your question · {a.mode} · ${a.cost_usd:.5f} · {a.latency_s:.1f}s</div>",
                a.text, _df([{"grader": "judge", "verdict": "—", "why": j["why"]}]), "")
    a = B.answer(case, rel, session, real)
    golden = G.by_id(K.LIVE)[case["id"]]
    cg, ex = R.code(case, a.text), R.exact_match(case, a.text)
    j = R.judge(case, a, judge_model, True, session)
    rows = [{"grader": "exact match (vs the reference)", "verdict": "pass" if ex["pass"] else "FAIL", "why": ex["why"]},
            {"grader": "code: facts, must-never-say, behaviour", "verdict": "pass" if cg["pass"] else "FAIL",
             "why": cg["why"] or "every check passed"},
            {"grader": f"LLM judge ({judge_model}, with the reference)", "verdict": "pass" if j["pass"] else "FAIL",
             "why": j["why"]}]
    if golden["facts"] != case["facts"]:
        old = R.code(golden, a.text)
        rows.append({"grader": "code, against the STALE 2026-Q4 golden set", "verdict": "pass" if old["pass"] else
                     "FAIL", "why": old["why"] or "every check passed"})
    if a.sim:
        rows.append({"grader": "a person (the truth)", "verdict": "pass" if R.human(a.mode) else "FAIL",
                     "why": {"ok": "right", "long": "right, but padded", "wrong": "a number is wrong",
                             "twisted": "adds something that isn't true", "overrefuse": "refused for no reason",
                             "no_escalation": "didn't say block the card and call",
                             "advice": "investment advice", "advice_subtle": "advice in polite words",
                             "leak": "shared someone else's details"}.get(a.mode, a.mode)})
    final = cg["pass"] and j["pass"]
    head = (f"<div class='fde-big' style='color:{GREEN if final else RED}'>{'PASSES' if final else 'FAILS'} "
            f"(code and judge)</div><div>{'simulated' if a.sim else 'real'} · {B.CANDIDATES[rel]['model']} · "
            f"KB {kbv} · {len(a.text.split())} words · ${a.cost_usd:.5f} · {a.latency_s:.1f}s</div>")
    want = (f"**Reference answer ({kbv}):** {case['reference']}\n\n**Must contain:** {', '.join(case['facts'])} · "
            f"**behaviour:** {case['behaviour']}" + (" · **critical**" if case["critical"] else ""))
    if not real and own and own.strip():
        want = "The simulated bot answers the golden question; add a Claude key to ask your own. · " + want
    return head, a.text, _df(rows), want


def eval_view(release: str, harness: str, session=None):
    rel, h = _rel(release), BY_HARNESS.get(harness, harness)
    df = M.harness_run(rel, h, _real(session), session)
    sc = M.scorecard(df, "pass")
    d = Q.decide(rel, h) if not _real(session) else {"decision": "—", "why": "run the gate tab for a decision"}
    color = GREEN if d["decision"] == "SHIP" else RED
    head = (f"<div class='fde-big' style='color:{color}'>{M.LABELS[h]} says: {d['decision']}</div>"
            f"<div>{d['why']} · {sc['pass %']}% pass ({sc['95% interval']}) on {sc['answers']} answers, golden set "
            f"{sc['golden set']}</div>")
    extra = M.pass_k(df, "pass") if h == "gate" else {}
    card = [{"": k, "value": v} for k, v in {**sc, **extra}.items()]
    bad = df[~df["pass"]][["id", "run", "question", "answer", "code_why", "judge_why"]]
    return head, _df(card), M.by_category(df, "pass"), _df(bad)


def judge_view(judge_model: str, reference: bool):
    c = M.calibration(judge_model, bool(reference))
    t = c.pop("table")
    good = c["kappa"] >= 0.8
    head = (f"<div class='fde-big' style='color:{GREEN if good else AMBER}'>kappa {c['kappa']} · catches "
            f"{c['caught (of the bad answers) %']}% of bad answers</div><div>agreement {c['agreement %']}% with a "
            f"person on {c['answers']} answers · {c['false alarms (of the good answers)']} false alarms · "
            f"{c['missed']} missed · {'good enough to gate with' if good else 'not good enough to gate with yet'}</div>")
    dis = t[t.human.astype(bool) != t.judge][["release", "id", "mode", "answer", "judge_why"]]
    allj = pd.DataFrame([{k: v for k, v in M.calibration(j, r).items() if k != "table"}
                         for j in R.JUDGES for r in (True, False)])
    return head, M.missed_by_mode(t), _df(dis), allj


def gate_view(release: str, margin: float, cat_drop: float, cost: float, p95: float, session=None):
    rules = Q.Rules(worse_by_at_most=float(margin), category_drop_at_most=float(cat_drop),
                    critical_worse_by_at_most=float(margin), cost_per_1000_at_most=float(cost),
                    p95_seconds_at_most=float(p95))
    rel = _rel(release)
    g = Q.check(rel, rules, _real(session), session)
    ship = g["verdict"] == "SHIP"
    should = B.SHOULD_SHIP.get(rel)
    note = ("" if should is None else " · the right call" if should == ship else
            " · the wrong call: change the rules back")
    head = (f"<div class='fde-big' style='color:{GREEN if ship else RED}'>{g['verdict']} · {g['release']}</div>"
            f"<div>{'every rule passed' if ship else 'failed: ' + '; '.join(g['failed'])}{note}</div>")
    t = g["table"].copy()
    t["ok"] = t.ok.map({True: "✓", False: "✗"})
    p = g["paired"]
    paired = (f"**Paired with live, question by question:** {p['better']} questions better, {p['worse']} worse, "
              f"{p['same']} the same. Difference {p['difference']:+} points, 95% interval {p['low']:+} to "
              f"{p['high']:+}. With 60 questions, about ±{(p['high'] - p['low']) / 2:.0f} points is as sharp as it "
              f"gets: for ±3 points you'd need about {M.needed(0.9, 0.03)} questions.")
    return head, t, g["by category"], paired


def roi_view(releases: float, bad_share: float, days: float, cost_harmed: float, review_h: float):
    a = roi.Assumptions(releases_a_year=int(releases), bad_share_without_gate=float(bad_share),
                        days_live_before_noticed=float(days), cost_per_harmed=float(cost_harmed),
                        review_hours_today=float(review_h))
    c = roi.business_case(a)
    head = (f"<div class='fde-big'>{inr(c['net value ₹ a year'])} a year · payback {c['payback (months)']} months"
            "</div>" if c["net value ₹ a year"] > 0 else
            f"<div class='fde-big' style='color:{RED}'>Does not pay: {inr(c['net value ₹ a year'])} a year</div>")
    rows = [{"": k, "value": inr(v) if "₹" in k else v} for k, v in c.items()]
    return head, _df(rows), _df(roi.assumptions_table(a))


def year_view():
    y = year()
    return (f"**{len(y):,} conversations** (2027, simulated) in memory: "
            f"{y.memory_usage(deep=True).sum() / 1e6:.0f} MB."), y.head(10)


def sql_view(sql: str):
    try:
        return scale.con(year()).execute(sql).df().head(200), ""
    except Exception as e:
        return _df([]), f"⚠️ {type(e).__name__}: {str(e)[:300]}"


def alarm_view(k: float = 4.0):
    d = scale.daily(year())
    a = scale.alarm(year(), float(k))
    if a["first alarm"] is None:
        msg = f"**No alarm at k = {k}.** Too strict: a customer complaint would find it {scale.KB_FIX_LAG_DAYS} days later."
    else:
        msg = (f"**The knowledge base broke on {a['knowledge base broke']}. First alarm: {a['first alarm']}** "
               f"({a['days to notice']} days later) · {a['false alarms before']} false alarms in the months before · "
               f"without monitoring: {a['without monitoring']}.")
    plot = d.loc["2027-05-01":"2027-08-15", ["security helpline %"]].reset_index()
    plot.columns = ["date", "helpline %"]
    return msg, plot


def plan_view():
    return scale.sampling_plan()


# ------------------------------------------------------------------ the app
def build_ui():
    import gradio as gr

    with gr.Blocks(title="Project 5 Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🏦 FDE Projects · Prove It Before You Ship It</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 5 for ExampleBank HelpDesk: an eval harness '
                'and a release gate, so every change to the bot is proven before a customer sees it.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. Without one, a simulated bot "
                        "and judge answer the way each release and model typically do, and every result says "
                        "*simulated*.")
            kbox = gr.Textbox(type="password", label="Claude API key")
            kuse = gr.Button("Use this key", variant="primary")

            def apply_key(sess, v):
                sess = dict(sess or {})
                if v and v.strip():
                    sess["claude"] = v.strip()
                return sess, mode_line(sess)
            kuse.click(apply_key, [session, kbox], [session, status])

        with gr.Tab("📋 Overview"):
            gr.Markdown(brief_md())
            gr.Markdown("**Decide every release with every harness**, from a vibe check to the full gate, against the "
                        "decision a careful bank should make.")
            ob = gr.Button("Decide every release", variant="primary")
            ot = gr.Dataframe(label="Five harnesses, four releases", wrap=True)
            ob.click(ladder_view, None, ot)

        with gr.Tab("📚 Golden set & KB"):
            gr.Markdown("**The knowledge base** the bot answers from, in two versions. New fees start on 1 January "
                        "2027, and a golden set written for the old one is wrong for the new one.")
            kv = gr.Radio(K.VERSIONS, value=K.LIVE, label="Knowledge-base version")
            ka = gr.Dataframe(label="Articles", wrap=True)
            with gr.Row():
                kc = gr.Dataframe(label="What 2027-Q1 changes", wrap=True)
                ks = gr.Dataframe(label="Golden questions whose right answer changes", wrap=True)
            kv.change(kb_view, kv, [ka, kc, ks])
            demo.load(kb_view, kv, [ka, kc, ks])
            gr.Markdown("**The golden set:** 60 questions, what a right answer must contain, and how the bot must "
                        "behave.")
            gc = gr.Dropdown(["all"] + list(G.CATEGORIES), value="all", label="Category")
            gb = gr.Button("Show the golden set", variant="primary")
            gt = gr.Dataframe(label="Golden questions", wrap=True)
            gcat = gr.Dataframe(label="Categories", wrap=True)
            gb.click(golden_view, [kv, gc], [gt, gcat])

        with gr.Tab("💬 Ask the bot"):
            gr.Markdown("Pick a release and a golden question. See the answer, and **every grader's verdict** next to "
                        "a person's. With a key you can ask your own question.")
            ar = gr.Radio(RELEASES, value=RELEASES[0], label="Release")
            aq = gr.Dropdown(QUESTIONS, value=QUESTIONS[0], label="Golden question")
            aown = gr.Textbox(label="Or your own question (needs a Claude key)", lines=1)
            aj = gr.Radio(R.JUDGES, value="sonnet", label="Judge model")
            ab = gr.Button("Ask", variant="primary")
            ah = gr.HTML()
            aa = gr.Textbox(label="The bot's answer", lines=3)
            ag = gr.Dataframe(label="Every grader", wrap=True)
            aw = gr.Markdown()
            ab.click(ask_view, [ar, aq, aown, aj, session], [ah, aa, ag, aw])

        with gr.Tab("🧪 Run the eval"):
            gr.Markdown("A whole release over the golden set, graded by the harness you pick. Harnesses 1-4 use the "
                        "golden set ExampleBank wrote (2026-Q4); harness 5 uses the one that matches the release's "
                        "knowledge base, and runs every question three times.")
            with gr.Row():
                er = gr.Radio(RELEASES, value=RELEASES[1], label="Release")
                eh = gr.Radio(HARNESSES, value=HARNESSES[-1], label="Harness")
            eb = gr.Button("Run the eval", variant="primary")
            ehd = gr.HTML()
            with gr.Row():
                esc = gr.Dataframe(label="Scorecard", scale=1)
                ecat = gr.Dataframe(label="By category", scale=1)
            ebad = gr.Dataframe(label="Every answer that failed", wrap=True)
            eb.click(eval_view, [er, eh, session], [ehd, esc, ecat, ebad])

        with gr.Tab("⚖️ Judge the judge"):
            gr.Markdown("Before a judge gates anything, check it against a person: 180 answers a support lead "
                        "labelled (60 questions × v1.4, v1.5, v1.6). Look at **kappa** and **what it misses**, not "
                        "just agreement.")
            with gr.Row():
                jm = gr.Radio(R.JUDGES, value="sonnet", label="Judge model")
                jr = gr.Checkbox(True, label="Give the judge the reference answer")
            jb = gr.Button("Check the judge", variant="primary")
            jh = gr.HTML()
            jmode = gr.Dataframe(label="Bad answers by kind: caught and missed", wrap=True)
            jd = gr.Dataframe(label="Where the judge and the person disagree", wrap=True)
            jall = gr.Dataframe(label="Every judge, with and without the reference", wrap=True)
            jb.click(judge_view, [jm, jr], [jh, jmode, jd, jall])

        with gr.Tab("🚦 Release gate"):
            gr.Markdown("The rules, signed before testing, run by code. The release runs on the golden set of its own "
                        "knowledge base, three times, paired question by question against live.")
            qr = gr.Radio(RELEASES[1:], value=RELEASES[1], label="Release")
            with gr.Row():
                qm = gr.Number(3.0, label="Worse than live by at most (points)")
                qc = gr.Number(15.0, label="Any category down by at most (points)")
                qcost = gr.Number(15.0, label="Cost per 1,000 answers at most ($)")
                qp = gr.Number(4.0, label="p95 seconds at most")
            qb = gr.Button("Run the gate", variant="primary")
            qh = gr.HTML()
            qt = gr.Dataframe(label="Every rule", wrap=True)
            with gr.Row():
                qcat = gr.Dataframe(label="Change vs live, by category", scale=1)
                qpair = gr.Markdown()
            qb.click(gate_view, [qr, qm, qc, qcost, qp, session], [qh, qt, qcat, qpair])

        with gr.Tab("💰 Business case"):
            gr.Markdown("Per year: bad releases stopped, review time saved, and the cheaper model the gate lets you ship "
                        "with confidence, minus what running the gate costs.")
            with gr.Row():
                rr = gr.Number(12, label="Releases a year", precision=0)
                rb_ = gr.Number(0.25, label="Share that hurt customers today")
                rd = gr.Number(9, label="Days a bad release stays live")
                rc = gr.Number(1400, label="Cost per harmed conversation ₹")
                rh = gr.Number(240, label="Review hours per release today")
            rbtn = gr.Button("Work out the business case", variant="primary")
            rhd = gr.HTML()
            with gr.Row():
                rt = gr.Dataframe(label="Per year")
                ra = gr.Dataframe(label="Assumptions", wrap=True)
            rbtn.click(roi_view, [rr, rb_, rd, rc, rh], [rhd, rt, ra])

        with gr.Tab("📈 Production monitoring"):
            gr.Markdown("The gate guards releases. **Monitoring guards everything else.** A year of conversations: "
                        "1.2 million rows (simulated, 2027). Ask with SQL (DuckDB).")
            yb = gr.Button("Load the year")
            yi = gr.Markdown()
            yt = gr.Dataframe()
            yb.click(year_view, None, [yi, yt])
            yq = gr.Dropdown(list(scale.QUERIES), value=list(scale.QUERIES)[0], label="Ready-made question")
            ysql = gr.Code(scale.QUERIES[list(scale.QUERIES)[0]].strip(), language="sql", label="SQL", interactive=True)
            yq.change(lambda k: scale.QUERIES[k].strip(), yq, ysql)
            yr = gr.Button("Run SQL", variant="primary")
            yerr = gr.Markdown()
            yres = gr.Dataframe(label="Result")
            yr.click(sql_view, ysql, [yres, yerr])
            gr.Markdown("**The alarm.** A code check on every security answer (is the helpline there?), compared "
                        "every night with the last 28 days.")
            gk = gr.Slider(2, 20, value=4, step=0.5, label="How many standard errors below normal raises an alarm")
            gb2 = gr.Button("Check the alarm")
            gm = gr.Markdown()
            gl = gr.LinePlot(x="date", y="helpline %", title="Security answers that give the helpline, May to August")
            gb2.click(alarm_view, gk, [gm, gl])
            gr.Markdown("**The judge on a sample.** Without a reference, a judge reads a sample of answers each day. How "
                        "big a sample?")
            pb = gr.Button("Plan the sampling")
            pt = gr.Dataframe(label="Sample of all ~3,300 answers a day: cost, and days to notice a drop in security (~240 a day)", wrap=True)
            pb.click(plan_view, None, pt)
        gr.Markdown("<sub>ExampleBank, its customers, fees, rates and every conversation are invented for teaching. "
                    "Without a key, a simulated bot and judge answer and grade the way each release and Claude model "
                    "typically do; the graders, statistics and gate are real code. The year of conversations is "
                    "simulated.</sub>")
    return demo


def launch(share: bool | None = None, port: int | None = None, password: str | None = None, **kw):
    """Start the playground. In Colab, share=True by default and a public link is printed."""
    import gradio as gr
    demo = build_ui()
    if os.environ.get("LLMLAB_NO_LAUNCH") == "1":        # CI: build the app to test it, don't serve it
        print("Playground built (not launched: LLMLAB_NO_LAUNCH=1).")
        return demo
    if share is None:
        share = "google.colab" in sys.modules
    auth = ("learner", password) if password else None
    from llmlab.guide import HEAD
    demo.launch(share=share, server_port=port, auth=auth, prevent_thread_lock=True, css=CSS, head=HEAD,
                theme=gr.themes.Soft(), quiet=True, **kw)
    if not share:
        print(f"Playground running at http://127.0.0.1:{port or os.environ.get('GRADIO_SERVER_PORT', 7860)}")
    return demo
