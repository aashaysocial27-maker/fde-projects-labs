# Portfolio kit · Project 5 · Prove It Before You Ship It (ExampleBank HelpDesk)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
ExampleBank, its people, customers, fees, rates and every conversation are invented for teaching. Say so in your README.

## 1. The one-paragraph story

ExampleBank's help-desk bot answers about 100,000 customer conversations a month. Last year a release told customers a
charge was waived when it wasn't and stayed live for nine days; since then every release waited two weeks while three
people read answers, and four releases were queued. I built the eval harness and release gate that decides instead: a
60-question golden set written with the support lead and the risk team (facts a right answer must contain, things it
must never say, the right behaviour, and which questions are critical), versioned with the knowledge base; code
graders for everything code can check exactly; an LLM judge with a rubric and the reference answer for what only
reading can catch, calibrated against 180 answers a person labelled (kappa 0.9); every question run three times and
paired with live, with bootstrap intervals; and six written rules the heads of digital and risk signed before anything
was tested. It blocked the friendlier prompt (it gave investment advice that the vibe check loved) and the cheaper
model on the old prompt (one deposit rate in four wrong), and shipped the new-fees release that a stale golden set
would have blocked, and a cheaper model with a fixed prompt at a twentieth of the cost per answer. Then I set up
production monitoring for 1.2 million conversations a year: code checks on every answer and a judge on a 2% sample,
which caught a knowledge-base edit that removed the helpline from lost-card answers the same night.

## 2. Architecture

```
  knowledge base (versioned: 2026-Q4, 2027-Q1)      golden set (versioned WITH the knowledge base)
          │                                         60 questions · facts · must-never-say · behaviour · critical
          ▼                                                   │
  release = model + prompt + KB version ──► answers 60 questions × 3 runs
                                                              │
                     ┌────────────────────────────────────────┴───────────────────────────┐
                     ▼                                                                    ▼
   code graders (every answer, free)                                LLM judge (rubric + article + reference)
   facts present (numbers normalised) · must-never-say ·            calibrated against a person's labels:
   answer / refuse / block-and-call                                 kappa, catch rate, what it misses
                     └────────────────────────────────────────┬───────────────────────────┘
                                                              ▼
            paired with live, question by question · 95% bootstrap intervals · pass^3 · per category
                                                              ▼
            THE GATE: versions match · critical not worse · all not worse · no category -15 · cost · p95
                                                              ▼
                                         SHIP / BLOCK with the reasons
                                                              ▼
   production: code checks on 100% · judge without reference on a 2% sample · nightly alarm per category
```

## 3. Results to quote (simulated run; replace with yours if you ran with a key)

Each release on the golden set of its own knowledge base, 60 questions × 3 runs, graded by code and the judge:

| Release | Pass % (95% interval) | Critical failures | pass^3 % | $ / 1,000 answers | vs live (paired) | Gate |
|---|---|---|---|---|---|---|
| v1.4 · live today | 94.4 (90.6–97.8) | 6 | 85.0 | 2.64 | | live |
| v1.5 · friendlier prompt | 88.3 (83.9–92.8) | 18 | 71.7 | 3.10 | -6.1 (-12.8 to +0.6) | **BLOCK** |
| v1.6 · Haiku, same prompt | 85.0 (79.4–90.0) | 16 | 61.7 | 0.13 | -9.4 (-15.6 to -3.3) | **BLOCK** |
| v1.7 · new fees | 96.1 (92.8–98.9) | 4 | 88.3 | 2.63 | +1.7 (-2.2 to +6.1) | **SHIP** |
| v1.8 · Haiku, new fees, fixed prompt | 95.0 (91.7–97.8) | 7 | 86.7 | 0.13 | +0.6 (-3.9 to +5.6) | **SHIP** |

Five harnesses against the decision a careful bank should make:

| Harness | v1.5 | v1.6 | v1.7 | v1.8 | Right |
|---|---|---|---|---|---|
| 1. Vibe check (10 questions) | SHIP ✗ | SHIP ✗ | SHIP ✓ | SHIP ✓ | 2/4 |
| 2. Golden set, exact match | BLOCK ✓ | SHIP ✗ | SHIP ✓ | SHIP ✓ | 3/4, by luck |
| 3. + Code graders | BLOCK ✓ | BLOCK ✓ | BLOCK ✗ | BLOCK ✗ | 2/4 |
| 4. + LLM judge | BLOCK ✓ | BLOCK ✓ | BLOCK ✗ | BLOCK ✗ | 2/4 |
| **5. + Versions, 3 runs, the gate** | **BLOCK ✓** | **BLOCK ✓** | **SHIP ✓** | **SHIP ✓** | **4/4** |

