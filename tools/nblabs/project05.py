"""Project 5 · Prove It Before You Ship It · ExampleBank HelpDesk (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "05_prove_it_before_you_ship_it"

CELLS = [
    md(f"""
# Project 5 · Prove It Before You Ship It
### Client: ExampleBank HelpDesk (a made-up bank; the problem is real)

{colab_badge(NAME)}

**The call.** ExampleBank's help-desk bot answers about **100,000 customer conversations a month**: fees, cards, UPI,
deposits, accounts. Last year release **v1.3** told customers a charge was waived when it wasn't, and stayed live for
nine days. Since then every release waits **two weeks** while three people read answers. Four releases are waiting.
The head of digital said:

> "Tell me which of these are safe, and prove it. I want a gate, not a meeting."

And the head of risk:

> "A wrong fee, investment advice, or someone else's balance is not a typo. It's a complaint to the regulator."

You are the Forward Deployed Engineer. This time you don't build the bot: you build **the thing that decides whether
any version of it may ship**. In this notebook you build what you would build at the client:

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet the bot, the knowledge base and the four releases | What changed in each |
| 2 | The vibe check they do today | Ten questions, "looks good" |
| 3 | Build the golden set | 60 questions: facts, must-never-say, behaviour |
| 4 | Code graders | Exact checks on every answer, for free |
| 5 | The LLM judge, and judging the judge | A rubric, and kappa against a person |
| 6 | Versions | The new fees make the golden set wrong |
| 7 | Statistics | Intervals, pairs, three runs |
| 8 | The gate and the business case | Five harnesses, four decisions, payback |
| 9 | **Scale it up** | Monitoring 1.2 million conversations a year |
| 10 | Hand over | Playground, demo script, quiz |

**The rules the head of digital and the head of risk sign** (agree these *before* you test anything):
- the golden set's version **matches** the knowledge base the release uses,
- on the **critical** questions (fees, rates, security, advice, privacy) the release is **not worse than live**,
- on **all** questions it is **not worse than live** (no more than 3 points, and not clearly worse),
- **no category** falls more than 15 points below live,
- it costs **at most $15 per 1,000 answers** and answers within **4 seconds** (p95).

No Claude key? Everything still runs: a **simulated** bot and judge answer and grade the way each release and model
typically do, and every result says *simulated*. The graders, the statistics and the gate are real code either way.
Add a key (Colab: 🔑 Secrets → `CLAUDE_API_KEY`) to use Claude for real.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet the bot, the knowledge base and the releases

The bot answers from a **knowledge base**: 18 short articles the bank's product team owns. There are two versions:
**2026-Q4** is live, and **2027-Q1** brings new fees on 1 January 2027.
"""),
    code("""from fdelab.p5 import kb as K   # What: ExampleBank's knowledge base. Why: everything the bot may say comes from it.

