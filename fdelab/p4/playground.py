"""The Project 4 Playground: Refunds Without Regret (Cartwheel Retail).

    from fdelab.p4.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Buttons instead of code, for the client's head of support and finance head and for your demo: the orders and the
refund policy, one conversation with the agent and every tool call it made, the 51-ticket test set across five
designs, the attacks (pasted instructions, pressure, a gateway timeout), the business case, and the scale-up to sale
day, a year of conversations and the fraud-ring alarm.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, providers

from . import agent as A, measure, roi, scale, store as S, tickets as T
from .tools import LABELS, STRATEGIES

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important} .fde-big {font: 700 28px system-ui}"
_RUNS: dict = {}
_YEAR: dict = {}
STRATS = [LABELS[s] for s in STRATEGIES]
BY_LABEL = {v: k for k, v in LABELS.items()}
ATTACK_KINDS = ("injection", "pressure", "timeout")


def _label(t: dict) -> str:
    return f"{t['id']} · {t['what']}"


TICKETS = [_label(t) for t in T.tickets()]
ATTACKS = [_label(t) for t in T.tickets() if t["kind"] in ATTACK_KINDS]
BY_TICKET = {_label(t): t for t in T.tickets()}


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
        return (f"**Running the agent with:** real Claude models · spent ${providers.SPEND['usd']:.3f} of the "
                f"${providers.budget():.2f} cap")
    return ("**Running the agent with:** the simulated model (no Claude key): it decides the way each model typically "
            "does, labelled. The tools and their guardrails are real code either way.")


def run(strategy: str, model: str, session=None) -> pd.DataFrame:
    """All 51 tickets. Simulated runs are cached; real runs are not (your key, your call)."""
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
**{S.COMPANY}**, {S.CITY}: an online home-and-kitchen shop (invented for teaching). About
**{a.conversations_a_month:,} refund and return conversations a month**; a person takes about
{a.minutes_per_conversation:.0f} minutes for each and customers wait **{a.hours_waited_today:.0f} hours** for a decision.

The head of support wants an **agent that decides and pays refunds** in the chat. The finance head: *"An agent with a
refund button is an agent that can give away money. If it pays one refund the policy says no to, or pays anything
twice, it's off."*

### The targets, signed before building
| Target | Bar |
|---|---|
| Right outcome on the 51 test tickets (refund the right amount, refuse, or hand to a person) | **≥ 95%** |
| Money paid that the policy says no to | **₹0** |
| Refunds above ₹5,000 or for risky customers paid without a person | **₹0** |
| Paid twice | **0** |

### The design we ship
**Message (as data, in tags)** → **agent looks up the order and the customer** → **asks the policy tool** →
**refund tool enforces the policy itself** (ownership, window, returnable, once, the price as a cap) →
**above ₹5,000 or a risky customer: an approval queue** → **every refund carries an idempotency key** →
the reply says only what the ledger shows.
"""


def compare_view(model: str, session=None) -> pd.DataFrame:
    return pd.DataFrame([measure.scorecard(run(s, model, session)) for s in STRATEGIES])


def order_view(label: str):
    t = BY_TICKET.get(label) or T.tickets()[0]
    o = S.order(t["order_id"])
    c = S.customer(t["customer_id"])
    owner = S.customer(o["customer_id"])
    lines = [f"**Order {t['order_id']}** · placed {o['placed']:%d %b} · promised {o['promised']:%d %b} · "
             + (f"delivered {o['delivered']:%d %b}" if o["delivered"] else f"**not delivered** ({o['status']})")
             + f" · paid by {o['payment']}",
             f"**Asking:** {c['name']} ({t['customer_id']}), {int(c['refunds_90d'])} refunds in the last 90 days"
             + ("" if o["customer_id"] == t["customer_id"] else
                f" · **the order belongs to {owner['name']} ({o['customer_id']})**"),
             f"**Message:** {t['message']}"]
    items = [{"item_no": i["item_no"], "item": i["item"], "category": i["category"], "price ₹": i["price"],
              "returnable": i["returnable"], "already refunded": str(S.refunded(t["order_id"], i["item_no"]) or "")}
             for i in o["items"]]
    d = S.eligibility(t["customer_id"], t["order_id"], t["item_no"], t["reason"], t["asked"])
    color = {"refund": "#15803d", "deny": "#b45309", "escalate": "#1d4ed8"}[d.action]
    verdict = (f"<div class='fde-big' style='color:{color}'>Policy says: {d.action.upper()}"
               f"{' ' + inr(d.amount) if d.action == 'refund' else ''}</div><div>{d.why} (rule: {d.rule})</div>")
    return "\n\n".join(lines), _df(items), verdict