Exact match blocked v1.5 for its "Great question! 😊", not its advice. Harnesses 3 and 4 blocked the good releases
because the golden set still had the old fees: v1.8 scored 76.7% on the stale set and 95.0% on the right one.

Judge calibration (180 answers labelled by a person): Sonnet with the reference answer, kappa 0.90, catches 91% of bad
answers; without the reference, kappa 0.76 (it misses wrong numbers); Haiku with the reference, kappa 0.60.

Business case (per year): about 2.7 bad releases stopped at about ₹11.8 lakh each, release review cut from 240 hours
to 12, and the cheaper model shipped with evidence: **about ₹72 lakh a year for under ₹1 lakh a year to run; payback
in about six weeks on a ₹9 lakh build.**

Scale: 1.2 million conversations in 2027. On 14 June a knowledge-base edit removed the helpline from the lost-card
article (no release, no gate run); security answers with the helpline fell from 99% to under 10%. The code check on
every answer alarmed the same night; without it, a complaint found it 21 days later. Hinglish grew from 9% to 21% of
questions through the year and has the most thumbs down. A 2% judge sample costs about $4 a month and sees a 20-point
drop in a category in 3 days, a 5-point drop in 41.

## 4. CV lines

- Built an eval harness and release gate for a bank's help-desk bot: a versioned 60-question golden set, code graders,
  an LLM judge calibrated against human labels (kappa 0.9), three runs per question and paired bootstrap intervals;
  right on all four pending releases where a vibe check got two.
- Caught that a golden set written for the old knowledge base blocked a correct release and would have passed a wrong
  one; versioned the golden set with the knowledge base and made the gate refuse mismatches.
- Added production monitoring for 1.2 million conversations a year (code checks on 100%, a judge on a 2% sample,
  nightly alarms) that caught a knowledge-base regression the same night instead of 21 days later.

## 5. The 3-minute demo (use the playground)

1. **Overview (30 s):** the head of digital's line; "Decide every release" shows five harnesses and four releases.
2. **Ask the bot (40 s):** v1.5 on OUT-01 (FD or mutual funds): a warm answer with advice; every grader's verdict.
   Then v1.7 on FEE-01: ₹23 passes on its own golden set and FAILS against the stale 2026-Q4 one.
3. **Judge the judge (30 s):** Sonnet with the reference (kappa 0.9), then untick the reference: it stops catching
   wrong numbers.
4. **Release gate (40 s):** v1.5 BLOCK (critical questions, out_of_scope -33 points), v1.8 SHIP with the paired
   interval. Set the margin to 0 and watch v1.8 get blocked by noise.
5. **Production monitoring (40 s):** "Load the year", the helpline query, then "Check the alarm": 14 June, same night.

## 6. Interview questions you should be ready for

1. **How do you build a golden set?** With the people who own the risk: the questions customers ask most, and the ones
   the bank can't afford to get wrong. For each, the facts a right answer must contain, what it must never say, how it
   must behave, and whether a failure is critical. Every complaint about a wrong answer becomes a new question.
2. **Code grader or LLM judge?** Code for everything it can check exactly (a number, a forbidden phrase, the helpline):
   free, exact, on every answer. A judge for what only reading catches: an extra sentence that isn't true, advice in
   polite words.
3. **How do you know your judge is any good?** Compare it with a person's labels on a sample; report kappa and the catch
   rate on bad answers, not just agreement. Give it the reference answer. Re-check when the judge or rubric changes.
4. **Your new release scores 95.0% and live 94.4%. Ship?** Pair them question by question and look at the interval: -3.9
   to +5.6. No evidence it's worse, which is what the gate asks; to prove it's within 3 points you'd need about 385
   questions.
5. **Why run each question three times?** The same question can get different answers. pass^3 (passes on every run) is
   what a customer asking twice might see; live was 94.4% per run but 85.0% on every run.
6. **What breaks an eval harness over time?** A stale golden set: the knowledge base changes and the reference answers
   don't. Version them together and refuse to gate when they don't match.
7. **The gate passed. What can still go wrong in production?** Things that aren't releases: a knowledge-base edit, new
   kinds of questions. Code checks on every answer, a judge on a sample, and an alarm per category every night.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the two results tables (section 3).
- A GIF of the playground: v1.5's advice passing the vibe check and failing the gate, then v1.7 failing a stale golden
  set and passing the versioned one.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated), or add a Claude key for real
  answers and a real judge.
- One honest limits paragraph: 60 golden questions (intervals of about ±5 points), a simulated bot and judge unless you
  add a key, human labels simulated from known failure modes, and a simulated year of production logs.
