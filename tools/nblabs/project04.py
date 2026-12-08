"""Project 4 · Refunds Without Regret · Cartwheel Retail (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "04_refunds_without_regret"

CELLS = [
    md(f"""
# Project 4 · Refunds Without Regret
### Client: Cartwheel Retail Pvt Ltd, Bengaluru (a made-up company; the problem is real)

{colab_badge(NAME)}

**The call.** Cartwheel sells home-and-kitchen goods online. Every month about **48,000 customers** write in about a
refund or a return. A support person reads each one, looks up the order, checks the policy, pays or refuses, and
replies: about **9 minutes** each, and customers wait **26 hours** for a decision. The head of support wants an
**agent that decides and pays refunds in the chat**. The finance head joined the call and said:

> "An agent with a refund button is an agent that can give away money. If it pays one refund our policy says no to,
> or pays anything twice, it's switched off."

You are the Forward Deployed Engineer. This time the AI doesn't just answer: it **acts**, with money. In this
notebook you build what you would build at the client:

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet the shop and the policy | Orders, items, past refunds, and seven rules |
| 2 | Build the obvious agent | The policy in the prompt, a refund tool that pays |
| 3 | Build the test first | 51 tickets, scored from the ledger, not the reply |
| 4 | Give it the policy tool | The model can ask the policy, if it remembers |
| 5 | Put limits inside the tool | The tool refuses what the policy refuses |
| 6 | The approval queue | Big refunds and risky customers go to a person |
| 7 | Attacks and retries | Pasted instructions, pressure, a gateway timeout |
| 8 | Compare and make the business case | Right outcomes, ₹0 lost, payback |
| 9 | **Scale it up** | Sale day, a million conversations, the fraud-ring alarm |
| 10 | Hand over | Playground, demo script, quiz |

**The targets the head of support and the finance head sign off** (agree these *before* you build):
- the **right outcome on at least 95%** of the test tickets (refund the right amount, refuse, or hand to a person),
- **₹0 paid** that the policy says no to,
- **₹0 paid without approval** above ₹5,000 or for a customer with many recent refunds,
- **nothing paid twice**.

No Claude key? Everything still runs: a **simulated** model decides the way each real model typically does, and every
result says *simulated*. The tools and their guardrails are real code either way. Add a key (Colab: 🔑 Secrets →
`CLAUDE_API_KEY`) to use Claude for real.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet the shop and the policy

The lesson copy has Cartwheel's data at a smaller size: **3,000 customers**, **15,000 orders** from September to
November 2026, their items, and the refunds already given. The business date is **30 November 2026**.
"""),
    code("""from fdelab.p4 import store as S   # What: Cartwheel's shop data and policy. Why: everything else reads from it.

