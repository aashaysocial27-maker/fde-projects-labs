"""The Project 6 Playground: Halve the AI Bill (Learnly).

    from fdelab.p6.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for Learnly's CTO, its head of academics, finance, and for your demo: six designs of the
same tutor compared on money, waiting time and quality; the bill by feature; one question answered any way; the
quality gate; the shortcuts that look the same and aren't; the cache through the day; the business case; and a
year of usage logs with the alarm that catches a broken cache.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from . import bill as B, golden as G, measure as M, roi, scale, tutor as T

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
_YEAR: dict = {}
DESIGNS = [d.label for d in T.DESIGNS.values()]
BY_DESIGN = {d.label: k for k, d in T.DESIGNS.items()}
SHORTCUTS = [v[0] for v in T.BREAKS.values()]
BY_SHORTCUT = {v[0]: k for k, v in T.BREAKS.items()}
HONEST = {"cache_date_first": "d2", "trim_no_summary": "d3", "one_small_cap": "d4", "route_by_length": "d5"}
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


def _design(label: str) -> T.Design:
    return T.DESIGNS[BY_DESIGN.get(label, label if label in T.DESIGNS else T.TODAY)]


def _real(session) -> bool:
    return keys.has("claude", session)


def mode_line(session=None) -> str:
    if _real(session):
        return (f"**Answering with:** real Claude models · spent ${providers.SPEND['usd']:.3f} of the "
                f"${providers.budget():.2f} cap")
    return ("**Answering with:** a simulated tutor (no Claude key): it answers the way each model typically does at "
            "each level and is cut off when max_tokens is too small, labelled. Token counts, prices, the grader and "
            "the statistics are real code.")


def year() -> pd.DataFrame:
    if "df" not in _YEAR:
        _YEAR["df"] = scale.usage()
    return _YEAR["df"]


# ------------------------------------------------------------------ views (plain functions: tested without a browser)
def brief_md() -> str:
    today = B.total(T.DESIGNS[T.TODAY])
    return f"""
### The client
**Learnly** (invented for teaching): an online tutoring app for Class 9-12, JEE and NEET, with about **400,000 students
a month**. Its AI tutor, Learnly Buddy, handles **4 million requests a month**: doubts in the chat, "explain it more
simply", homework feedback and practice quizzes. The Claude bill is **${today:,} a month (about ₹{today * B.USD_INR /
1e5:.0f} lakh)**, and it doubles in exam season.

The CFO: *"The AI bill is now our second-biggest cost after salaries. Halve it."* The head of academics: *"Not if
the answers get worse. A JEE student who gets a wrong answer the night before the exam doesn't come back."* The CTO:
*"And students already wait two seconds for the first word."*

### The targets, signed before building
| Target | Bar |
|---|---|
| Monthly bill | **half of today's or less** |
| All 56 golden questions · hard (JEE/NEET) · follow-ups | **not worse than today** (by more than 2 · 5 · 5 points, and not clearly worse) |
| Replies cut off by max_tokens | **none** |
| First word on screen, p95 (doubt chat) | **≤ 1.5 s** |

