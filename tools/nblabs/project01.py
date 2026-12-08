"""Project 1 · The Invoice Mountain · Saraswati Distributors (notebook source)."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "01_invoice_mountain"

CELLS = [
    md(f"""
# Project 1 · The Invoice Mountain
### Client: Saraswati Distributors Pvt Ltd, Pune (a made-up company; the problem is real)

{colab_badge(NAME)}

**The call.** Saraswati distributes FMCG goods across Maharashtra. Every month **6,000 supplier invoices** arrive:
digital PDFs by email, scanned copies, phone photos of hand-written *kachha* bills, some in Hindi and English.
Four people in accounts type each one into the ERP. It takes about **4 minutes an invoice**, about **2% have a typing
mistake**, and at quarter end the backlog grows to two weeks. Suppliers chase payments. The CFO says:

> "Can AI read these for us? I need it to be right, I can't have it paying wrong amounts."

You are the Forward Deployed Engineer. In this notebook you build what you would build at the client:

| Part | What you do | What you'd show the client |
|---|---|---|
| 1 | Meet the invoices | "Here is what your inbox really looks like" |
| 2 | Try the old way (regex) | Why templates fail on scans and photos |
| 3 | Design a fixed schema | Every invoice becomes the same 15 fields |
| 4 | Extract with a vision model | Haiku vs Sonnet vs Opus, cost per invoice |
| 5 | Check the maths and the law | GST rules catch what the model can't know |
| 6 | Score confidence, route to people | Auto / confirm / review / reject |
| 7 | Measure and work out the ROI | Hours freed, errors avoided, payback |
| 8 | **Scale it up** | 1 million invoices: batch plan, DuckDB, drift, audit |
| 9 | Hand over | ERP export, playground, demo script, quiz |

**The targets the CFO signs off** (agree these *before* you build, never "99% accuracy"):
- at least **70% of invoices need no person**,
- **zero escaped errors** on the test set (an escaped error = auto-approved *and* wrong),
- model cost **at most ₹1 an invoice**.

No Claude key? Everything still runs: a **simulated** model makes the mistakes each real model typically makes,
and every result says *simulated*. Add a key (Colab: 🔑 Secrets → `CLAUDE_API_KEY`) to read the invoices for real.
"""),
    code(SETUP),

    # ------------------------------------------------------------------ Part 1
    md("""
## Part 1 · Meet the invoices

Before any AI, open the inbox and look. An FDE's first day is spent here, with the accounts team, asking
"which ones hurt?". Our test set is **60 documents** that copy Saraswati's real mix, traps included.
"""),
    code("""from fdelab.p1 import ingest   # What: Load the code that opens each document. Why: PDFs and photos need different handling.