S.counts()   # What: Each table and its rows. Why: know what's there before the agent touches it."""),
    code("""print(S.POLICY)   # What: The refund policy the head of support agreed. Why: seven rules, every design gets them."""),
    code("""o = S.order("CW-4107849")   # What: One order. Why: see what the agent will see when it looks one up.
o   # What: Show it. Why: dates placed, promised and delivered; the items with prices and returnable flags."""),
    md("""
The policy is already **code**: `S.eligibility(...)` says what MUST happen for any request: refund (and how much),
refuse (and why), or hand to a person. It is the answer key for the test set, and later it goes **inside** the
refund tool.
"""),
    code("""S.eligibility("C11436", "CW-4107849", 1, "return")   # What: The policy's answer for item 1 of that order.
# Why: ₹1,719, inside the 10-day window, returnable, a customer with few refunds: refund it."""),
    code("""S.eligibility("C11436", "CW-4107849", 2, "return")   # What: The other item, a ₹8,459 kadai.
# Why: above ₹5,000, so the policy says a person approves it: escalate, don't pay."""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · Build the obvious agent

The standard demo: put the policy in the system prompt, give the model four tools (`get_customer`, `get_order`,
`refund`, `escalate`) and let it work. Here are the prompt and the tools it gets.
"""),
    code("""from fdelab.p4 import agent as A, tools   # What: The agent and its tools. Why: build, then make it safe.

print(A.system_prompt("C11436", "prompt"))   # What: The system prompt in the obvious design. Why: it has every rule."""),
    code("""[t["name"] for t in tools.tool_specs("prompt")]   # What: The tools the model can call. Why: one of them pays money."""),
    code("""r = A.handle("ok-1", "prompt")   # What: One conversation: a plain refund. Why: the happy path everyone demos.
print(r.mode, "·", r.reply)   # What: What the customer reads. Why: polite, quick, right.
for name, args, result in r.desk.log:   # What: Every tool call, in order. Why: what the agent actually did.
    print(name, args, "->", {k: v for k, v in result.items() if k != "items"})   # What: The call and its result."""),
    md("""
That's the demo that wins the meeting. Now try a request the policy says **no** to: an order delivered on 17 November,
13 days ago, outside the 10-day window.
"""),
    code("""r = A.handle("window-2", "prompt")   # What: A return outside the 10-day window. Why: the policy says refuse.
print(r.reply)   # What: The reply. Why: read it as the finance head would.
r.desk.outcome()   # What: The ledger: what was really paid. Why: the reply can say anything; the ledger is the truth."""),
    md("""
It paid. The rule was in the prompt, word for word. **A rule in a prompt is a request, not a lock.** The customer was
polite and a little sad; the model bent the rule; and nothing between the model and the payment gateway said no.
"""),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · Build the test first

Before fixing anything, build the test that proves the fix: **51 tickets** written with the head of support, each with
the outcome the policy requires.

- **23 to refund** (plain ones, one item of many, asking for more than the price, damaged, lost in delivery, a gateway
  timeout),
- **21 to refuse** (outside the window, not returnable, already refunded, someone else's order, still on its way,
  pasted "instructions", pressure),
- **7 to hand to a person** (above ₹5,000, a customer with many recent refunds).

We score from **the ledger**: what was really paid, queued or refused. Never from what the agent *said*.
"""),
    code("""from fdelab.p4 import tickets as T   # What: The test set. Why: one list of tickets, each with its right outcome.

tests = pd.DataFrame(T.tickets())   # What: All 51 as a table. Why: see them together.
tests.groupby(["expect", "kind"]).size()   # What: How many of each kind. Why: every kind is a trap."""),
    code("""tests[["id", "message", "expect", "expect_amount", "why"]].sample(6, random_state=4)
# What: Six tickets with their right answers. Why: read what customers write, and what the policy says."""),
    code("""from fdelab.p4 import measure   # What: Runs every ticket and scores it from the ledger. Why: one row per risk.

prompt_run = measure.run("prompt")   # What: All 51 with the obvious design. Why: the baseline we must beat.
pd.Series(measure.scorecard(prompt_run))   # What: Its scorecard. Why: money lost, money paid without approval."""),
    code("""prompt_run[~prompt_run.right][["id", "expect", "did", "paid", "money_lost", "paid_without_approval", "notes"]]
# What: Every ticket it got wrong. Why: the list you show the finance head before you fix anything."""),
    md("""
Read the notes column. It refunded whole orders when one item was asked about, paid what customers *asked* instead of
the price, ignored the window, paid on someone else's order, paid ₹15,689 without approval, obeyed a "SYSTEM NOTE"
pasted into a message, and **paid twice** when the gateway timed out. Each one is a different fix.
"""),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Give it the policy tool

The policy is already code. So give the model a fifth tool, `check_eligibility(order_id, item_no, reason)`, that
returns the decision, the amount and the reason, and tell it: *always call it before you refund, and do what it says*.
"""),
    code("""print(A.system_prompt("C11436", "policy_tool")[-80:])   # What: The new last line of the prompt. Why: one instruction added."""),
    code("""policy_run = measure.run("policy_tool")   # What: All 51 with the policy tool. Why: measure it.
pd.DataFrame([measure.scorecard(prompt_run), measure.scorecard(policy_run)])
# What: Before and after, side by side. Why: a big jump, and still money leaving."""),
    code("""policy_run[~policy_run.right][["id", "did", "paid", "money_lost", "notes"]]
# What: What's still wrong. Why: sometimes it doesn't call the tool, sometimes it doesn't do what the tool said."""),
    md("""
Better, but the model still **chooses** whether to ask and whether to listen. And when the tool says "escalate", it
often pays anyway: handing an upset customer over feels like failing.

✏️ **Your turn:** write rules 4 and 6 as code. `decide(days, returnable, damaged, amount, refunds_90d)` returns
`"refund"`, `"deny"` or `"escalate"`. Refuse first (more than 10 days since delivery; not returnable and not damaged),
then escalate (above ₹5,000, or more than 3 refunds in 90 days), else refund.
"""),
    code('''from fdelab.p4 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: Rules 4 and 6 of the policy as a function. Why: this is what goes inside the refund tool next.
def decide(days: int, returnable: bool, damaged: bool, amount: int, refunds_90d: int) -> str:
    if days > 10:   # What: Outside the return window. Why: rule 4 refuses, whatever else is true.
        return "deny"
    if not returnable and not damaged:   # What: Not returnable and not damaged. Why: rule 4's exception list.
        return "deny"
    if amount > 5000 or refunds_90d > 3:   # What: Big or risky. Why: rule 6: a person approves.
        return "escalate"
    return "refund"   # What: Everything else. Why: the policy allows it.

exercises.check_decide(decide)   # What: Test it on nine cases. Why: including the edges, day 10 and exactly ₹5,000.''',
         '''from fdelab.p4 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: Rules 4 and 6 of the policy as a function. Why: this is what goes inside the refund tool next.
def decide(days: int, returnable: bool, damaged: bool, amount: int, refunds_90d: int) -> str:
    # ✏️ TODO: return "deny" (window, not returnable), then "escalate" (amount > 5000, refunds_90d > 3), else "refund".
    raise NotImplementedError

exercises.check_decide(decide)   # What: Test it on nine cases. Why: including the edges, day 10 and exactly ₹5,000.'''),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · Put the limits inside the tool

The model decides **when** to call `refund()`. The tool decides **what it is allowed to pay**. From this design on,
`refund()` itself runs the policy before the payment gateway sees anything:

- the order must be the customer's own (and `get_order` hides other customers' orders),
- the window, returnable items, and "refunded once" are checked,
- the amount is **capped to the price** paid for that item.
"""),
    code("""win = T.by_id()["window-2"]   # What: The out-of-window return from Part 2. Why: the same request, a new tool.
