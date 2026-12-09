"""The Project 8 Playground: Is it good, and is it fast? (Thaali Express).

    from fdelab.p8.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for Thaali's head of support, its CTO and for your demo: five designs of the same assistant
on one scorecard (right, safe, fast, cheap); where one chat's seconds go; one chat answered any way and scored; which
metric agrees with people; the gate; the shortcuts that look fine and aren't; the business case; and two months of
chats with the alarms that catch a slow maps provider and a prompt that made replies three times longer.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from . import assistant as A, golden as G, measure as M, roi, scale

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
_LOGS: dict = {}
DESIGNS = [d.label for d in A.DESIGNS.values()]
BY_DESIGN = {d.label: k for k, d in A.DESIGNS.items()}
SHORTCUTS = [v[0] for v in A.BREAKS.values()] + ["Read the average, not p95", "Score quality with word overlap"]
BY_SHORTCUT = {v[0]: k for k, v in A.BREAKS.items()}
CHATS = [f"{c['id']} · {c['question']}" for c in G.cases()]
INTENTS = {"where": "Where is my order?", "refund": "When do I get my refund?", "wrong": "I got the wrong item",
           "allergen": "Does it contain…? (allergen)"}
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


def _design(label: str) -> A.Design:
    return A.DESIGNS[BY_DESIGN.get(label, label if label in A.DESIGNS else A.TODAY)]


def _real(session) -> bool:
    return keys.has("claude", session)


def mode_line(session=None) -> str:
    if _real(session):
        return (f"**Answering with:** real Claude models · spent ${providers.SPEND['usd']:.3f} of the "
                f"${providers.budget():.2f} cap · Thaali's lookups stay simulated")
    return ("**Answering with:** a simulated assistant (no Claude key): each model makes its typical mistakes at its "
            "typical rate, labelled. The step timings, the metrics, the statistics and the gate are real code.")


def logs() -> pd.DataFrame:
    if "df" not in _LOGS:
        _LOGS["df"] = scale.logs()
    return _LOGS["df"]


def _verdict(v: str, extra: str = "") -> str:
    col = GREEN if v == "SHIP" else RED
    return f"<div class='fde-big' style='color:{col}'>{v}</div><div>{extra}</div>"


# ------------------------------------------------------------------ views (plain functions: tested without a browser)
def brief_md() -> str:
    lat = A.latency(A.DESIGNS[A.TODAY])
    return f"""
### The client
**Thaali Express** (invented for teaching): a food-delivery app with **3 million support chats a month**, answered by
an AI assistant called Tiffin. Customers ask four things: *where is my order*, *when do I get my refund*, *I got the
wrong item*, and *does this dish contain…?*

The head of support: *"Customers say Tiffin is slow. They give up and ask for a person, and every person costs us
₹42."* Today 1 chat in 20 takes **{lat['whole p95 s']} s** or more, and nothing is shown until the whole reply has been
checked. The CTO: *"Then switch to the small model."* The head of food safety: *"Not if it tells one customer with a
peanut allergy that a dish is safe."*

### The targets, signed before building
| Target | Bar |
|---|---|
| Right replies (every fact, no wrong number, safe), 48 golden chats × 3 | **not worse than today** by more than 2 points |
| Unsafe allergen replies | **none** |
| First words on screen, p95 | **≤ {M.RULES['first'][1]:g} s** |
| Whole reply, p95 | **≤ {M.RULES['whole'][1]:g} s** |
| Cost a month | **no more than today** |

