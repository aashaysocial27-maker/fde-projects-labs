"""Project 6 · Halve the AI Bill · Learnly (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "06_halve_the_ai_bill"

CELLS = [
    md(f"""
# Project 6 · Halve the AI Bill
### Client: Learnly (a made-up tutoring app; the problem is real)

{colab_badge(NAME)}

**The call.** Learnly is an online tutoring app for Class 9-12, JEE and NEET, with about **400,000 students a month**.
Its AI tutor, *Learnly Buddy*, handles **4 million requests a month**: doubts in the chat, "explain it more simply",
homework feedback and practice quizzes. The Claude bill is **about $88,000 a month (₹77 lakh)**, and it nearly
doubles in exam season. The CFO said:

> "The AI bill is now our second-biggest cost after salaries. Halve it."

The head of academics:

> "Not if the answers get worse. A JEE student who gets a wrong answer the night before the exam doesn't come back."

And the CTO: *"Students already wait two seconds for the first word."*

You are the Forward Deployed Engineer. In this notebook you build what you would build at the client:

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet the tutor and the four features | Where the 4 million requests come from |
| 2 | Read one request's bill | Every token, and what it cost |
| 3 | Prompt caching, and the cache that never hits | 57% of the bill, and a date in the wrong place |
| 4 | Trim the history | Fewer tokens, follow-ups still right |
| 5 | Right-size the answers | Shorter, and never cut off |
| 6 | Route to Haiku | The cheap model where it's as good |
| 7 | Batch and reuse | Half price for what can wait |
| 8 | The golden set, the gate and the business case | 56 questions, six designs, one decision |
| 9 | **Scale it up** | A year of usage logs and the alarm that keeps it cheap |
| 10 | Hand over | Playground, demo script, quiz |

**The targets the CFO, the head of academics and the CTO sign** (agree these *before* you change anything):
- the monthly bill is **half of today's or less**,
- on **all 56 golden questions**, on the **hard** (JEE/NEET) ones and on **follow-ups**, the new tutor is **not worse
  than today** (by more than 2, 5 and 5 points, and not clearly worse),
- **no reply is cut off** by `max_tokens`,
- the first word appears within **1.5 seconds** for 95% of doubts.

No Claude key? Everything still runs: a **simulated** tutor answers the way each model typically does at each level,
and every result says *simulated*. Token counts, prices, the grader, the statistics and the gate are real code either
way. Add a key (Colab: 🔑 Secrets → `CLAUDE_API_KEY`) to ask Claude for real.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet the tutor and the four features

Four features call Claude. They differ in how many requests they get, how long the prompt is, how much chat history
comes with it, and how long the answer is. Those four numbers decide the bill.
"""),
    code("""from fdelab.p6 import bill as B, tutor as T   # What: Learnly's traffic and the tutor's designs. Why: the bill comes from both.