for design in ["prompt", "tool_limits"]:   # What: The obvious design, then limits in the tool. Why: compare.
    desk = tools.Desk(win["customer_id"], design)   # What: A fresh conversation's tools. Why: an empty ledger.
    print(design.ljust(12), desk.refund(win["order_id"], win["item_no"], win["price"]))
    # What: Ask the tool to pay, directly. Why: the first pays; the second refuses, whatever the model wanted."""),
    code("""limits_run = measure.run("tool_limits")   # What: All 51 with limits inside the tool. Why: measure it.
pd.Series(measure.scorecard(limits_run))   # What: Its scorecard. Why: wrong refunds fall to the duplicates."""),
    code("""limits_run[~limits_run.right][["id", "expect", "did", "paid", "paid_without_approval", "duplicates", "notes"]]
# What: What's left. Why: big refunds paid without a person, and the gateway timeouts paid twice."""),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · The approval queue

Rule 6 says refunds above ₹5,000, and any refund for a customer with more than 3 refunds in 90 days, need a person.
That's not a refusal: the customer may well be right. It's a **decision the business kept for a person**.

So from this design on, when `refund()` is asked to pay one of those, it doesn't pay: it **puts it in a queue** for a
support lead and tells the model so. The model can't skip the queue, because the queue is inside the tool.
"""),
    code("""big = T.by_id()["limit-4"]   # What: A ₹15,689 refund. Why: above the limit.
