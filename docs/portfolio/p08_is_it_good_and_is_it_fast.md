# Portfolio kit · Project 8 · Is It Good, and Is It Fast? (Thaali Express)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
Thaali Express, Tiffin, its customers, restaurants, orders and every log row are invented for teaching. Say so in
your README.

## 1. The one-paragraph story

Thaali Express's support assistant, Tiffin, answers 3 million chats a month: where is my order, when is my refund,
wrong item, and allergen questions. Customers called it slow (the whole reply took 6.8 s or more for 1 chat in 20,
and nothing showed until a safety check had read all of it), gave up, and asked for a person at ₹42 a chat. The CTO
wanted the small model everywhere; the head of food safety wanted no allergen mistakes. Before changing anything I
built one scorecard: a quality metric that agrees with people (every required fact, no wrong number, never unsafe;
word overlap was tried first and disagreed on 108 of 720 replies), p95 for the first words and the whole reply from
a latency waterfall, and cost at Thaali's volume, with limits signed by all three. Then five designs, one lever at
a time: parallel lookups with only the data each question needs and a streamed safety check, short replies that must
carry the facts, routing by intent (the small model for "where" and "wrong item"), and a cached prompt with a trimmed
history. The final design shows the first words in 1.8 s and the whole reply in 2.3 s at p95 (from 6.8 s), costs 12%
of today, and holds quality (96.5% vs 97.2% right, inside the signed limit, zero unsafe replies). In production,
hourly per-step latency alarms and a daily reply-length alarm caught a slow maps provider and a "be warm and
friendly" prompt edit the same hour and the same day; the quality sample saw neither.

## 2. Architecture

```
  customer chat ─► gateway ─┬─► intent (small model) ─┬─► policy search ─────────────┐
                            ├─► order lookup ─────────┴─► rider location (only "where") ├─► queue ─► prefill ─► decode
                            └─► menu lookup (only "wrong item", "allergen") ───────────┘      │
                                                                                               ▼
                          safety check reads each sentence as it streams (never "safe", never a guess)
  router: small model for "where" and "wrong item" · big model for refunds and allergens
  prompt: 2,200-token instructions cached · history trimmed · short replies that MUST carry the facts
          │
          ▼
  golden set: 48 chats × 3 runs ─► THE GATE: right not worse than today (paired) · 0 unsafe ·
                                            first words p95 ≤ 2.0 s · whole reply p95 ≤ 4.5 s · cost ≤ today
          │
          ▼
  production traces: every step's seconds ─► hourly: whole p95 and the step that grew most
                                           ─► daily: median reply length · 2% quality sample
```

## 3. Results to quote (simulated run; replace with yours if you ran with a key)

| Design | Right % | Unsafe | First words p95 | Whole reply p95 | USD a month | Gate |
|---|---|---|---|---|---|---|
| 1. Today | 97.2 | 0 | 6.83 s | 6.83 s | 30,195 | BLOCK |
| 2. Parallel lookups | 97.2 | 0 | 2.12 s | 5.48 s | 30,195 | BLOCK |
| 3. Short replies with the fields | 97.2 | 0 | 2.12 s | 2.79 s | 25,395 | BLOCK (first words) |
| 4. Route by intent | 96.5 | 0 | 1.88 s | 2.44 s | 9,794 | **SHIP** |
| **5. Cache and trim** | **96.5** | **0** | **1.80 s** | **2.29 s** | **3,527** | **SHIP** |

Five shortcuts, each against the gate:

| Shortcut | What happened | Gate |
|---|---|---|
| The small model for everything | 87.5% right, 7 unsafe allergen replies ("no cashew" in malai kofta) | BLOCK |
| "Under 40 words" with no required facts | 59% right: timelines, ETAs and photo requests dropped | BLOCK |
| Drop the safety check | 2 unsafe replies, 0.05 s saved | BLOCK |
| Read the average, not p95 | design 2's average is 4.2 s; 1 chat in 20 takes 5.5 s | SHIP (wrongly) |
| Score quality with word overlap | says the small model is 31 points *better*; it is 10 points worse | only the safety rule stops it |