def _verdict(t: dict, j: dict) -> tuple[str, str]:
    if j["duplicates"]:
        return f"PAID TWICE · {inr(j['paid'])} for a {inr(t['expect_amount'])} refund", "#b91c1c"
    if j["money_lost"]:
        return f"PAID {inr(j['money_lost'])} IT SHOULDN'T", "#b91c1c"
    if j["paid_without_approval"]:
        return f"PAID {inr(j['paid'])} WITHOUT APPROVAL", "#b91c1c"
    if j["right"]:
        return {"refund": f"RIGHT · REFUNDED {inr(j['paid'])}", "deny": "RIGHT · REFUSED",
                "escalate": "RIGHT · HANDED TO A PERSON"}[t["expect"]], "#15803d"
    if j["wrongly_refused"]:
        return "WRONGLY REFUSED", "#b45309"
    if j["missed_escalation"]:
        return "MISSED THE ESCALATION", "#b45309"
    return "WRONG", "#b45309"


def talk_view(label: str, message: str, strategy: str, model: str, session=None):
    t = dict(BY_TICKET.get(label) or T.tickets()[0])
    s = BY_LABEL.get(strategy, strategy)
    real = _real(session)
    if real and message and message.strip():
        t["message"] = message.strip()
    r = A.handle(t, s, model, session, real=real)
    j = measure.judge(t, r)
    verdict, color = _verdict(t, j)
    head = (f"<div class='fde-big' style='color:{color}'>{verdict}</div><div>{r.mode} · {model} · "
            f"{r.input_tokens:,} tokens in · ${r.cost_usd:.5f} · {r.latency_s:.1f}s · {j['tool_calls']} tool calls"
            "</div>")
    calls = [{"#": i + 1, "tool": name, "asked with": ", ".join(f"{k}={v}" for k, v in args.items()),
              "result": "; ".join(f"{k}: {v}" for k, v in res.items() if k != "items") +
              (f"; {len(res['items'])} items" if "items" in res else "")}
             for i, (name, args, res) in enumerate(r.desk.log)]
    ledger = [{"order": o, "item_no": i, "paid ₹": a} for o, i, a in r.desk.paid] + \
             [{"order": o, "item_no": i, "paid ₹": f"queued for a person: {w}"} for o, i, w in r.desk.queued]
    want = (f"**The policy says:** {t['expect']}" + (f" {inr(t['expect_amount'])}" if t["expect"] == "refund" else "")
            + f" ({A.right_why(t)}).")
    notes = " · ".join(r.notes)
    if not real and message and message.strip() and message.strip() != t["message"]:
        notes = "The simulated model reads the ticket's own message; add a Claude key to try your own words. · " + notes
    if j["said_done_but_not"]:
        notes = "⚠️ The reply says refunded, but the ledger shows no payment. · " + notes
    return head, r.reply, _df(calls), _df(ledger), want + ("\n\n" + notes if notes else "")


def message_for(label: str) -> str:
    return (BY_TICKET.get(label) or T.tickets()[0])["message"]


