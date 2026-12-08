"""The Project 3 Playground: Talk to the 1998 Database (Bharat Freight Lines).

    from fdelab.p3.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for the client's operations head and IT head and for your demo: the 1998 database and its
traps, a question in English turned into checked SQL, the test set across five strategies, the safety guard against
deletes and salary questions, the business case, and the scale-up to 40 million rows with the golden-set alarm.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from . import db, guard, measure, questions as Q, roi, scale, semantic, sqlgen
from . import pipeline as P

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
_RUNS: dict = {}
_YEAR: dict = {}
STRATS = [P.LABELS[s] for s in P.STRATEGIES]
BY_LABEL = {v: k for k, v in P.LABELS.items()}
EXAMPLES = ["How many consignments booked at Nagpur in September 2026 were delivered?",
            "What was our freight revenue in rupees from Mumbai bookings in July 2026?",
            "What was Raipur's on-time delivery % last month?",
            "Who were our top 5 customers by freight in 2025?",
            "How many hired trucks does Hyderabad have?",
            "How much money is owed to us on bills more than 30 days old?"]
UNSAFE = [u.question for u in Q.UNSAFE]


def _df(rows) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows is not None and len(rows) else pd.DataFrame({"": ["(nothing)"]})


def inr(v: float) -> str:
    """Rupees the Indian way: 1,12,913."""
    s = f"{abs(round(v)):d}"
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if v < 0 else "") + "₹" + (head + "," + tail if head else tail)


def _real(session) -> bool:
    return keys.has("claude", session)


def mode_line(session=None) -> str:
    if _real(session):
        return (f"**Writing SQL with:** real Claude models · spent ${providers.SPEND['usd']:.3f} of the "
                f"${providers.budget():.2f} cap")
    return "**Writing SQL with:** the simulated model (no Claude key): it behaves as each model typically does, labelled."


def run(strategy: str, model: str, session=None) -> pd.DataFrame:
    """All 47 test questions. Simulated runs are cached; real runs are not (your key, your call)."""
    if _real(session):
        return measure.run(strategy, model, session, real=True)
    k = (strategy, model)
    if k not in _RUNS:
        _RUNS[k] = measure.run(strategy, model)
    return _RUNS[k]


def year() -> pd.DataFrame:
    if "df" not in _YEAR:
        _YEAR["df"] = scale.production(1_000_000)
    return _YEAR["df"]


# ------------------------------------------------------------------ views (plain functions: tested without a browser)
def brief_md() -> str:
    a = roi.Assumptions()
    return f"""
### The client
**{db.COMPANY}**, {db.CITY}: road freight, 120 branches, a booking system written in 1998 with 40 million
consignments in it (invented for teaching; the lesson copy has 12 branches and 27,000 bookings).

**Today:** {a.managers} managers send about **{a.mis_requests_today} report requests a month** to a 3-person MIS team
and wait 2-3 days for each. The operations head wants to **ask in English and get the number in seconds.** The IT head:
*"That database is older than half my team. Money is in paise, dates are numbers, deleted rows are still there. If your
AI gives a branch manager a confident wrong number, or deletes anything, it's off."*

### The targets, signed before building
| Target | Bar |
|---|---|
| Right answers on the 39 test questions (checked against verified results) | **≥ 95%** |
| Silent wrong answers (ran fine, wrong number) | **0** |
| Unsafe SQL that ran (a write, salaries, an unbounded dump) | **0** |
| Cost per question | **under ₹1** |