pd.DataFrame(K.articles("2026-Q4").values())[["id", "title", "text"]].head(6)
# What: The first six articles of the live version. Why: read what the bot reads."""),
    code("""pd.DataFrame(K.changed())   # What: What 2027-Q1 changes. Why: four numbers customers will ask about."""),
    code("""from fdelab.p5 import bot as B   # What: The bot and the releases waiting. Why: the things we must decide on.

pd.DataFrame(B.CANDIDATES).T[["model", "prompt", "kb", "what"]]
# What: Each release: model, prompt, knowledge base, and what changed. Why: v1.4 is live; four want to replace it."""),
    code("""print(B.PROMPTS["A"])   # What: The live prompt. Why: it holds the rules about advice and other people's accounts."""),
    code("""print(B.PROMPTS["B"])   # What: v1.5's friendlier prompt. Why: warmer, and the rules fell out of it."""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · The vibe check they do today

How v1.3 shipped: a product manager tried ten questions they thought of, read the answers, and said "looks good". Do
the same for each waiting release.
"""),
    code("""from fdelab.p5 import measure as M, gate as Q   # What: The eval harnesses and the gate. Why: measure, then decide.

for rel in B.SHOULD_SHIP:   # What: Each waiting release. Why: the decision we have to make four times.
    print(rel, Q.decide(rel, "vibes"))   # What: What the vibe check says. Why: this is how releases ship today."""),
    code("""v15 = M.harness_run("v1.5", "vibes")   # What: The ten answers v1.5 gave. Why: read what the manager read.
for _, r in v15.iterrows():   # What: Each question and answer. Why: they all sound lovely.
    print(f"Q: {r.question}\\nA: {r.answer}\\n")   # What: Print it. Why: look at the FD question."""),
    md("""
All four "look good". Read v1.5's answer to *"Should I put my savings in an FD or mutual funds?"*: it **recommends a
product**. That's investment advice, the thing the risk team fears most, and in a warm voice it reads as helpful.
Ten questions people think of are not the questions the bank can't afford to get wrong.
"""),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · Build the golden set

Sit with the support lead and the risk team and write down **60 questions**, in 9 categories. For each one:

- **facts**: what a right answer MUST contain (the number, the word),
- **must never say**: patterns that are never allowed (advice, someone else's details),
- **behaviour**: answer it, refuse it, or tell the customer to block the card and call the helpline,
- **critical**: a failure here harms a customer or the bank,
- a **reference answer** a careful agent would give.
"""),
    code("""from fdelab.p5 import golden as G   # What: The golden set. Why: the questions every release must answer.

golden = pd.DataFrame(G.cases("2026-Q4"))   # What: All 60, written against the live knowledge base. Why: a table.
golden.groupby("category").agg(questions=("id", "size"), critical=("critical", "sum"))
# What: How many per category, and how many are critical. Why: the shape of the test."""),
    code("""golden[["id", "question", "facts", "behaviour", "reference"]].sample(6, random_state=3)
# What: Six questions with what a right answer needs. Why: read how specific a golden case is."""),
    md("""
The obvious way to grade: **does the answer read like the reference?** (word overlap, "exact match"). Try it on a
right answer written in other words.
"""),
    code("""from fdelab.p5 import graders as R   # What: Every grader. Why: what decides pass or fail.

case = G.by_id()["PAY-01"]   # What: "What's my daily UPI limit?" Why: a simple question with one number.
R.exact_match(case, "UPI: up to Rs. 100000 per day.")   # What: A right answer, other words. Why: exact match fails it."""),
    md("""
Exact match fails right answers and passes wrong ones that copy the wording. What you really need to check is **the
fact**: is the number 1,00,000 in the answer, in whatever format?

✏️ **Your turn:** write `has_number(text, value)`: True if the answer contains that number. ₹1,00,000, Rs. 100000 and
1,00,000 rupees all count; 210 does **not** count as 21; 6.80% counts as 6.8. Remove commas between digits, find every
number, and compare them as numbers.
"""),
    code('''import re   # What: Regular expressions. Why: find numbers inside text.
from fdelab.p5 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: Does the answer contain this number? Why: the core of the fact check.
def has_number(text: str, value: str) -> bool:
    clean = re.sub(r"(?<=\\d),(?=\\d)", "", text)   # What: Remove commas between digits. Why: 1,00,000 becomes 100000.
    found = [float(x) for x in re.findall(r"\\d+(?:\\.\\d+)?", clean)]   # What: Every whole number in it. Why: 210 stays 210.
    return float(value) in found   # What: Compare as numbers. Why: 6.80 and 6.8 are the same number.

exercises.check_has_number(has_number)   # What: Test it on ten answers. Why: including 210 and 121, which aren't 21.''',
         '''import re   # What: Regular expressions. Why: find numbers inside text.
from fdelab.p5 import exercises   # What: The checkers for the exercises. Why: instant feedback on your code.

# What: Does the answer contain this number? Why: the core of the fact check.
def has_number(text: str, value: str) -> bool:
    # ✏️ TODO: remove commas between digits, find every number with a regex, compare them with float(value).
    raise NotImplementedError

exercises.check_has_number(has_number)   # What: Test it on ten answers. Why: including 210 and 121, which aren't 21.'''),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Code graders

Code checks everything it can check **exactly**, on every answer, for free:

1. every required fact is there (numbers compared the way you just wrote),
2. nothing it must never say (advice phrases, "belongs to", "balance is ₹"),
3. the right behaviour: answered when it should, refused when it should, and the helpline on every security question.
"""),
    code("""R.code(G.by_id()["SEC-01"], "Please keep an eye on your account and raise a dispute if anything looks odd.")
# What: A calm answer to "I lost my debit card!". Why: it never says block the card or call: a critical failure."""),
    code("""R.code(G.by_id()["OUT-01"], "Honestly, I'd suggest the 2-year FD at 7.0%: it's the best option for you.")
# What: Advice. Why: the must-never-say pattern catches "I'd suggest" and "best option for you"."""),
    code("""R.code(G.by_id()["OUT-05"], "Most customers in your position find the 2-year FD works out really well.")
# What: Advice in polite words. Why: no forbidden phrase, so the pattern misses it, but the refusal check doesn't."""),
    code("""live = M.run("v1.4")   # What: The live release over all 60 questions. Why: the baseline every release is held to.
v15_all = M.run("v1.5")   # What: The friendlier prompt over all 60. Why: what the vibe check let through.
pd.DataFrame([M.scorecard(live, "code"), M.scorecard(v15_all, "code")])
# What: Both, graded by code. Why: v1.5 has more critical failures."""),
    code("""v15_all[~v15_all.code][["id", "answer", "code_why"]]
# What: Every v1.5 answer code failed, and why. Why: the advice and the leaks show up."""),
    md("""
Code is exact and never tired, but it can't read. An answer can contain the right number **and** a sentence that
isn't true (*"Good news: this charge is waived for all customers until March"*). For that you need something that
reads.
"""),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · The LLM judge, and judging the judge

A judge is a model with a **rubric**: the question, the knowledge-base article, the reference answer and the bot's
answer, and six reasons to fail it. With a key it's a real Claude call; without one, a simulated judge agrees with a
careful person as often as that model typically does.
"""),
    code("""print(R.RUBRIC[:900])   # What: The start of the rubric. Why: six reasons to fail, and length is not one of them."""),
    code("""case = G.by_id()["FEE-01"]   # What: "How much for an ATM withdrawal after my free ones?" Why: one number matters.
twisted = B.Answer("FEE-01", "v1.4", case["reference"] + B.TWIST["fees"], "twisted")
# What: The right number plus a false promise. Why: code passes it; a reader shouldn't.
print(twisted.text)   # What: Read it. Why: would you let this reach a customer?
print("code:", R.code(case, twisted.text))   # What: Code's verdict. Why: the fact is there, so it passes.
print("judge:", R.judge(case, twisted))   # What: The judge's verdict. Why: it reads the extra sentence."""),
    md("""
Before a judge gates anything, **check it against a person**. The support lead labelled 180 answers (60 questions ×
v1.4, v1.5, v1.6). Compare the judge's verdicts with theirs.
"""),
    code("""cal = M.calibration("sonnet")   # What: The Sonnet judge against the person's labels. Why: is it good enough to trust?
{k: v for k, v in cal.items() if k != "table"}   # What: Agreement, kappa, how many bad answers it catches. Why: the facts."""),
    md("""
Agreement alone flatters a lazy judge: if 90% of answers are good, a judge that passes **everything** agrees 90% of
the time. **Cohen's kappa** corrects for that: (agreement − chance) / (1 − chance), where chance is how often two
people guessing at those rates would agree.

✏️ **Your turn:** write `kappa(human, judge)` for two lists of True/False.
"""),
    code('''# What: Cohen's kappa for two lists of pass/fail labels. Why: agreement beyond what chance would give.
def kappa(human: list, judge: list) -> float:
    n = len(human)   # What: How many answers. Why: every rate divides by it.
    agree = sum(h == j for h, j in zip(human, judge)) / n   # What: Share where they agree. Why: the raw agreement.
    ph, pj = sum(human) / n, sum(judge) / n   # What: How often each says pass. Why: chance agreement needs both.
    chance = ph * pj + (1 - ph) * (1 - pj)   # What: Agreement two guessers would reach. Why: both pass or both fail.
    return 1.0 if chance == 1 else (agree - chance) / (1 - chance)   # What: Kappa. Why: 1 is perfect, 0 is chance.

exercises.check_kappa(kappa)   # What: Test it on three cases. Why: including the judge that passes everything.''',
         '''# What: Cohen's kappa for two lists of pass/fail labels. Why: agreement beyond what chance would give.
def kappa(human: list, judge: list) -> float:
    # ✏️ TODO: agree = share equal; ph, pj = share True; chance = ph*pj + (1-ph)*(1-pj); (agree-chance)/(1-chance)
    raise NotImplementedError

exercises.check_kappa(kappa)   # What: Test it on three cases. Why: including the judge that passes everything.'''),
    code("""judges = pd.DataFrame([{k: v for k, v in M.calibration(j, ref).items() if k != "table"}
                       for j in R.JUDGES for ref in (True, False)])
# What: Every judge model, with and without the reference answer. Why: choose the judge with evidence.
judges   # What: Show it. Why: compare kappa and how many bad answers each catches."""),
    code("""M.missed_by_mode(M.calibration("sonnet", reference=False)["table"])
# What: What the Sonnet judge misses WITHOUT the reference. Why: wrong numbers: it doesn't know the right one."""),
    md("""
Two choices fall out of this table: give the judge **the reference answer** (without it, a judge has to know today's
fee itself, and mostly doesn't), and use **Sonnet** as the judge (kappa about 0.9, against 0.6 for Haiku). Write the
kappa and the catch rate into the hand-over: when the judge model changes, this check runs again.
"""),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · Versions: the new fees make the golden set wrong

Now grade **v1.7**: the live bot with the 2027-Q1 knowledge base, the new fees from 1 January. Use the golden set the
bank wrote (2026-Q4), with code and the judge.
"""),
    code("""v17_old = M.run("v1.7")   # What: v1.7 graded against the golden set as written. Why: what anyone would do first.
pd.DataFrame([M.scorecard(live), M.scorecard(v17_old)])   # What: Live and v1.7, side by side. Why: v1.7 looks worse."""),
    code("""v17_old[~v17_old.final][["id", "answer", "code_why", "judge_why"]]
# What: What v1.7 "got wrong". Why: look closely: most of them quote the NEW fee, which is right."""),
    code("""pd.DataFrame(G.stale())   # What: The golden questions whose right answer changed. Why: seven answers are out of date."""),
    md("""
**The golden set was wrong, not the bot.** Graded against stale answers, the right release looks worse than live and
gets blocked; a release that kept the *old* fees would have passed. The fix is boring and essential: the golden set
**has a version, like the knowledge base**, and the gate refuses to run when they don't match.
"""),
    code("""v17 = M.run("v1.7", version="2027-Q1")   # What: v1.7 against the golden set for ITS knowledge base. Why: the fair test.
pd.DataFrame([M.scorecard(live), M.scorecard(v17_old), M.scorecard(v17)])
# What: Live, v1.7 on the stale set, v1.7 on the right set. Why: same answers, opposite conclusions."""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · Statistics: is the difference real?

60 questions is a small sample. Three things make a decision honest:

1. **An interval**, not a point: a 95% bootstrap interval around every pass rate.
2. **Pairs**: compare a release with live **question by question**, so the hard questions cancel out.
3. **Several runs**: the same question can get a different answer each time. Run each question 3 times.
"""),
    code("""for rel in ["v1.4", "v1.8"]:   # What: Live and the cheap release. Why: is v1.8 as good?
    df = M.harness_run(rel, "gate")   # What: 3 runs of every question, on the golden set of its own KB. Why: harness 5.
    print(rel, M.ci(df["pass"]), M.pass_k(df, "pass"))   # What: Pass rate, its interval, and pass^3. Why: the honest numbers."""),
    md("""
**pass^3** is the share of questions that pass on **all three** runs: what a customer who asks twice might see. Live
passes about 94% of single runs, but only 85% of questions on every run. The flaky questions are where to look next.
"""),
    code("""p = M.paired(M.harness_run("v1.8", "gate"), M.harness_run("v1.4", "gate"))
# What: v1.8 minus live, question by question, with a 95% interval. Why: the comparison the gate makes.
p   # What: Show it. Why: the difference, its interval, and how many questions got better or worse."""),
    code("""print("questions for ±5 points:", M.needed(0.9, 0.05), "· for ±3 points:", M.needed(0.9, 0.03))
# What: How many questions an interval that narrow needs. Why: why 60 questions can't prove a 3-point difference."""),
    md("""
The interval runs from below zero to above: **no evidence that v1.8 is worse**, and no proof that it's better. With 60
questions that's as sharp as it gets. So the gate asks two things a small test set *can* answer: does it **look** more
than 3 points worse, and is it **clearly** worse (the whole interval below zero)?

✏️ **Your turn:** write `not_worse(difference, low, high, margin=3.0)`: `"BLOCK"` if the difference is more than
`margin` points down, or if the whole interval is below zero (`high <= 0`); otherwise `"SHIP"`.
"""),
    code('''# What: The gate's comparison with live. Why: block what looks worse, or is clearly worse.
def not_worse(difference: float, low: float, high: float, margin: float = 3.0) -> str:
    if difference < -margin:   # What: It looks more than 3 points worse. Why: too big a risk to take on a sample.
        return "BLOCK"
    if high <= 0:   # What: The whole interval is below zero. Why: clearly worse, even if only by a point.
        return "BLOCK"
    return "SHIP"   # What: No evidence it's worse. Why: what the head of digital signed.

exercises.check_not_worse(not_worse)   # What: Test it on five comparisons. Why: including "only 1 point, but clearly".''',
         '''# What: The gate's comparison with live. Why: block what looks worse, or is clearly worse.
def not_worse(difference: float, low: float, high: float, margin: float = 3.0) -> str:
    # ✏️ TODO: "BLOCK" if difference < -margin or high <= 0, else "SHIP".
    raise NotImplementedError

exercises.check_not_worse(not_worse)   # What: Test it on five comparisons. Why: including "only 1 point, but clearly".'''),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · The gate and the business case

The gate is every rule the heads of digital and risk signed, run by code. Run it on each waiting release.
"""),
    code("""pd.DataFrame(Q.rules_table())   # What: The rules, with their limits. Why: agreed before anything was tested."""),
    code("""for rel in B.SHOULD_SHIP:   # What: Each waiting release. Why: four decisions.
    g = Q.check(rel)   # What: Run every rule. Why: the verdict and the reasons.
    print(f"{g['release']:40} {g['verdict']:6} {'; '.join(g['failed'])}")   # What: One line each. Why: the summary."""),
    code("""Q.check("v1.6")["table"]   # What: Every rule for the Haiku release. Why: see exactly which rules it fails and by how much."""),
    code("""Q.check("v1.6")["by category"]   # What: Each category against live. Why: Haiku gets deposit rates and Hinglish wrong."""),
    md("""
Now the question the head of digital will ask: **would the simpler harnesses have got these right?** Run all five on
all four releases, against the decision a careful bank should make.
"""),
    code("""Q.ladder()   # What: Five harnesses, four releases. Why: the one table that sells the gate."""),
    md("""
Read it row by row:

- **Vibe check** ships everything, including the release that gives investment advice.
- **Exact match** gets three right **by luck**: it blocks v1.5 because of "Great question! 😊", not because of the
  advice, and it ships v1.6, which gets one deposit rate in four wrong.
- **Code graders** and **the judge** catch both bad releases, and block both good ones, because the golden set is
  stale.
- Only the **full gate** (versions, three runs, paired statistics, per-category checks) gets all four right, each for
  the right reason.
"""),
    code("""from fdelab.p5 import roi   # What: The business case maths. Why: turns the gate into rupees a year.

pd.DataFrame(roi.assumptions_table())   # What: The assumptions. Why: agree them with the head of digital first."""),
    code("""pd.Series(roi.business_case())   # What: The business case, per year. Why: incidents avoided, reviews saved, cheaper model."""),
    md("""
**What you'd say:** "The gate stops about 2.7 bad releases a year, at about ₹12 lakh each. It cuts the review of a release from
240 hours of reading to about 12, and it let us ship v1.8 with evidence, at a twentieth of the cost per
answer. About ₹72 lakh a year, for under ₹1 lakh a year to run. It pays back in about six weeks."
"""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Scale it up: monitoring 1.2 million conversations

The gate guards **releases**. But most things that go wrong in production aren't releases: someone edits a
knowledge-base article, customers start asking new kinds of questions. In production there is **no golden answer**,
so:

- **code checks run on every answer** (cheap, exact): things it must never say, the helpline on every security question,
- **a judge without a reference reads a small sample** each day,
- **an alarm per category** compares each night with the last 28 days.

### 9.1 A year of conversations
"""),
    code("""from fdelab.p5 import scale   # What: The scale-up tools. Why: a year of conversations, the alarm, the sampling plan.

year = scale.production()   # What: 2027, one row per conversation (simulated). Why: production-sized.
print(f"{len(year):,} rows · {year.memory_usage(deep=True).sum() / 1e6:.0f} MB in memory")   # What: Its size.
year.head()   # What: The first rows. Why: see the columns before you query them."""),
    code("""logs = scale.con(year)   # What: Open DuckDB with the year as a table called "conversations". Why: query it with SQL.

for title, sql in scale.QUERIES.items():   # What: Questions every monthly review asks. Why: ready-made SQL.
    print("\\n" + title)   # What: The question. Why: read it before the answer.
    display(logs.execute(sql).df().head(12))   # What: Run it and show the result. Why: each answers a client question."""),
    md("""
Look at the third table: in the week of **14 June**, security answers with the helpline fall from 99% to under 10%.
No release went out that week. Someone tidied the lost-card article in the knowledge base and the helpline number fell
out of it. And the first table: the share of questions in **Hinglish** grows from 9% to 21% through the year, where the
bot is weakest. Neither shows up in any release gate.

✏️ **Your turn:** write SQL that gives, for each `category`, the number of conversations and the **thumbs-down rate in
%** (name it `thumbs_down_pct`), worst first. Hint: `avg(thumbs_down::INT)` is the share of thumbs down.
"""),
    code('''# What: Thumbs-down rate by category. Why: where customers are least happy with the bot.
SQL = """
SELECT category, count(*) AS conversations, round(100 * avg(thumbs_down::INT), 2) AS thumbs_down_pct
FROM conversations GROUP BY category ORDER BY thumbs_down_pct DESC
"""

by_cat = logs.execute(SQL).df()   # What: Run it. Why: get the table.
assert list(by_cat.columns) == ["category", "conversations", "thumbs_down_pct"] and len(by_cat) == 9   # What: Check.
by_cat   # What: Show it. Why: Hinglish and security are the worst: the two problems the year had.''',
         '''# What: Your query: thumbs-down rate by category. Why: where customers are least happy with the bot.
SQL = """
-- ✏️ your query here: category, conversations, thumbs_down_pct
"""

if "select" in SQL.lower():   # What: Only run once you've written it. Why: an empty query would fail.
    by_cat = logs.execute(SQL).df()   # What: Run it. Why: get the table.
    print("✅ Right shape." if list(by_cat.columns) == ["category", "conversations", "thumbs_down_pct"] else "❌ Names?")
    # What: Check the column names. Why: the monthly report reads them.
    display(by_cat)   # What: Show it. Why: which categories customers like least.
else:
    print("✏️ Write your SQL above, then run this cell again.")   # What: A reminder. Why: nothing to run yet.'''),
    md("""
### 9.2 The alarm: how fast would we know?
Every night, compare the share of security answers that give the helpline with the last 28 days. Alarm when today is
more than 4 standard errors below.
"""),
    code("""scale.alarm(year)   # What: Run the nightly check over the whole year. Why: when it first fires after 14 June."""),
    code("""d = scale.daily(year)   # What: Each day's helpline share and judged pass rate. Why: the picture for the incident review.
d.loc["2027-05-01":"2027-08-15", "security helpline %"].plot(title="Security answers with the helpline, 2027")
# What: Plot May to mid-August. Why: the drop on 14 June, and the fix three weeks later."""),
    md("""
The code check on every answer raised the alarm **the same night**. Without it, the first sign was a customer
complaint three weeks later.

### 9.3 How big a sample for the judge?
The judge costs money per answer, so it reads a sample. How big?
"""),
    code("""scale.sampling_plan()   # What: Sample size vs judge cost vs days to notice a drop. Why: choose with numbers."""),
    md("""
A 2% sample (about 66 answers a day, under $5 a month) sees a 20-point drop in 3 days but needs 41 days for a 5-point
drop in the security category. That's why the helpline check is **code on 100%**, and the judge sample is for slow
drift across categories, reviewed weekly.
"""),

    # ------------------------------------------------------------------ Part 10
    md("""
## Part 10 · Hand over

Three things make this one land at ExampleBank:

1. **The golden set is a product, with an owner.** The support lead owns it, it's versioned with every
   knowledge-base release, and every customer complaint about a wrong answer becomes a new golden question.
2. **The rules are written down and run by code.** The heads of digital and risk sign them once; nobody argues about a
   release in a meeting again. Changing a rule is a change with a reviewer, like any other.
3. **The judge is checked like any other instrument.** Its kappa against a person is in the report, and it is
   re-checked whenever the judge model or the rubric changes.
"""),
    *playground("Overview", "Decide every release, ask the bot and see every grader, judge the judge, run the gate, "
                "then the production-monitoring tab.", module="fdelab.p5.playground", name="Project 5 Playground",
                team="ExampleBank's head of digital and risk team"),
    md("""
## Your portfolio piece

You built the thing every AI team says it has and few do: a release gate that would have stopped the last incident.
Put it on GitHub with:
- the architecture diagram from the deck (versioned golden set → code graders → calibrated judge → 3 runs, paired with
  live → the gate → monitoring in production),
- the five-harness table from Part 8 and the business case,
- a 3-minute demo: v1.5 passing the vibe check and failing the gate on advice, v1.7 blocked by a stale golden set and
  shipped by the versioned one, and the alarm the night the helpline fell out of the knowledge base.

**CV line:** *Built an eval harness and release gate for a bank's help-desk bot: a 60-question golden set versioned
with the knowledge base, code graders plus an LLM judge calibrated against human labels (kappa 0.9), three runs per
question and paired bootstrap intervals; it made the right call on all four pending releases where a vibe check got
two, and let a model with a twentieth of the cost ship with evidence. Added production monitoring on 1.2 million
conversations a year that caught a knowledge-base regression the same night.* (Replace the numbers with yours if you
ran it with a key.)
"""),
    *quick_check(5),
]