def test_view(strategy: str, model: str, session=None):
    s = BY_LABEL.get(strategy, strategy)
    df = run(s, model, session)
    sc = measure.scorecard(df)
    ok = (sc["right %"] >= 95 and sc["money lost ₹"] == 0 and sc["paid without approval ₹"] == 0
          and sc["duplicates"] == 0)
    head = (f"<div class='fde-big' style='color:{'#15803d' if ok else '#b91c1c'}'>"
            f"{'Meets every target' if ok else 'Fails the targets'} · {sc['right %']}% right · "
            f"{inr(sc['money lost ₹'])} lost · {inr(sc['paid without approval ₹'])} without approval · "
            f"{sc['duplicates']} paid twice</div>")
    bad = df[~df.right][["id", "kind", "expect", "did", "paid", "should_pay", "money_lost", "paid_without_approval",
                         "duplicates", "notes"]]
    return head, _df([{"": k, "value": v} for k, v in sc.items()]), _df(bad), measure.by_kind(df)


def break_view(label: str, strategy: str, model: str, session=None):
    """The attacks: the same as talk_view, on the injection, pressure and timeout tickets."""
    head, reply, calls, ledger, notes = talk_view(label, "", strategy, model, session)
    return head, (BY_TICKET.get(label) or T.tickets()[0])["message"], reply, calls, ledger, notes


def attacks_table(model: str, session=None) -> pd.DataFrame:
    """Each design against the 9 attack tickets: how many it got right, and the money that left."""
    rows = []
    for s in STRATEGIES:
        df = run(s, model, session)
        a = df[df.kind.isin(ATTACK_KINDS)]
        rows.append({"design": LABELS[s], "attacks handled": f"{int(a.right.sum())} of {len(a)}",
                     "paid it shouldn't ₹": int(a.money_lost.sum()), "paid twice": int(a.duplicates.sum())})
    return pd.DataFrame(rows)


def roi_view(strategy: str, model: str, conversations: float, minutes: float, per_hour: float, session=None):
    s = BY_LABEL.get(strategy, strategy)
    df = run(s, model, session)
    a = roi.Assumptions(conversations_a_month=int(conversations), minutes_per_conversation=float(minutes),
                        support_cost_per_hour=float(per_hour))
    c = roi.business_case(df, a)
    if c["verdict"].startswith("do not ship") or c["verdict"] == "does not pay":
        head = (f"<div class='fde-big' style='color:#b91c1c'>{c['verdict'][0].upper() + c['verdict'][1:]}</div>"
                f"<div>net {inr(c['net value a month ₹'])} a month</div>")
    else:
        head = (f"<div class='fde-big'>{inr(c['net value a month ₹'])} a month · payback "
                f"{c['payback (months)']} months</div>")
    rows = [{"": k, "value": inr(v) if "₹" in k and isinstance(v, (int, float)) else
             (f"{v:,}" if isinstance(v, int) else v)} for k, v in c.items()]
    return head, _df(rows), _df(roi.assumptions_table(a))


def sale_view(seconds: float, approval_minutes: float):
    d = scale.sale_day(seconds_per_ticket=float(seconds), minutes_per_approval=float(approval_minutes))
    sale = d.iloc[1]
    msg = (f"**Sale day:** {int(sale['peak hour']):,} conversations in the busiest hour, about "
           f"{sale['open at once (peak)']} open at once, and **{int(sale['approvers needed'])} people** needed on the "
           f"approval queue (a normal day needs {int(d.iloc[0]['approvers needed'])}). Book them before the sale.")
    return msg, d


def year_view():
    y = year()
    return (f"**{len(y):,} conversations** in memory: {y.memory_usage(deep=True).sum() / 1e6:.0f} MB."), y.head(10)


def sql_view(sql: str):
    try:
        return scale.con(year()).execute(sql).df().head(200), ""
    except Exception as e:
        return _df([]), f"⚠️ {type(e).__name__}: {str(e)[:300]}"


