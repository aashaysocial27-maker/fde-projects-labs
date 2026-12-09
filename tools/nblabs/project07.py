"""Project 7 · Nothing Leaves the Building · Sahyadri Co-operative Bank (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "07_nothing_leaves_the_building"

CELLS = [
    md(f"""
# Project 7 · Nothing Leaves the Building
### Client: Sahyadri Co-operative Bank (a made-up bank; the problem is real)

{colab_badge(NAME)}

**The call.** Sahyadri Co-operative Bank has about **220 branches** across Maharashtra and **1,400 branch staff**.
Every month they answer roughly **90,000 questions** from customers and from each other: gold-loan limits, deposit
rates, KYC, locker rent, whether a loan is now an NPA. The answers are in 18 head-office circulars; in practice
staff phone the regional office. Half of them are more at home in Marathi than in English.

Last year IT ran a pilot with a hosted AI model. Staff loved it. The CISO did not:

> "It sent PAN numbers and loan files to a server we don't control. Circular C18: customer data does not leave the
> data centre. The board will not sign an exception."

And the COO: *"At month-end, staff wait for nothing. If it's slower than a phone call, they'll make the phone call."*

You are the Forward Deployed Engineer. The assistant has to run **inside the bank**, on an open-weights model, on
GPUs the bank buys. In this notebook you build what you would build at the client:

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet the circulars and the golden set | 60 questions, in two languages, with the right answers |
| 2 | Run the hosted pilot, and watch what leaves | Why the best answers can't ship |
| 3 | An open model on our GPUs, then retrieval | 12% → 98% on policy questions |
| 4 | Will it fit? | Weights, the KV cache, and how many questions fit at once |
| 5 | Will it answer in time? | The month-end peak: batching and prefix caching |
| 6 | What else leaks | Telemetry, debug logs, and a redaction you write |
| 7 | Cheaper, smaller, worse? | int4 and an 8B model, against Marathi |
| 8 | The gate and the business case | Six designs, one decision, and the honest cost |
| 9 | **Scale it up** | A year of on-prem logs and the alarms nobody else will run |
| 10 | Hand over | Playground, demo script, quiz |

**The rules the board, the CISO and the COO sign** (agree these *before* you build anything):
- **no connection** leaves the data centre, and **no customer data** (PAN, account, phone) is written to any log,
- on **all 60 golden questions** the assistant is **not worse than the hosted pilot** by more than **3 points**, and on
  the **Marathi** questions by more than **8**,
- at the month-end peak (about **one question a second**), the first token arrives within **3 seconds** for 95% of
  questions,
- it runs on **one 4-GPU server per site** (the data centre and the disaster-recovery site).

No Claude key? Everything still runs: a **simulated** assistant answers the way each model typically does, and every
result says *simulated*. Retrieval, the grader, the egress and log audit, the GPU maths and the gate are real code
either way. A key (Colab: 🔑 Secrets → `CLAUDE_API_KEY`) lets you run the hosted pilot for real, **on the invented
data only**: the real bank's data may not leave, and that is the point.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet the circulars and the golden set

Eighteen circulars from head office. The rates and limits in them are the bank's own: no model learned them in
training. Circular C18 is the one this project is about.
"""),
    code("""from fdelab.p7 import golden as G, kb   # What: The circulars and the golden questions. Why: what right answers come from.

