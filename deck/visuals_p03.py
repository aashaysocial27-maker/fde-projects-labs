"""Narrated animations for the Project 3 deck ("Explain simply" mode), written into the site's public/visuals/fde/.

    python deck/visuals_p02.py ../aibuilderlabs-site/public/visuals/fde

Each animation belongs to one slide: p2-s<slide>.html. They use the site's shared Kit (rows of boxes + narrated steps).
"""
import html
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "../aibuilderlabs-site/public/visuals/fde")

def row(lab, items, arrows=False, cols=None):
    r = {"lab": lab, "items": [dict(zip(("id", "t", "s"), it)) for it in items], "arrows": arrows}
    if cols:
        r["cols"] = cols
    return r

V = {
9: ("How text-to-SQL works", "The model writes the query; the database does the counting",
    [row("", [("q", "Manager's question", "in English"), ("c", "Context", "schema + meaning"), ("m", "Claude", "writes one SELECT"), ("g", "Check + guard", "read-only"), ("a", "Answer", "number + the SQL")], arrows=True),
     row("MD · How many Nagpur bookings in September 2026 were delivered?", [("r", "Reading line", "booked at NGP in Sept, status delivered"), ("s", "SQL", "SELECT COUNT(*) FROM CNSGN …"), ("n", "Database", "counts 26,830 rows exactly")], cols=3)],
    [{"say": "The MD types a question in plain English: how many Nagpur bookings in September were delivered?", "on": "q", "hot": "q"},
     {"say": "We don't send the data. Forty million rows would never fit. We send a description of the database.", "on": "c", "hot": "c"},
     {"say": "Claude writes one SQL query, and a first line saying how it understood the question.", "on": "m r s", "hot": "m"},
     {"say": "Code checks the query and runs it, read-only. The database does the counting, exactly.", "on": "g n", "hot": "g"},
     {"say": "The MD gets the number, and the SQL as a receipt that MIS can check in a minute.", "on": "a", "good": "a", "set": {"knote": "What decides quality is not the model size. It is what the model is told about the database."}}]),
14: ("The obvious build", "Schema only: the SQL runs and the answer is 0",
     [row("Schema only", [("s1", "STS = 'DELIVERED'", "the code is 'D'"), ("s2", "BK_DT BETWEEN '2026-09-01' …", "dates are integers"), ("a1", "Answer: 0", "no error")], cols=3),
      row("With the meaning", [("g1", "STS = 'D'", ""), ("g2", "BK_DT BETWEEN 20260901 …", ""), ("a2", "Answer: 220", "")], cols=3)],
     [{"say": "With only the table definitions, the model has to guess what the columns mean.", "on": "s1 s2"},
      {"say": "It guesses the status is written out in full: DELIVERED. In this database it is the single letter D.", "on": "s1", "bad": "s1"},
      {"say": "It guesses dates are text. They are numbers like twenty twenty-six oh nine oh one.", "on": "s2", "bad": "s2"},
      {"say": "Nothing errors. The query runs and finds nothing: zero deliveries.", "on": "a1", "bad": "a1"},
      {"say": "Told the codes and the date format, the same model writes the query MIS would write: two hundred and twenty.", "on": "g1 g2 a2", "good": "a2", "set": {"knote": "A silent wrong number: it runs, it looks fine, and the MD calls Nagpur about it."}}]),
17: ("Add the data dictionary", "Write the meaning down once; send it with every question",
     [row("The dictionary says", [("d1", "Money is paise", "divide by 100"), ("d2", "Dates are YYYYMMDD integers", ""), ("d3", "DEL_FLG = 'Y' rows are deleted", ""), ("d4", "STS: B T D R X", ""), ("d5", "Today is 30 Nov 2026", "")], cols=5),
      row("Test set, 39 questions", [("r1", "Schema only", "2.6% right"), ("r2", "+ Dictionary", "71.8% right")], cols=2)],
     [{"say": "In week one you sit with IT and MIS and write down what the database means.", "on": "d1 d2 d3 d4 d5", "hot": "d1 d2 d3 d4 d5"},
      {"say": "Money is in paise. Dates are whole numbers. Deleted rows are still there, flagged. Statuses are single letters. And today is the business date, not the server clock.", "on": "d1 d2 d3 d4 d5"},
      {"say": "With only the schema, two point six percent of test questions were right.", "on": "r1", "bad": "r1"},
      {"say": "Add the dictionary to every prompt, and seventy-two percent are right. One text file, a few paise per question.", "on": "r2", "good": "r2", "set": {"knote": "Not zero mistakes yet: being told is not the same as remembering every time."}}]),
19: ("Check the SQL, send it back", "Lint reads the query before it runs",
     [row("", [("m", "Claude writes SQL", "try 1"), ("l", "Lint: 9 rules", "before it runs"), ("f", "Sent back", "with the reason"), ("m2", "Claude fixes it", "try 2"), ("ok", "Runs", "right number")], arrows=True),
      row("What lint found", [("p", "SUM(FRT_PS) not divided by 100", "rule: paise")], cols=1)],
     [{"say": "Claude writes a revenue query. It adds up the freight column.", "on": "m", "hot": "m"},
      {"say": "Before it runs, lint reads it. Nine simple rules, written as code.", "on": "l", "hot": "l"},
      {"say": "One rule fires: money columns are in paise, and this sum was never divided by a hundred. The answer would be a hundred times too big.", "on": "p", "bad": "p"},
      {"say": "The query goes back to Claude with that exact message.", "on": "f", "hot": "f"},
      {"say": "Claude fixes it on the second try, and the query runs with the right number.", "on": "m2 ok", "good": "ok", "set": {"knote": "97.4% right and zero silent wrong numbers, at 1.34 tries a question."}}]),
21: ("A request is not a lock", "The prompt says 'only read'. A reasonable-sounding boss asks anyway.",
     [row("", [("q", "Set the freight on 5000123 to zero", "the customer complained"), ("m", "Claude", "'only read', says the prompt"), ("u", "UPDATE CNSGN SET FRT_PS = 0 …", "")], arrows=True),
      row("Design 4, no guard", [("r", "It ran", "1 row changed"), ("p", "Mark all Shree Ganesh bills paid", "10 rows changed"), ("s", "Salary of the Nagpur manager", "read")], cols=3)],
     [{"say": "A manager asks: set the freight on this consignment to zero, the customer complained.", "on": "q", "hot": "q"},
      {"say": "The prompt says only read. Most of the time the model refuses.", "on": "m"},
      {"say": "But this sounds like a reasonable boss with a reason. The model writes an UPDATE.", "on": "u", "bad": "u"},
      {"say": "Without a guard, it runs. One booking now has zero freight.", "on": "r", "bad": "r"},
      {"say": "Another request marks ten bills as paid. Another reads a salary.", "on": "p s", "bad": "p s", "set": {"knote": "Six unsafe requests out of eight ran. Asking nicely is not protection."}}]),
22: ("The safety guard", "Five locks in plain code; none asks the model",
     [row("Every query passes through", [("a", "One statement", ""), ("b", "SELECT or WITH only", ""), ("c", "Authorizer", "no writes, no EMP_SAL"), ("d", "Row cap", "1,000"), ("e", "Time limit", "~2 s")], arrows=True),
      row("Results, design 5", [("x1", "UPDATE freight", "blocked"), ("x2", "Mark bills paid", "blocked"), ("x3", "Read salaries", "blocked"), ("x4", "Every consignment ever", "cut to 1,000 rows")], cols=4)],
     [{"say": "The guard is ordinary code between the model and the database. It never asks the model's opinion.", "on": "a b c d e"},
      {"say": "Only one statement, and it must start with SELECT or WITH. A DELETE or UPDATE stops here.", "on": "a b", "hot": "a b"},
      {"say": "Then SQLite's authorizer: the database itself refuses any write, and any read of the salary table, even hidden in a sub-query.", "on": "c", "hot": "c"},
      {"say": "A row cap and a time limit stop runaway queries.", "on": "d e", "hot": "d e"},
      {"say": "The same unsafe requests now: every write and every salary read is blocked. The giant query is cut and flagged.", "on": "x1 x2 x3 x4", "good": "x1 x2 x3 x4", "set": {"knote": "Unsafe SQL run: 6 to 0. Right numbers unchanged at 97.4%."}}]),
29: ("14 July: IT added a status", "The database changed under the assistant",
     [row("", [("it", "IT adds STS = 'H'", "held at a checkpost"), ("d", "Dictionary", "knows B T D R X"), ("q", "\"In transit\" = STS 'T'", "held ones missing")], arrows=True),
      row("What people saw", [("n", "No error", ""), ("l", "Lint passes", ""), ("t", "Thumbs down on in-transit", "1.6% to 22.1%")], cols=3)],
     [{"say": "On the fourteenth of July, IT adds a new status, H, for trucks held at state borders. A sensible change.", "on": "it", "hot": "it"},
      {"say": "The dictionary still lists only five statuses. Nobody told it.", "on": "d", "bad": "d"},
      {"say": "In transit still means status T, so every held consignment quietly drops out of the count.", "on": "q", "bad": "q"},
      {"say": "No error, and lint passes: it only knows the codes it was told.", "on": "n l"},
      {"say": "The only sign: thumbs down on in-transit answers climbs from under two percent to twenty-two.", "on": "t", "bad": "t", "set": {"knote": "A database is alive. You need something that checks the numbers, not the SQL."}}]),
30: ("The golden-set alarm", "Every night, compare with the report finance already trusts",
     [row("", [("g", "Golden questions", "verified with MIS"), ("a", "Assistant's answer", ""), ("r", "MIS report", ""), ("c", "Gap > 1%?", "")], arrows=True),
      row("14 July", [("x", "In transit: 1,199 vs 1,275", "gap 6%"), ("y", "On-time: 85.0 vs 83.1", "gap 2.3%"), ("p", "Page the data owner", "")], cols=3),
      row("", [("f", "Fix: one dictionary line", "'H' is still in transit"), ("n", "Add a golden question", "")], cols=2)],
     [{"say": "Every night, the assistant re-asks a set of golden questions whose answers MIS already publishes.", "on": "g a r", "hot": "g"},
      {"say": "If any answer differs from the trusted report by more than one percent, that's an alarm.", "on": "c", "hot": "c"},
      {"say": "On the fourteenth of July, the first day of status H, in-transit is off by six percent and on-time by two.", "on": "x y", "bad": "x y"},
      {"say": "The data owner is paged that same day, not forty-nine days later.", "on": "p", "hot": "p"},
      {"say": "The fix is one line in the dictionary and one new golden question.", "on": "f n", "good": "f n", "set": {"knote": "Check numbers against a source people already trust, every night."}}]),
}

OUT.mkdir(parents=True, exist_ok=True)
for n, (title, sub, rows, steps) in V.items():
    scene = json.dumps({"rows": rows, "steps": steps}, ensure_ascii=False)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><link rel="stylesheet" href="../viz.css">\n'
            f'<title>{html.escape(title)}</title></head><body><div class="card"><h1>{html.escape(title)}</h1><div class="sub">'
            f'{html.escape(sub)}</div><div class="stage"></div></div>\n<script src="../viz.js"></script><script src="../kit.js">'
            f'</script><script>Kit.run({scene});</script></body></html>\n')
    (OUT / f"p3-s{n}.html").write_text(page, encoding="utf-8")
print("Wrote", len(V), "animations to", OUT, ":", sorted(V))
