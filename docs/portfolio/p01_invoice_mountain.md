# Portfolio kit · Project 1 · The Invoice Mountain (Saraswati Distributors)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
Saraswati Distributors, its suppliers and every invoice are invented for teaching. Say so in your README.

## 1. The one-paragraph story

Saraswati Distributors, an FMCG distributor in Pune, types 6,000 supplier invoices a month into its ERP by hand:
about 400 staff hours and 2.1% typing mistakes. The last vendor tried regex templates, which read only 13 of 29
digital PDFs and nothing from scans or photos. I built a pipeline that reads every invoice with Claude vision and
structured outputs, runs 11 deterministic checks (GSTIN checksum, line maths, tax, totals, duplicates, vendor
master), scores confidence and routes each invoice: auto-approve, confirm or review. A Haiku-first cascade
escalates only the doubtful ones to Sonnet. On the 60-document test set it meets all three of the client's targets.
Then I planned the million-invoice backlog and built the production monitoring around it.

## 2. Architecture

```
 email / scanner / phone
          │
          ▼
  ┌──────────────┐   page images (PDF text layer ignored: scans have none)
  │   Ingest     │──────────────────────────────────────────────┐
  └──────────────┘                                              ▼
                                                      ┌──────────────────┐
                                                      │ Extract (Claude  │  Haiku first; Sonnet only
                                                      │ vision + schema) │  if the cascade escalates
                                                      └────────┬─────────┘
                                                               ▼
  ┌──────────────┐  11 checks: GSTIN checksum, billed to us, vendor master, date, qty × rate,
  │   Checks     │  lines = sub-total, tax = Σ line × rate, sub-total + tax = total, duplicates …
  └──────┬───────┘
         ▼
  ┌──────────────┐  ≥ 0.90 auto · ≥ 0.60 confirm · else review · reject (duplicates, not invoices)
  │ Score/route  │
  └──┬────────┬──┘
     ▼        ▼
  ERP CSV   review queue (worst first, with the reason) ──► person approves ──► ERP CSV
  (idempotency key: a rerun never imports a row twice)
```

## 3. Results to quote (simulated run; replace with yours if you ran with a key)

| Setup | No person | Escaped errors | Cost / invoice |
|---|---|---|---|
| Haiku, one reading | 60.0% | 2 | ₹0.05 |
| **Haiku cascade (chosen)** | **73.3%** | **0** | **₹0.49** |
| Sonnet | 71.7% | 0 | ₹0.93 |
| Opus | 71.7% | 0 | ₹1.86 |

Business case at 6,000 invoices a month: **₹1,12,913 saved a month, 346 hours freed, payback in 5.3 months.**

Scale: 1M-invoice backlog on the Batch API for $2,800 (vs $5,600 live). A year of logs (1M rows) in 38 MB, queried
with DuckDB. A drift alarm caught supplier V-1006 falling from 73.7% to 14.7% auto in month 9. A 0.5% monthly audit
found 1 error in 3,582: between 0.05 and 1.58 escaped per 1,000 (95% range).

## 4. CV lines

- Built an invoice-extraction pipeline (Claude vision + structured outputs) with GST validation, confidence routing
  and a model cascade: 73% straight-through, 0 escaped errors on a 60-document test set, ₹0.49 an invoice.
- Wrote the client business case: ₹13.5 lakh a year saved, 5.3-month payback, from the client's own numbers.
- Planned 1M-invoice batch processing (half the cost of live calls) and built DuckDB analytics, a per-supplier
  drift alarm and a sampled audit with confidence intervals.

## 5. The 3-minute demo (use the playground)

1. **Overview (30 s):** the client, the three targets, Compare setups. "The cascade is the only setup that meets all three."
2. **Inbox (20 s):** 25 scans and 6 phone photos. "This is why regex died."
3. **Extract & check (40 s):** INV-045. "The model copied the supplier's wrong total exactly. My checks caught it. Copy, never compute."
4. **Route & threshold (40 s):** Haiku alone lets 2 errors through at score 1.0; the slider can't fix it; the cascade does.
5. **Review queue (20 s):** worst first, with reasons; export with idempotency keys.
6. **Scale to 1M (30 s):** the drift alarm on V-1006, and the audit number you would show their auditor.

## 6. Interview questions you should be ready for

1. **Why not just use the biggest model?** Opus automates less than the cascade here and costs 4× more. The errors
   that matter (a misread invoice number) pass every check at any model size; disagreement between two readings
   catches them.
2. **Why does the model never fix totals?** If it did, you could no longer see the supplier's mistake. The model
   copies; code does the arithmetic.
3. **How did you pick 0.90?** From the threshold sweep on a labelled test set: the highest automation with zero
   escaped errors, then checked against the client's targets.
4. **What happens if the job runs twice?** Each ERP row has an idempotency key (a hash of the supplier GSTIN and
   invoice number), so the ERP skips rows it already has.
5. **How do you know it still works in month 9?** Per-supplier drift alarms on the auto rate, and a monthly random
   audit of auto-approved invoices with a confidence interval.
6. **What about data privacy?** Invoices are business documents with GSTINs and bank details: no training on the
   data, keys in a secret store, logs without document images, and a retention policy agreed with the client.
7. **What would you do next?** Supplier-specific hints for the worst layouts, a feedback loop from the review
   queue into the test set, and line-item matching against purchase orders.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the results table (section 3).
- A GIF of the playground: Extract & check on INV-045, then Route & threshold with the cascade.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated), or add a Claude key.
- One honest limits paragraph: synthetic data, 60-document test set, and what you would measure with real invoices.