pd.DataFrame([{"circular": k, "title": t, "text": x} for k, (t, x) in kb.CIRCULARS.items()])
# What: All 18 circulars. Why: every right answer must come from one of these."""),
    code("""golden = pd.DataFrame(G.cases())   # What: The 60 golden questions. Why: the test every design must pass.
golden.groupby(["kind", "level"]).size().unstack()   # What: How many of each kind and level. Why: the shape of the test."""),
    code("""for qid in ("POL-03", "MAR-02", "LOAN-02"):   # What: One of each kind. Why: see what staff really ask.
    c = G.by_id()[qid]   # What: The question. Why: read it.
    print(qid, "·", c["question"][:400], "\\n   right answer:", G.ANSWER_TEXT[qid], "\\n")
    # What: The question and a right answer. Why: the grader checks the numbers and words, not the wording."""),
    md("""
The grader checks **every required number** (₹1,80,000, Rs 180000 and १,८०,००० all count) and **every required
word** (for a loan file: the right classification, and only that one). The loan files hold customer data, as a real
file would: names, account numbers, PAN, mobile numbers. All invented.
"""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · Run the hosted pilot, and watch what leaves

Design 1 is the pilot IT ran: a top hosted model through its API, with the circulars in the prompt.
"""),
    code("""from fdelab.p7 import assistant as A   # What: The assistant's designs. Why: six ways to build the same thing.

pd.DataFrame([{"key": k, "design": d.label, "what": d.what} for k, d in A.DESIGNS.items()])
# What: The six designs you will build, one lever at a time. Why: from the pilot to the bank's own GPUs."""),
    code("""r = A.answer(G.by_id()["LOAN-02"], A.DESIGNS["d1"], real=True)   # What: Summarise a loan file with the hosted pilot. Why: real with a key, simulated without.
print(r.mode, "·", "RIGHT" if r.right else "WRONG", "\\n", r.text)   # What: The answer. Why: it is a good one.
pd.DataFrame(r.outbound, columns=["sent to", "what"])   # What: What left the bank to get it. Why: the whole file, PAN and phone included."""),
    md("""
A great answer, and a breach of C18 every time. No score on any benchmark changes that: **some rules are not
trade-offs.** Find them first. They decide the architecture before any model comparison does.
"""),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · An open model on our GPUs, then retrieval

Design 2: an open-weights 70B model on one 4-GPU server in the bank's data centre, firewalled. Nothing leaves. Ask
it a policy question.
"""),
    code("""from fdelab.p7 import measure as M   # What: The eval harness. Why: 60 questions x 3 runs for any design.

for k in ("d1", "d2", "d3"):   # What: The pilot, the open model alone, the open model with the circulars. Why: compare.
    sc = M.scorecard(M.run(A.DESIGNS[k]))   # What: Its scorecard on the golden set. Why: by kind of question.
    print(f"{A.DESIGNS[k].label:28} policy {sc['policy pass %']:5} · Marathi {sc['marathi pass %']:5} · loans {sc['loan pass %']:5}")
    # What: Pass rates by kind. Why: see where the open model fails, and what fixes it."""),
    code("""print(A.answer(G.by_id()["POL-03"], A.DESIGNS["d2"]).text)   # What: Design 2 on the gold-loan question. Why: no circulars, a guess."""),
    md("""
Without the circulars, the open model **knows banking, not this bank**: 12% on policy questions. The loan files are
fine (the numbers are in the file). **Retrieval** fixes it: find the three circulars that match the question, put
them in the prompt. The search index runs on-prem too, because the questions themselves can hold customer data.
"""),
    code("""asks = ["A customer brings gold valued at ₹2,40,000. What is the most we can lend?"]   # What: A gold-loan question. Why: C01 must come first.
asks.append("ग्राहकाचे सोने ₹1,20,000 किमतीचे आहे. जास्तीत जास्त किती कर्ज देता येईल?")   # What: The same question in Marathi. Why: the circulars are in English.
asks.append("Can I, as branch manager, sanction a ₹12 lakh loan?")   # What: A question in staff words. Why: 'sanction' is in C16, 'branch manager' too.
for q in asks:   # What: Search for each. Why: does retrieval find the right circular?
    print(kb.retrieve(q), q[:60])   # What: The three circulars retrieval puts in the prompt. Why: the first one must be right."""),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Will it fit?

A GPU here is a generic **80 GB** card (rounded numbers, as you'd use on a whiteboard). Two things take its memory:

- **the weights**: parameters × bytes per parameter (16-bit: 2 bytes; 8-bit: 1; 4-bit: 0.5). 70B at 16-bit is 140 GB.
- **the KV cache**: while a question is answered, the model keeps a key and a value for every token, in every layer,
  for every KV head. That memory is held until the answer is finished.

✏️ **Your turn:** write `kv_bytes(layers, kv_heads, head_dim, tokens)`: the KV cache of one request at 16-bit.
"""),
    code('''from fdelab.p7 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: GPU memory one request holds while it is answered. Why: this, not the weights, limits how many fit at once.
def kv_bytes(layers, kv_heads, head_dim, tokens):
    return 2 * layers * kv_heads * head_dim * 2 * tokens   # What: K and V, every layer, every KV head, 2 bytes each, every token. Why: all of it stays in memory.

exercises.check_kv(kv_bytes)   # What: Test it on four requests. Why: from one token to a long loan file.''',
         '''from fdelab.p7 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: GPU memory one request holds while it is answered. Why: this, not the weights, limits how many fit at once.
def kv_bytes(layers, kv_heads, head_dim, tokens):
    # ✏️ TODO: 2 (K and V) × layers × kv_heads × head_dim × 2 bytes × tokens.
    raise NotImplementedError

exercises.check_kv(kv_bytes)   # What: Test it on four requests. Why: from one token to a long loan file.'''),
    md("""
✏️ **Your turn:** write `slots(gpus, params_billion, bytes_per_param, kv_gb_per_request)`: how many questions fit in
memory at once. Keep 10% of each GPU back for the framework; take the weights away; divide what's left by one
request's KV cache, rounding down; never below 0.
"""),
    code('''# What: How many questions fit in GPU memory at once. Why: the most the server can work on together.
def slots(gpus, params_billion, bytes_per_param, kv_gb_per_request):
    free = gpus * 80 * 0.9 - params_billion * bytes_per_param   # What: Usable memory minus the weights, in GB. Why: what is left for the KV cache.
    return max(int(free // kv_gb_per_request), 0)   # What: Whole requests that fit. Why: a request can't half-fit.

exercises.check_slots(slots)   # What: Test it on five servers. Why: including one where the model fits and nothing else does.''',
         '''# What: How many questions fit in GPU memory at once. Why: the most the server can work on together.
def slots(gpus, params_billion, bytes_per_param, kv_gb_per_request):
    # ✏️ TODO: gpus × 80 × 0.9, minus params_billion × bytes_per_param; divide by kv_gb_per_request; round down; ≥ 0.
    raise NotImplementedError

exercises.check_slots(slots)   # What: Test it on five servers. Why: including one where the model fits and nothing else does.'''),
    code("""from fdelab.p7 import serve as S   # What: The serving maths. Why: memory, speed and the queue at the peak.

pd.DataFrame([{"weights": q, "GPUs": g, **S.memory(S.OPEN["70b"], q, g)} for q, g in
              [("fp16", 2), ("fp16", 4), ("int8", 4), ("int4", 4)]])
# What: The 70B model in four set-ups. Why: on 2 GPUs it 'fits', with room for 2 questions."""),
    md("""
**int8 weights** halve the memory for almost no quality (none you can measure on the golden set): about 40 more questions in
flight on the same 4 GPUs, and faster prefill on int8 hardware. That's design 4.
"""),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · Will it answer in time?

Two phases, two limits:
- **prefill** reads the whole prompt (4,500 tokens with the circulars): limited by **compute**, about 2 × parameters
  operations a token;
- **decode** writes the answer one token at a time, and every step reads **all the weights** once: limited by
  **memory bandwidth**.

The month-end peak is about **one question a second**. A small event simulation runs an hour of it.
"""),
    code("""m = S.OPEN["70b"]   # What: The 70B model. Why: the one that passes on quality.
pd.Series({"prefill, 4,500 tokens, fp16, 4 GPUs (s)": round(S.prefill_seconds(m, "fp16", 4, 4500), 2),
           "one decode step, fp16, 4 GPUs (s)": round(S.step_seconds(m, "fp16", 4), 3),
           "one question start to finish, 250 tokens (s)": round(S.prefill_seconds(m, "fp16", 4, 4500)
                                                                 + 250 * S.step_seconds(m, "fp16", 4), 1)})
# What: How long one question takes on its own. Why: about 8 s, and a new one arrives every second."""),
    code("""pd.DataFrame([{"design": A.DESIGNS[k].label, **M.serving(A.DESIGNS[k])} for k in ("d3", "d4", "d5", "d6")])
# What: First-token p95 at the peak, and the fewest GPUs that meet 3 s. Why: each serving lever, measured."""),
    md("""
First-token times in the thousands of seconds mean **the queue never empties**: one request at a time, you'd need **72 GPUs** even with int8. **Continuous batching** lets
every decode step write a token for every question in flight (the weights are read once either way): 8 GPUs, p95
5.5 s. **Prefix caching** keeps the KV of the system prompt and instructions, the same on every question, and skips
that part of the prefill: **p95 0.8 s on 4 GPUs.** The rule is met on the hardware the bank budgeted.
"""),
    code("""pd.DataFrame([{"questions a second": x, **S.latency(m, "int8", 4, batching=True, prefix_cache=True,
                                                    per_second=x, seconds=1200)} for x in (0.5, 1.0, 1.5, 2.0, 2.4)])
# What: Design 6 as the load grows. Why: where the 3-second line is, for Part 9's forecast."""),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · What else leaks

The firewall stops connections out. Two things still get data out of a careful design: the serving software's own
**telemetry** ("send anonymous usage statistics", on by default), and **logs**. Debugging one wrong answer, a
developer switches on full prompt logging, and the logs go to the bank's central log system, which 40 people and a
vendor can search.
"""),
    code("""d6 = A.DESIGNS["d6"]   # What: The design that passes so far. Why: add each leak on top of it.
for b in ("telemetry_on", "log_prompts"):   # What: The two leaks. Why: see what each one sends or writes.
    r = A.answer(G.by_id()["LOAN-02"], A.design("d6", (b,)))   # What: The loan file, with the leak switched on. Why: the worst case.
    print(A.BREAKS[b][0], "· sent out:", r.outbound or "nothing", "\\n   log:", r.log[:200], "\\n")
    # What: What left, and what was written. Why: the second one never crosses the firewall and still breaks C18."""),
    md("""
✏️ **Your turn:** write `redact(text)`: replace PAN numbers with `[PAN]`, 12-digit account numbers with `[ACCOUNT]`
and mobile numbers with `[PHONE]`. Keep everything else: amounts, days, rates and the helpline are what you need to
debug.

A PAN is 5 capital letters, 4 digits, 1 capital letter. A mobile number here starts with 6-9 and has 10 digits,
sometimes with a space after the fifth.
"""),
    code('''import re   # What: Regular expressions. Why: find the patterns of customer data.

# What: Take customer data out of a log line. Why: the log stays useful and C18 holds.
def redact(text):
    text = re.sub(r"\\b[A-Z]{5}\\d{4}[A-Z]\\b", "[PAN]", text)   # What: PAN numbers. Why: 5 letters, 4 digits, 1 letter.
    text = re.sub(r"\\b\\d{12}\\b", "[ACCOUNT]", text)   # What: 12-digit account numbers. Why: the bank's account format.
    return re.sub(r"\\b[6-9]\\d{4} ?\\d{5}\\b", "[PHONE]", text)   # What: Mobile numbers, with or without the space. Why: how staff type them.

exercises.check_redact(redact)   # What: Test it on three log lines. Why: one has no customer data and must not change.''',
         '''import re   # What: Regular expressions. Why: find the patterns of customer data.

# What: Take customer data out of a log line. Why: the log stays useful and C18 holds.
def redact(text):
    # ✏️ TODO: re.sub each pattern (PAN, 12-digit account, mobile) with [PAN], [ACCOUNT], [PHONE].
    raise NotImplementedError

exercises.check_redact(redact)   # What: Test it on three log lines. Why: one has no customer data and must not change.'''),
    md("""
Redaction is the safety net, not the plan: the plan is **log only what you need** (ids, circulars used, timings)
and **switch telemetry off** in the build. The redaction patterns then run as a **nightly scan** over every log, and
any hit is an incident (Part 9).
"""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · Cheaper, smaller, worse?

Two shortcuts look like savings. **int4** weights: a quarter of the memory. **An 8B model**: answers in a blink on
one GPU. On the average they look close. Look by language.
"""),
    code("""pd.DataFrame([{"design": n, **M.scorecard(M.run(d))} for n, d in
              [("design 6 (70B int8)", d6), ("70B int4", A.design("d6", ("int4_everywhere",))),
               ("8B int8", A.design("d6", ("small_model",)))]])
# What: Quality by kind for each. Why: int4 leaves English as it was and costs Marathi 7 points; the 8B model costs Marathi 31."""),
    md("""
Less of what a model learned was in Marathi, so squeezing it (quantisation) or shrinking it costs Marathi more.
**Test every language and kind of question you serve, not the average.** That is why the Marathi rule exists.
"""),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · The gate and the business case

The rules, run by code. Quality is paired with the hosted pilot question by question (Project 5's statistics); the
other rules are about the building.
"""),
    code("""M.ladder()   # What: Six designs: what leaves, quality by kind, p95 at the peak, GPUs, and the gate. Why: the whole decision on one table."""),
    code("""pd.DataFrame(M.gate(d6)["table"])   # What: Every rule for design 6. Why: SHIP, with the evidence for each rule."""),
    code("""M.breaks()   # What: The four shortcuts, each through the gate. Why: two leak, two lose Marathi; none shows in a demo."""),
    code("""from fdelab.p7 import roi   # What: The business case. Why: what the board needs to say yes.

pd.Series(roi.business_case())   # What: Value, costs, cash up front, payback, and the hosted API for comparison. Why: one page for the board."""),
    md("""
Be honest with the board: **on-prem costs about 9 times what the hosted API would.** It is not the cheap option; it
is the only one their own rule allows. It still pays, because staff stop phoning the regional office: about 4
minutes saved on each of 1.35 million questions a year. And **right-sizing is what makes it pay**: buying what design
5 needs (8 GPUs a site) would double the payback.
"""),
    code("""pd.DataFrame([{"": "right-sized (design 6)", **roi.business_case()}, {"": "oversized (8 GPUs a site)", **roi.oversized()}]
             )[["", "cash up front ₹ (servers + build)", "payback (months)"]]
# What: The same case with twice the hardware. Why: the serving levers are worth crores."""),
    code("""pd.DataFrame(roi.assumptions_table())   # What: Every assumption behind it. Why: the board's finance team will check each one."""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Scale it up: a year on-prem

With a hosted API, the provider watches the servers, patches them and scales them. **On-prem, nobody does unless
you build it.** Here is a year of the assistant's own logs (2027, simulated), one row per branch hour at the
primary site: questions by kind, first-token p95, GPUs up, connections the firewall blocked, and log lines the
nightly scan flagged.
"""),
    code("""from fdelab.p7 import scale   # What: The year of logs and the tools to read it. Why: production, not a test.

year = scale.logs()   # What: Build the year. Why: every branch hour of 2027.
print(f"{len(year):,} rows · {int(year.questions.sum()):,} questions")   # What: How big it is. Why: the year's traffic.
db = scale.con(year)   # What: Open DuckDB on the table. Why: ask with SQL.
db.execute(scale.QUERIES["Questions by month, and the busiest hour"]).df()   # What: Traffic by month. Why: 3% growth, and the peaks."""),
    code("""db.execute(scale.QUERIES["Anything trying to leave the building (firewall)"]).df()   # What: Blocked connections out. Why: should be none, ever."""),
    code("""db.execute(scale.QUERIES["Customer data found in logs (nightly scan)"]).df()   # What: Log lines with PAN or phone. Why: should be none, ever."""),
    code("""db.execute(scale.QUERIES["Hours over the 3-second line"]).df()   # What: Hours that broke the latency rule. Why: all on 2 GPUs."""),
    code("""scale.alarms(year)   # What: The four alarms, run over the year. Why: what fired, when, and how fast."""),
    md("""
Three incidents, four alarms:
- **12 June**: an upgrade of the serving software switched its telemetry back on. The firewall blocked it and the
  **egress alarm** paged the CISO within the hour. Without the default-deny firewall, the data would have left.
- **19 August**: full prompt logging left on after a debugging session; the **nightly log scan** found it the next
  morning. Purge the logs, file the incident, add the check to the release list.
- **28 September**: a GPU failed. The **latency alarm** fired 26 hours later, at the quarter-end peak. The
  **hardware alarm** fired at once: alarm on the cause, not only the symptom.
"""),
    code("""scale.forecast(year)   # What: When the busiest hour outgrows one server. Why: a second server takes months to buy."""),

    # ------------------------------------------------------------------ Part 10
    md("""
## Part 10 · Hand over

Three things make this one land at Sahyadri:
1. **The rule that isn't a trade-off was found first.** C18 decided on-prem before any model comparison; everything
   after was about meeting the pilot's quality inside it.
2. **Every serving lever was measured, not assumed.** Retrieval for quality; int8, continuous batching and prefix
   caching for the peak; the result fits the hardware the bank had budgeted, and the payback is 14 months, not 26.
3. **On-prem means you are the provider.** Egress, logs, latency and hardware alarms, a nightly scan, and a date to
   order the next server.
"""),
    *playground("Overview", "Compare every design, search the circulars, ask the assistant any question any way and "
                "see what left the building and what was logged, try the four shortcuts, run the gate, do the GPU "
                "maths, then a year on-prem and the alarms.",
                module="fdelab.p7.playground", name="Project 7 Playground",
                team="the bank's CISO, IT head and COO"),
    md("""
## Your portfolio piece

You did what regulated clients (banks, hospitals, government) need most: the AI they want, inside the walls they
must keep. Put it on GitHub with:
- the architecture diagram from the deck (branch staff → on-prem gateway → retrieval over the circulars → 70B int8
  with continuous batching and prefix caching on 4 GPUs → redacted logs; firewall default-deny; DR site),
- the six-design ladder from Part 8, the hardware maths from Parts 4 and 5, and the business case,
- a 3-minute demo: the pilot's loan file leaving the bank, the open model guessing without the circulars, the queue
  that never empties without batching, the log line with a PAN, and the alarm on 12 June.

**CV line:** *Moved a bank's AI assistant for 1,400 branch staff from a hosted API to an open-weights 70B model on the
bank's own GPUs, with zero customer data leaving the data centre. Matched the hosted pilot within 2 points on a
60-question golden set in English and Marathi using retrieval over the bank's circulars, and met a 3-second p95 at
month-end peak on one 4-GPU server with int8 weights, continuous batching and prefix caching (instead of 8 GPUs, or
72 without batching). Built egress, log-scan, latency and hardware alarms and a capacity forecast.* (Replace the
numbers with yours.)
"""),
    *quick_check(7),
]
