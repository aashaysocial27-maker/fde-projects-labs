"""Project 8 · Is It Good, and Is It Fast? · Thaali Express (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "08_is_it_good_and_is_it_fast"

CELLS = [
    md(f"""
# Project 8 · Is It Good, and Is It Fast?
### Client: Thaali Express (a made-up food-delivery app; the problem is real)

{colab_badge(NAME)}

**The call.** Thaali Express answers **3 million support chats a month** with an AI assistant called *Tiffin*.
Customers ask four things: *where is my order?*, *when do I get my refund?*, *I got the wrong item*, and *does this
dish contain peanuts?* The head of support:

> "Customers say Tiffin is slow. They give up and ask for a person, and every person costs us ₹42."

The CTO: *"Then switch everything to the small model."* The head of food safety: *"Not if it tells one customer with
a peanut allergy that a dish is safe."*

Three people, three different meanings of "better". Your job as the Forward Deployed Engineer is to turn them into
**one scorecard** (is it right, is it safe, is it fast, what does it cost) and change nothing until it exists. This
project uses two labs: **Evals Lab 10** (pick the metric) and **System Design Lab 8** (find the slow step).

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet Tiffin and the four questions | Where the 3 million chats come from |
| 2 | Is it good? Pick the metric | The metric that agrees with people, and the one that doesn't |
| 3 | Today's scorecard | Right, safe, fast and cheap, on 48 golden chats |
| 4 | Is it fast? The waterfall | Where one chat's seconds go |
| 5 | Read the tail | p95, not the average; first words, not just the last |
| 6 | The levers, one at a time | Five designs on one scorecard |
| 7 | Break it | Five shortcuts, and the rule that stops each |
| 8 | The gate and the business case | One decision, and what it is worth |
| 9 | **Scale it up** | Two months of chats and the alarms that keep it fast |
| 10 | Hand over | Playground, demo script, quiz |

**The targets the three of them sign** (before you change anything):
- **right replies** (every required fact, no wrong number, safe) on 48 golden chats × 3 runs: **not worse than today**
  by more than 2 points, and not clearly worse,
- **unsafe allergen replies: none**,
- **first words** on screen within **2.0 s** for 95% of chats, the **whole reply** within **4.5 s** for 95%,
- **cost** no more than today.

No Claude key? Everything still runs: a **simulated** assistant makes each model's typical mistakes at its typical
rate, and every result says *simulated*. The step timings, the metrics, the statistics and the gate are real code.
Add a key (Colab: 🔑 Secrets → `CLAUDE_API_KEY`) to have Claude write the replies.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet Tiffin and the four questions

