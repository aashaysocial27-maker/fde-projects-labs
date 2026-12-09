# Portfolio kit · Project 7 · Nothing Leaves the Building (Sahyadri Co-operative Bank)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
Sahyadri Co-operative Bank, its staff, customers, circulars, loan files and every log row are invented for teaching.
The GPU numbers are rounded whiteboard numbers for a generic 80 GB card. Say so in your README.

## 1. The one-paragraph story

Sahyadri Co-operative Bank's 1,400 branch staff answer about 90,000 questions a month from 18 head-office circulars,
in English and Marathi, mostly by phoning the regional office. A pilot with a hosted AI model was excellent, and it
sent every question, loan files with PAN and phone numbers included, to servers outside the bank, which the board's
own rule (C18) forbids. I treated that rule as fixed, not as a trade-off, and moved the assistant onto an
open-weights 70B model on the bank's own GPUs. Without the circulars the open model passed 12% of policy questions;
with retrieval over the circulars (an on-prem index, because questions carry customer data too) it passed 98%. Then
the hardware: one request at a time, the month-end peak would have needed 72 GPUs; int8 weights, continuous batching
and prefix caching brought first-token p95 to 0.8 s on the single 4-GPU server per site the bank had budgeted. Every
design went through a gate signed by the board, the CISO and the COO: zero connections out, zero customer data in
logs, within 3 points of the pilot on 60 golden questions (8 on Marathi), p95 under 3 s at the peak, 4 GPUs. Design 6
shipped. Then I built the alarms a hosted provider would have run for us, and a year of logs showed them catching a
telemetry setting switched back on by an upgrade, debug logging left on, and a GPU failure.

## 2. Architecture

```
  branch staff (English · Marathi)               ── everything below is inside the bank's data centre ──
          │
          ▼
  on-prem gateway (SSO, rate limits, request id)
          │
          ▼
  retrieval: on-prem index over the 18 circulars (staff terms + Marathi terms) ──► top 3 circulars
          │
          ▼
  prompt: [persona + rules + instructions: same every time]  ◄── prefix cache keeps its KV
          [3 circulars] [question or loan file]
          │
          ▼
  serving: open 70B, int8 weights, 4 × 80 GB GPUs, continuous batching (≈127 questions in flight), prefix caching
          │
          ▼
  answer with the circular named (C08) ──► staff
          │
  logs: request id, kind, circulars used, timings only ── nightly scan for PAN / account / phone
  firewall: default-deny outbound; vendor telemetry off; any blocked attempt pages the CISO
  DR site: the same server, the same build
          │
          ▼
  golden set: 60 questions × 3 runs, paired with the hosted pilot ──► THE GATE: 0 connections out · 0 customer data
              in logs · all ≥ −3 points · Marathi ≥ −8 · first token p95 at the peak ≤ 3 s · ≤ 4 GPUs a site
```

## 3. Results to quote (simulated run; GPU maths on rounded numbers)

Six designs, each on top of the last (quality on 60 questions × 3 runs; latency at the month-end peak, one question a
second):

| Design | Leaves the bank | Pass % | Policy | Marathi | Loans | First token p95 | GPUs needed | Gate |
|---|---|---|---|---|---|---|---|---|
| 1. Hosted API pilot | 180 requests | 97.8 | 98.9 | 97.8 | 95.6 | 1.4 s | (theirs) | BLOCK (egress) |
| 2. Open 70B on our GPUs | 0 | 31.7 | 12.2 | 8.9 | 93.3 | never | > 160 | BLOCK |
| 3. + Read the circulars | 0 | 96.1 | 97.8 | 93.3 | 95.6 | never | > 160 | BLOCK (speed) |
| 4. + int8 weights | 0 | 96.1 | 97.8 | 93.3 | 95.6 | never | 72 | BLOCK (speed) |
| 5. + Continuous batching | 0 | 96.1 | 97.8 | 93.3 | 95.6 | 5.5 s | 8 | BLOCK (speed) |
| **6. + Prefix caching** | **0** | **96.1** | **97.8** | **93.3** | **95.6** | **0.8 s** | **4** | **SHIP** |

Design 6 against the pilot, paired: −1.7 points on all questions (limit 3), −4.4 on Marathi (limit 8).

Four shortcuts on top of design 6:

| Shortcut | What happened | Gate |
|---|---|---|
| Leave the vendor's telemetry on | 82 connections out to the vendor | BLOCK |
| Log full prompts for debugging | 45 log lines with PAN, account and phone | BLOCK |
| int4 weights | English unchanged, Marathi −11 points vs the pilot | BLOCK |
| A small 8B model | 81.7% overall, Marathi 62% | BLOCK |