### What you build
Six designs of the same tutor, one lever at a time: **prompt caching → trim the history → right-size answers →
route to Haiku → batch and reuse**. Each one measured on the bill (Learnly's traffic), the waiting time, and the
56 golden questions (3 runs, paired with today). Then a year of usage logs and the alarms that keep it cheap.
"""


def ladder_view():
    return M.ladder(), B.waterfall()


def bill_view(label: str):
    d = _design(label)
    m = B.monthly(d)
    usd = int(m["USD a month"].iloc[-1])
    base = B.total(T.DESIGNS[T.TODAY])
    lat = B.latency(d)
    head = (f"<div class='fde-big'>${usd:,} a month · {inr(usd * B.USD_INR)} · {round(100 * usd / base)}% of today"
            f"</div><div>{d.label}: {d.what}</div>")
    feats = _df([{"feature": f.label, "requests a month": f"{f.per_month:,}", "what it is": f.what}
                 for f in B.FEATURES])
    wait = _df([{"": k, "seconds": v} for k, v in lat.items()])
    return head, m, wait, feats


def ask_view(label: str, question: str, shortcuts=None, own: str = "", session=None):
    breaks = tuple(BY_SHORTCUT[s] for s in (shortcuts or []) if s in BY_SHORTCUT)
    d = T.design(BY_DESIGN.get(label, T.TODAY), breaks)
    qid = question.split(" · ")[0]
    case = G.by_id().get(qid) or G.cases()[0]
    real = _real(session)
    if real and own and own.strip():
        case = {**case, "id": "OWN", "question": own.strip(), "answers": [r"."], "level": "medium", "kind": "doubt",
                "history": [], "long": False}
        a = T._real(case, d, session, 0)
        verdict, color = "Your question (no answer key: read it yourself)", AMBER
    else:
        a = T.answer(case, d, session, real)
        verdict, color = ("RIGHT" if a.right else "WRONG" if a.stop_reason != "max_tokens" else
                          "CUT OFF (no Answer line)"), GREEN if a.right else RED
    head = (f"<div class='fde-big' style='color:{color}'>{verdict}</div><div>{a.mode} · {a.model} · "
            f"${a.cost:.5f} · first word {a.ttft:.2f} s · last word {a.seconds:.1f} s · stop: {a.stop_reason}</div>")
    tok = _df([{"tokens": "input, not cached (full price)", "count": a.input_tokens},
               {"tokens": "read from the cache (a twentieth of the price on Sonnet)", "count": a.cached_tokens},
               {"tokens": "written to the cache (1.25× the price)", "count": a.cache_write_tokens},
               {"tokens": "output (thinking included)", "count": a.output_tokens}])
    want = (f"**Right answer:** {G.ANSWER_TEXT.get(case['id'], '—')} · **level:** {case['level']} · "
            f"**kind:** {case['kind']}" + (" · needs a long derivation" if case.get("long") else "")
            + (f" · **earlier in the chat:** \"{case['history'][0][1]}\" (then {len(case['history']) // 2 - 1} more "
               "turns)" if case.get("history") else "")
            + "\n\n" + " · ".join(a.notes))
    if not real and own and own.strip():
        want = "The simulated tutor answers golden questions; add a Claude key to ask your own. · " + want
    return head, a.text, tok, want


def gate_view(label: str, all_m: float, hard_m: float, fw: float, bill_pct: float):
    d = _design(label)
    rules = {"all": float(all_m), "hard": float(hard_m), "followup": 5.0, "cut": 0, "first_word": float(fw),
             "bill": float(bill_pct)}
    g = M.gate(d, rules)
    ship = g["verdict"] == "SHIP"
    head = (f"<div class='fde-big' style='color:{GREEN if ship else RED}'>{g['verdict']} · {d.label}</div>"
            f"<div>{'every rule passed' if ship else 'failed: ' + '; '.join(g['failed'])} · ${g['USD a month']:,} "
            f"a month, {g['vs today %']}% of today</div>")
    t = g["table"].copy()
    t["ok"] = t.ok.map({True: "✓", False: "✗"})
    df = M.run(d)
    sc = M.scorecard(df)
    card = _df([{"": k, "value": v} for k, v in sc.items()])
    return head, t, M.by_group(df, "level"), card


def break_view(shortcut: str):
    b = BY_SHORTCUT.get(shortcut, "cache_date_first")
    good, bad = T.DESIGNS[HONEST[b]], T.design(HONEST[b], (b,))
    sg, sb = M.scorecard(M.run(good)), M.scorecard(M.run(bad))
    gg, gb = M.gate(good), M.gate(bad)
    ub, ug = B.total(bad), B.total(good)
    head = (f"<div class='fde-big' style='color:{RED}'>{T.BREAKS[b][0]}: {gb['verdict']}</div>"
            f"<div>{T.BREAKS[b][2]}</div>")
    rows = [{"": "USD a month", "shortcut": f"{ub:,}", "done right": f"{ug:,}"},
            {"": "pass %", "shortcut": sb["pass %"], "done right": sg["pass %"]},
            {"": "hard pass %", "shortcut": sb["hard pass %"], "done right": sg["hard pass %"]},
            {"": "follow-up pass %", "shortcut": sb["follow-up pass %"], "done right": sg["follow-up pass %"]},
            {"": "cut off by max_tokens", "shortcut": sb["cut off"], "done right": sg["cut off"]},
            {"": "first word p95 s", "shortcut": B.latency(bad)["first word p95 s"],
             "done right": B.latency(good)["first word p95 s"]},
            {"": "gate", "shortcut": gb["verdict"], "done right": gg["verdict"]}]
    df = M.run(bad)
    worst = df[~df.right][["id", "level", "kind", "model", "cut", "text"]].drop_duplicates("id")
    return head, _df(rows), _df(worst), M.breaks()


def cache_view(requests_m: float, variants: float):
    reqs = int(float(requests_m) * 1e6)
    v = int(variants)
    rows = []
    for h in range(24):
        chat = reqs * (scale.SHARE["doubt"] + scale.SHARE["explain"]) / 30 * scale.HOURLY[h]
        rows.append({"hour": h, "chat requests": round(chat),
                     "5-minute cache hit %": round(100 * scale.hit_rate(chat, 300, v), 1),
                     "1-hour cache hit %": round(100 * scale.hit_rate(chat, 3600, v), 1)})
    t = pd.DataFrame(rows)
    plot = t.melt("hour", ["5-minute cache hit %", "1-hour cache hit %"], "cache", "hit %")
    w5 = (t["chat requests"] * t["5-minute cache hit %"]).sum() / t["chat requests"].sum()
    w60 = (t["chat requests"] * t["1-hour cache hit %"]).sum() / t["chat requests"].sum()
    msg = (f"**Over the day: {w5:.1f}% of chat requests find the 5-minute cache warm, {w60:.1f}% the 1-hour one.** "
           f"The night is where it misses: at 3 am, {v} prompt variants share {t['chat requests'][3]:,} requests an "
           "hour. A 1-hour cache costs 2× to write instead of 1.25×: worth it when misses are common.")
    return msg, plot, t, scale.ttl_compare()


def roi_view(build_lakh: float, eval_runs: float, monitor_h: float, students: float):
    a = roi.Assumptions(build_cost=float(build_lakh) * 1e5, eval_runs_a_month=int(eval_runs),
                        monitoring_hours_a_month=float(monitor_h), active_students=int(students))
    c = roi.business_case(a)
    head = (f"<div class='fde-big'>{inr(c['net value ₹ a year'])} a year · payback {c['payback (days)']} days</div>"
            if c["net value ₹ a year"] > 0 else
            f"<div class='fde-big' style='color:{RED}'>Does not pay: {inr(c['net value ₹ a year'])} a year</div>")
    rows = [{"": k, "value": inr(v) if "₹" in k and "student" not in k else v} for k, v in c.items()]
    return head, _df(rows), _df(roi.assumptions_table(a)), scale.forecast()


def year_view():
    y = year()
    return (f"**{len(y):,} rows** (2027, simulated: a 1-in-40 sample of about "
            f"{y.weight.sum() / 1e6:.0f} million requests) in memory: {y.memory_usage(deep=True).sum() / 1e6:.0f} MB."
            ), y.head(10)


def sql_view(sql: str):
    try:
        return scale.con(year()).execute(sql).df().head(200), ""
    except Exception as e:
        return _df([]), f"⚠️ {type(e).__name__}: {str(e)[:300]}"


def alarm_view(k: float = 4.0, min_drop: float = 5.0):
    d = scale.daily(year())
    a = scale.alarm(year(), float(k), float(min_drop))
    if a["first alarm"] is None:
        msg = f"**No alarm.** Too strict: finance would find it on the invoice, {scale.FIX_LAG_DAYS} days later."
    else:
        fa = a["false alarms before"]
        msg = (f"**The cache broke on {a['cache broke']}. First alarm: {a['first alarm']}** ({a['days to notice']} "
               f"days later) · **{fa} false alarm{'' if fa == 1 else 's'} before it** "
               + ("(nobody reads an alarm that cries wolf) " if fa > 3 else "")
               + f"· chat cost per 1,000 went from ${a['chat USD per 1,000 before']} to ${a['while broken']} · "
               f"without an alarm: {a['without an alarm']}.")
    plot = d.loc["2027-08-01":"2027-10-15", ["USD per 1,000"]].reset_index()
    plot.columns = ["date", "USD per 1,000 chat requests"]
    return msg, plot


# ------------------------------------------------------------------ the app
def build_ui():
    import gradio as gr
    with gr.Blocks(title="Project 6 Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">📚 FDE Projects · Halve the AI Bill</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 6 for Learnly: the same AI tutor for a '
                'fraction of the bill, with the answers proven no worse and the first word on screen sooner.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. Without one, a simulated "
                        "tutor answers the way each model typically does, and every result says *simulated*.")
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
            gr.Markdown("**Compare every design**: the bill, the waiting time, the 56 golden questions, and the gate.")
            ob = gr.Button("Compare every design", variant="primary")
            ot = gr.Dataframe(label="Six designs of the same tutor", wrap=True)
            ow = gr.Dataframe(label="What each step takes off the bill (USD a month)")
            ob.click(ladder_view, None, [ot, ow])
        with gr.Tab("💸 Where the money goes"):
            gr.Markdown("Learnly's month: **4 million requests** in four features. Pick a design and see the bill by "
                        "feature, the tokens behind it, and how long students wait.")
            bd = gr.Radio(DESIGNS, value=DESIGNS[0], label="Design")
            bb = gr.Button("Show the bill", variant="primary")
            bh = gr.HTML()
            bt = gr.Dataframe(label="The bill by feature", wrap=True)
            with gr.Row():
                bw = gr.Dataframe(label="Doubt chat: waiting time", scale=1)
                bf = gr.Dataframe(label="The four features", wrap=True, scale=2)
            bb.click(bill_view, bd, [bh, bt, bw, bf])
        with gr.Tab("💬 Ask the tutor"):
            gr.Markdown("One golden question, any design, any shortcut. See the reply, **every token and what it cost**, "
                        "the wait, and whether the answer is right. With a key you can ask your own.")
            ad = gr.Radio(DESIGNS, value=DESIGNS[0], label="Design")
            aq = gr.Dropdown(QUESTIONS, value=QUESTIONS[0], label="Golden question")
            ab_ = gr.CheckboxGroup(SHORTCUTS, label="Shortcuts (Part 4: try one)")
            aown = gr.Textbox(label="Or your own question (needs a Claude key)", lines=1)
            ab = gr.Button("Ask", variant="primary")
            ah = gr.HTML()
            aa = gr.Textbox(label="The tutor's reply", lines=4)
            at = gr.Dataframe(label="Tokens")
            aw = gr.Markdown()
            ab.click(ask_view, [ad, aq, ab_, aown, session], [ah, aa, at, aw])
        with gr.Tab("🧪 Quality gate"):
            gr.Markdown("The rules, signed before building, run by code. Every design answers the 56 golden questions "
                        "three times, paired question by question with today's tutor.")
            qd = gr.Radio(DESIGNS, value=DESIGNS[-1], label="Design")
            with gr.Row():
                qa = gr.Number(2.0, label="All questions: worse by at most (points)")
                qh = gr.Number(5.0, label="Hard questions: worse by at most (points)")
                qf = gr.Number(1.5, label="First word p95 at most (s)")
                qb_ = gr.Number(50, label="Bill at most (% of today)")
            qb = gr.Button("Run the gate", variant="primary")
            qhd = gr.HTML()
            qt = gr.Dataframe(label="Every rule", wrap=True)
            with gr.Row():
                ql = gr.Dataframe(label="By level", scale=1)
                qs = gr.Dataframe(label="Scorecard", scale=1)
            qb.click(gate_view, [qd, qa, qh, qf, qb_], [qhd, qt, ql, qs])
        with gr.Tab("🔨 Break it"):
            gr.Markdown("Four shortcuts that look like the same lever and aren't. Each against the same step done "
                        "right: the bill, the quality, and the gate.")
            xs = gr.Radio(SHORTCUTS, value=SHORTCUTS[0], label="Shortcut")
            xb = gr.Button("Try the shortcut", variant="primary")
            xh = gr.HTML()
            xt = gr.Dataframe(label="Shortcut vs done right", wrap=True)
            xw = gr.Dataframe(label="Golden questions it got wrong", wrap=True)
            xa = gr.Dataframe(label="All four shortcuts", wrap=True)
            xb.click(break_view, xs, [xh, xt, xw, xa])
        with gr.Tab("⏱️ Cache through the day"):
            gr.Markdown("A cached prompt start lives **5 minutes** after its last use (or 1 hour, for twice the write "
                        "price). Learnly has many prompt variants (subject × course × language). At night, each "
                        "one is used rarely, and the cache goes cold.")
            with gr.Row():
                cr = gr.Slider(1, 12, value=4, step=0.5, label="Requests a month (millions)")
                cv = gr.Slider(1, 200, value=48, step=1, label="Prompt variants (distinct cached starts)")
            cb = gr.Button("Show the day", variant="primary")
            cm = gr.Markdown()
            cp = gr.LinePlot(x="hour", y="hit %", color="cache", title="Share of chat requests that find the cache warm")
            ct = gr.Dataframe(label="Hour by hour")
            cc = gr.Dataframe(label="5 minutes or 1 hour: a day of Sonnet chat")
            cb.click(cache_view, [cr, cv], [cm, cp, ct, cc])
        with gr.Tab("💰 Business case"):
            gr.Markdown("Per year: the bill before and after, at 2027's traffic (exam season included), minus "
                        "keeping it honest.")
            with gr.Row():
                rb = gr.Number(18, label="Build cost (₹ lakh)")
                re_ = gr.Number(6, label="Golden-set runs a month", precision=0)
                rm = gr.Number(10, label="Monitoring hours a month")
                rs = gr.Number(400000, label="Active students a month", precision=0)
            rbtn = gr.Button("Work out the business case", variant="primary")
            rhd = gr.HTML()
            with gr.Row():
                rt = gr.Dataframe(label="Per year")
                ra = gr.Dataframe(label="Assumptions", wrap=True)
            rf = gr.Dataframe(label="2027 month by month (USD): the budget for exam season")
            rbtn.click(roi_view, [rb, re_, rm, rs], [rhd, rt, ra, rf])
        with gr.Tab("📈 A year of usage"):
            gr.Markdown("The new design keeps the bill down only while its assumptions hold. **A year of usage logs**: "
                        "1.2 million rows (simulated, 2027), as the API reports them. Ask with SQL (DuckDB).")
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
            gr.Markdown("**The alarm.** Every night: the chat's cache hit rate against the last 28 days. A broken cache is "
                        "easy to catch; the hard part is not crying wolf on a quiet Sunday.")
            with gr.Row():
                gk = gr.Slider(2, 10, value=4, step=0.5, label="How many standard errors below normal raises an alarm")
                gd = gr.Number(5, label="And at least this many points below normal")
            gb2 = gr.Button("Check the alarm")
            gm = gr.Markdown()
            gl = gr.LinePlot(x="date", y="USD per 1,000 chat requests", title="Chat cost per 1,000 requests, "
                                                                               "August to mid-October")
            gb2.click(alarm_view, [gk, gd], [gm, gl])
        gr.Markdown("<sub>Learnly, its students, its traffic and every log row are invented for teaching; the golden "
                    "questions are real school work. Without a key, a simulated tutor answers the way each Claude "
                    "model typically does; token accounting, prices (December 2026), the grader, the statistics and "
                    "the gate are real code.</sub>")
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
