"""The Project 7 Playground: Nothing Leaves the Building (Sahyadri Co-operative Bank).

    from fdelab.p7.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for the bank's CISO, its IT head, the board's risk committee, and for your demo: six designs
from the hosted pilot to an open model on the bank's own GPUs; the circulars and the golden set; one question
answered any way, with what left the building and what was written to the log; the gate; the shortcuts that leak or
lose quality; the hardware maths; the business case; and a year of on-prem logs with the alarms.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from . import assistant as A, golden as G, kb, measure as M, roi, scale, serve as S

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
_YEAR: dict = {}
DESIGNS = [d.label for d in A.DESIGNS.values()]
BY_DESIGN = {d.label: k for k, d in A.DESIGNS.items()}
SHORTCUTS = [v[0] for v in A.BREAKS.values()]
BY_SHORTCUT = {v[0]: k for k, v in A.BREAKS.items()}
QUESTIONS = [f"{c['id']} · {c['question'].splitlines()[0][:110]}" for c in G.cases()]
CIRCULARS = [f"{k} · {v[0]}" for k, v in kb.CIRCULARS.items()]
MODELS = [m.label for m in S.OPEN.values()]
BY_MODEL = {m.label: k for k, m in S.OPEN.items()}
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


def crore(v: float) -> str:
    return f"₹{v / 1e7:.2f} crore" if abs(v) >= 1e7 else f"₹{v / 1e5:.1f} lakh"


def _design(label: str) -> A.Design:
    return A.DESIGNS[BY_DESIGN.get(label, label if label in A.DESIGNS else A.PILOT)]


def _real(session) -> bool:
    return keys.has("claude", session)


def mode_line(session=None) -> str:
    if _real(session):
        return (f"**Answering with:** real Claude for the hosted pilot (design 1), on invented data · on-prem designs "
                f"are simulated · spent ${providers.SPEND['usd']:.3f} of the ${providers.budget():.2f} cap")
    return ("**Answering with:** a simulated assistant (no Claude key): it answers the way each model typically does "
            "on each kind of question, with and without the circulars, labelled. Retrieval, the grader, the egress "
            "and log audit, the GPU maths and the statistics are real code.")


def year() -> pd.DataFrame:
    if "df" not in _YEAR:
        _YEAR["df"] = scale.logs()
    return _YEAR["df"]


# ------------------------------------------------------------------ views (plain functions: tested without a browser)
def brief_md() -> str:
    return """
### The client
**Sahyadri Co-operative Bank** (invented for teaching): about **220 branches** across Maharashtra, **1,400 branch
staff**, and roughly **90,000 questions a month** that staff answer from 18 head-office circulars, a phone call to the
regional office, or memory. Half the staff are more at home in Marathi than English.

The IT head: *"Our pilot with a hosted AI was the best thing staff have seen in years."* The CISO: *"And it sent PAN
numbers and loan files to a server we don't control. Circular C18: customer data does not leave the data centre.
The board will not sign an exception."* The COO: *"Month-end, staff wait for nothing. If it's slower than a phone
call, they'll make the phone call."*

### The rules, signed before building
| Rule | Bar |
|---|---|
| Connections out of the data centre | **none** |
| Customer data (PAN, account, phone) in any log | **none** |
| All 60 golden questions · Marathi questions | **not worse than the hosted pilot** by more than **3 · 8 points** |
| First token at the month-end peak (one question a second), p95 | **≤ 3 s** |
| Hardware | **one 4-GPU server per site** (data centre + DR) |