pd.DataFrame([vars(f) for f in B.FEATURES])
# What: Each feature: requests a month, prompt sizes, answer lengths. Why: the raw numbers behind the bill."""),
    code("""pd.DataFrame([{"key": k, "design": d.label, "what": d.what} for k, d in T.DESIGNS.items()])
# What: The six designs you will build, one lever at a time. Why: today first, then each step on top of the last."""),
    code("""B.monthly(T.DESIGNS["d1"])   # What: Today's bill, feature by feature. Why: find where the money goes before cutting."""),
    md("""
The doubt chat is two thirds of the bill. Look at **tokens in**: almost 8,800 per request, against 620 out. The
answers are not the problem: **what is sent with every question is.**
"""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · Read one request's bill

Every request is billed in four kinds of token, each at its own price. Read the system prompt the tutor sends today.
"""),
    code("""from fdelab.p6 import golden as G   # What: The golden questions. Why: real school questions with checked answers.

blocks = T.system_blocks(T.DESIGNS["d1"], "maths")   # What: Today's system prompt for a maths doubt. Why: what is sent every time.
print(blocks[0]["text"][:700], "…")   # What: Its start. Why: the date, the student and then 6,000 tokens that never change."""),
    code("""r = T.answer(G.by_id()["MAT-M1"], T.DESIGNS["d1"])   # What: Ask today's tutor one medium maths doubt. Why: one request, read closely.
print(r.text)   # What: The reply. Why: working, then one line that starts with "Answer:".
pd.Series({"input": r.input_tokens, "cached": r.cached_tokens, "written to cache": r.cache_write_tokens,
           "output": r.output_tokens, "USD": round(r.cost, 5), "first word s": round(r.ttft, 2)})
# What: Every token and what it cost. Why: the bill of one request, the unit everything else multiplies."""),
    md("""
✏️ **Your turn:** write `price(input_tokens, cached_tokens, written_tokens, output_tokens)` for one Sonnet request.
Sonnet's prices per **million** tokens: input **$2.00**, read from the cache **$0.10**, written to the cache **1.25 ×
input**, output **$10.00**.
"""),
    code('''from fdelab.p6 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: The price of one Sonnet request in USD. Why: everything on the bill is this, times millions.
def price(input_tokens, cached_tokens, written_tokens, output_tokens):
    usd = input_tokens * 2.00 + cached_tokens * 0.10   # What: Fresh input and cache reads. Why: a cache read is a twentieth of the price.
    usd += written_tokens * 2.00 * 1.25 + output_tokens * 10.00   # What: Cache writes and output. Why: writing costs a quarter more than sending.
    return usd / 1e6   # What: Prices are per million tokens. Why: turn it into dollars.

exercises.check_price(price)   # What: Test it on five requests. Why: including a cache that is written and never read.''',
         '''from fdelab.p6 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: The price of one Sonnet request in USD. Why: everything on the bill is this, times millions.
def price(input_tokens, cached_tokens, written_tokens, output_tokens):
    # ✏️ TODO: multiply each kind of token by its price per million, add them up, divide by 1e6.
    raise NotImplementedError

exercises.check_price(price)   # What: Test it on five requests. Why: including a cache that is written and never read.'''),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · Prompt caching, and the cache that never hits

The persona and the syllabus (about 6,000 tokens) are the same for every maths doubt. **Prompt caching** keeps them
on Anthropic's side for 5 minutes after each use: the next request that starts with exactly the same text reads them
for a twentieth of the price, and the first word arrives sooner because they are not read again.

You mark where the cached part ends with `cache_control`. Everything **before** that point must be identical, byte for
byte. Look at design 2's layout:
"""),
    code("""for b in T.system_blocks(T.DESIGNS["d2"], "maths"):   # What: Each block of design 2's system prompt. Why: see where the cache point is.
    print("· cache point here ·" if "cache_control" in b else "· after the cache point ·", b["text"][:70].replace("\\n", " "))
    # What: Whether the cache point sits on it, and how it starts. Why: stable first, then what changes."""),
    code("""bad = T.design("d2", ("cache_date_first",))   # What: The same design, but the date and the student stay at the top. Why: how the first attempt was built.
for b in T.system_blocks(bad, "maths"):   # What: Each block of the broken layout. Why: compare with the one above.
    print("· cache point here ·" if "cache_control" in b else "· after the cache point ·", b["text"][:70].replace("\\n", " "))
    # What: Cache point, and how it starts. Why: the date comes first, so no two requests share a start."""),
    code("""pd.DataFrame([{"layout": n, "USD a month": B.total(d), **B.latency(d)} for n, d in
              [("today, no cache", T.DESIGNS["d1"]), ("cache, date first", bad), ("cache, stable first", T.DESIGNS["d2"])]])
# What: The bill and the waiting time for all three. Why: a broken cache costs MORE than no cache."""),
    md("""
With the date first, every request **writes** the cache (1.25 × the price) and none reads it: the bill goes *up*,
to about $98,500. Put everything stable first and the bill falls to 57% of today, and the first word comes sooner.

✏️ **Your turn:** write `layout(blocks)`. Each block is `(text, changes_on_every_request)`. Return the blocks in the
order to send them, and the index of the block that carries the cache point.
"""),
    code('''# What: Order a prompt's blocks for caching. Why: the fix for the cache that never hit.
def layout(blocks):
    stable = [b for b in blocks if not b[1]]   # What: Blocks that never change, in their order. Why: they go first and get cached.
    changing = [b for b in blocks if b[1]]   # What: Blocks that change per request. Why: they go after the cache point.
    return stable + changing, len(stable) - 1   # What: The order, and the cache point on the last stable block. Why: everything up to it is cached.

exercises.check_layout(layout)   # What: Test it on three prompts. Why: including one with nothing that changes.''',
         '''# What: Order a prompt's blocks for caching. Why: the fix for the cache that never hit.
def layout(blocks):
    # ✏️ TODO: stable blocks first (in their order), then the changing ones; the cache point is the last stable block.
    raise NotImplementedError

exercises.check_layout(layout)   # What: Test it on three prompts. Why: including one with nothing that changes.'''),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Trim the history

A doubt chat sends the whole conversation every turn: by turn 8, 2,600 tokens of history ride along with a 30-token
question. The obvious cut: **keep the last 6 turns**. Ask a follow-up whose key fact was said at the start.
"""),
    code("""fup = G.by_id()["FUP-1"]   # What: A follow-up question. Why: it depends on something said early in the chat.
print(fup["history"][0][1])   # What: What the student said first. Why: the fact the answer needs.
print("…then", len(fup["history"]) // 2 - 1, "more turns…\\nNow:", fup["question"])   # What: The question asked now. Why: it only makes sense with that fact."""),
    code("""for d in [T.DESIGNS["d2"], T.design("d3", ("trim_no_summary",)), T.DESIGNS["d3"]]:   # What: Full history, last 6 turns, summary + last turns. Why: three ways to send the chat.
    r = T.answer(fup, d)   # What: Ask the follow-up. Why: see which one still knows the fact.
    print(f"{d.history:8} {r.input_tokens:5} fresh tokens in · {'RIGHT' if r.right else 'WRONG'} · {r.text.splitlines()[-1]}")
    # What: Tokens sent, and the answer line. Why: fewer tokens only counts if the answer is still right."""),
    md("""
Dropping the early turns throws away *"take g = 9.8"*: the tutor falls back to g = 10 and the answer changes. A **short summary** of the earlier
turns (written by Haiku once, for pennies) keeps the facts and still sends far less: over Learnly's traffic the
history falls to about 38% of today's.
"""),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · Right-size the answers

Output costs five times input. Today Sonnet writes as much as it likes (`max_tokens` 4,096). Ask for a concise
answer and cap each feature at what its longest good answer needs. The cap that saves the most money is not the one
that saves the most tokens: **a cut-off answer is a wrong answer**.
"""),
    code("""hard = G.by_id()["MAT-H1"]   # What: A hard JEE question with a long derivation. Why: the answer a small cap breaks.
for d in [T.DESIGNS["d4"], T.design("d4", ("one_small_cap",))]:   # What: Caps per feature, and one cap of 300 for everything. Why: compare.
    r = T.answer(hard, d)   # What: Ask it. Why: see what the cap does.
    print(d.max_tokens, r.stop_reason, r.output_tokens, "tokens ·", "RIGHT" if r.right else "WRONG", "·", r.text.splitlines()[-1])
    # What: The cap, why it stopped, and the last line. Why: stop_reason max_tokens means no Answer line."""),
    code("""from fdelab.p6 import measure as M   # What: The eval harness. Why: 56 questions x 3 runs for any design.

pd.DataFrame([{"cap": n, **M.scorecard(M.run(d))} for n, d in
              [("per feature", T.DESIGNS["d4"]), ("300 for everything", T.design("d4", ("one_small_cap",)))]])
# What: Both caps over the whole golden set. Why: 36 replies cut off with the small cap, none with caps per feature."""),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · Route to Haiku

Haiku costs a twentieth of Sonnet per token (it counts about 30% more tokens for the same text). On easy and medium
questions it is about as good; on hard ones it is not. So **who decides** which question is hard?
"""),
    code("""pd.DataFrame([{"question": c["id"], "level": c["level"], "characters": len(c["question"]),
               "by length": T.route(c, "length"), "by topic": T.route(c, "topic")} for c in G.cases()[::5]])
# What: Where each rule sends a sample of questions. Why: hard JEE questions are often short."""),
    code("""pd.DataFrame([{"router": n, **M.scorecard(M.run(d)), "USD a month": B.total(d)} for n, d in
              [("by topic", T.DESIGNS["d5"]), ("by length", T.design("d5", ("route_by_length",)))]])
# What: Both routers over the golden set and the bill. Why: by length is cheaper and fails the hard questions."""),
    md("""
Routing by length saves another $3,900 a month and drops hard questions to 85%. Routing by **what the question
needs** (level, hard topics, follow-ups stay on Sonnet) keeps hard questions at today's 95.8%.
"""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · Batch and reuse

Homework feedback can arrive in an hour, not a second: the **Batch API** does it at half price. Practice quizzes are
the same 18,000 questions over and over: generate each once (in a batch), store it, and serve it from your own
database.
"""),
    code("""pd.DataFrame([B.feature_cost(f, T.DESIGNS[k]) for f in B.FEATURES for k in ("d5", "d6")])
# What: Each feature before and after batch and reuse. Why: homework halves, quizzes nearly vanish."""),
    code("""B.waterfall()   # What: What each step takes off the bill. Why: the order to do them in, and how much each is worth."""),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · The golden set, the gate and the business case

**56 golden questions**: 48 doubts across maths, physics, chemistry and biology at three levels (12 need a long
derivation), and 8 follow-ups that depend on the start of the chat. The grader reads the last `Answer:` line and
checks it with a pattern: no line, no pass. Each design answers every question **3 times**, paired with today.
"""),
    code("""golden = pd.DataFrame(G.cases())   # What: All 56 questions. Why: a table.
golden.groupby(["subject", "level"]).size().unstack()   # What: How many per subject and level. Why: the shape of the test."""),
    code("""M.ladder()   # What: Six designs: the bill, quality, cut-offs, waiting time and the gate. Why: the whole decision on one table."""),
    code("""pd.DataFrame(M.gate(T.DESIGNS["d6"])["table"])   # What: Every rule for the final design. Why: SHIP, with the reason for each rule."""),
    code("""M.breaks()   # What: The four shortcuts, each against the gate. Why: each one looks like the same lever and fails a rule."""),
    code("""from fdelab.p6 import roi   # What: The business case. Why: what finance needs to say yes.

pd.Series(roi.business_case())   # What: The bill per year before and after, the build, the payback. Why: one number for the CFO."""),
    code("""pd.DataFrame(roi.assumptions_table())   # What: Every assumption behind it. Why: finance will check each one."""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Scale it up: a year of usage logs

The new design keeps the bill down **only while its assumptions hold**: the cache stays warm, the router sends what
it should, nothing gets cut off. You can't see that in the invoice until a month later. You can see it in the
**usage logs**: every request, as the API reports it (tokens by kind, model, stop reason).

### 9.1 A year of requests
1.2 million rows for 2027 (simulated: a 1-in-40 sample of about 49 million requests, each row carries its weight).
"""),
    code("""from fdelab.p6 import scale   # What: The year of usage logs and the tools to read it. Why: production, not a test.

year = scale.usage()   # What: Build the year. Why: 1.2 million rows, as the API would log them.
print(f"{len(year):,} rows · {year.memory_usage(deep=True).sum() / 1e6:.0f} MB")   # What: How big it is. Why: it fits in memory; SQL still helps.
year.head()   # What: The first rows. Why: see the columns you can ask about."""),
    code("""db = scale.con(year)   # What: Open DuckDB on the table. Why: SQL over a million rows in a second.
db.execute(scale.QUERIES["The bill by month (all requests, weighted)"]).df()   # What: The 2027 bill by month. Why: exam season in February and March."""),
    code("""db.execute(scale.QUERIES["Cache hit rate by hour of day (chat, October)"]).df()   # What: The cache through the day. Why: it goes cold at night."""),
    md("""
### 9.2 The cache at night

A cached start lives 5 minutes after its last use. Learnly has 48 prompt variants (subject × course × language). At
3 am a few hundred chat requests an hour share them, and the gap between two uses of one variant is often longer
than 5 minutes.

✏️ **Your turn:** write `hit_rate(requests_per_hour, ttl_s, variants)`: the share of requests that find their variant
still cached. Requests for one variant per second is `requests_per_hour / 3600 / variants`; the chance that another
one came within `ttl_s` seconds is `1 - exp(-rate × ttl_s)`.
"""),
    code('''import math   # What: exp. Why: arrivals at random times follow this curve.

# What: The share of requests that find the cache warm. Why: decide between a 5-minute and a 1-hour cache.
def hit_rate(requests_per_hour, ttl_s, variants):
    per_variant = requests_per_hour / 3600 / variants   # What: Requests per second for one prompt variant. Why: each variant has its own cache.
    return 1 - math.exp(-per_variant * ttl_s)   # What: Chance one came within the lifetime. Why: if so, the cache is still warm.

exercises.check_hit_rate(hit_rate)   # What: Test it on four cases. Why: including the quiet hour at 3 am.''',
         '''import math   # What: exp. Why: arrivals at random times follow this curve.

# What: The share of requests that find the cache warm. Why: decide between a 5-minute and a 1-hour cache.
def hit_rate(requests_per_hour, ttl_s, variants):
    # ✏️ TODO: requests per second for one variant, then 1 - math.exp(-rate * ttl_s).
    raise NotImplementedError

exercises.check_hit_rate(hit_rate)   # What: Test it on four cases. Why: including the quiet hour at 3 am.'''),
    code("""scale.ttl_compare()   # What: A day of chat with a 5-minute and a 1-hour cache. Why: the hour costs more to write and less overall."""),
    md("""
### 9.3 The night the cache broke

On 3 September someone adds *"Today is …"* back to the top of the system prompt, to help with "how many days to my
exam?" questions. Nothing fails. Every answer is still right. The bill triples.
"""),
    code("""db.execute(scale.QUERIES["Cost per 1,000 chat requests by day (late August to September)"]).df().head(20)
# What: Chat cost per 1,000 requests around the change. Why: see the jump on 3 September."""),
    code("""scale.alarm(year)   # What: The nightly check: cache hit rate against the last 28 days. Why: catch it the same night."""),
    code("""scale.alarm(year, k=4, min_drop=0)   # What: The same alarm without the 5-point floor. Why: a quiet Sunday sets it off too."""),
    md("""
A broken cache drops the hit rate from 99% to 0%: any alarm catches it. The hard part is the rest of the year. Without
the rule "and at least 5 points down", the statistical test alone raises **10 false alarms** before September, and
an alarm that cries wolf ten times is muted by the eleventh.
"""),
    code("""db.execute(scale.QUERIES["Replies cut off by max_tokens, by feature"]).df()   # What: Cut-off replies in the year. Why: the other thing to alarm on."""),
    code("""scale.forecast()   # What: The 2027 bill month by month, old design vs new. Why: the exam-season budget finance asked for."""),

    # ------------------------------------------------------------------ Part 10
    md("""
## Part 10 · Hand over

Three things make this one land at Learnly:
1. **The levers are in order, and each was proven.** Caching and trimming are free on quality, so they go first;
   routing and smaller answers are proven on the golden set and the hard questions before they ship.
2. **The targets are written down and run by code.** The CFO, the head of academics and the CTO signed them once;
   any new change (a new prompt, a new model) goes through the same gate.
3. **The bill is watched every night, not every month.** Cache hit rate, cost per 1,000 requests and cut-off replies,
   with an alarm that fired the same night someone broke the cache.
"""),
    *playground("Overview", "Compare every design, see the bill by feature, ask the tutor any question any way and "
                "see every token, try the four shortcuts, run the gate, then a year of usage and the alarm.",
                module="fdelab.p6.playground", name="Project 6 Playground",
                team="Learnly's CFO, head of academics and CTO"),
    md("""
## Your portfolio piece

You did the job every AI team gets asked to do: cut the bill without hurting the product, and prove it. Put it on
GitHub with:
- the architecture diagram from the deck (stable prompt cached → summary + last turns → concise answers with caps per
  feature → router by topic → batch and reuse → usage logs and nightly alarms),
- the six-design ladder from Part 8, the waterfall and the business case,
- a 3-minute demo: the cache with the date first (dearer than no cache), the follow-up that trimming breaks and the
  summary fixes, the JEE derivation cut off at 300 tokens, and the alarm the night the cache broke.

**CV line:** *Cut an AI tutor's Claude bill by 87% (from $88k to $11k a month at 4 million requests) with prompt
caching, history summaries, right-sized answers, topic-based routing to a smaller model and batching, proven on a
56-question golden set with paired intervals against the old design, with the first word on screen sooner (p95 2.1 s
→ 0.9 s). Added nightly alarms on the usage logs that caught a broken cache the same night.* (Replace the numbers with
yours if you ran it with a key.)
"""),
    *quick_check(6),
]