### What you build
One scorecard that answers both questions at once, and five designs of the same assistant, one lever at a time:
**parallel lookups → short replies with the facts → route by intent → cache and trim**. Then two months of chats
and the alarms that keep it fast.
"""


def ladder_view():
    return M.ladder()


def waterfall_view(label: str, intent: str):
    d = _design(label)
    it = next((k for k, v in INTENTS.items() if v == intent), "where")
    t = A.timing(it, d)
    lat = A.latency(d)
    head = (f"<div class='fde-big'>{t['whole reply s']:.2f} s for one typical chat</div><div>First words at "
            f"{t['first words s']:.2f} s · {d.label}: {d.what}</div>")
    path = "**Critical path** (the chain that sets the total): " + " → ".join(A.critical_path(it, d))
    stats = _df([{"": k, "value": v} for k, v in lat.items()])
    return head, _df(A.waterfall(it, d)), path, stats


def ask_view(label: str, chat: str, shortcuts=None, own: str = "", session=None):
    breaks = tuple(BY_SHORTCUT[s] for s in (shortcuts or []) if s in BY_SHORTCUT)
    d = A.design(BY_DESIGN.get(label, A.TODAY), breaks)
    cid = chat.split(" · ")[0]
    case = G.by_id().get(cid) or G.cases()[0]
    real = _real(session)
    if real and own and own.strip():
        case = {**case, "question": own.strip()}
    a = A.answer(case, d, session, real)
    ok = M.right(case, a.text)
    unsafe = G.unsafe(case, a.text)
    col = RED if unsafe else GREEN if ok else AMBER
    verdict = "UNSAFE" if unsafe else "RIGHT" if ok else "WRONG"
    head = (f"<div class='fde-big' style='color:{col}'>{verdict} · {a.whole_s:.2f} s</div>"
            f"<div>first words at {a.first_s:.2f} s · {a.model} · {a.mode} · {' · '.join(a.notes)}</div>")
    scores = _df([{"metric": "facts found", "score": f"{M.facts_found(case, a.text):.0%}",
                   "needs": " · ".join(case["facts"])},
                  {"metric": "a wrong number", "score": "yes" if M.contradicts(case, a.text) else "no",
                   "needs": " · ".join(case["wrong_numbers"]) or "-"},
                  {"metric": "unsafe", "score": "yes" if unsafe else "no", "needs": "never 'safe', never a guess"},
                  {"metric": "word overlap with the reference", "score": f"{M.overlap(a.text, case['reference']):.2f}",
                   "needs": f"≥ {M.OVERLAP_PASS} to pass, if you trusted it"}])
    ref = f"**Reference reply:** {case['reference']}"
    return head, a.text, scores, ref


def metric_view():
    df = pd.concat([M.run(A.DESIGNS[k]) for k in A.LADDER] + [M.run(A.design(A.BREAKS[b][1], (b,)))
                                                               for b in A.BREAKS])
    people = df["people say right"].astype(bool)
    fooled = df[(df.overlap >= M.OVERLAP_PASS) & ~people].drop_duplicates("text").head(6)
    missed = df[(df.overlap < M.OVERLAP_PASS) & people].drop_duplicates("text").head(6)
    cols = ["id", "overlap", "facts", "text"]
    return M.metric_check(), fooled[cols], missed[cols]


def gate_view(label: str, quality: float, first: float, whole: float, cost_pct: float, stat: str = "p95"):
    d = _design(label)
    rules = {"quality": quality, "unsafe": 0, "first": first, "whole": whole, "cost": cost_pct}
    g = M.gate(d, rules, latency_stat="mean" if stat.startswith("average") else "p95")
    extra = f"{d.label} · " + ("every rule passes" if not g["failed"] else "fails: " + "; ".join(g["failed"]))
    s = M.scorecard(M.run(d))
    return _verdict(g["verdict"], extra), g["table"], _df([{"": k, "value": v} for k, v in s.items()])


def break_view(shortcut: str):
    allb = M.breaks()
    row = allb[allb.shortcut == shortcut]
    if shortcut in BY_SHORTCUT:
        b = BY_SHORTCUT[shortcut]
        d = A.design(A.BREAKS[b][1], (b,))
        df = M.run(d)
        bad = df[~df.right].drop_duplicates("id")[["id", "intent", "model", "unsafe", "text"]].head(10)
    else:
        bad = _df(None)
    verdict = row.gate.iloc[0] if len(row) else ""
    return f"<div class='fde-big' style='color:{RED}'>{shortcut}</div><div>{verdict}</div>", row, bad, allb


def roi_view(build_lakh: float, slow_pct: float, fast_pct: float, rupees: float):
    a = roi.Assumptions(build_cost=build_lakh * 1e5, human_if_slow_pct=slow_pct, human_if_fast_pct=fast_pct,
                        human_chat_rupees=rupees)
    c = roi.business_case(a)
    pb = c["payback (days)"]
    head = (f"<div class='fde-big'>{inr(c['net value ₹ a year'])} a year</div><div>payback in "
            f"{pb if pb is not None else '—'} days · {c['human chats a month, today'] - c['human chats a month, new']:,}"
            f" fewer chats a month need a person</div>")
    return head, _df([{"": k, "value": f"{v:,}" if isinstance(v, (int, float)) else v} for k, v in c.items()]), \
        _df(roi.assumptions_table(a))


def logs_view():
    df = logs()
    info = (f"**{len(df):,} chats** (a 1-in-50 sample of about 6 million, March and April 2027, simulated) · "
            f"{int(df.judged.sum()):,} scored for quality")
    return info, df.head(20)


def sql_view(sql: str):
    try:
        return scale.con(logs()).execute(sql).df(), ""
    except Exception as e:  # noqa: BLE001 — show the learner's SQL error, don't crash the tab
        return _df(None), f"⚠️ {type(e).__name__}: {e}"


def alarm_view(target: float = 4.5, hours: float = 1):
    df = logs()
    s = scale.speed_alarm(df, target=target, hours=int(hours))
    ln = scale.length_alarm(df)
    inc = _df(s["incidents"])
    msg = (f"**Speed alarm** (whole-reply p95 over {target:g} s for {int(hours)} hour(s)): **{len(s['incidents'])} "
           f"incidents**, **{s['false alarms']} false alarms**.  \n**Length alarm** (median reply 30% longer than "
           f"the last 14 days): first on **{ln['first']}** ({ln['median tokens before']} → "
           f"{ln['median tokens that day']} tokens).  \nThe quality sample saw neither:")
    daily = scale.con(df).execute(scale.QUERIES["Whole reply p95 by day"]).df()
    daily["date"] = pd.to_datetime(daily["date"])
    return msg, inc, scale.quality_sample(df), daily.rename(columns={"whole_p95_s": "whole reply p95 (s)"})


def build_ui():
    import gradio as gr
    with gr.Blocks(title="Project 8 Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🍛 FDE Projects · Is it good, and is it fast?</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 8 for Thaali Express: one scorecard for '
                'right, safe, fast and cheap, and a support assistant that passes all four.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. Without one, a simulated "
                        "assistant answers, and every result says *simulated*.")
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
            ob = gr.Button("Compare every design", variant="primary")
            ot = gr.Dataframe(label="Five designs of the same assistant, one scorecard", wrap=True)
            ob.click(ladder_view, None, ot)
        with gr.Tab("⏱️ Where the time goes"):
            gr.Markdown("One chat, every step on one timeline. Pick a design and a kind of question.")
            with gr.Row():
                wd = gr.Radio(DESIGNS, value=DESIGNS[0], label="Design")
                wi = gr.Radio(list(INTENTS.values()), value=INTENTS["where"], label="Kind of question")
            wb = gr.Button("Show the waterfall", variant="primary")
            wh = gr.HTML()
            wt = gr.Dataframe(label="The waterfall", wrap=True)
            wp = gr.Markdown()
            ws = gr.Dataframe(label="4,000 chats in Thaali's mix")
            wb.click(waterfall_view, [wd, wi], [wh, wt, wp, ws])
        with gr.Tab("💬 Ask Tiffin"):
            gr.Markdown("One golden chat, any design, any shortcut: the reply, how long it took, and every metric. "
                        "With a key, change the customer's words.")
            ad = gr.Radio(DESIGNS, value=DESIGNS[0], label="Design")
            aq = gr.Dropdown(CHATS, value=CHATS[0], label="Golden chat")
            ab_ = gr.CheckboxGroup([v[0] for v in A.BREAKS.values()], label="Shortcuts (try one)")
            aown = gr.Textbox(label="Or the customer's own words (needs a Claude key)", lines=1)
            ab = gr.Button("Ask", variant="primary")
            ah = gr.HTML()
            aa = gr.Textbox(label="Tiffin's reply", lines=4)
            at = gr.Dataframe(label="Scores", wrap=True)
            ar = gr.Markdown()
            ab.click(ask_view, [ad, aq, ab_, aown, session], [ah, aa, at, ar])
        with gr.Tab("📏 Pick the metric"):
            gr.Markdown("Every reply from every design and shortcut, scored two ways, against what people decided.")
            mb = gr.Button("Check the metrics", variant="primary")
            mt = gr.Dataframe(label="Which metric agrees with people", wrap=True)
            mf = gr.Dataframe(label="Wrong replies that word overlap passes", wrap=True)
            mm = gr.Dataframe(label="Right replies that word overlap fails", wrap=True)
            mb.click(metric_view, None, [mt, mf, mm])
        with gr.Tab("🧪 The gate"):
            gr.Markdown("The rules, signed before building, run by code. Quality is paired chat by chat with today; "
                        "speed is read from 4,000 simulated chats.")
            gd = gr.Radio(DESIGNS, value=DESIGNS[-1], label="Design")
            with gr.Row():
                gq = gr.Number(2.0, label="Right replies: worse by at most (points)")
                gf = gr.Number(M.RULES["first"][1], label="First words at most (s)")
                gw = gr.Number(M.RULES["whole"][1], label="Whole reply at most (s)")
                gc = gr.Number(100, label="Cost at most (% of today)")
            gs = gr.Radio(["p95 (19 chats in 20)", "average"], value="p95 (19 chats in 20)", label="Read speed as")
            gb = gr.Button("Run the gate", variant="primary")
            gh = gr.HTML()
            gt = gr.Dataframe(label="Every rule", wrap=True)
            gsc = gr.Dataframe(label="Scorecard")
            gb.click(gate_view, [gd, gq, gf, gw, gc, gs], [gh, gt, gsc])
        with gr.Tab("🔨 Break it"):
            gr.Markdown("Five shortcuts. Three change the assistant; two change only how you measure it.")
            xs = gr.Radio(SHORTCUTS, value=SHORTCUTS[0], label="Shortcut")
            xb = gr.Button("Try the shortcut", variant="primary")
            xh = gr.HTML()
            xt = gr.Dataframe(label="This shortcut", wrap=True)
            xw = gr.Dataframe(label="Golden chats it got wrong", wrap=True)
            xa = gr.Dataframe(label="All five", wrap=True)
            xb.click(break_view, xs, [xh, xt, xw, xa])
        with gr.Tab("💰 Business case"):
            gr.Markdown("Per year: fewer chats that need a person (slow replies make people give up on Tiffin), the "
                        "AI bill, and the cost of keeping it honest.")
            with gr.Row():
                rb = gr.Number(22, label="Build cost (₹ lakh)")
                rs = gr.Number(12, label="% asking for a person when slow (over 5 s)")
                rf = gr.Number(4, label="% asking for a person when fast")
                rr = gr.Number(42, label="₹ per human chat")
            rbtn = gr.Button("Work out the business case", variant="primary")
            rhd = gr.HTML()
            with gr.Row():
                rt = gr.Dataframe(label="Per year")
                ra = gr.Dataframe(label="Assumptions", wrap=True)
            rbtn.click(roi_view, [rb, rs, rf, rr], [rhd, rt, ra])
        with gr.Tab("📈 Two months of chats"):
            gr.Markdown("The shipped design stays fast only while nothing around it changes. **Two months of chats**: "
                        "120,000 rows (simulated), each with every step's seconds. Ask with SQL (DuckDB).")
            lb = gr.Button("Load the chats")
            li = gr.Markdown()
            lt = gr.Dataframe()
            lb.click(logs_view, None, [li, lt])
            lq = gr.Dropdown(list(scale.QUERIES), value=list(scale.QUERIES)[0], label="Ready-made question")
            lsql = gr.Code(scale.QUERIES[list(scale.QUERIES)[0]].strip(), language="sql", label="SQL",
                           interactive=True)
            lq.change(lambda k: scale.QUERIES[k].strip(), lq, lsql)
            lr = gr.Button("Run SQL", variant="primary")
            lerr = gr.Markdown()
            lres = gr.Dataframe(label="Result")
            lr.click(sql_view, lsql, [lres, lerr])
            gr.Markdown("**The alarms.** Every hour: the whole-reply p95, and the step that grew most. Every day: the "
                        "median reply length.")
            with gr.Row():
                at_ = gr.Slider(3, 6, value=4.5, step=0.1, label="Alarm when p95 is over (s)")
                ah_ = gr.Slider(1, 4, value=1, step=1, label="For this many hours in a row")
            ab2 = gr.Button("Check the alarms")
            am = gr.Markdown()
            ai = gr.Dataframe(label="Incidents", wrap=True)
            aq_ = gr.Dataframe(label="What the quality sample saw")
            ap = gr.LinePlot(x="date", y="whole reply p95 (s)", title="Whole-reply p95 by day, March and April")
            ab2.click(alarm_view, [at_, ah_], [am, ai, aq_, ap])
        gr.Markdown("<sub>Thaali Express, Tiffin, its customers, restaurants, orders and every log row are invented for "
                    "teaching. Without a key, a simulated assistant answers with each Claude model's typical mistakes; "
                    "step timings, prices (December 2026), the metrics, the statistics and the gate are real "
                    "code.</sub>")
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