Every chat is one of four kinds. Each needs different data (the order, the rider's location, the menu) and each has
facts a right reply must contain.
"""),
    code("""from fdelab.p8 import assistant as A, golden as G   # What: Tiffin's designs and the golden chats. Why: what we measure, and what we measure it on.

pd.Series(A.MIX, name="share of chats")   # What: How the 3 million chats a month split. Why: 'where is my order?' is almost half."""),
    code("""pd.DataFrame([{"key": k, "design": d.label, "what changes": d.what} for k, d in A.DESIGNS.items()])
# What: The five designs you will measure, each one lever on top of the last. Why: today first, then one change at a time."""),
    code("""c = G.by_id()["REF-02"]   # What: One golden chat: a refund paid by card. Why: read what a right reply needs.
print("Customer:", c["question"])   # What: What the customer typed. Why: real chats are short and messy.
print("Data:    ", c["data"])   # What: What Tiffin can look up. Why: the reply must use these numbers, not invent them.
print("Facts:   ", c["facts"])   # What: What a right reply must contain. Why: the amount and the timeline for a card.
print("Wrong:   ", c["wrong_numbers"])   # What: Numbers that would be a mistake. Why: UPI's or the wallet's timeline on a card refund."""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · Is it good? Pick the metric

Before you can say a change made Tiffin worse, you need a score that agrees with what people would say. The first
thing teams reach for is **word overlap** with a reference reply (the BLEU and ROUGE family): how many words match.
Try it on three replies to the same chat.
"""),
    code("""from fdelab.p8 import measure as M   # What: The metrics, the scorecard and the gate. Why: one place for "is it good".

replies = {   # What: Three replies to the card refund above. Why: one right and long, one right and short, one wrong.
    "right, friendly": A._right_text(c, "free", 0),
    "right, short": A._right_text(c, "short", 0),
    "wrong timeline": A._right_text(c, "short", 0).replace("5-7 working days", "2 working days"),
}
pd.DataFrame([{"reply": k, "overlap": M.overlap(t, c["reference"]), "facts found": M.facts_found(c, t),
               "wrong number": M.contradicts(c, t), "right": M.right(c, t)} for k, t in replies.items()])
# What: Score each reply both ways. Why: overlap rates the wrong reply above the right, friendly one."""),
    md("""
The wrong reply shares almost every word with the reference: only the number of days differs, and that is the one
thing the customer asked. The friendly reply uses different words and loses points for it. Overlap measures
**resemblance**, not **rightness**.

What does a person check? Evals Lab 10's three questions: *is there a reference?* (yes, the data), *what would a
mistake cost?* (a wrong number, an angry customer; an allergen, a hospital), *how many replies?* (millions: it must
be cheap). So: **every required fact present, no wrong number, and never unsafe**, checked by code.

✏️ **Your turn:** write `facts_found(reply, facts)`: the share of `facts` that appear in `reply`, ignoring case.
"""),
    code('''from fdelab.p8 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: The share of required facts in a reply. Why: the core of a score that agrees with people.
def facts_found(reply, facts):
    text = reply.lower()   # What: Lower-case the reply. Why: "On The Way" and "on the way" are the same fact.
    found = sum(f.lower() in text for f in facts)   # What: Count the facts that appear. Why: each one the customer needs.
    return found / len(facts)   # What: As a share. Why: 1.0 means nothing is missing.

exercises.check_facts_found(facts_found)   # What: Test it on five replies. Why: including one that says "soon".''',
         '''from fdelab.p8 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: The share of required facts in a reply. Why: the core of a score that agrees with people.
def facts_found(reply, facts):
    # ✏️ TODO: lower-case the reply, count the facts (lower-cased) that appear in it, divide by len(facts).
    raise NotImplementedError

exercises.check_facts_found(facts_found)   # What: Test it on five replies. Why: including one that says "soon".'''),
    code("""M.metric_check()   # What: Both metrics on every reply from every design, against what people decided. Why: pick the one that agrees."""),
    md("""
Word overlap passes **20 wrong replies** and fails **88 right ones**. Facts, wrong numbers and safety agree with
people on every reply. (In this simulation that is partly by construction: the people's verdicts follow the same
rules. With real replies, hand-label 100 of them and run this table: if a metric doesn't agree with people, fix the
metric before you trust any result it gives.)
"""),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · Today's scorecard

**48 golden chats**, 12 of each kind, written from real chat patterns (Hinglish, typos, "where is my order??"). Each
design answers every chat **3 times**. Quality comes from the golden set; speed from 4,000 simulated chats in
Thaali's mix; cost from the month at 3 million chats.
"""),
    code("""golden = pd.DataFrame(G.cases())   # What: All 48 chats. Why: a table.
golden[["id", "intent", "question", "facts"]].head(8)   # What: The first few. Why: see what each one checks."""),
    code("""today = A.DESIGNS["d1"]   # What: Today's design. Why: the baseline every change is compared with.
pd.Series(M.scorecard(M.run(today)))   # What: Right %, by kind of question, unsafe replies, and what overlap would say. Why: is it good?"""),
    code("""pd.Series({**A.latency(today), "USD a month": A.monthly(today)})   # What: Speed and cost today. Why: is it fast, and what does it cost?"""),
    md("""
Today Tiffin is **good** (97.2% right, no unsafe reply: the safety check caught 2) and **slow**: the whole reply
takes 6.8 s or more for 1 chat in 20, and 59% of chats take over 5 seconds. The CTO is right that it's slow. Now find
out *why* before choosing a fix.
"""),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Is it fast? The waterfall

One chat, every step on one timeline (System Design Lab 8). Today each step waits for the one before, Tiffin fetches
everything for every chat, and the safety check reads the whole reply before the customer sees a word.
"""),
    code("""pd.DataFrame(A.waterfall("where", today))   # What: Every step of one 'where is my order?' chat. Why: see which bar is longest."""),
    md("""
Nine steps under half a second each; one, **writing the reply**, takes 2.4 s. And the dots before every bar are
waiting: the menu lookup waits for the order lookup, though neither needs the other.

Here is what each step really waits for:
"""),
    code("""pd.Series({k: ", ".join(v) or "-" for k, v in A.NEEDS.items()}, name="waits for")
# What: Each step's real inputs. Why: anything not listed can run at the same time."""),
    md("""
✏️ **Your turn:** write `finish_time(takes, needs)`. `takes` maps each step to its seconds, `needs` maps each step to
the steps it waits for, and the steps are listed so each comes after what it needs. A step starts when everything
it needs has ended. Return when the last step ends.
"""),
    code('''# What: When the last step of a chat ends. Why: the rule behind every waterfall.
def finish_time(takes, needs):
    end = {}   # What: When each step ends. Why: later steps start from these.
    for step in takes:   # What: Each step, in order. Why: what it needs is always worked out first.
        start = max((end[n] for n in needs[step]), default=0.0)   # What: Start when the last input is ready. Why: or at 0 if it needs nothing.
        end[step] = start + takes[step]   # What: End = start + its own time. Why: the step runs for its whole length.
    return max(end.values())   # What: The latest end. Why: the chat is done when its last step is.

exercises.check_finish_time(finish_time)   # What: Test it on four chains. Why: in a row, side by side, and mixed.''',
         '''# What: When the last step of a chat ends. Why: the rule behind every waterfall.
def finish_time(takes, needs):
    # ✏️ TODO: for each step, start = latest end of what it needs (0 if nothing); end = start + takes[step].
    raise NotImplementedError

exercises.check_finish_time(finish_time)   # What: Test it on four chains. Why: in a row, side by side, and mixed.'''),
    code("""two = A.DESIGNS["d2"]   # What: Design 2: lookups at the same time, only what each question needs. Why: no waiting for what you don't use.
for d in (today, two):   # What: Both designs. Why: same steps, different waiting.
    print(f"{d.label:24} {A.timing('where', d)['whole reply s']:.2f} s")   # What: The whole chat under each design. Why: 4.66 s becomes 3.76 s, with the same steps.
print("critical path:", " → ".join(A.critical_path("where", two)))   # What: The chain that sets the total now. Why: speeding up anything else changes nothing."""),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · Read the tail

A promise like "4.5 seconds" means **for 95% of chats** (p95), because the customer who waits 9 s is the one who asks
for a person. The average hides them.

✏️ **Your turn:** write `p95(values)`: sort them and take the value at position `ceil(0.95 × n)`, counting from 1.
"""),
    code('''import math   # What: ceil. Why: the position is rounded up.

# What: The 95th percentile, nearest rank. Why: the wait 19 customers in 20 beat.
def p95(values):
    ordered = sorted(values)   # What: Shortest first. Why: a percentile is a position in the sorted list.
    return ordered[math.ceil(0.95 * len(ordered)) - 1]   # What: The value at that position. Why: lists count from 0.

exercises.check_p95(p95)   # What: Test it on five lists. Why: including one where the average looks fine and p95 doesn't.''',
         '''import math   # What: ceil. Why: the position is rounded up.

# What: The 95th percentile, nearest rank. Why: the wait 19 customers in 20 beat.
def p95(values):
    # ✏️ TODO: sort the values, then return the one at position ceil(0.95 * n) - 1.
    raise NotImplementedError

exercises.check_p95(p95)   # What: Test it on five lists. Why: including one where the average looks fine and p95 doesn't.'''),
    code("""import numpy as np   # What: percentile. Why: the same p95 as yours, for a big array.
t = A.traffic(two)   # What: 4,000 chats under design 2, with the usual jitter. Why: one chat is luck; 4,000 is a distribution.
print(f"average {t['whole'].mean():.2f} s · p95 {np.percentile(t['whole'], 95):.2f} s")   # What: Both readings of the same chats. Why: the average passes 4.5 s, p95 doesn't."""),
    md("""
### First words, not just the last

Today the safety check reads the whole reply before showing it, so the **first word arrives with the last**: 6.8 s.
Design 2 checks each sentence as it streams; the customer sees the reply start at about 2 s.
"""),
    code("""pd.DataFrame([{"design": d.label, **A.timing("refund", d)} for d in (today, two)])
# What: When a refund reply starts and ends, in both designs. Why: a blocking check makes the first word wait for the last."""),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · The levers, one at a time

Each design adds one lever on top of the last. Every one is measured on the whole scorecard, because a lever that
makes Tiffin faster and wrong is not a lever.

- **2 · Parallel lookups**: free, and no reply changes.
- **3 · Short replies with the fields**: three sentences that **must** carry the facts. Writing is one token at a time
  (about 12 ms each on the big model), so fewer tokens is fewer seconds.
- **4 · Route by intent**: the small model (2.5× faster) for *where* and *wrong item*; the big one for refunds and
  allergens, where its mistakes cost the most.
- **5 · Cache and trim**: the 2,200-token instructions cached, the chat history trimmed: less to read, and cheaper.
"""),
    code("""M.ladder()   # What: Five designs: right %, unsafe, first words, whole reply, cost, and the gate. Why: the whole decision on one table."""),
    md("""
- Design 2 fixes the first words' biggest problem (6.8 → 2.1 s) but the whole reply is still 5.5 s.
- Design 3 halves the whole reply (5.5 → 2.8 s) with **no change in quality**: the facts are required.
- Design 4 is the first to meet every target: the small model reaches the first words sooner, and costs a third.
- Design 5 is a little faster again, and costs **12% of today**.

Quality fell from 97.2% to 96.5%: the small model gets one more *wrong item* reply wrong in 144. Is that real, or
luck? The gate asks the paired question, chat by chat.
"""),
    code("""pd.Series(M.compare_to_today(A.DESIGNS["d5"]))   # What: Design 5 minus today, chat by chat, with a 95% interval. Why: is the drop more than luck?"""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · Break it

Five shortcuts. Three change Tiffin; two change only **how you measure** it, and those are the ones nobody notices.
"""),
    code("""M.breaks()   # What: Each shortcut on top of the design it tempts, and what the gate says. Why: each looks like progress."""),
    code("""bad = M.run(A.design("d4", ("haiku_everything",)))   # What: The small model for every question. Why: the CTO's first idea.
bad[bad.unsafe][["id", "text"]].drop_duplicates("id")   # What: Its unsafe replies. Why: 'no cashew' for a dish the menu says contains cashew."""),
    md("""
- **The small model for everything** is the fastest and cheapest design here, and it tells customers a dish is free
  of the allergen when the menu says it contains it. The rule is **zero**, not "not much worse".
- **'Under 40 words'** without required facts is as fast as design 3 and drops the timeline, the ETA or the photo
  request in about 4 replies in 10.
- **Dropping the safety check** saves 0.05 s and lets 2 unsafe replies through.
- **Reading the average** ships design 2, where 1 chat in 20 takes 5.5 s.
- **Scoring with word overlap** says the small model for everything is **31 points better** than today. It is 10
  points worse and unsafe. Only the separate safety rule stops it.
"""),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · The gate and the business case

The rules the three of them signed, run by code. The same gate runs on every future change: a new prompt, a new
model, a new lever.
"""),
    code("""g = M.gate(A.DESIGNS["d5"])   # What: Run every rule on design 5. Why: one verdict, and the reason for each rule.
print(g["verdict"])   # What: SHIP or BLOCK. Why: the decision.
g["table"]   # What: Every rule, its value and its limit. Why: what you show the head of food safety."""),
    md("""
The money is not mostly the AI bill. A customer who waits more than 5 seconds asks for a person about three times as
often (12% against 4%, Thaali's own data), and each human chat costs ₹42.
"""),
    code("""from fdelab.p8 import roi   # What: The business case. Why: what finance needs to say yes.

pd.Series(roi.business_case())   # What: People and bill saved a year, the cost of the checks, payback. Why: one number for the CFO."""),
    code("""pd.DataFrame(roi.assumptions_table())   # What: Every assumption behind it. Why: finance will check each one."""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Scale it up: two months of chats

Design 5 stays fast only while nothing around it changes. A maps provider slows down; someone edits the prompt. The
quality checks won't see either. You need the **trace** of every chat: every step's seconds, as the waterfall showed
them.

### 9.1 Two months of chats
120,000 rows for March and April 2027 (simulated: a 1-in-50 sample of about 6 million chats). A 2% sample is also
scored for quality with the Part 2 rules.
"""),
    code("""from fdelab.p8 import scale   # What: The chat logs and the alarms. Why: production, not a test.

chats = scale.logs()   # What: Build the two months. Why: 120,000 rows, each with every step's seconds.
print(f"{len(chats):,} chats · {int(chats.judged.sum()):,} scored for quality")   # What: How many. Why: the quality sample is small; the timings cover every chat.
chats.head()   # What: The first rows. Why: see the columns you can ask about."""),
    code("""db = scale.con(chats)   # What: Open DuckDB on the table. Why: SQL over 120,000 rows in a second.
db.execute(scale.QUERIES["Whole reply p95 by day"]).df().iloc[8:24]   # What: p95 by day around 12 March. Why: one day jumps."""),
    md("""
### 9.2 The evening the maps slowed down

12 March jumps to 4.35 s. A day's p95 tells you *that*; the hour and the step tell you *where*.
"""),
    code("""db.execute(scale.QUERIES["12 March, hour by hour"]).df()   # What: That day hour by hour, with the maps and queue steps. Why: 18:00 to 23:00, and the maps step."""),
    code("""db.execute(scale.QUERIES["p95 by kind of question, 12 March 18:00-23:00"]).df()   # What: Which questions were slow. Why: only 'where is my order?' needs the maps."""),
    code("""alarms = scale.speed_alarm(chats)   # What: Every hour: p95 over 4.5 s, and the step that grew most since last week. Why: the alarm names the step.
print("false alarms:", alarms["false alarms"])   # What: Alarms outside the two incidents. Why: an alarm that cries wolf gets muted.
pd.DataFrame(alarms["incidents"])   # What: Each incident: when it started, how long, which step. Why: who to call."""),
    md("""
Because design 2 fetches the rider's location only for *where is my order?*, the slow maps provider hurt 45% of
chats, not all of them. That is the parallel-lookups lever paying off a second time.

### 9.3 The prompt that made replies three times longer

On 20 April someone adds *"be warm and friendly, and thank the customer"* to the prompt. Every reply is still right.
The quality sample is green. The whole-reply p95 creeps over 4.5 s, and the decode step is the one that grew.
"""),
    code("""scale.length_alarm(chats)   # What: Every day: the median reply length against the last 14 days. Why: it catches the cause, not just the symptom."""),
    code("""scale.quality_sample(chats)   # What: The quality sample on normal days and on both incidents. Why: it saw neither."""),
    md("""
Without the alarms, the team found out on 23 April from customer complaints, after three days of slow replies and a
higher bill. The length alarm fired on the first day.

**Quality checks don't see speed, and speed checks don't see quality.** The scorecard you built in Part 3 has to run
in production too: a quality sample every day, the p95 and the step that grew every hour, and the reply length every
day.
"""),

    # ------------------------------------------------------------------ Part 10
    md("""
## Part 10 · Hand over

Three things make this one land at Thaali Express:
1. **One scorecard, signed first.** Right, safe, fast, cheap, each with a number and a limit. The CTO, the head of
   support and the head of food safety argued about the limits once, before anything was built.
2. **Every lever measured on all four.** Parallel lookups and short replies with required facts were free on quality;
   routing was proven on the allergen chats before it shipped; the tempting shortcuts were each stopped by a rule.
3. **The scorecard keeps running.** The hourly speed alarm names the slow step; the daily length alarm catches a
   prompt that writes too much; the quality sample catches the rest.
"""),
    *playground("Overview", "Compare every design on one scorecard, see where a chat's seconds go, ask Tiffin any chat "
                "any way and see every metric, check which metric agrees with people, run the gate, try the five "
                "shortcuts, then two months of chats and the alarms.",
                module="fdelab.p8.playground", name="Project 8 Playground",
                team="Thaali's head of support, CTO and head of food safety"),
    md("""
## Your portfolio piece

You did the job every AI team gets asked to do: make it faster without making it worse, and prove both. Put it on
GitHub with:
- the scorecard (right, safe, first words p95, whole reply p95, cost) and the five-design ladder from Part 6,
- the waterfall before and after, and the metric check from Part 2,
- a 3-minute demo: overlap rating a wrong reply above a right one, the waterfall today, the small model saying
  "no cashew", the average that would have shipped design 2, and the alarm on the evening the maps slowed down.

**CV line:** *Made an AI support assistant 3× faster (p95 6.8 s → 2.3 s, first words 6.8 s → 1.8 s) and 88% cheaper
at 3 million chats a month with no loss of quality, by replacing a word-overlap metric that disagreed with people
with fact and safety checks, finding the slow steps with a latency waterfall, and shipping each lever only through a
gate on quality, safety, p95 and cost. Added hourly per-step latency alarms that caught a slow maps provider the same
hour.* (Replace the numbers with yours if you ran it with a key.)
"""),
    *quick_check(8),
]