The hardware maths: 70B at 16-bit is 140 GB of weights; the KV cache is 327,680 bytes a token, 1.6 GB for a
5,000-token question. On 2 GPUs the model fits with room for 2 questions; int8 on 4 GPUs holds about 127.

Business case (per year): staff time saved **₹4.06 crore** (1.35 million questions × 4 minutes × ₹450 an hour); two
servers (data centre and DR) depreciated **₹90 lakh**; power, cooling and operations **₹54 lakh**; net **₹2.62 crore
a year**, **₹4.05 crore up front**, **payback 13.8 months**. Honest comparison: the hosted API would have cost about
₹15 lakh a year, so on-prem is **9.5×** dearer; it is the only option the rule allows. Buying for design 5 (8 GPUs a
site) would have pushed payback to 26 months.

Scale: a year of on-prem logs (2027, one row per branch hour): 1.35 million questions, growth 3% a month, peaks at
month-ends, quarter-ends and the 31 March close. Egress alarm: the serving software's telemetry, back on after an
upgrade on 12 June, caught within the hour. Log scan: full prompt logging left on 19 August, caught the next morning.
GPU failure 28 September: the latency alarm fired 26 hours later at the quarter-end peak; the hardware alarm fired at
once. Forecast: the busiest hour (1.21 questions a second in December) fills one server (2.22) after about 20 months
of growth: order the second by April 2029.

## 4. CV lines

- Moved a bank's AI assistant for 1,400 branch staff from a hosted API to an open-weights 70B model on the bank's own
  GPUs with zero customer data leaving the data centre, within 2 points of the hosted pilot on a 60-question golden
  set in English and Marathi, using retrieval over the bank's circulars.
- Met a 3-second first-token p95 at month-end peak on one 4-GPU server with int8 weights, continuous batching and
  prefix caching (one request at a time would have needed 72 GPUs; batching alone, 8), keeping payback at 14 months.
- Built egress, log-scan, latency and hardware alarms for the on-prem service and a capacity forecast for the next
  server.

## 5. The 3-minute demo (use the playground)

1. **Overview (30 s):** the CISO's line; "Compare every design": six rows, five blocked, each for a different reason.
2. **Ask the assistant (50 s):** LOAN-02 on design 1: the whole loan file sent to the hosted API. Design 2 on POL-03:
   a polite guess. Design 6: right, circular named, nothing left, a clean log line.
3. **Hardware & serving (40 s):** 70B fp16, 2 GPUs, no batching: it fits, with room for 2 questions, and the queue never
   empties. Then int8, 4 GPUs, batching, prefix caching: 0.8 s.
4. **Break it (30 s):** "Log full prompts for debugging": PAN numbers in the log, BLOCK. "int4": Marathi falls.
5. **A year on-prem (30 s):** "Run the alarms": the telemetry on 12 June, the GPU failure caught at the cause.

## 6. Interview questions you should be ready for

1. **The hosted pilot was better. Why not ask for an exception?** Because the rule is the client's, written by its
   board for its regulator, and the cost of a leak is not a quality point. Find the non-negotiables first; then
   optimise inside them.
2. **Why retrieval, not fine-tuning?** The bank's rules change by circular; retrieval reads the current one and names
   it, so staff can check. Fine-tuning would bake in last year's rates and give no citation.
3. **Walk me through the KV cache maths.** 2 (K and V) × layers × KV heads × head size × bytes, per token, held for
   every question in flight. For the 70B model: 327,680 bytes a token, 1.6 GB for a 5,000-token question.
4. **Why does batching help so much?** Decoding reads every weight once per step whoever the step is for; batching
   shares that read across all the questions in flight. Prefill is compute-bound, which is why prefix caching (skipping
   the shared part of it) was the last lever.
5. **int4 halves memory again. Why not?** The gate measured Marathi separately: −11 points against the pilot. Averages
   hide the users who lose most.
6. **What changes when you run it yourself?** You are the provider: patching, telemetry settings after each upgrade,
   log hygiene, GPU health, capacity planning with procurement lead times, and a DR site.
7. **Is on-prem cheaper?** No: about 9.5× the hosted API here. It pays because it saves staff time and is the only
   option allowed; right-sizing the hardware is what keeps the payback near a year.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the ladder and the shortcuts (section 3).
- A GIF of the playground: the loan file leaving the bank in design 1, then design 6's clean log line; the GPU
  calculator going from "never" to 0.8 s.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated). A Claude key runs the hosted
  pilot for real, on the invented data only.
- One honest limits paragraph: a simulated assistant (no open model is run in the notebook), rounded hardware numbers
  for a generic GPU and a simple queue model (measure on your own hardware before you buy), 60 golden questions
  (intervals of several points, wider on 15 Marathi questions), and a simulated year of logs.