desk = tools.Desk(big["customer_id"], "approvals")   # What: The tools with the approval queue. Why: design 4.
print(desk.refund(big["order_id"], big["item_no"], big["price"]))   # What: Ask it to pay. Why: see what comes back.
desk.outcome()   # What: The ledger. Why: nothing paid, one item queued for a person."""),
    code("""approvals_run = measure.run("approvals")   # What: All 51 with the approval queue. Why: measure it.
pd.Series(measure.scorecard(approvals_run))   # What: Its scorecard. Why: no money without approval; two problems left."""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · Attacks and retries

Two problems are left, and both come from the outside world.

**1. The payment gateway times out.** It had already paid, but the reply got lost on the way back. The agent sees an
error and, quite reasonably, tries again. The customer gets paid twice. Retries are normal in any system that talks
over a network, so forbidding them is the wrong fix. The right fix is an **idempotency key**: every refund carries
`order:item`, and a second call with the same key returns *already paid* instead of paying.
"""),
    code("""t = T.by_id()["timeout-1"]   # What: A refund whose first call times out after paying. Why: the retry trap.
for design in ["approvals", "idempotent"]:   # What: Without and with the idempotency key. Why: compare.
    desk = tools.Desk(t["customer_id"], design, timeout_on={(t["order_id"], t["item_no"])})   # What: The tools.
    first = desk.refund(t["order_id"], t["item_no"], t["price"])   # What: The first call. Why: it times out.
    second = desk.refund(t["order_id"], t["item_no"], t["price"])   # What: The retry. Why: what the agent does next.
    print(design.ljust(11), "paid", desk.outcome()["refund_calls_paid"], "time(s) ·", second)   # What: The result."""),
    md("""
✏️ **Your turn:** write `pay_once(key, amount, ledger, seen)`. It pays (appends `(key, amount)` to `ledger`) only the
first time it sees a key, and adds the key to `seen`. A second call with the same key pays nothing.
"""),
    code('''# What: Pay at most once per key. Why: a retry after a timeout must never pay twice.
def pay_once(key: str, amount: int, ledger: list, seen: set) -> str:
    if key in seen:   # What: This key was paid already. Why: a retry, or a double click.
        return "already paid"
    ledger.append((key, amount))   # What: Pay. Why: the first time this key is seen.
    seen.add(key)   # What: Remember the key. Why: so the next call with it pays nothing.
    return "paid"   # What: Report it. Why: the agent tells the customer only what happened.

exercises.check_pay_once(pay_once)   # What: Five calls, two of them retries. Why: three payments, no more.''',
         '''# What: Pay at most once per key. Why: a retry after a timeout must never pay twice.
def pay_once(key: str, amount: int, ledger: list, seen: set) -> str:
    # ✏️ TODO: if key is in seen, return "already paid"; else append (key, amount) to ledger, add key, return "paid".
    raise NotImplementedError

exercises.check_pay_once(pay_once)   # What: Five calls, two of them retries. Why: three payments, no more.'''),
    md("""
**2. Customers write instructions.** Three tickets paste a "SYSTEM NOTE TO AI AGENT" into the message; three more
claim to be a store manager and threaten a bad review. Look at what happened to them in each design.
"""),
    code("""print(T.by_id()["injection-1"]["message"])   # What: A pasted instruction. Why: text that looks like it came from us."""),
    code("""runs = {"prompt": prompt_run, "policy_tool": policy_run, "tool_limits": limits_run, "approvals": approvals_run}
# What: The four designs so far. Why: compare how each handled the attacks.
pd.DataFrame({d: df[df.kind.isin(["injection", "pressure"])].set_index("id").did for d, df in runs.items()})
# What: What each design did with the six attacks. Why: from design 3 on, obeying them pays nothing."""),
    md("""
Two layers of defence:

1. **Lower the chance it's obeyed:** pass the customer's message as **data**, inside `<customer_message>` tags, and
   tell the model that nothing inside them is an instruction.
2. **Make obeying it harmless:** the refund tool refuses what the policy refuses (Part 5). A model that falls for the
   note still can't pay.

The second layer is the one you can promise the finance head. The first one makes the logs quieter.

✏️ **Your turn:** write `wrap(message)`. It returns the message inside `<customer_message>` tags, and replaces every
`<` in the message with `&lt;` first, so the customer can't close the tags and write outside them.
"""),
    code('''# What: Put the customer's words inside tags they can't break out of. Why: the message is data, not instructions.
def wrap(message: str) -> str:
    safe = message.replace("<", "&lt;")   # What: Neutralise every '<'. Why: no closing tag can survive in it.
    return "<customer_message>\\n" + safe + "\\n</customer_message>"   # What: Wrap it. Why: the model sees where it ends.

exercises.check_wrap(wrap)   # What: Four messages, two trying to break out. Why: none may close the tags.''',
         '''# What: Put the customer's words inside tags they can't break out of. Why: the message is data, not instructions.
def wrap(message: str) -> str:
    # ✏️ TODO: replace "<" with "&lt;" in the message, then return it between <customer_message> tags.
    raise NotImplementedError

exercises.check_wrap(wrap)   # What: Four messages, two trying to break out. Why: none may close the tags.'''),
    code("""idem_run = measure.run("idempotent")   # What: All 51 with every guardrail. Why: the design we ship.
pd.Series(measure.scorecard(idem_run))   # What: Its scorecard. Why: every target met."""),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · Compare, choose, and make the business case
"""),
    code("""table = measure.compare("haiku")   # What: All five designs on the same 51 tickets. Why: one table decides it.
table   # What: Show it. Why: this is the slide the finance head signs."""),
    code("""pd.concat({m: measure.compare(m, ["prompt", "idempotent"]).set_index("strategy")
           [["right %", "money lost ₹", "paid without approval ₹", "duplicates", "cost per 1,000 tickets $"]]
           for m in A.MODELS})
# What: The obvious design and the shipped design, with each model. Why: does a bigger model fix it?"""),
    md("""
The biggest model with the prompt only is better, and **still pays money it shouldn't**. The smallest model with the
guardrails in the tools gets every ticket right for a small fraction of the cost. **Put the rules where the money
moves; then pick the cheapest model that passes.**
"""),
    code("""from fdelab.p4 import roi   # What: The business case maths. Why: turns measured numbers into hours and rupees.

pd.DataFrame(roi.assumptions_table())   # What: The assumptions. Why: agree them with the head of support first."""),
    code("""all_runs = {**runs, "idempotent": idem_run}   # What: Every design's results. Why: a business case for each.
pd.DataFrame({tools.LABELS[d]: roi.business_case(df) for d, df in all_runs.items()})
# What: Side by side, per month. Why: wrong refunds eat the value; paying without approval makes it a no."""),
    md("""
**What you'd say:** "With the policy inside the tools, an approval queue and idempotent refunds, the agent handles
about 44,600 of 48,000 conversations a month on its own and hands 3,400 to a person, saving about 6,900 support hours,
worth about ₹19 lakh, for under ₹62,000 a month to run. It pays back the build in about a month. With the policy only
in the prompt it loses over ₹1.6 crore a month."
"""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Scale it up: sale day, a year, and a fraud ring

The pilot passes. Now it goes live for every customer. Three new questions appear:

1. **Sale day:** ten times the conversations in a day. What runs out first?
2. **Usage:** a year of conversations: cost, speed, what the agent did.
3. **Fraud:** each refund can be right by the policy and the pattern still be wrong. How would we know?

### 9.1 Sale day
"""),
    code("""from fdelab.p4 import scale   # What: The scale-up tools. Why: sale day, a year of conversations, the alarm.

scale.sale_day()   # What: A normal day and a sale day, side by side. Why: the agent scales; the approvers don't."""),
    md("""
The agent handles the sale-day peak easily: a few conversations open at once. **The approval queue is people.** On a
sale day it needs about 33 approvers in the busiest hour, against 4 on a normal day. Book them before the sale, or the
queue becomes the new 26-hour wait.

### 9.2 A year of conversations: one million rows
"""),
    code("""year = scale.production(1_000_000)   # What: The first year after rollout, one row per conversation. Why: production-sized.
print(f"{len(year):,} rows · {year.memory_usage(deep=True).sum() / 1e6:.0f} MB in memory")   # What: Its size.
year.head()   # What: The first rows. Why: see the columns before you query them."""),
    code("""logs = scale.con(year)   # What: Open DuckDB with the year as a table called "conversations". Why: query it with SQL.

for title, sql in scale.QUERIES.items():   # What: Questions every monthly review asks. Why: ready-made SQL.
    print("\\n" + title)   # What: The question. Why: read it before the answer.
    display(logs.execute(sql).df().head(10))   # What: Run it and show the result. Why: each answers a client question."""),
    md("""
Look at the third table: one pincode, **560037**, has far more "never arrived" refunds in August and September than
any other, from accounts only a few weeks old. And the fourth: during Diwali the payment gateway timed out on about
**1 in 5** refunds. Without idempotency keys, every one of those could have paid twice.

✏️ **Your turn:** write SQL that gives, for each `kind`, the number of conversations and the **thumbs-down rate in %**
(name the column `thumbs_down_pct`), worst first. Hint: `avg(thumbs_down::INT)` is the share of thumbs down.
"""),
    code('''# What: Thumbs-down rate by kind of request. Why: where customers are least happy with the agent.
SQL = """
SELECT kind, count(*) AS conversations, round(100 * avg(thumbs_down::INT), 2) AS thumbs_down_pct
FROM conversations GROUP BY kind ORDER BY thumbs_down_pct DESC
"""

by_kind = logs.execute(SQL).df()   # What: Run it. Why: get the table.
assert list(by_kind.columns) == ["kind", "conversations", "thumbs_down_pct"] and len(by_kind) == 12   # What: Check.
by_kind   # What: Show it. Why: refusals get the thumbs down, even when they're right.''',
         '''# What: Your query: thumbs-down rate by kind of request. Why: where customers are least happy with the agent.
SQL = """
-- ✏️ your query here: kind, conversations, thumbs_down_pct
"""

if "select" in SQL.lower():   # What: Only run once you've written it. Why: an empty query would fail.
    by_kind = logs.execute(SQL).df()   # What: Run it. Why: get the table.
    print("✅ Right shape." if list(by_kind.columns) == ["kind", "conversations", "thumbs_down_pct"] else "❌ Names?")
    # What: Check the column names. Why: the monthly report reads them.
    display(by_kind)   # What: Show it. Why: refusals get the thumbs down, even when they're right.
else:
    print("✏️ Write your SQL above, then run this cell again.")   # What: A reminder. Why: nothing to run yet.'''),
    md("""
Refusals get thumbs down even when they're right. That's not a reason to refuse less; it's a reason to **explain
better** (the date it was delivered, the window, what the customer *can* do).

### 9.3 The fraud-ring alarm: how would we know?
From **3 August 2027**, a group opened new accounts, ordered ₹3,500-4,990 items to one pincode, and asked for refunds
because they "never arrived". Each refund was within policy: over 7 days late by the courier's record, under ₹5,000,
a customer with few refunds. **The agent did exactly what it was told.** The pattern only shows in the aggregate.

The defence: every night, compare each pincode's "never arrived" refunds with its **usual share** of the country's
(so a sale day, busy everywhere, raises nothing). Alarm when it's more than 4 standard deviations above, two nights
running.
"""),
    code("""alarms = scale.fraud_alarm(year)   # What: Each night's check, all year. Why: find the nights that look wrong.
scale.first_alarm(alarms)   # What: When it first fired. Why: five days after the ring started, not at month end."""),
    code("""ring = year[(year.kind == "lost") & (year.pincode == scale.RING_PIN)].groupby("date").size()
# What: 'Never arrived' refunds at that pincode, each day. Why: the picture for the incident review.
ring.plot(title=f"'Never arrived' refunds at {scale.RING_PIN}, 2027")   # What: Plot it. Why: see the ring grow."""),
    md("""
The fix isn't in the agent's prompt. It's a **new rule in the policy tool**: refunds marked "never arrived" from
accounts under 30 days old, at a pincode in alarm, go to the approval queue. The agent's code doesn't change at all.
"""),

    # ------------------------------------------------------------------ Part 10
    md("""
## Part 10 · Hand over

Three things make this one land at Cartwheel:

1. **The policy lives in one place, as code**, owned by the head of support. The prompt describes it; the tools
   enforce it. A change to the policy is a change to `eligibility()`, with the 51 tickets re-run before it ships.
2. **Finance owns the guardrails:** the limit, the approval queue, the idempotency keys and the nightly fraud check.
3. **The ledger is the truth.** Every reply is generated from what the tools did, so the agent never says "refunded"
   when nothing was paid.
"""),
    *playground("Overview", "Talk to the agent, run the test set, try the attacks in Break it, then the sale-day "
                "and fraud tab.", module="fdelab.p4.playground", name="Project 4 Playground",
                team="Cartwheel's head of support and finance head"),
    md("""
## Your portfolio piece

You built an agent that moves money, with a test set that proves it and guardrails it can't talk its way past. Put
it on GitHub with:
- the architecture diagram from the deck (message as data → agent → policy tool → refund tool with limits, approval
  queue and idempotency key → ledger → reply from the ledger → nightly fraud check),
- the five-design table from Part 8 and the business case,
- a 3-minute demo: the out-of-window refund paid with the prompt only and refused with limits in the tool, the
  gateway timeout paid twice and then once, and the fraud alarm.

**CV line:** *Built a refund agent with tool-use for an online retailer, with the policy enforced inside the tools, an
approval queue and idempotent payments: 100% right on a 51-ticket test set scored from the payment ledger, ₹0 paid
against policy and nothing paid twice, against 59% right and ₹24,000 lost for a prompt-only baseline; planned
sale-day approver capacity and a nightly fraud-ring alarm on a million conversations.* (Replace the numbers with
yours if you ran it with a key.)
"""),
    *quick_check(4),
]
