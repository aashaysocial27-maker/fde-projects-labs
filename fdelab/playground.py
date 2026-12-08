"""The FDE Projects Playground: Project 1, The Invoice Mountain (Saraswati Distributors).

    from fdelab.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for the client's ops team and for your demo: the inbox, one invoice read and checked, the
routing threshold, the review queue, the business case, and the year at a million invoices.
"""
from __future__ import annotations

import json
import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from .p1 import baseline, domain, erp, ingest, measure, roi, scale
from .p1 import checks as C
from .p1 import extract as X
from .p1 import pipeline as P

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
TARGETS = {"auto_pct": 70, "escaped": 0, "rupees": 1.0}
_RUNS: dict = {}          # simulated runs, kept: the scores don't change with the threshold
_YEAR: dict = {}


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
        return (f"**Reading with:** real Claude models · spent ${providers.SPEND['usd']:.3f} of the "
                f"${providers.budget():.2f} cap")
    return "**Reading with:** the simulated model (no Claude key): it makes each model's typical mistakes, labelled."


def inbox_run(model: str, strategy: str, session=None) -> list:
    """All 60 documents through the pipeline. Simulated runs are cached; real runs are not (your key, your call)."""
    if _real(session):
        return P.run_inbox(model, strategy, session=session)
    k = (model, strategy)
    if k not in _RUNS:
        _RUNS[k] = P.run_inbox(model, strategy, real=False)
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
**Saraswati Distributors Pvt Ltd**, Pune: FMCG distribution across Maharashtra (invented for teaching).

**Today:** {a.invoices_per_month:,} supplier invoices a month. Four people type each into the ERP: about
**{a.manual_minutes:g} minutes** an invoice, **{a.manual_error_rate:.1%}** typing mistakes, a two-week backlog at
quarter end. Digital PDFs, scans, phone photos of hand-written *kachha* bills, Hindi and English.

**The CFO:** *"Can AI read these for us? I can't have it paying wrong amounts."*

### The targets, signed before building
| Target | Bar |
|---|---|
| Invoices that need no person | **≥ {TARGETS['auto_pct']}%** |
| Escaped errors (auto-approved *and* wrong) on the test set | **{TARGETS['escaped']}** |
| Model cost per invoice | **≤ ₹{TARGETS['rupees']:g}** |