inbox = pd.DataFrame(ingest.summary())   # What: One row per document in the inbox. Why: see the whole mix at once.
inbox.head(8)   # What: Show the first eight rows. Why: get a feel before counting."""),
    code("""inbox.groupby("format").agg(documents=("id", "count"), pages=("pages", "sum"))
# What: Count documents and pages by format. Why: the format decides how hard each document is to read."""),
    md("""
Half are clean digital PDFs. The rest are **pixels**: scans, phone photos, kachha bills. Let's look at three.
"""),
    code("""from IPython.display import display   # What: Show images in the notebook. Why: you can't fix what you haven't seen.

for doc in ["INV-001", "INV-024", "INV-039"]:   # What: A clean PDF, a scan and a phone photo. Why: the three worlds.
    m = ingest.meta()[doc]   # What: What we know about this file. Why: print its format beside the picture.
    print(doc, "·", m["format"], "·", m["note"])   # What: Label the picture. Why: so you know what you're looking at.
    page = ingest.pages(doc, width=700)[0]   # What: Its first page as an image. Why: this is what the model will see.
    display(page)   # What: Show it. Why: look at the layout, the stamps, the handwriting."""),
    code("""pd.DataFrame([ingest.meta()[d] for d in ingest.ids()])[["id", "format", "note", "expected_route"]].tail(16)
# What: The last 16 documents and what each one tests. Why: these are the traps a real inbox always holds."""),
    md("""
The traps are deliberate: wrong totals, a GSTIN typo, the wrong tax type, a hand-corrected total, a 3-page invoice,
blurred and rotated photos, a credit note, a delivery challan (not an invoice), an unknown vendor, and two
duplicates. A good pipeline doesn't have to read all of them perfectly. It has to **know which ones it can't trust**.

✅ **Self-check:** how many documents have no text layer at all? (Hint: `inbox["text layer"].value_counts()`)
"""),
    code("""inbox["text layer"].value_counts()   # What: Count documents with and without text. Why: that's the regex's whole world."""),

    # ------------------------------------------------------------------ Part 2
    md("""
## Part 2 · Try the old way first (regex templates)

Clients have often tried templates before. Always measure the old way first: it is your **baseline**, and it tells
the CFO what the AI must beat. Our regex reads four fields (GSTIN, invoice number, date, total) from the text layer.
"""),
    code("""from fdelab.p1 import baseline   # What: The regex template. Why: the best "no AI" option, to compare against.

base = pd.DataFrame(baseline.score_all())   # What: Run it on all 60 and count fields it got right. Why: a fair baseline.
base.groupby("format").agg(documents=("id", "count"), usable=("usable", "sum"))
# What: How many documents had all 4 fields right, by format. Why: a reading is only useful if it's complete."""),
    code("""baseline.read("INV-001"), baseline.read("INV-011")   # What: Regex on two digital PDFs. Why: see one work and one fail."""),
    md("""
**What you'd say to the client:** "Templates read 13 of your 29 digital PDFs, because every supplier's layout is
different, and **none** of the 31 scans and photos, because a scan has no text to match. Every new supplier means a
new template. We need something that *reads* the page like a person does."

That something is a **vision model**. But a model that reads freely gives free text. The ERP needs fixed fields.
"""),

    # ------------------------------------------------------------------ Part 3
    md("""
## Part 3 · Design the schema: every invoice becomes the same fields

The schema is the **contract** between the model, the checks and the ERP. Three rules from real projects:
1. **Every field is required**, but may be `null`. Then the model must say "I couldn't read it" instead of guessing.
2. **No extra fields** (`additionalProperties: false`). Nothing surprising reaches the ERP.
3. **Two honesty fields**: `unreadable` (fields the model couldn't read) and `handwritten` (fields written by hand).
   These cost nothing and become strong signals in Part 6.
"""),
    code("""from fdelab.p1 import schema   # What: The invoice schema, written with Pydantic. Why: one definition, used everywhere.

js = schema.json_schema()   # What: The JSON Schema we send to Claude. Why: the API forces the answer to match it.
pd.DataFrame([{"field": k, "type": str(v.get("type", v.get("anyOf", "")))[:60]} for k, v in js["properties"].items()])
# What: List each field and its type. Why: this table is what you'd review with the client's accountant."""),
    code("""sample = ingest.truth()["INV-001"]   # What: The correct answer for INV-001. Why: see a filled schema.
inv, err = schema.parse(sample)   # What: Validate it against the schema. Why: the same check every model answer gets.
print("valid" if inv else err)   # What: Say whether it passed. Why: a broken answer must never reach the checks.
{k: sample[k] for k in schema.HEADER_FIELDS}   # What: Show the header fields. Why: the ones the ERP needs."""),
    md("""
### The GSTIN: India's free check digit

Every supplier's GSTIN has 15 characters: state code (2), PAN (10), entity number (1), `Z`, and a **check digit**.
The check digit is computed from the first 14, so a single misread character almost always breaks it. That gives us
a free, exact test of whether the model read the GSTIN right, without any answer key.

**The algorithm:** map each character to a number (`0-9` → 0-9, `A-Z` → 10-35). Multiply characters at odd
positions (counting from 0) by 2, even positions by 1. For each product add `product // 36 + product % 36`. The
check digit is the character for `(36 - total % 36) % 36`.

✏️ **Your turn:** write `gstin_checksum(first14)`.
"""),
    code('''ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"   # What: The 36 characters a GSTIN uses. Why: position = value.

# What: The 15th character of a GSTIN, from the first 14. Why: lets us test any GSTIN with no lookup.
def gstin_checksum(first14: str) -> str:
    total = 0   # What: Start the running sum. Why: we add one term per character.
    for i, ch in enumerate(first14):   # What: Walk the 14 characters with their positions. Why: the weight depends on it.
        product = ALNUM.index(ch) * (2 if i % 2 else 1)   # What: Value times weight. Why: odd positions weigh 2.
        total += product // 36 + product % 36   # What: Add both "digits" in base 36. Why: that's the GSTN rule.
    return ALNUM[(36 - total % 36) % 36]   # What: The character that makes it add up. Why: that's the check digit.

from fdelab.p1 import exercises   # What: The marker for the exercises. Why: it tests your function on real GSTINs.
exercises.check_gstin_checksum(gstin_checksum)   # What: Test it. Why: on all 10 suppliers and Saraswati's own GSTIN.''',
         '''ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"   # What: The 36 characters a GSTIN uses. Why: position = value.

# What: The 15th character of a GSTIN, from the first 14. Why: lets us test any GSTIN with no lookup.
def gstin_checksum(first14: str) -> str:
    # ✏️ TODO: follow the algorithm above. Start with total = 0, loop with enumerate(first14), and return a character.
    raise NotImplementedError

from fdelab.p1 import exercises   # What: The marker for the exercises. Why: it tests your function on real GSTINs.
exercises.check_gstin_checksum(gstin_checksum)   # What: Test it. Why: on all 10 suppliers and Saraswati's own GSTIN.'''),
    code("""from fdelab.p1 import domain   # What: Suppliers, GSTINs and the vendor master. Why: the client's own reference data.

typo = ingest.truth()["INV-047"]["supplier_gstin"]   # What: The GSTIN printed on INV-047. Why: it has a typo.
print(typo, "valid?", domain.gstin_valid(typo))   # What: Test it. Why: the check digit catches the typo with no lookup."""),

    # ------------------------------------------------------------------ Part 4
    md("""
## Part 4 · Extract: let a vision model fill the schema

Each page goes to Claude as an image, with a short system prompt and the schema. **Structured outputs** make the API
return JSON that matches the schema, so we never parse free text. Read the prompt: each rule is there because of a
real failure (rule 1, *copy, never compute*, is the most important one in this project).
"""),
    code("""from fdelab.p1 import extract as X   # What: The extraction step. Why: it sends pages to Claude, or simulates it.

print(X.SYSTEM)   # What: Show the system prompt. Why: every rule here prevents a specific mistake.
X.prompt_preview()["output_config"]   # What: Show the request settings. Why: the schema is enforced by the API itself."""),
    code("""x = X.extract("INV-001", "haiku")   # What: Read one clean invoice with Haiku. Why: start small and inspect.
print(x.mode, "·", x.input_tokens, "tokens in ·", x.output_tokens, "out ·", f"${x.cost_usd:.5f}", "·", x.notes)
# What: How it was read and what it cost. Why: you'll quote the cost per invoice to the client.
{k: x.data[k] for k in ["supplier_name", "supplier_gstin", "invoice_number", "invoice_date", "total", "unreadable"]}
# What: The main fields it read. Why: compare them with the picture above."""),
    code("""from fdelab.p1 import measure   # What: Compare readings with the answer key. Why: to count mistakes field by field.

for doc in ["INV-001", "INV-039", "INV-049"]:   # What: Clean, phone photo, hand-corrected total. Why: easy to hard.
    for model in X.MODELS:   # What: Read each one with all three models. Why: see where the cheap model slips.
        r = X.extract(doc, model)   # What: One reading. Why: we compare it with the truth below.
        wrong = measure.wrong_fields(r.data, ingest.truth()[doc])   # What: Fields it got wrong. Why: the real measure.
        print(f"{doc} {model:6} wrong: {', '.join(wrong) or '-':40} ${r.cost_usd:.4f}")   # What: Print it. Why: compare."""),
    md("""
Now the whole inbox with each model. A model reading **all 60** documents once is the simplest pipeline. With a key,
Opus on 60 invoices costs about $1.30, which the spending cap allows.
"""),
    code("""from fdelab.p1 import pipeline as P   # What: The full pipeline. Why: extract, check, score and route each document.

runs = {m: P.run_inbox(m) for m in X.MODELS}   # What: Run all 60 with each model, reading once. Why: a fair comparison.
acc = pd.concat({m: measure.field_accuracy(r).set_index("field")["accuracy %"] for m, r in runs.items()}, axis=1)
# What: Field accuracy side by side. Why: see which fields each model struggles with.
acc   # What: Show it. Why: dates and totals are where cheap models slip."""),
    md("""
Notice what this table **doesn't** tell you: *which* invoices are wrong. 95% field accuracy sounds good, but if the
wrong ones are auto-approved, Saraswati pays the wrong amount. That's why the next two parts matter more than the
model choice.
"""),

    # ------------------------------------------------------------------ Part 5
    md("""
## Part 5 · Check the maths and the law

The model reads. **Code checks.** These checks need no answer key, so they run on every invoice in production:

| Check | Catches |
|---|---|
| quantity × rate = amount, for each line | misread digits, missed lines |
| lines add up to the sub-total; sub-total + tax = total | wrong totals (the supplier's or the model's) |
| GST matches the rate | wrong tax |
| CGST+SGST inside Maharashtra, IGST from other states | the wrong tax type (Saraswati can't claim the credit) |
| GSTIN check digit; buyer GSTIN is Saraswati's | misreads, typos, invoices meant for someone else |
| supplier in the vendor master; date sensible | unknown vendors, swapped day and month |
| is it an invoice? seen before? | delivery challans, duplicates (paid twice!) |
"""),
    code("""from fdelab.p1 import checks as C   # What: The business rules. Why: they decide what may skip a person.

trap = X.extract("INV-045", "sonnet").data   # What: An invoice whose printed total is ₹90 too high. Why: test the checks.
pd.DataFrame(C.table(C.run_all(trap)))   # What: Run every check and show the results. Why: see exactly which one fails."""),
    md("""
The model copied the wrong total exactly (rule 1: *copy, never compute*), and the check caught it. If the model had
"fixed" the total, the supplier's mistake would have been hidden and paid.

✏️ **Your turn:** write `total_ok(inv)`: is `subtotal + cgst + sgst + igst` within ₹1 of `total`? A missing tax is
`None` (treat it as 0). A missing total can't be checked, so it is not OK.
"""),
    code('''# What: Does sub-total + all GST equal the grand total, within ₹1? Why: the most common invoice mistake.
def total_ok(inv: dict) -> bool:
    if inv.get("total") is None or inv.get("subtotal") is None:   # What: Nothing to compare. Why: never pass a blank.
        return False
    tax = sum(inv.get(k) or 0 for k in ("cgst", "sgst", "igst"))   # What: Add all GST, None as 0. Why: one kind is blank.
    return abs(inv["subtotal"] + tax - inv["total"]) <= 1.0   # What: Allow ₹1. Why: invoices round off to the rupee.

exercises.check_total(total_ok)   # What: Test it on five cases. Why: including round-off and IGST-only invoices.''',
         '''# What: Does sub-total + all GST equal the grand total, within ₹1? Why: the most common invoice mistake.
def total_ok(inv: dict) -> bool:
    # ✏️ TODO: return False if total or subtotal is None; add cgst, sgst, igst (None counts as 0); allow ₹1.
    raise NotImplementedError

exercises.check_total(total_ok)   # What: Test it on five cases. Why: including round-off and IGST-only invoices.'''),

    # ------------------------------------------------------------------ Part 6
    md("""
## Part 6 · Confidence and routing: who needs a person?

Every invoice gets a **confidence score** from evidence the pipeline really has, then a **route**:

| Route | When | A person spends |
|---|---|---|
| **auto** | score ≥ 0.90 and no check failed | 0 minutes |
| **confirm** | score 0.60-0.90 | 30 seconds: glance and click |
| **review** | low score or a failed check | 3 minutes: fix the fields |
| **reject** | not an invoice, duplicate, not ours | 1 minute: send back |

The score starts at 1.0 and loses points for: failed checks, fields the model marked unreadable or handwritten, a
blurry image, a phone photo, extra pages, and (if we read twice) disagreements between readings.
"""),
    code("""one = runs["haiku"]   # What: Haiku, reading once, from Part 4. Why: the cheapest possible pipeline.
measure.table(one)[["id", "format", "route", "score", "fields wrong", "escaped", "why"]].sort_values("score").head(12)
# What: The 12 least confident invoices. Why: these are the ones a person sees, and why."""),
    code("""s1 = measure.summary(one)   # What: The headline numbers for Haiku, reading once. Why: what you'd report.
s1   # What: Show them. Why: look at "escaped errors": wrong invoices that nobody would have checked."""),
    code("""measure.sweep(one)   # What: Move the auto-approve threshold from 0.5 to 0.99. Why: can a stricter bar stop the escapes?"""),
    md("""
Even at 0.99 some errors still escape. Those misreads pass every check (a plausible wrong date, a confusable
digit) and the model wasn't unsure. **A threshold can only use signals you have.** We need a new signal:

- **Two readings:** read every invoice twice. Where the two disagree, something is wrong. Costs double.
- **Cascade:** Haiku reads twice. Only the doubtful invoices are read again by Sonnet. Most invoices are easy, so
  most pay only Haiku prices.
"""),
    code("""# What: Five setups to compare. Why: model choice and strategy, together.
setups = [("haiku", "one reading"), ("haiku", "two readings"), ("haiku", "cascade"), ("sonnet", "one reading"),
          ("opus", "one reading")]
results = {}   # What: Keep each run's summary. Why: one table at the end.
for model, strategy in setups:   # What: Run every setup on all 60. Why: a fair, side-by-side comparison.
    recs = runs[model] if strategy == "one reading" else P.run_inbox(model, strategy)   # What: Reuse runs we have.
    results[f"{model} · {strategy}"] = measure.summary(recs)   # What: Its headline numbers. Why: compare below.
# What: Keep just the four numbers that matter. Why: the decision needs nothing else.
compare = pd.DataFrame(results).T[["auto (no person) %", "escaped errors", "person-minutes per invoice",
                                   "model cost per invoice $"]]
compare["₹ per invoice"] = (compare["model cost per invoice $"] * 88).round(2)   # What: Rupees. Why: the CFO's currency.
compare   # What: Show it. Why: this is the slide the decision is made on."""),
    md("""
✏️ **Your turn: choose the setup.** Pick a model, a strategy and an auto-approve threshold that meet **all three**
targets the CFO signed off: ≥70% with no person, 0 escaped errors, ≤ ₹1 an invoice.
"""),
    code("""MODEL, STRATEGY, AUTO_AT = "haiku", "cascade", 0.90   # What: The chosen setup. Why: it meets all three targets.

targets = {"auto_pct": 70, "escaped": 0, "rupees": 1.0}   # What: The targets the CFO signed. Why: decide against them.
chosen = P.run_inbox(MODEL, STRATEGY, auto_at=AUTO_AT)   # What: Run the chosen setup. Why: measure it, don't assume.
exercises.check_choice(measure.summary(chosen), targets)   # What: Compare with the targets. Why: a clear yes or no.""",
         """MODEL, STRATEGY, AUTO_AT = "haiku", "one reading", 0.90   # ✏️ change these (strategies: see P.STRATEGIES)
# What: Your chosen setup. Why: try the options from the table above.

targets = {"auto_pct": 70, "escaped": 0, "rupees": 1.0}   # What: The targets the CFO signed. Why: decide against them.
chosen = P.run_inbox(MODEL, STRATEGY, auto_at=AUTO_AT)   # What: Run the chosen setup. Why: measure it, don't assume.
exercises.check_choice(measure.summary(chosen), targets)   # What: Compare with the targets. Why: a clear yes or no."""),

    # ------------------------------------------------------------------ Part 7
    md("""
## Part 7 · Measure what matters, then the business case

Field accuracy is for engineers. The client needs: how many invoices need nobody, how many mistakes slip through,
how much staff time is freed, and when the project pays for itself.
"""),
    code("""final = measure.table(chosen)   # What: Every invoice with its route and any wrong fields. Why: the full audit trail.
pd.crosstab(final["expected"], final["route"])   # What: Where each kind of invoice ended up. Why: spot wrong routes."""),
    code("""final[final["fields wrong"] != ""][["id", "case", "route", "fields wrong"]]
# What: Every invoice the model got wrong, and where it went. Why: each one should be in review, not auto."""),
    code("""from fdelab.p1 import roi   # What: The business case maths. Why: turns measured numbers into rupees and hours.

pd.DataFrame(roi.assumptions_table())   # What: The assumptions. Why: agree them with the client's finance team first."""),
    code("""case = roi.from_summary(measure.summary(chosen))   # What: Today vs with the pipeline, per month. Why: the CFO's question.
pd.Series(case, name="Saraswati, per month")   # What: Show it. Why: hours freed, mistakes, cost and payback."""),
    code("""pd.Series(roi.from_summary(measure.summary(one)), name="haiku · one reading")[
    ["mistakes a month: today", "mistakes a month: with AI (escaped)", "saving a month ₹"]]
# What: The same case for the cheapest setup. Why: cheaper per call, but it lets more mistakes through unseen."""),
    md("""
**What you'd say:** "The cascade frees about 346 staff hours a month and pays back in about 5 months. Haiku alone
looks cheaper per call, but its escaped errors would reach your ledger with nobody looking. We recommend the cascade."

These numbers are from the **simulated** model if you have no key. With a key, rerun the notebook: your numbers
will differ a little, and that's the point. **Measure on the client's documents, never quote a model card.**
"""),

    # ------------------------------------------------------------------ Part 8
    md("""
## Part 8 · Scale it up: from 60 invoices to a million

The pilot is 60 documents. Saraswati alone sends 6,000 a month, but after the pilot its parent group wants the
pipeline for **all its distributors: about a million invoices a year**, plus last year's archive. Three new
questions appear at scale:

1. **Throughput and cost:** live calls or the Batch API?
2. **Analytics:** a million rows doesn't fit a spreadsheet. What does?
3. **Trust over time:** nobody looks at auto-approved invoices. How do you know it's *still* right in September?

### 8.1 Plan the backlog: live calls vs the Batch API
"""),
    code("""from fdelab.p1 import scale   # What: The scale-up tools. Why: planning, a year of data, drift and audit.

scale.plan(1_000_000)   # What: Plan a million invoices both ways. Why: time, cost and the first limit you hit."""),
    md("""
Live calls are limited by your rate limits and take more than a day; the **Message Batches API** costs half and
returns within 24 hours. Rule of thumb: **today's invoices go live (someone is waiting), the archive goes batch.**

### 8.2 A year in production: one million rows
We simulate a year of Saraswati at scale: month, supplier, format, route, cost, seconds, and the first check that
failed. (In real life these rows come from your pipeline's logs.)
"""),
    code("""year = scale.production(1_000_000)   # What: A year of invoices, one row each. Why: practise on production-sized data.
print(f"{len(year):,} rows · {year.memory_usage(deep=True).sum() / 1e6:.0f} MB in memory")
# What: Its size. Why: category columns keep a million rows small (about 38 MB instead of 245 MB).
year.head()   # What: The first rows. Why: see the columns before you query them."""),
    md("""
### 8.3 Ask questions with SQL (DuckDB)
**DuckDB** runs SQL directly on the table in memory: no server, no setup, a million rows in milliseconds. It is the
fastest way to answer a client's question on a call.
"""),
    code("""db = scale.con(year)   # What: Open DuckDB with the year as a table called "invoices". Why: query it with SQL.

for title, sql in scale.QUERIES.items():   # What: Three questions every ops review asks. Why: ready-made SQL to learn from.
    print("\\n" + title)   # What: The question. Why: read it before the answer.
    display(db.execute(sql).df().head(12))   # What: Run it and show the result. Why: each answers one client question."""),
    md("""
✏️ **Your turn:** write SQL that gives, for each `format`, the number of invoices and the **auto-approve rate in %**
(name the column `auto_pct`). Hint: `avg((route = 'auto')::INT)` is the share of auto-approved rows.
"""),
    code('''# What: Auto rate by format. Why: shows where better capture (e.g. a scanning app) would pay off.
SQL = """
SELECT format, count(*) AS invoices, round(100 * avg((route = 'auto')::INT), 1) AS auto_pct
FROM invoices GROUP BY format ORDER BY auto_pct
"""

by_format = db.execute(SQL).df()   # What: Run it. Why: get the table.
exercises.check_sql(by_format)   # What: Check its shape. Why: three formats, one auto column.
by_format   # What: Show it. Why: phone photos need people most.''',
         '''# What: Your query: auto rate by format. Why: shows where better capture would pay off.
SQL = """
-- ✏️ your query here: format, invoices, auto_pct
"""

if "select" in SQL.lower():   # What: Only run once you've written it. Why: an empty query would fail.
    by_format = db.execute(SQL).df()   # What: Run it. Why: get the table.
    exercises.check_sql(by_format)   # What: Check its shape. Why: three formats, one auto column.
    display(by_format)   # What: Show it. Why: phone photos need people most.
else:
    print("✏️ Write your SQL above, then run this cell again.")   # What: A reminder. Why: nothing to run yet.'''),
    md("""
### 8.4 The drift alarm
In September one supplier changed its invoice design. Nobody told you. The model still reads it, but the line maths
fails, so invoices pile up in review. The alarm compares **each supplier with its own history**, every month.
"""),
    code("""scale.drift_alarm(year)   # What: Suppliers whose auto rate fell 25+ points below their usual. Why: catch it in week one."""),
    code("""monthly = db.execute(\"\"\"SELECT month, round(100 * avg((route = 'auto')::INT), 1) AS auto_pct
                         FROM invoices WHERE supplier = 'V-1006' GROUP BY month ORDER BY month\"\"\").df()
# What: V-1006's auto rate by month. Why: see the drop the alarm caught.
monthly.plot(x="month", y="auto_pct", marker="o", title="V-1006: auto-approved %", legend=False, ylim=(0, 100))
# What: Plot it. Why: one picture for the monthly ops review."""),
    md("""
### 8.5 The audit: is it still right?
The test set proved the pipeline in the pilot. In production nobody checks auto-approved invoices, so you
**sample them**: a person re-checks 0.5% at random every month. The sample gives an estimate *and a range*
(Wilson interval): the honest way to report "how many errors escape".
"""),
    code("""pd.Series(scale.audit(year, sample_pct=0.5))   # What: Re-check a random 0.5% of auto-approved. Why: prove it, monthly."""),
    md("""
### 8.6 Store it: Parquet
Logs this size belong in **Parquet**: columnar and compressed, read directly by DuckDB, Spark, BigQuery and pandas.
"""),
    code("""print(scale.save_parquet(year, "results/year.parquet"))   # What: Write the year to Parquet. Why: a fraction of the size, fast to query.
scale.con(year).execute("SELECT count(*) AS rows FROM 'results/year.parquet'").df()
# What: Query the file directly. Why: DuckDB reads Parquet without loading it first."""),

    # ------------------------------------------------------------------ Part 9
    md("""
## Part 9 · Hand over

The last mile is where many AI projects die. Three things make this one land:

1. **ERP export with an idempotency key.** Each row has a key made from the supplier GSTIN and invoice number. If
   the export runs twice (it will), the ERP ignores the second copy: no double payment.
2. **The review queue** for the accounts team (the playground below shows it).
3. **A one-page runbook:** what each route means, who checks the drift alarm, and the monthly audit.
"""),
    code("""from fdelab.p1 import erp   # What: The ERP export. Why: the pipeline's output must land in the client's system.

csv = erp.export(chosen)   # What: Export the auto-approved invoices as CSV. Why: the format their ERP imports.
print(csv[:600])   # What: Show the first rows. Why: check the columns with the client's ERP admin."""),
    code("""dupes = [r for r in chosen if r.route == "reject"]   # What: The invoices sent back. Why: check the duplicates were caught.
[(r.doc_id, [c.name for c in C.failed(r.checks)]) for r in dupes]   # What: Each one and why. Why: never pay twice."""),
    *playground("Overview", "Try the review queue and the threshold slider, then the scale tab."),
    md("""
## Your portfolio piece

You built a real document pipeline with measured results. Put it on GitHub with:
- the architecture diagram from the deck (ingest → extract → checks → score → route → ERP),
- the comparison table from Part 6 and the business case from Part 7,
- a 3-minute demo: the inbox, one trap caught, the threshold slider, the drift alarm.

**CV line:** *Built an invoice-extraction pipeline (Claude vision + structured outputs) with GST validation,
confidence routing and a model cascade: 73% straight-through, 0 escaped errors on a 60-document test set, ₹0.49 an
invoice; planned 1M-invoice batch processing with DuckDB analytics, drift alarms and sampled audits.*
(Replace the numbers with yours if you ran it with a key.)
"""),
    *quick_check(1),
]
