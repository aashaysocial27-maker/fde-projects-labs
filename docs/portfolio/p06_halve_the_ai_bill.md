# Portfolio kit · Project 6 · Halve the AI Bill (Learnly)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
Learnly, its students, its traffic and every log row are invented for teaching (the golden questions are real school
work). Say so in your README.

## 1. The one-paragraph story

Learnly's AI tutor answers 4 million requests a month for 400,000 students (doubts, "explain it more simply", homework
feedback, practice quizzes), and its Claude bill of about $88,000 a month had become the company's second-biggest cost.
The CFO wanted it halved; the head of academics wanted no worse answers; the CTO wanted the first word on screen
sooner. I measured where the money went (a 6,000-token system prompt sent fresh with every doubt, the whole chat
history every turn, answers as long as the model liked), got the three of them to sign the targets first, then built
six designs one lever at a time: prompt caching with the stable part first, a short summary plus the last turns
instead of the whole history, concise answers with a cap per feature, routing easy and medium questions to Haiku by
topic and level (not by length), and batch plus reuse for homework and quizzes. Each design ran 56 golden questions
three times, paired with today's tutor, through a gate. The final design costs 13% of today (about $11,000 a month),
passes 97.0% vs 98.2% (inside the signed limit, hard questions and follow-ups held, nothing cut off) and shows the
first word in 0.86 s at p95 instead of 2.13 s. Then I set up nightly alarms on a year of usage logs that caught a
broken cache the same night it broke.

## 2. Architecture

```
  student request (doubt · explain · homework · quiz)
          │
          ▼
  system prompt:  [persona + syllabus: 6,000 tokens, identical]  ◄── cache_control here (read at 1/20 the price)
                  [date · student · course]                       ◄── changes every time: AFTER the cache point
  history:        [Haiku summary of earlier turns] + [last 6 turns]
          │
          ▼
  router (topic + level + follow-up) ──► Haiku: easy and medium, no hard topic
                                     └─► Sonnet: hard, hard topics, follow-ups
          │
          ▼
  concise style · max_tokens per feature (doubt 1,200 · explain 900 · homework 900 · quiz 3,000)
          │
  homework ──► Batch API (half price, within the hour) · quizzes ──► generated once in a batch, served from the DB
          │
          ▼
  golden set: 56 questions × 3 runs, paired with today ──► THE GATE: bill ≤ 50% · all / hard / follow-ups not worse ·
                                                            nothing cut off · first word p95 ≤ 1.5 s
          │
          ▼
  production: usage logs (tokens by kind, model, stop reason) ──► nightly alarms: cache hit rate, $ per 1,000, cut-offs
```

## 3. Results to quote (simulated run; replace with yours if you ran with a key)

