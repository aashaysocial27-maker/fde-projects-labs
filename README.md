# FDE Projects

Client-grade AI projects for aspiring **Forward Deployed Engineers**. Each project starts from a client's business
problem (the companies are invented, the problems are real) and ends with a measured, handed-over system:

| # | Project | Client | Status |
|---|---|---|---|
| 1 | **The Invoice Mountain**: document extraction pipeline | Saraswati Distributors | ✅ ready |
| 2 | **Ask Anything, Leak Nothing**: permission-aware enterprise RAG | Orion Pharma | ✅ ready |
| 3 | **Talk to the 1998 Database**: text-to-SQL on a legacy schema | Bharat Freight Lines | ✅ ready |
| 4 | **Refunds Without Regret**: a customer-support agent with guardrails | Cartwheel | ✅ ready |
| 5 | **Prove It Before You Ship It**: an eval harness and release gate | ExampleBank HelpDesk | ✅ ready |
| 6 | **Halve the AI Bill**: cost and latency optimisation | Learnly | ✅ ready |
| 7 | **Nothing Leaves the Building**: on-prem AI for a regulated bank | Sahyadri Co-operative Bank | ✅ ready |
| 8 | **Is It Good, and Is It Fast?**: one scorecard for quality and speed | Thaali Express | ✅ ready |

Each project has a deck (client call → design → build → real-world mess → **scale it up** → prove it and hand over),
a Colab notebook where every code line explains *what* it does and *why*, a playground with buttons instead of code,
and a portfolio kit.

## Project 1 · The Invoice Mountain

Saraswati Distributors receives 6,000 supplier invoices a month (digital PDFs, scans, phone photos of hand-written
bills, Hindi and English). You build: ingest → Claude vision extraction into a fixed schema → GST and maths checks
→ confidence score → route (auto / confirm / review / reject) → ERP export with idempotency keys. Then you scale it to
a million invoices a year: Batch API planning, DuckDB analytics, a drift alarm and a sampled audit.

Results on the 60-document test set (simulated model; rerun with your key for real numbers):

| Setup | No person | Escaped errors | ₹ / invoice |
|---|---|---|---|
| Haiku, one reading | 60% | 2 | 0.05 |
| Haiku, cascade to Sonnet | **73%** | **0** | **0.49** |
| Sonnet | 72% | 0 | 0.93 |

```bash
pip install -r requirements.txt
jupyter notebook notebooks/01_invoice_mountain.ipynb
```

```bash
python -c "from fdelab.playground import launch; launch()"
```

No Claude key? Everything runs: a simulated model makes each real model's typical mistakes, and every result is
labelled *simulated*. Add `CLAUDE_API_KEY` (Colab Secrets or environment) to read the invoices for real; spending stops
at $2 a session unless you raise it.

**Portfolio kit:** [docs/portfolio/p01_invoice_mountain.md](docs/portfolio/p01_invoice_mountain.md): the story, the
architecture, results to quote, CV lines, a 3-minute demo script and the interview questions to prepare.

## Layout

- `fdelab/p1/`: the pipeline (ingest, schema, extract, checks, pipeline, measure, roi, erp, scale)
- `fdelab/p1/data/invoices/`: the 60 test documents, `truth.jsonl` (answer key), `meta.jsonl`
- `tools/gen_invoices.py`: regenerates the documents (seeded)
- `tools/nblabs/project01.py`: the notebook source; `tools/build_notebooks.py` builds learner and solution notebooks
- `deck/`: the deck source; `docs/`: quizzes and the portfolio kit

## Develop

```bash
pip install -r requirements-dev.txt
python tools/build_notebooks.py && python tools/check_comments.py project01 && pytest -q
LLMLAB_OFFLINE=1 LLMLAB_NO_LAUNCH=1 python tools/run_notebooks.py
```