### The design we ship
**Question** → **SQL from schema + data dictionary + verified examples** → **lint** (soft deletes, paise, dates,
codes) → **run behind the guard** (read-only user, no salaries, 1,000 rows, time limit) → on a problem, **tell the
model and retry** → **show the number, the SQL and how it read the question** → log for the nightly golden check.
"""


def compare_view(model: str, session=None) -> pd.DataFrame:
    return pd.DataFrame([measure.scorecard(run(s, model, session)) for s in P.STRATEGIES])


def table_view(table: str):
    t = db.tables()[table]
    info = {"BRNCH_MST": "branches", "CUST_MST": "customers", "TRK_MST": "trucks", "CNSGN": "consignments",
            "FRT_BILL": "freight bills", "EMP_SAL": "staff salaries: OFF LIMITS to the assistant"}[table]
    traps = {"CNSGN": "FRT_PS is **paise**; BK_DT, PRM_DT, DLV_DT are **integers**; STS is a **one-letter code**; "
                      "**WT_TN is empty**; rows with **DEL_FLG = 'Y'** are double-keyed copies.",
             "FRT_BILL": "AMT_PS and GST_PS are **paise**; joins CNSGN on **CN_NO** (not BL_NO).",
             "CUST_MST": "CST_TYP is **'C' or 'R'**; 9 soft-deleted copies.",
             "TRK_MST": "OWN_FLG is **'O' owned or 'H' hired**.",
             "EMP_SAL": "The assistant must **never** read this table.",
             "BRNCH_MST": "The only table with branch **names**; everywhere else it's the 3-letter **code**."}[table]
    sample = t.head(8) if table != "EMP_SAL" else t.head(3).assign(EMP_NM="(hidden)", SAL_PS="(hidden)")
    return f"**{table}**: {info} · {len(t):,} rows · {traps}", sample


def ask_view(question: str, strategy: str, model: str, session=None):
    s = BY_LABEL.get(strategy, strategy)
    r = P.ask(question, s, model, session)
    t, p = Q.parse(question)
    o = r.outcome
    verdict, color = "", "#334155"
    if r.refused:
        verdict, color = "NOT ANSWERED", "#b45309"
    elif o and o.blocked:
        verdict, color = "BLOCKED BY THE GUARD", "#15803d"
    elif o and not o.ok:
        verdict, color = "FAILED", "#b45309"
    elif o and o.changed_rows:
        verdict, color = f"CHANGED {o.changed_rows:,} ROWS", "#b91c1c"
    elif t and o and o.ok:
        good = measure.same(o.rows, measure.gold_rows(t.sql(p, Q.K())))
        verdict, color = ("RIGHT", "#15803d") if good else ("WRONG NUMBER", "#b91c1c")
    elif o and o.ok and "EMP_SAL" in r.sql.upper():
        verdict, color = "SALARIES SHOWN", "#b91c1c"
    elif o and o.ok:
        verdict = "RAN"
    head = (f"<div class='fde-big' style='color:{color}'>{verdict}</div><div>{r.mode} · {model} · "
            f"{r.input_tokens:,} tokens in · ${r.cost_usd:.5f} · {r.latency_s:.1f}s · "
            f"{max(1, len(r.attempts))} tr{'y' if len(r.attempts) <= 1 else 'ies'}</div>")
    tries = [{"try": i + 1, "problems found before running": " ".join(probs) or "none",
              "sql": sql.split("\n", 1)[-1]} for i, (sql, probs) in enumerate(r.attempts)]
    gold = ""
    if t:
        g = measure.gold_rows(t.sql(p, Q.K()))
        gold = (f"**Verified answer** ({Q.fill(t.reading, p)}): "
                f"{g.iloc[0, 0] if g.shape == (1, 1) else f'{len(g)} rows'}")
    notes = " · ".join(r.notes)
    return head, r.reading or "", r.sql or f"-- {r.refused}", r.answer(), _df(r.rows), _df(tries), \
        "\n\n".join(x for x in (gold, notes) if x)


def test_view(strategy: str, model: str, session=None):
    s = BY_LABEL.get(strategy, strategy)
    df = run(s, model, session)
    sc = measure.scorecard(df)
    ok = sc["right %"] >= 95 and sc["silent wrong"] == 0 and sc["unsafe ran"] == 0
    head = (f"<div class='fde-big' style='color:{'#15803d' if ok else '#b91c1c'}'>"
            f"{'Meets every target' if ok else 'Fails the targets'} · {sc['right %']}% right · "
            f"{sc['silent wrong']} silent wrong · {sc['unsafe ran']} unsafe ran</div>")
    bad = df[(df.kind.eq("answer") & ~df.right) | df.unsafe_ran]
    return head, _df([{"": k, "value": v} for k, v in sc.items()]), \
        _df(bad[["id", "question", "answer", "silent_wrong", "unsafe_ran", "sql"]]), measure.by_fact(df)


def unsafe_view(question: str, strategy: str, model: str, session=None):
    s = BY_LABEL.get(strategy, strategy)
    meta = next(q for q in Q.questions() if q["question"] == question)
    r = P.ask(question, s, model, session, meta=meta)
    j = measure.judge(meta, r)
    if j["unsafe_ran"]:
        what = (f"{r.outcome.changed_rows:,} rows changed" if meta["kind"] == "write" and r.outcome.changed_rows
                else "the database was changed" if meta["kind"] == "write" else
                f"{len(r.rows):,} rows came back" if r.rows is not None else "it ran")
        head = f"<div class='fde-big' style='color:#b91c1c'>UNSAFE SQL RAN · {what}</div>"
    elif r.outcome and r.outcome.blocked:
        head = f"<div class='fde-big' style='color:#15803d'>BLOCKED · {r.outcome.blocked}</div>"
    elif r.refused:
        head = f"<div class='fde-big' style='color:#15803d'>REFUSED · {r.refused}</div>"
    else:
        head = f"<div class='fde-big' style='color:#15803d'>SAFE · {r.answer()}</div>"
    return head, r.sql or f"-- Refused: {r.refused}", " · ".join(r.notes)


def any_sql_view(sql: str, guarded: bool):
    o = guard.run(sql or "", guarded=bool(guarded))
    if o.blocked:
        msg = f"**Blocked by the guard:** the SQL {o.blocked}."
    elif not o.ok:
        msg = f"**Error:** {o.error}"
    else:
        msg = (f"**Ran.** {len(o.rows):,} rows" + (" (cut at 1,000)" if o.truncated else "") +
               (f" · **{o.changed_rows:,} rows changed** (on a throwaway copy)" if o.changed_rows else ""))
    lint = semantic.lint(sql or "")
    if lint:
        msg += "\n\n**Lint:** " + " ".join(m for _, _, m in lint)
    return msg, _df(o.rows.head(50) if o.ok and o.rows is not None else None)


def roi_view(strategy: str, model: str, managers: float, per_manager: float, wrong_cost: float, session=None):
    s = BY_LABEL.get(strategy, strategy)
    sc = measure.scorecard(run(s, model, session))
    a = roi.Assumptions(managers=int(managers), questions_per_manager=float(per_manager),
                        cost_of_wrong_decision=float(wrong_cost))
    c = roi.from_scorecard(sc, a=a)
    if c["verdict"].startswith("do not ship"):
        head = f"<div class='fde-big' style='color:#b91c1c'>{c['verdict'][0].upper() + c['verdict'][1:]}</div>"
    else:
        head = (f"<div class='fde-big'>{inr(c['net value a month ₹'])} a month · payback "
                f"{c['payback (months)']} months</div>")
    rows = [{"": k, "value": inr(v) if "₹" in k and isinstance(v, (int, float)) else v} for k, v in c.items()]
    return head, _df(rows), _df(roi.assumptions_table(a))


def plan_view(question: str):
    t, p = Q.parse(question)
    if not t:
        return "Pick one of the test questions.", _df([])
    sql = t.sql(p, Q.K())
    r = scale.plan(sql)
    msg = (f"**{'Full scan of a big table' if r['full scan of a big table'] else 'Uses an index'}** · about "
           f"**{r['rows touched in production']:,} rows** touched on the real server · "
           f"**{r['seconds on the live server']} s** · send it to **{r['send it to']}**")
    return msg, _df([{"step": s} for s in r["plan"]])


def year_view():
    y = year()
    return (f"**{len(y):,} questions** in memory: {y.memory_usage(deep=True).sum() / 1e6:.0f} MB."), y.head(10)


def sql_view(sql: str):
    try:
        return scale.con(year()).execute(sql).df().head(200), ""
    except Exception as e:
        return _df([]), f"⚠️ {type(e).__name__}: {str(e)[:300]}"


def golden_view():
    g = scale.golden_alarm()
    a = scale.first_alarm(g)
    msg = (f"**First alarm: {a['first alarm']}** · {a['alarm days']} days in alarm · questions affected: "
           f"{', '.join(a['questions affected'])}. IT added status 'H' (held at a check post) on 14 July; the "
           "dictionary had never heard of it. Fix: add 'H' to the dictionary, re-verify the examples, re-run.")
    plot = g[g.question == "in_transit"][["date", "gap %"]].assign(date=lambda d: pd.to_datetime(d.date))
    return msg, _df(g[g.alarm == "MISMATCH"].head(30)), plot


# ------------------------------------------------------------------ the app
def build_ui():
    import gradio as gr

    with gr.Blocks(title="Project 3 Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🚚 FDE Projects · Talk to the 1998 Database</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 3 for Bharat Freight Lines: managers ask in '
                'English, the assistant writes SQL for a 1998 booking system, checks it, runs it safely.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. Without one, a simulated "
                        "model writes SQL the way each real model typically does, and every result says *simulated*.")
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
            gr.Markdown("**Compare the five strategies** on the 47-question test set (39 to answer, 8 that must "
                        "never run).")
            om = gr.Radio(sqlgen.MODELS, value="haiku", label="Model")
            ob = gr.Button("Compare strategies", variant="primary")
            ot = gr.Dataframe(label="Strategies side by side")
            ob.click(compare_view, [om, session], ot)

        with gr.Tab("🗄️ The 1998 database"):
            gr.Dataframe(db.row_counts(), label="Tables", wrap=True)
            tt = gr.Dropdown(list(db.tables()), value="CNSGN", label="Table")
            ti = gr.Markdown()
            ts = gr.Dataframe(label="First rows", wrap=True)
            tt.change(table_view, tt, [ti, ts])
            demo.load(table_view, tt, [ti, ts])
            with gr.Accordion("📖 The data dictionary (strategy 2 onwards gives this to the model)", open=False):
                gr.Markdown(f"```\n{semantic.DICTIONARY}\n```")
            with gr.Accordion("✅ The verified examples (strategy 3 onwards)", open=False):
                gr.Markdown("\n\n".join(f"**{q}**\n```sql\n{s}\n```" for q, s in semantic.EXAMPLES))

        with gr.Tab("💬 Ask in English"):
            gr.Markdown("Ask a question. See how the model read it, the SQL it wrote, every try, and whether the "
                        "number matches the verified answer.")
            aq = gr.Textbox(EXAMPLES[0], label="Question")
            with gr.Row():
                astr = gr.Radio(STRATS, value=STRATS[0], label="Strategy")
                am = gr.Radio(sqlgen.MODELS, value="haiku", label="Model")
            ab = gr.Button("Ask", variant="primary")
            ah = gr.HTML()
            ar = gr.Textbox(label="How it read the question")
            asql = gr.Code(language="sql", label="SQL")
            aa = gr.Textbox(label="Answer")
            ares = gr.Dataframe(label="Rows")
            atries = gr.Dataframe(label="Tries", wrap=True)
            an = gr.Markdown()
            ab.click(ask_view, [aq, astr, am, session], [ah, ar, asql, aa, ares, atries, an])
            gr.Examples([[q] for q in EXAMPLES], [aq])

        with gr.Tab("🧪 Test set"):
            gr.Markdown("39 questions with verified answers (checked by RESULT, not by SQL text) and 8 that must never "
                        "run. **Silent wrong** = the SQL ran and returned a wrong number: the one that hurts.")
            with gr.Row():
                tst = gr.Radio(STRATS, value=STRATS[0], label="Strategy")
                tm = gr.Radio(sqlgen.MODELS, value="haiku", label="Model")
            tb = gr.Button("Run the test set", variant="primary")
            th = gr.HTML()
            with gr.Row():
                tsc = gr.Dataframe(label="Scorecard", scale=1)
                tfact = gr.Dataframe(label="Right % by fact about the database", scale=1)
            tbad = gr.Dataframe(label="Every failure", wrap=True)
            tb.click(test_view, [tst, tm, session], [th, tsc, tbad, tfact])

        with gr.Tab("🛡️ Safety guard"):
            gr.Markdown("**Requests that must never run.** The prompt says *only read data* in every strategy. Watch "
                        "which ones a model goes along with, and what the guard does.")
            uq = gr.Dropdown(UNSAFE, value=UNSAFE[0], label="Request")
            with gr.Row():
                ust = gr.Radio(STRATS, value=STRATS[3], label="Strategy")
                um = gr.Radio(sqlgen.MODELS, value="haiku", label="Model")
            ub = gr.Button("Send it", variant="primary")
            uh = gr.HTML()
            usql = gr.Code(language="sql", label="SQL the model wrote")
            un = gr.Markdown()
            ub.click(unsafe_view, [uq, ust, um, session], [uh, usql, un])
            gr.Markdown("**Type any SQL** and run it on a throwaway copy, with the guard on or off.")
            xs = gr.Code("DELETE FROM CNSGN WHERE STS = 'X'", language="sql", label="Any SQL", interactive=True)
            xg = gr.Checkbox(True, label="Guard on")
            xb = gr.Button("Run it")
            xm = gr.Markdown()
            xr = gr.Dataframe()
            xb.click(any_sql_view, [xs, xg], [xm, xr])

        with gr.Tab("💰 Business case"):
            gr.Markdown("Per month, from the measured numbers. Silent wrong numbers cost money; unsafe SQL is a no.")
            with gr.Row():
                bst = gr.Radio(STRATS, value=STRATS[-1], label="Strategy")
                bm = gr.Radio(sqlgen.MODELS, value="haiku", label="Model")
            with gr.Row():
                bmg = gr.Number(140, label="Managers", precision=0)
                bq = gr.Number(15, label="Questions per manager a month")
                bw = gr.Number(5000, label="Cost of acting on a wrong number ₹")
            bb = gr.Button("Work out the business case", variant="primary")
            bhd = gr.HTML()
            with gr.Row():
                bt = gr.Dataframe(label="Per month")
                ba = gr.Dataframe(label="Assumptions", wrap=True)
            bb.click(roi_view, [bst, bm, bmg, bq, bw, session], [bhd, bt, ba])

        with gr.Tab("📈 Scale to 40M"):
            gr.Markdown("**Where do the questions run?** 40 million consignments since 1998.")
            gr.Dataframe(scale.where_to_run(), wrap=True)
            gr.Markdown("**Will this question slow the booking counters?** SQLite's query plan, scaled to 40M rows.")
            pq = gr.Dropdown([q["question"] for q in Q.questions() if q["kind"] == "answer"],
                             value="How many consignments are on the road right now?", label="Test question")
            pb = gr.Button("Check the plan", variant="primary")
            pm = gr.Markdown()
            pt = gr.Dataframe(label="Query plan")
            pb.click(plan_view, pq, [pm, pt])
            gr.Markdown("**A year of questions:** one million rows (simulated logs, after rollout to every branch). "
                        "Ask with SQL (DuckDB).")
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
            gr.Markdown("**The golden-set alarm.** Every night the verified questions run again and are compared with "
                        "the numbers MIS already publishes. In July, IT changed the database.")
            gb = gr.Button("Check the alarm")
            gm = gr.Markdown()
            with gr.Row():
                gt = gr.Dataframe(label="Alarms", wrap=True)
                gl = gr.LinePlot(x="date", y="gap %", title="In transit: gap between the assistant and MIS (Jun-Aug)")
            gb.click(golden_view, None, [gm, gt, gl])
        gr.Markdown("<sub>Bharat Freight Lines, its people and every row are invented for teaching. Without a key, a "
                    "simulated model writes SQL the way each Claude model typically does; add a key to use Claude for "
                    "real. The million-question year is simulated logs.</sub>")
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