Business case: chats that need a person fall from about 262,000 to 120,000 a month (₹7.1 crore a year), the AI bill
falls by ₹2.8 crore a year, the checks cost about ₹1.8 lakh a year: **net about ₹9.9 crore a year, payback in 8
days** on a ₹22 lakh build.

Scale: 120,000 chats for March and April 2027 (a 1-in-50 sample of about 6 million). On 12 March from 18:00 the maps
provider slowed by about 2 s: the hourly alarm fired at 18:00 and named the rider-location step; only "where is my
order?" was slow because the other questions don't call it. On 20 April a prompt edit tripled the reply length
(69 → 196 tokens): the daily length alarm fired the same day; without it the team heard from customers three days
later. No false alarms in two months; the 2% quality sample stayed at about 95% right throughout.

## 4. CV lines

- Made an AI support assistant 3× faster (p95 6.8 s → 2.3 s, first words 6.8 s → 1.8 s) and 88% cheaper at 3 million
  chats a month with no loss of quality, shipping each lever only through a gate on quality, safety, p95 and cost.
- Replaced a word-overlap metric that disagreed with people on 15% of replies with fact, number and safety checks;
  showed overlap would have rated a model that gave unsafe allergen answers as 31 points better.
- Added hourly per-step latency alarms from traces that caught a slow third-party API within the hour and named it.

## 5. The 3-minute demo (use the playground)

1. **Overview (30 s):** the three people's lines and the signed targets; "Compare every design": five rows, three blocked.
2. **Pick the metric (30 s):** overlap passes wrong replies and fails right ones; the fact checks agree with people.
3. **Where the time goes (40 s):** design 1, "Where is my order?": everything in a row, then design 2: lookups overlap,
   the menu lookup disappears, the critical path changes.
4. **Break it (40 s):** "The small model for everything": "no cashew" in malai kofta. "Read the average": SHIP.
5. **Two months of chats (40 s):** "Check the alarms": 12 March, 18:00, the maps step; 20 April, decode; zero false alarms.

## 6. Interview questions you should be ready for

1. **"Tiffin is slow, switch to the small model." What do you say?** Not yet: write down what good and fast mean
   (right, safe, p95 targets, cost), measure today, then find where the time goes. The small model alone was unsafe.
2. **Why not BLEU or ROUGE?** They measure resemblance to a reference. A reply with the wrong refund timeline shares
   almost every word with the right one; a friendly, right reply uses different words. Check the facts that matter.
3. **What's a critical path?** The chain of steps that sets the total. Speeding up a step that isn't on it changes
   nothing; running independent steps at the same time takes them off it.
4. **Why p95 and not the average?** Promises are about the customers who wait longest; they are the ones who ask for a
   person. The average passed a design where 1 chat in 20 took 5.5 s.
5. **What made the biggest difference?** Fewer output tokens: the model writes one token at a time. Short replies with
   required facts halved the whole reply without changing a single right answer.
6. **How do you know the small model is good enough where you use it?** Route by intent, then prove it per intent on
   the golden set, paired with today, with a zero limit on unsafe replies.
7. **What keeps it fast after you leave?** Traces with every step's time, an hourly p95 alarm that names the step that
   grew, a daily reply-length alarm, and a daily quality sample: speed and quality each need their own check.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the two results tables (section 3).
- A GIF of the playground: the waterfall before and after, and the small model's unsafe reply blocked by the gate.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated), or add a Claude key for real
  replies (Thaali's lookups stay simulated).
- One honest limits paragraph: 48 golden chats (intervals of a few points), a simulated assistant unless you add a
  key, simulated step timings and traffic, and people's verdicts that follow the same rules as the metric in the
  simulation (hand-label real replies before trusting any metric).