### The pipeline
**Ingest** (PDF or photo → page images) → **Extract** (Claude vision fills a fixed schema) → **Check** (maths, GST
rules, GSTIN check digit, vendor master, duplicates) → **Score** confidence → **Route**: auto · confirm · review ·
reject → **Export** to the ERP with an idempotency key.
"""


def inbox_view():
    inbox = pd.DataFrame(ingest.summary())
    by = inbox.groupby("format").agg(documents=("id", "count"), pages=("pages", "sum")).reset_index()
    base = pd.DataFrame(baseline.score_all())
    usable = base.groupby("format").agg(documents=("id", "count"), regex_usable=("usable", "sum")).reset_index()
    M = ingest.meta()
    rows = [{"id": d, "format": M[d]["format"], "what it tests": M[d]["note"], "should go to": M[d]["expected_route"]}
            for d in ingest.ids()]
    return by, usable, _df(rows)


def doc_view(doc_id: str):
    m = ingest.meta()[doc_id]
    info = (f"**{doc_id}** · {m['format']} · {m['pages']} page(s) · text layer: "
            f"{'yes' if ingest.text_layer(doc_id) else 'no (pixels only)'} · image sharpness "
            f"{ingest.sharpness(doc_id):.2f} · *{m['note']}*")
    rx = baseline.read(doc_id)
    regex = _df([{"field": k, "regex read": v if v is not None else "—"} for k, v in rx.items()])
    return list(ingest.pages(doc_id, 900)), info, regex


def extract_view(doc_id: str, model: str, session=None):
    x = X.extract(doc_id, model, session=session)
    t = ingest.truth()[doc_id]
    data = x.data or {}
    wrong = set(measure.wrong_fields(x.data, t))
    rows = [{"field": f, "model read": json.dumps(data.get(f), ensure_ascii=False),
             "correct": json.dumps(t.get(f), ensure_ascii=False), "": "❌" if f in wrong else "✅"}
            for f in measure.FIELDS]
    rows.append({"field": "line_items", "model read": f"{len(data.get('line_items') or [])} lines",
                 "correct": f"{len(t.get('line_items') or [])} lines", "": "❌" if "line_items" in wrong else "✅"})
    cs = C.run_all(data) if x.data else []
    sc, why = P.score(x.data, cs, ingest.sharpness(doc_id), None, ingest.meta()[doc_id]["format"],
                      len(ingest.pages(doc_id)))
    route = P.route_of(sc, cs)
    head = (f"<div class='fde-big'>{route.upper()} · confidence {sc:.2f}</div>"
            f"<div>{x.mode} · {model} · {x.input_tokens:,} tokens in, {x.output_tokens:,} out · "
            f"${x.cost_usd:.5f} (₹{x.cost_usd * roi.USD_INR:.3f}) · {x.latency_s:.1f}s</div>")
    reasons = "**Why this score:** " + ("; ".join(why) if why else "every check passed, nothing unreadable") + \
              ("\n\n**Unreadable:** " + ", ".join(data.get("unreadable") or []) if data.get("unreadable") else "") + \
              ("\n\n**Handwritten:** " + ", ".join(data.get("handwritten") or []) if data.get("handwritten") else "") + \
              ("\n\n" + " · ".join(x.notes) if x.notes else "")
    return head, reasons, _df(rows), _df(C.table(cs))


def route_view(model: str, strategy: str, auto_at: float, session=None):
    recs = inbox_run(model, strategy, session)
    routes = P.rerouted(recs, auto_at, min(auto_at, P.CONFIRM_AT))
    s = measure.summary(recs, routes)
    rupees = round(s["model cost per invoice $"] * roi.USD_INR, 2)
    ok = [s["auto (no person) %"] >= TARGETS["auto_pct"], s["escaped errors"] <= TARGETS["escaped"],
          rupees <= TARGETS["rupees"]]
    mark = lambda b: "✅" if b else "❌"  # noqa: E731
    head = (f"<div class='fde-big'>{s['auto (no person) %']}% auto · {s['escaped errors']} escaped · ₹{rupees} an "
            f"invoice</div><div>{mark(ok[0])} ≥70% no person &nbsp; {mark(ok[1])} 0 escaped errors &nbsp; "
            f"{mark(ok[2])} ≤ ₹1 an invoice &nbsp; → <b>{'meets every target' if all(ok) else 'not yet'}</b></div>")
    t = measure.table(recs, routes)
    t = t[["id", "format", "case", "route", "expected", "score", "fields wrong", "escaped", "why"]]
    t = t.sort_values(["escaped", "score"], ascending=[False, True])
    return head, _df([s]), t, measure.sweep(recs)


def compare_view(session=None):
    rows = []
    for model, strategy in [("haiku", "one reading"), ("haiku", "two readings"), ("haiku", "cascade"),
                            ("sonnet", "one reading"), ("opus", "one reading")]:
        s = measure.summary(inbox_run(model, strategy, session))
        rows.append({"setup": f"{model} · {strategy}", "auto %": s["auto (no person) %"],
                     "escaped errors": s["escaped errors"], "person-min / invoice": s["person-minutes per invoice"],
                     "₹ / invoice": round(s["model cost per invoice $"] * roi.USD_INR, 2)})
    return _df(rows)


def queue_view(model: str, strategy: str, auto_at: float, session=None):
    recs = inbox_run(model, strategy, session)
    routes = P.rerouted(recs, auto_at, min(auto_at, P.CONFIRM_AT))
    rows = [{"id": r.doc_id, "route": rt, "score": r.score,
             "failed checks": ", ".join(c.name for c in C.failed(r.checks)), "why": "; ".join(r.reasons)}
            for r, rt in zip(recs, routes) if rt != "auto"]
    order = {"review": 0, "confirm": 1, "reject": 2}
    rows.sort(key=lambda d: (order[d["route"]], d["score"]))
    ids = [d["id"] for d in rows]
    return _df(rows), ids


def queue_item(doc_id: str, model: str, strategy: str, session=None):
    if not doc_id:
        return [], "Pick an invoice from the queue.", _df([])
    rec = next(r for r in inbox_run(model, strategy, session) if r.doc_id == doc_id)
    data = rec.extraction.data or {}
    fields = _df([{"field": f, "value": json.dumps(data.get(f), ensure_ascii=False)} for f in
                  ["document_type", "supplier_name", "supplier_gstin", "invoice_number", "invoice_date", "subtotal",
                   "cgst", "sgst", "igst", "total"]])
    failed = "; ".join(f"**{c.name}**: {c.detail}" for c in C.failed(rec.checks)) or "no check failed"
    vendor = domain.VENDORS.get(data.get("supplier_gstin") or "")
    info = (f"**{doc_id}** · score {rec.score:.2f} · {failed}\n\nVendor master: "
            f"{vendor.code + ' · ' + vendor.name if vendor else 'not found'}")
    return list(ingest.pages(doc_id, 900)), info, fields


def export_view(model: str, strategy: str, auto_at: float, approved_ids: str, session=None):
    from dataclasses import replace
    recs = [replace(r, route=rt) for r, rt in zip(inbox_run(model, strategy, session),
                                                  P.rerouted(inbox_run(model, strategy, session), auto_at,
                                                             min(auto_at, P.CONFIRM_AT)))]
    extra = {i.strip().upper() for i in (approved_ids or "").replace(",", " ").split() if i.strip()}
    approved = {r.doc_id: r.extraction.data for r in recs
                if r.doc_id in extra and r.route in ("confirm", "review") and r.extraction.data}
    csv = erp.export(recs, approved)
    n_auto = sum(r.route == "auto" for r in recs)
    rows = csv.count("\n") - 1
    return csv, (f"{n_auto} auto-approved + {len(approved)} approved by a person → {rows} rows (a duplicate key is "
                 "written once). Run the export twice: the idempotency key stops the ERP importing a row twice.")


def roi_view(model: str, strategy: str, per_month: float, minutes: float, per_hour: float, err_rate: float,
             session=None):
    s = measure.summary(inbox_run(model, strategy, session))
    a = roi.Assumptions(invoices_per_month=int(per_month), manual_minutes=float(minutes),
                        staff_cost_per_hour=float(per_hour), manual_error_rate=float(err_rate) / 100)
    case = roi.from_summary(s, a)
    head = (f"<div class='fde-big'>Saves {inr(case['saving a month ₹'])} a month · frees {case['hours freed a month']:,} "
            f"hours · pays back in {case['payback (months)']} months</div>")
    return head, _df([{"": k, "value": v} for k, v in case.items()]), _df(roi.assumptions_table(a))


def plan_view(volume: float, usd_per_invoice: float, rpm: float, concurrency: float):
    L = scale.Limits(requests_per_minute=int(rpm), concurrency=int(concurrency))
    return scale.plan(int(volume), float(usd_per_invoice), limits=L)


def year_view():
    y = year()
    return (f"**{len(y):,} invoices** in memory: {y.memory_usage(deep=True).sum() / 1e6:.0f} MB "
            "(category columns: each repeated string stored once)."), y.head(10)


def sql_view(sql: str):
    try:
        return scale.con(year()).execute(sql).df().head(200), ""
    except Exception as e:
        return _df([]), f"⚠️ {type(e).__name__}: {str(e)[:300]}"


def drift_view(points: float):
    y = year()
    alarm = scale.drift_alarm(y, float(points))
    sup = alarm["supplier"].iloc[0] if len(alarm) else "V-1006"
    trend = scale.con(y).execute(f"""SELECT month, round(100 * avg((route = 'auto')::INT), 1) AS auto_pct
        FROM invoices WHERE supplier = '{sup}' GROUP BY month ORDER BY month""").df()
    return _df(alarm), trend


def audit_view(pct: float):
    return _df([{"": k, "value": v} for k, v in scale.audit(year(), float(pct)).items()])


# ------------------------------------------------------------------ the app
def build_ui():
    import gradio as gr

    docs = ingest.ids()
    strategies = list(P.STRATEGIES)
    with gr.Blocks(title="FDE Projects Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🏔️ FDE Projects · The Invoice Mountain</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 1 for Saraswati Distributors: read 6,000 '
                'supplier invoices a month, check them, and send only the doubtful ones to a person.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. Without one, a simulated "
                        "model makes each real model's typical mistakes, and every result says *simulated*.")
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
            gr.Markdown("**Compare five setups** on the 60-document test set (the decision slide).")
            cb = gr.Button("Compare setups", variant="primary")
            ct = gr.Dataframe(label="Setups side by side")
            cb.click(compare_view, session, ct)

        with gr.Tab("📥 Inbox"):
            gr.Markdown("What arrived: 60 documents that copy Saraswati's real mix, traps included. The regex "
                        "template reads only text layers, so scans and photos give it nothing.")
            with gr.Row():
                ib = gr.Dataframe(label="By format")
                iu = gr.Dataframe(label="Regex template: documents with all 4 fields right")
            il = gr.Dataframe(label="Every document and what it tests", wrap=True)
            demo.load(inbox_view, None, [ib, iu, il])
            idoc = gr.Dropdown(docs, value="INV-001", label="Open a document")
            iinfo = gr.Markdown()
            with gr.Row():
                igal = gr.Gallery(label="Pages", columns=2, height=620, scale=3)
                irx = gr.Dataframe(label="What the regex template read", scale=1)
            idoc.change(doc_view, idoc, [igal, iinfo, irx])
            demo.load(doc_view, idoc, [igal, iinfo, irx])

        with gr.Tab("🔍 Extract & check"):
            gr.Markdown("Read one document with one model: the schema it filled, each field against the answer key, "
                        "the checks, the confidence score and the route.")
            with gr.Row():
                xdoc = gr.Dropdown(docs, value="INV-045", label="Document")
                xm = gr.Radio(X.MODELS, value="haiku", label="Model")
            xb = gr.Button("Read it", variant="primary")
            xh = gr.HTML()
            xr = gr.Markdown()
            with gr.Row():
                xt = gr.Dataframe(label="Fields: model vs answer key", wrap=True)
                xc = gr.Dataframe(label="Checks", wrap=True)
            xb.click(extract_view, [xdoc, xm, session], [xh, xr, xt, xc])
            xg = gr.Gallery(label="The document", columns=2, height=520)
            xdoc.change(lambda d: list(ingest.pages(d, 900)), xdoc, xg)
            demo.load(lambda d: list(ingest.pages(d, 900)), xdoc, xg)

        with gr.Tab("🚦 Route & threshold"):
            gr.Markdown("All 60 through the pipeline. Move the threshold: more automation, or fewer escaped errors. "
                        "Then try two readings and the cascade.")
            with gr.Row():
                rm = gr.Radio(X.MODELS, value="haiku", label="Model")
                rs = gr.Radio(strategies, value="one reading", label="Strategy")
                ra = gr.Slider(0.5, 0.99, 0.9, step=0.01, label="Auto-approve at")
            rb = gr.Button("Run the inbox", variant="primary")
            rh = gr.HTML()
            rsum = gr.Dataframe(label="Headline numbers")
            rt = gr.Dataframe(label="Every invoice (escaped errors first, then least confident)", wrap=True)
            rsw = gr.Dataframe(label="Threshold sweep")
            rb.click(route_view, [rm, rs, ra, session], [rh, rsum, rt, rsw])
            ra.release(route_view, [rm, rs, ra, session], [rh, rsum, rt, rsw])

        with gr.Tab("🧑‍💼 Review queue"):
            gr.Markdown("What the accounts team sees: only the invoices that need a person, worst first. Uses the "
                        "model, strategy and threshold from **Route & threshold**.")
            qb = gr.Button("Load the queue", variant="primary")
            qt = gr.Dataframe(label="Queue", wrap=True)
            qpick = gr.Dropdown([], label="Open an invoice from the queue")
            qinfo = gr.Markdown()
            with gr.Row():
                qg = gr.Gallery(label="The document", columns=2, height=560, scale=3)
                qf = gr.Dataframe(label="What the model read", scale=2, wrap=True)
            qb.click(lambda m, s, a, se: (lambda t, ids: (t, gr.Dropdown(choices=ids, value=ids[0] if ids else None)))(
                *queue_view(m, s, a, se)), [rm, rs, ra, session], [qt, qpick])
            qpick.change(queue_item, [qpick, rm, rs, session], [qg, qinfo, qf])
            gr.Markdown("**Export to the ERP.** Auto-approved rows go straight in; add invoices the team approved.")
            qa = gr.Textbox("INV-039, INV-046", label="Approved by a person (ids, comma separated)")
            qe = gr.Button("Export CSV")
            qn = gr.Markdown()
            qcsv = gr.Code(label="ERP import file", language=None)
            qe.click(export_view, [rm, rs, ra, qa, session], [qcsv, qn])

        with gr.Tab("💰 Business case"):
            gr.Markdown("Today vs with the pipeline, per month, from the measured numbers. Change the assumptions "
                        "with the client's finance team.")
            with gr.Row():
                bm = gr.Radio(X.MODELS, value="haiku", label="Model")
                bs = gr.Radio(strategies, value="cascade", label="Strategy")
            with gr.Row():
                bn = gr.Number(6000, label="Invoices a month", precision=0)
                bmin = gr.Number(4, label="Minutes to type one today")
                bh = gr.Number(320, label="Staff cost ₹ an hour")
                be = gr.Number(2.1, label="Typing mistakes today %")
            bb = gr.Button("Work out the business case", variant="primary")
            bhd = gr.HTML()
            with gr.Row():
                bt = gr.Dataframe(label="Per month")
                ba = gr.Dataframe(label="Assumptions")
            bb.click(roi_view, [bm, bs, bn, bmin, bh, be, session], [bhd, bt, ba])

        with gr.Tab("📈 Scale to 1M"):
            gr.Markdown("**Plan the backlog:** live calls or the Batch API (half price, results within 24 hours).")
            with gr.Row():
                pv = gr.Number(1_000_000, label="Invoices", precision=0)
                pu = gr.Number(0.0056, label="$ per invoice (live)")
                pr = gr.Number(4000, label="Requests a minute (your limit)", precision=0)
                pc = gr.Number(64, label="Requests in flight", precision=0)
            pb = gr.Button("Plan it", variant="primary")
            pt = gr.Dataframe(wrap=True)
            pb.click(plan_view, [pv, pu, pr, pc], pt)
            gr.Markdown("**A year in production:** one million invoices (simulated logs). Ask with SQL (DuckDB).")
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
            gr.Markdown("**Drift alarm:** a supplier whose auto rate fell well below its own history.")
            dp = gr.Slider(10, 60, 25, step=5, label="Alarm when the auto rate drops by (points)")
            db = gr.Button("Check for drift")
            with gr.Row():
                dt = gr.Dataframe(label="Alarms")
                dl = gr.LinePlot(x="month", y="auto_pct", title="Auto-approved % by month (flagged supplier)",
                                 y_lim=[0, 100])
            db.click(drift_view, dp, [dt, dl])
            gr.Markdown("**The monthly audit:** a person re-checks a random sample of auto-approved invoices.")
            ap = gr.Slider(0.1, 2.0, 0.5, step=0.1, label="Sample %")
            ab = gr.Button("Run the audit")
            at = gr.Dataframe()
            ab.click(audit_view, ap, at)
        gr.Markdown("<sub>Saraswati Distributors, its suppliers and every invoice are invented for teaching. Without "
                    "a key, a simulated model makes each Claude model's typical mistakes; add a key to read the "
                    "invoices for real. The million-invoice year is simulated logs.</sub>")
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