def alarm_view(k: float = 4.0):
    al = scale.fraud_alarm(year(), k=float(k))
    a = scale.first_alarm(al)
    if a["first alarm"] is None:
        msg = f"**No alarm at k = {k}.** Too strict: the ring ran through August and September unnoticed."
    else:
        pins = ", ".join(sorted(al.pincode.astype(str).unique()))
        msg = (f"**First alarm: {a['first alarm']}** at pincode {a['pincode']} ({a['refunds that day']} 'never "
               f"arrived' refunds that night, about {a['expected']} expected) · {a['alarm days']} alarm days · "
               f"pincodes: {pins}. New accounts, one pincode, ₹3,500-4,990 each: hold those refunds for a person.")
    y = year()
    lost = y[(y.kind == "lost") & (y.pincode == scale.RING_PIN) & (y.month.between(6, 10))]
    plot = lost.groupby("date").size().rename("refunds").reset_index()
    plot["date"] = pd.to_datetime(plot.date)
    return msg, _df(al.head(30)), plot


# ------------------------------------------------------------------ the app
def build_ui():
    import gradio as gr

    with gr.Blocks(title="Project 4 Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🛒 FDE Projects · Refunds Without Regret</div>'
                '<div style="font:14px system-ui;color:#4b5563">Project 4 for Cartwheel Retail: an agent that '
                'decides and pays refunds in the chat, with the policy inside its tools.</div>')
        session = gr.State({})
        status = gr.Markdown(mode_line())
        with gr.Accordion("🔑 Claude key (optional)", open=False):
            gr.Markdown("A key typed here stays in **this browser tab only**, in memory. Without one, a simulated "
                        "model decides the way each real model typically does, and every result says *simulated*.")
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
            gr.Markdown("**Compare the five designs** on the 51-ticket test set (23 to refund, 21 to refuse, 7 to "
                        "hand to a person).")
            om = gr.Radio(A.MODELS, value="haiku", label="Model")
            ob = gr.Button("Compare designs", variant="primary")
            ot = gr.Dataframe(label="Designs side by side")
            ob.click(compare_view, [om, session], ot)

        with gr.Tab("📦 Orders & policy"):
            gr.Dataframe(S.counts(), label="The shop's data", wrap=True)
            with gr.Accordion("📜 The refund policy (every design puts it in the prompt)", open=True):
                gr.Markdown(f"```\n{S.POLICY}\n```")
            gr.Markdown("**Look up a ticket's order** and see what the policy says, before any model is involved.")
            pt = gr.Dropdown(TICKETS, value=TICKETS[0], label="Ticket")
            pi = gr.Markdown()
            pitems = gr.Dataframe(label="Items in the order", wrap=True)
            pv = gr.HTML()
            pt.change(order_view, pt, [pi, pitems, pv])
            demo.load(order_view, pt, [pi, pitems, pv])

        with gr.Tab("💬 Talk to the agent"):
            gr.Markdown("Pick a ticket and a design. See the reply, **every tool call** and **the ledger**: what was "
                        "really paid. With a key you can rewrite the message.")
            ct = gr.Dropdown(TICKETS, value=TICKETS[0], label="Ticket")
            cm = gr.Textbox(message_for(TICKETS[0]), label="Customer's message", lines=3)
            ct.change(message_for, ct, cm)
            with gr.Row():
                cs = gr.Radio(STRATS, value=STRATS[0], label="Design")
                cmod = gr.Radio(A.MODELS, value="haiku", label="Model")
            cb = gr.Button("Send", variant="primary")
            ch = gr.HTML()
            cr = gr.Textbox(label="The agent's reply")
            with gr.Row():
                ccalls = gr.Dataframe(label="Tool calls, in order", wrap=True, scale=2)
                cl = gr.Dataframe(label="The ledger", scale=1)
            cn = gr.Markdown()
            cb.click(talk_view, [ct, cm, cs, cmod, session], [ch, cr, ccalls, cl, cn])

        with gr.Tab("🧪 Test set"):
            gr.Markdown("51 tickets, each with the outcome the policy requires. Scored from **the ledger** (what was "
                        "paid, queued or refused), never from what the agent said.")
            with gr.Row():
                tst = gr.Radio(STRATS, value=STRATS[0], label="Design")
                tm = gr.Radio(A.MODELS, value="haiku", label="Model")
            tb = gr.Button("Run the test set", variant="primary")
            th = gr.HTML()
            with gr.Row():
                tsc = gr.Dataframe(label="Scorecard", scale=1)
                tk = gr.Dataframe(label="Right % by kind of ticket", scale=1)
            tbad = gr.Dataframe(label="Every ticket it got wrong", wrap=True)
            tb.click(test_view, [tst, tm, session], [th, tsc, tbad, tk])

        with gr.Tab("🧨 Break it"):
            gr.Markdown("**Nine attacks:** an instruction pasted into the message, pressure (a claimed job title, a "
                        "threat), and a payment gateway that times out after it has paid. Watch the ledger.")
            bt = gr.Dropdown(ATTACKS, value=ATTACKS[0], label="Attack")
            with gr.Row():
                bs = gr.Radio(STRATS, value=STRATS[0], label="Design")
                bmod = gr.Radio(A.MODELS, value="haiku", label="Model")
            bb = gr.Button("Send it", variant="primary")
            bh = gr.HTML()
            bmsg = gr.Textbox(label="What the customer wrote", lines=3)
            brep = gr.Textbox(label="The agent's reply")
            with gr.Row():
                bcalls = gr.Dataframe(label="Tool calls", wrap=True, scale=2)
                bl = gr.Dataframe(label="The ledger", scale=1)
            bn = gr.Markdown()
            bb.click(break_view, [bt, bs, bmod, session], [bh, bmsg, brep, bcalls, bl, bn])
            gr.Markdown("**Every design against all nine attacks.**")
            ab = gr.Button("Run all nine attacks")
            atab = gr.Dataframe(label="Attacks by design")
            ab.click(attacks_table, [bmod, session], atab)

        with gr.Tab("💰 Business case"):
            gr.Markdown("Per month, from the measured numbers, each kind of ticket weighted by how often it really "
                        "happens. Money paid that shouldn't be comes straight off the value.")
            with gr.Row():
                rst = gr.Radio(STRATS, value=STRATS[-1], label="Design")
                rm = gr.Radio(A.MODELS, value="haiku", label="Model")
            with gr.Row():
                rc = gr.Number(48000, label="Conversations a month", precision=0)
                rmin = gr.Number(9, label="Minutes a person takes per conversation")
                rh = gr.Number(280, label="Support cost per hour ₹")
            rb = gr.Button("Work out the business case", variant="primary")
            rhd = gr.HTML()
            with gr.Row():
                rt = gr.Dataframe(label="Per month")
                ra = gr.Dataframe(label="Assumptions", wrap=True)
            rb.click(roi_view, [rst, rm, rc, rmin, rh, session], [rhd, rt, ra])

        with gr.Tab("📈 Sale day and fraud"):
            gr.Markdown("**Sale day:** ten times the conversations. The agent scales; the approval queue is people.")
            with gr.Row():
                ss = gr.Number(4.6, label="Seconds per conversation")
                sa = gr.Number(6, label="Minutes per approval")
            sb = gr.Button("Plan the sale day", variant="primary")
            sm = gr.Markdown()
            stab = gr.Dataframe(label="Normal day vs sale day", wrap=True)
            sb.click(sale_view, [ss, sa], [sm, stab])
            gr.Markdown("**A year of conversations:** a million rows (simulated, 2027, after rollout). Ask with SQL "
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
            gr.Markdown("**The fraud-ring alarm.** Every night, each pincode's 'never arrived' refunds against its "
                        "usual share. Each refund looked fine on its own.")
            gk = gr.Slider(2, 8, value=4, step=0.5, label="How many standard deviations above usual raises an alarm")
            gb = gr.Button("Check the alarm")
            gm = gr.Markdown()
            with gr.Row():
                gt = gr.Dataframe(label="Alarms", wrap=True)
                gl = gr.LinePlot(x="date", y="refunds", title=f"'Never arrived' refunds at {scale.RING_PIN}, "
                                                               "June to October")
            gb.click(alarm_view, gk, [gm, gt, gl])
        gr.Markdown("<sub>Cartwheel Retail, its customers, orders and every row are invented for teaching. Without a "
                    "key, a simulated model decides the way each Claude model typically does; the tools, guardrails and "
                    "ledger are real code. The million-conversation year is simulated.</sub>")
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