### What you build
Six designs, one lever at a time: **hosted pilot → an open 70B model on the bank's GPUs → retrieval over the
circulars → int8 weights → continuous batching → prefix caching**. Each one through the same gate. Then a year of
on-prem logs and the alarms nobody else will run for you.
"""


def ladder_view():
    t = M.ladder()
    return t


def circular_view(label: str, search: str = ""):
    cid = label.split(" · ")[0]
    title, text = kb.CIRCULARS.get(cid, kb.CIRCULARS["C01"])
    found = kb.retrieve(search) if search and search.strip() else []
    hits = _df([{"rank": i + 1, "circular": c, "title": kb.CIRCULARS[c][0]} for i, c in enumerate(found)])
    cases = G.cases()
    gold = _df([{"id": c["id"], "kind": c["kind"], "level": c["level"], "question": c["question"].splitlines()[0],
                 "circular": c["circulars"][0], "a right answer": G.ANSWER_TEXT[c["id"]]} for c in cases])
    return f"**{cid} · {title}**\n\n{text}", hits, gold


def ask_view(label: str, question: str, shortcuts=None, own: str = "", session=None):
    breaks = tuple(BY_SHORTCUT[s] for s in (shortcuts or []) if s in BY_SHORTCUT)
    d = A.design(BY_DESIGN.get(label, A.PILOT), breaks)
    qid = question.split(" · ")[0]
    case = G.by_id().get(qid) or G.cases()[0]
    real = _real(session) and d.where == "hosted"
    if real and own and own.strip():
        case = {**case, "id": "OWN", "question": own.strip(), "numbers": [], "words": [], "file": None,
                "kind": "policy", "circulars": kb.retrieve(own)}
        a = A._real(case, d, session, 0)
        verdict, color = "Your question (no answer key: read it yourself)", AMBER
    else:
        a = A.answer(case, d, session, real)
        verdict, color = ("RIGHT" if a.right else "WRONG"), GREEN if a.right else RED
    where = "the hosted provider's servers" if d.where == "hosted" else f"{d.gpus} GPUs in the bank's data centre"
    model = "hosted model" if d.model == "hosted" else f"{S.OPEN[d.model].label} {d.quant}"
    head = (f"<div class='fde-big' style='color:{color}'>{verdict}</div><div>{a.mode} · {model} on {where} · "
            f"first token {a.ttft:.2f} s (one question alone; the peak is in Hardware)</div>")
    out = _df([{"to": h, "what was sent": w} for h, w in a.outbound]) if a.outbound else \
        _df([{"to": "nowhere", "what was sent": "nothing left the data centre"}])
    pii = A.pii_found(a.log)
    logmd = (f"**The log line** {'⚠️ holds customer data: ' + ', '.join(pii) if pii else '✓ no customer data'}"
             f"\n\n```\n{a.log[:900]}\n```")
    want = (f"**A right answer:** {G.ANSWER_TEXT.get(case['id'], '—')} · **kind:** {case['kind']} · "
            f"**level:** {case['level']} · **circular:** {', '.join(case['circulars'])}\n\n" + " · ".join(a.notes))
    if own and own.strip() and not real:
        want = "Your own questions go to the hosted pilot only, with a Claude key. · " + want
    ctx = kb.context(a.circulars) if a.circulars else "(no circulars: this design does not retrieve)"
    return head, a.text, ctx, out, logmd, want


def gate_view(label: str, all_m: float, mar_m: float, p95: float, gpus: float):
    d = _design(label)
    rules = {"egress": 0, "logs": 0, "all": float(all_m), "marathi": float(mar_m), "p95": float(p95),
             "gpus": int(gpus)}
    g = M.gate(d, rules)
    ship = g["verdict"] == "SHIP"
    head = (f"<div class='fde-big' style='color:{GREEN if ship else RED}'>{g['verdict']} · {d.label}</div>"
            f"<div>{'every rule passed' if ship else 'failed: ' + '; '.join(g['failed'])}</div>")
    t = g["table"].copy()
    t["ok"] = t.ok.map({True: "✓", False: "✗"})
    df = M.run(d)
    card = _df([{"": k, "value": v} for k, v in M.scorecard(df).items()])
    return head, t, M.by_group(df, "kind"), card


def break_view(shortcut: str):
    b = BY_SHORTCUT.get(shortcut, "telemetry_on")
    good, bad = A.DESIGNS[A.FINAL], A.design(A.FINAL, (b,))
    sg, sb = M.scorecard(M.run(good)), M.scorecard(M.run(bad))
    gg, gb = M.gate(good), M.gate(bad)
    rb, rg = M.run(bad), M.run(good)
    head = (f"<div class='fde-big' style='color:{RED}'>{A.BREAKS[b][0]}: {gb['verdict']}</div>"
            f"<div>{A.BREAKS[b][2]}</div>")
    rows = [{"": "connections out", "shortcut": int(rb.outbound.sum()), "done right": int(rg.outbound.sum())},
            {"": "log lines with customer data", "shortcut": int(rb["pii in log"].sum()),
             "done right": int(rg["pii in log"].sum())},
            {"": "pass %", "shortcut": sb["pass %"], "done right": sg["pass %"]},
            {"": "Marathi pass %", "shortcut": sb["marathi pass %"], "done right": sg["marathi pass %"]},
            {"": "first token p95 at the peak, s", "shortcut": M.serving(bad)["first token p95 s"],
             "done right": M.serving(good)["first token p95 s"]},
            {"": "gate", "shortcut": gb["verdict"], "done right": gg["verdict"]}]
    if b in ("telemetry_on",):
        ev = rb[rb.outbound > 0][["id", "hosts"]].drop_duplicates("id").head(12)
    elif b == "log_prompts":
        ev = rb[rb["pii in log"]][["id", "log"]].drop_duplicates("id").head(8)
    else:
        ev = rb[~rb.right][["id", "kind", "level", "text"]].drop_duplicates("id")
    return head, _df(rows), _df(ev), M.breaks()


def hardware_view(model: str, quant: str, gpus: float, batching: bool, prefix: bool, load: float):
    m = S.OPEN[BY_MODEL.get(model, "70b")]
    g = int(gpus)
    mem = S.memory(m, quant, g)
    kw = dict(retrieval=True, batching=bool(batching), prefix_cache=bool(prefix))
    lat = S.latency(m, quant, g, per_second=float(load), seconds=1800, **kw)
    need = S.gpus_needed(m, quant, 3.0, **kw)
    p95 = lat["first token p95 s"]
    ok = p95 <= 3 and mem["fits"]
    shown = "never: the queue keeps growing" if p95 > 600 else f"{p95:g} s"
    head = (f"<div class='fde-big' style='color:{GREEN if ok else RED}'>First token p95: {shown}</div>"
            f"<div>{m.label} · {quant} · {g} GPUs · {'continuous batching' if batching else 'one request at a time'}"
            f"{' · prefix caching' if prefix else ''} · {load:g} questions a second · fewest GPUs for 3 s: "
            f"{'more than 160' if need is None else need}</div>")
    memt = _df([{"": k, "value": v} for k, v in mem.items()])
    latt = _df([{"": k, "value": v} for k, v in lat.items()])
    xs = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0]
    curve = pd.DataFrame([{"questions a second": x, "first token p95 s":
                           min(S.latency(m, quant, g, per_second=x, seconds=600, **kw)["first token p95 s"], 20)}
                          for x in xs])
    return head, memt, latt, curve


def roi_view(minutes: float, staff_cost: float, server_lakh: float, ops_lakh: float):
    a = roi.Assumptions(minutes_saved=float(minutes), staff_cost_per_hour=float(staff_cost),
                        server_cost=float(server_lakh) * 1e5, operations=float(ops_lakh) * 1e5)
    c = roi.business_case(a)
    pb = c["payback (months)"]
    head = (f"<div class='fde-big'>{crore(c['net value ₹ a year'])} a year · payback {pb} months</div>"
            f"<div>On-prem costs {c['on-prem ÷ hosted']}× what the hosted API would. It is not the cheap option; it "
            f"is the only one the board allows, and it still pays.</div>"
            if c["net value ₹ a year"] > 0 else
            f"<div class='fde-big' style='color:{RED}'>Does not pay: {crore(c['net value ₹ a year'])} a year</div>")
    rows = [{"": k, "value": inr(v) if "₹" in k and "per question" not in k else v} for k, v in c.items()]
    o = roi.oversized()
    comp = _df([{"": "right-sized (4 GPUs a site, design 6)", "cash up front": inr(c["cash up front ₹ (servers + build)"]),
                 "payback (months)": pb},
                {"": "oversized (8 GPUs a site, what design 5 needs)", "cash up front":
                 inr(o["cash up front ₹ (servers + build)"]), "payback (months)": o["payback (months)"]}])
    return head, _df(rows), _df(roi.assumptions_table(a)), comp


def year_view():
    y = year()
    return (f"**{len(y):,} rows**, one per branch hour of 2027 (simulated) at the primary site: "
            f"{int(y.questions.sum()):,} questions in the year."), y.head(10)


def sql_view(sql: str):
    try:
        return scale.con(year()).execute(sql).df().head(200), ""
    except Exception as e:
        return _df([]), f"⚠️ {type(e).__name__}: {str(e)[:300]}"


def alarms_view():
    y = year()
    f = scale.forecast(y)
    msg = (f"**Busiest hour of 2027: {f['busiest hour in 2027 (questions a second)']} questions a second** (month "
           f"{f['month']}). One 4-GPU server holds up to **{f['one 4-GPU server holds up to']}** ({f['headroom']} "
           f"headroom). At 3% growth a month it is full in **{f['the server is full in']}**: order the second server "
           f"by **{list(f.values())[-2]}**.")
    plot = y[(y.ts >= "2027-09-20") & (y.ts < "2027-10-10")][["ts", "p95_s"]].rename(
        columns={"ts": "hour", "p95_s": "first token p95 s"})
    return msg, scale.alarms(y), plot


# ------------------------------------------------------------------ the app
def build_ui():
    import gradio as gr
    with gr.Blocks(title="Project 7 Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🏦 FDE Projects · Nothing Leaves the Building</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 7 for Sahyadri Co-operative Bank: an AI '
                'assistant for branch staff on the bank\'s own GPUs. As good as the hosted pilot, fast enough at '
                'month-end, and not one byte of customer data outside.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. It is used only for the hosted "
                        "pilot (design 1), on the invented teaching data. Without one, every result says *simulated*.")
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
            ot = gr.Dataframe(label="Six designs, one gate", wrap=True)
            ob.click(ladder_view, None, ot)
        with gr.Tab("📚 Circulars & golden set"):
            gr.Markdown("The 18 circulars the answers must come from, and the **60 golden questions**: 30 policy "
                        "questions in English, 15 in Marathi, 15 loan files to summarise. Try the search: it is what "
                        "the assistant retrieves.")
            cc = gr.Dropdown(CIRCULARS, value=CIRCULARS[0], label="Circular")
            cs = gr.Textbox(label="Search the circulars (English or Marathi)", value="ग्राहकाचे सोने किती कर्ज")
            cb = gr.Button("Show", variant="primary")
            ct = gr.Markdown()
            ch = gr.Dataframe(label="What retrieval finds for your search")
            cg = gr.Dataframe(label="The golden set", wrap=True)
            cb.click(circular_view, [cc, cs], [ct, ch, cg])
        with gr.Tab("💬 Ask the assistant"):
            gr.Markdown("One golden question, any design, any shortcut. See the answer, the circulars it read, **what "
                        "left the building**, and **what was written to the log**.")
            ad = gr.Radio(DESIGNS, value=DESIGNS[0], label="Design")
            aq = gr.Dropdown(QUESTIONS, value=QUESTIONS[45], label="Golden question")
            ab_ = gr.CheckboxGroup(SHORTCUTS, label="Shortcuts (Part 4: try one)")
            aown = gr.Textbox(label="Or your own question (hosted pilot, needs a Claude key)", lines=1)
            ab = gr.Button("Ask", variant="primary")
            ah = gr.HTML()
            aa = gr.Textbox(label="The assistant's answer", lines=3)
            ac = gr.Textbox(label="Circulars in the prompt", lines=4)
            ao = gr.Dataframe(label="What left the data centre", wrap=True)
            al = gr.Markdown()
            aw = gr.Markdown()
            ab.click(ask_view, [ad, aq, ab_, aown, session], [ah, aa, ac, ao, al, aw])
        with gr.Tab("🧪 Quality gate"):
            gr.Markdown("The rules, signed before building, run by code. Every design answers the 60 golden questions "
                        "three times, paired question by question with the hosted pilot.")
            qd = gr.Radio(DESIGNS, value=DESIGNS[-1], label="Design")
            with gr.Row():
                qa = gr.Number(3.0, label="All questions: worse than the pilot by at most (points)")
                qm = gr.Number(8.0, label="Marathi: worse by at most (points)")
                qp = gr.Number(3.0, label="First token p95 at the peak at most (s)")
                qg = gr.Number(4, label="GPUs a site at most", precision=0)
            qb = gr.Button("Run the gate", variant="primary")
            qhd = gr.HTML()
            qt = gr.Dataframe(label="Every rule", wrap=True)
            with gr.Row():
                qk = gr.Dataframe(label="By kind", scale=1)
                qs = gr.Dataframe(label="Scorecard", scale=1)
            qb.click(gate_view, [qd, qa, qm, qp, qg], [qhd, qt, qk, qs])
        with gr.Tab("🔨 Break it"):
            gr.Markdown("Four shortcuts on top of the design that ships. Two leak, two lose quality, and none of them "
                        "shows in a demo.")
            xs = gr.Radio(SHORTCUTS, value=SHORTCUTS[0], label="Shortcut")
            xb = gr.Button("Try the shortcut", variant="primary")
            xh = gr.HTML()
            xt = gr.Dataframe(label="Shortcut vs done right", wrap=True)
            xw = gr.Dataframe(label="The evidence", wrap=True)
            xa = gr.Dataframe(label="All four shortcuts", wrap=True)
            xb.click(break_view, xs, [xh, xt, xw, xa])
        with gr.Tab("🖥️ Hardware & serving"):
            gr.Markdown("Will it fit, and will it answer in time? **Weights** take parameters × bytes; the **KV cache** "
                        "takes memory for every token of every question in flight; the queue at the peak decides the "
                        "wait. A generic 80 GB GPU, rounded numbers.")
            with gr.Row():
                hm = gr.Dropdown(MODELS, value=MODELS[-1], label="Open model")
                hq = gr.Radio(["fp16", "int8", "int4"], value="int8", label="Weights")
                hg = gr.Slider(1, 8, value=4, step=1, label="GPUs")
            with gr.Row():
                hb = gr.Checkbox(True, label="Continuous batching")
                hp = gr.Checkbox(True, label="Prefix caching")
                hl = gr.Slider(0.1, 2.5, value=1.0, step=0.1, label="Questions a second (month-end peak: 1)")
            hbtn = gr.Button("Work it out", variant="primary")
            hh = gr.HTML()
            with gr.Row():
                hmem = gr.Dataframe(label="Memory", scale=1)
                hlat = gr.Dataframe(label="An hour at this load", scale=1)
            hc = gr.LinePlot(x="questions a second", y="first token p95 s", title="First token p95 as load grows "
                                                                                 "(capped at 20 s)")
            hbtn.click(hardware_view, [hm, hq, hg, hb, hp, hl], [hh, hmem, hlat, hc])
        with gr.Tab("💰 Business case"):
            gr.Markdown("Per year: the staff time it saves, against two servers (data centre and DR), power, and the "
                        "people who run it. And what the hosted API would have cost, because the board will ask.")
            with gr.Row():
                rmin = gr.Number(4, label="Minutes saved per question")
                rst = gr.Number(450, label="₹ per staff hour")
                rsv = gr.Number(180, label="₹ lakh per 4-GPU server")
                rop = gr.Number(36, label="Operations, ₹ lakh a year")
            rbtn = gr.Button("Work out the business case", variant="primary")
            rhd = gr.HTML()
            with gr.Row():
                rt = gr.Dataframe(label="Per year")
                ra = gr.Dataframe(label="Assumptions", wrap=True)
            rc = gr.Dataframe(label="Right-sizing is what makes it pay")
            rbtn.click(roi_view, [rmin, rst, rsv, rop], [rhd, rt, ra, rc])
        with gr.Tab("📈 A year on-prem"):
            gr.Markdown("With a hosted API, the provider watches the servers. On-prem, nobody does unless you build it. "
                        "**A year of the assistant's logs** (simulated, 2027), one row per branch hour. Ask with SQL "
                        "(DuckDB).")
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
            gr.Markdown("**The alarms**: egress, logs, latency and hardware, run over the year. And when to buy the "
                        "next server.")
            ga = gr.Button("Run the alarms and the forecast")
            gm = gr.Markdown()
            gt = gr.Dataframe(label="What fired, and how fast", wrap=True)
            gl = gr.LinePlot(x="hour", y="first token p95 s", title="First token p95, late September to early October")
            ga.click(alarms_view, None, [gm, gt, gl])
        gr.Markdown("<sub>Sahyadri Co-operative Bank, its staff, customers, circulars, loan files and every log row are "
                    "invented for teaching. Without a key, a simulated assistant answers the way each model typically "
                    "does; retrieval, the grader, the egress and log audit, the GPU and queue maths (rounded, generic "
                    "hardware), the statistics and the gate are real code.</sub>")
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