Six designs of the same tutor, each on top of the last (bill at Learnly's traffic; quality on 56 questions × 3 runs):

| Design | USD a month | vs today | Pass % | Hard % | Follow-up % | Cut off | First word p95 | Gate |
|---|---|---|---|---|---|---|---|---|
| 1. Today | 87,726 | 100% | 98.2 | 95.8 | 100 | 0 | 2.13 s | BLOCK |
| 2. + Prompt caching | 49,652 | 57% | 98.2 | 95.8 | 100 | 0 | 1.48 s | BLOCK (bill) |
| 3. + Trim the history | 39,873 | 45% | 98.2 | 95.8 | 100 | 0 | 0.99 s | **SHIP** |
| 4. + Right-size answers | 30,173 | 34% | 98.2 | 95.8 | 100 | 0 | 0.99 s | **SHIP** |
| 5. + Route to Haiku | 17,472 | 20% | 97.0 | 95.8 | 100 | 0 | 0.86 s | **SHIP** |
| **6. + Batch and reuse** | **11,129** | **13%** | **97.0** | **95.8** | **100** | **0** | **0.86 s** | **SHIP** |

What each step takes off the bill: caching $38,074 · trimming $9,779 · right-sizing $9,700 · routing $12,701 · batch
and reuse $6,343 a month.

Four shortcuts that look like the same lever, each against the gate:

| Shortcut | USD a month | Pass % | What broke | Gate |
|---|---|---|---|---|
| Cache with the date first | 98,501 (more than no cache) | 98.2 | every request writes the cache, none reads it | BLOCK |
| Trim without a summary | 39,174 | 89.3 | follow-ups 100% → 37.5% | BLOCK |
| One max_tokens of 300 | 25,361 | 77.4 | hard 35.4%, 36 replies cut off | BLOCK |
| Route by question length | 13,616 | 92.9 | hard 85.4%: JEE questions are often short | BLOCK |

Business case (per year, 2027's traffic with exam season): the bill falls from **₹9.42 crore to ₹1.19 crore**; the
checks cost about ₹1.6 lakh a year to run; **net ₹8.2 crore a year, payback in 8 days** on a ₹18 lakh build. AI cost
per student a month: ₹19.3 → ₹2.45.

Scale: 1.2 million usage rows for 2027 (a 1-in-40 sample of about 49 million requests). February is 1.6 × an
ordinary month. With a 5-minute cache 98.7% of chat requests find it warm (47% at 3 am); a 1-hour cache reaches 100%
and costs $62 a day instead of $81 for the stable prompt. On 3 September the date went back to the top of the system
prompt: chat cost per 1,000 requests went from $2.94 to $8.71. The nightly alarm on the cache hit rate fired the same
night with no false alarms all year (without a 5-point minimum drop, the same test raised 10); the invoice would have
shown it 26 days later, about $15,500 later.

## 4. CV lines

- Cut an AI tutor's Claude bill by 87% ($88k → $11k a month at 4 million requests) with prompt caching, history
  summaries, right-sized answers, topic-based routing to a smaller model and batching; proven on a 56-question golden
  set with paired intervals against the old design, with the first word on screen sooner (p95 2.1 s → 0.9 s).
- Found that the first caching attempt made the bill 12% higher (a timestamp above the cache point meant every request
  wrote the cache and none read it); fixed the prompt layout and added a nightly cache-hit alarm.
- Built nightly cost alarms on 49 million requests a year of usage logs that caught a broken cache the same night
  instead of on the invoice 26 days later.

## 5. The 3-minute demo (use the playground)

1. **Overview (30 s):** the CFO's and the head of academics' lines; "Compare every design": six rows, two blocked.
2. **Ask the tutor (50 s):** MAT-M1 on design 1, then design 6: tokens cached, cost a fraction, first word sooner.
   Then design 2 with "Cache with the date first": every token written to the cache, none read.
3. **Break it (40 s):** "One max_tokens of 300": a JEE derivation cut off before the Answer line, 36 replies cut off.
   "Route by question length": cheaper, hard questions at 85%.
4. **Quality gate (30 s):** design 6 SHIP with every rule; set the all-questions limit to 0 and a 1.2-point wobble blocks it.
5. **A year of usage (30 s):** "Load the year", then "Check the alarm": broken 3 September, caught the same night.

## 6. Interview questions you should be ready for

1. **"Halve the AI bill." Where do you start?** Measure where the money goes: tokens by feature, by kind (fresh input,
   cached, written, output) and by model. Then sign the targets for quality and waiting time before changing anything.
2. **How does prompt caching work, and how does it fail?** The API caches the prompt up to a `cache_control` point for 5
   minutes (or an hour) after its last use; a later request that starts with exactly the same text reads it for a
   fraction of the price (a twentieth on Sonnet), and faster. It fails silently when anything that changes (a date, a name) sits before
   the cache point: every request then pays 1.25× to write and nothing is read.
3. **Isn't the smaller model worse?** On some questions. Route by what the question needs, not by something easy to
   measure like length, and prove it on the hard questions and follow-ups separately, paired with the old design.
4. **How do you pick max_tokens?** Per feature, from the longest good answer it needs, with a concise instruction.
   Track `stop_reason == "max_tokens"`: a cut-off answer is a wrong answer.
5. **The new design passes 97.0% vs 98.2%. Is that worse?** Pair them question by question; the drop is within the
   2-point limit everyone signed and the interval does not show it clearly worse; hard questions and follow-ups held.
6. **What keeps the bill down after you leave?** Usage logs and nightly alarms: cache hit rate, cost per 1,000 requests
   by feature, the router's mix, cut-off replies. A prompt edit can triple the bill without one wrong answer.
7. **5-minute or 1-hour cache?** Depends on traffic per prompt variant. When the gap between uses is often longer than
   5 minutes (night, many variants), the 1-hour cache's higher write price pays for itself.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the two results tables (section 3).
- A GIF of the playground: the cache with the date first costing more than no cache, then the fix; the JEE answer cut
  off at 300 tokens.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated), or add a Claude key for real
  answers and real token counts.
- One honest limits paragraph: 56 golden questions (intervals of a few points), a simulated tutor unless you add a
  key, a traffic model built from assumptions (shown in the business case), and a simulated year of usage logs.
