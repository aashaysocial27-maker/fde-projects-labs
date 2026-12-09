"""Narrated animations for the Project 6 deck ("Explain simply" mode), written into the site's public/visuals/fde/.

    python deck/visuals_p06.py ../aibuilderlabs-site/public/visuals/fde

Each animation belongs to one slide: p6-s<slide>.html. They use the site's shared Kit (rows of boxes + narrated steps).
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
9: ("How a request is billed", "Four kinds of token, four prices",
    [row("One doubt, today", [("p", "Prompt + syllabus", "6,000 tokens"), ("h", "History", "2,600 tokens"), ("q", "Question", "150 tokens"), ("o", "Answer", "620 tokens out")], arrows=True),
     row("Price per million (Sonnet)", [("i", "Input", "$2.00"), ("r", "Cache read", "$0.10"), ("w", "Cache write", "$2.50"), ("out", "Output", "$10.00")], cols=4),
     row("The bill", [("b", "About 2.4 cents a doubt", "× 2.4 million doubts = $57,000 a month")], cols=1)],
    [{"say": "Every doubt sends the tutor's rule book and syllabus: six thousand tokens that never change.", "on": "p", "hot": "p"},
     {"say": "Then the whole chat so far, and the student's short question.", "on": "h q", "hot": "h"},
     {"say": "All of it is input, at two dollars per million tokens on Sonnet.", "on": "i", "hot": "i"},
     {"say": "The answer is output: five times the price per token, but only six hundred and twenty tokens.", "on": "o out", "hot": "o"},
     {"say": "Two point four cents a doubt, times two point four million doubts. Most of it is the rule book, read again every time.", "on": "b", "bad": "b p", "set": {"knote": "Fourteen tokens in for every token out. Start with what is sent, not with what is written."}}]),
11: ("How prompt caching works", "An exact match on the start of the prompt, for 5 minutes",
     [row("Request 1 · 19:42:00", [("a1", "Persona + syllabus", "written to the cache · 1.25×"), ("b1", "Date, student", "sent fresh"), ("c1", "Question", "sent fresh")], arrows=True),
      row("Request 2 · 19:43:10", [("a2", "Persona + syllabus", "read from the cache · 1/20 the price"), ("b2", "Date, student", "sent fresh"), ("c2", "Question", "sent fresh")], arrows=True),
      row("Rules", [("m", "Match exactly", "byte for byte, up to the cache point"), ("t", "5 minutes", "each read resets the clock")], cols=2)],
     [{"say": "The first request sends the persona and syllabus, marked with a cache point. The API stores them, for a quarter more than the normal price.", "on": "a1 b1 c1", "hot": "a1"},
      {"say": "What changes, the date, the student and the question, comes after the cache point and is sent fresh.", "on": "b1 c1", "hot": "b1"},
      {"say": "A minute later another student asks. The start of the prompt is exactly the same, so it is read from the cache, at a twentieth of the price.", "on": "a2 b2 c2", "good": "a2"},
      {"say": "And the first word arrives sooner, because the model doesn't read the syllabus again.", "on": "a2", "good": "a2"},
      {"say": "Two rules: the start must match byte for byte, and the cache lives five minutes after its last use.", "on": "m t", "hot": "m t", "set": {"knote": "Stable first, cache point, then whatever changes."}}]),
12: ("The architecture we ship", "Five levers in one request path",
     [row("A request", [("c", "Cached prompt", "stable first"), ("h", "Summary + last 6", "history"), ("r", "Router", "topic + level"), ("s", "Concise", "cap per feature"), ("b", "Batch + quiz bank", "what can wait")], arrows=True),
      row("Around it", [("g", "Golden set + gate", "every change"), ("l", "Usage logs", "every request"), ("a", "Nightly alarms", "cache, $/1,000, cut-offs")], cols=3)],
     [{"say": "The six thousand stable tokens are cached, and everything that changes comes after them.", "on": "c", "good": "c"},
      {"say": "The chat history is a short summary of the early turns plus the last six.", "on": "h", "good": "h"},
      {"say": "A router sends easy and medium questions to Haiku, and keeps hard ones and follow-ups on Sonnet.", "on": "r", "good": "r"},
      {"say": "Answers are concise, with a cap per feature. Homework is batched, and quizzes come from a bank.", "on": "s b", "good": "s b"},
      {"say": "Around it: a golden set and a gate for every change, and usage logs with alarms every night.", "on": "g l a", "hot": "g l a", "set": {"knote": "No new model, no new vendor: just how you call the model."}}]),
14: ("The gate: six rules, run by code", "Design 6 against today",
     [row("Quality", [("q1", "All 56 questions", "-1.2 (-3 to 0)"), ("q2", "Hard questions", "+0"), ("q3", "Follow-ups", "+0")], cols=3),
      row("Limits", [("c", "Cut off", "0"), ("f", "First word p95", "0.86 s ≤ 1.5"), ("bl", "Bill", "13% ≤ 50%")], cols=3),
      row("Verdict", [("v", "SHIP", "every rule passed")], cols=1)],
     [{"say": "Design six answers all fifty-six questions three times. Paired with today, it is one point two lower, and the interval reaches zero: not clearly worse.", "on": "q1", "good": "q1"},
      {"say": "Hard questions and follow-ups get their own rules. Both unchanged.", "on": "q2 q3", "good": "q2 q3"},
      {"say": "No reply was cut off by max tokens.", "on": "c", "good": "c"},
      {"say": "The first word arrives in under a second for ninety-five percent of doubts, and the bill is thirteen percent of today.", "on": "f bl", "good": "f bl"},
      {"say": "Every rule passed: ship. The same rules block all four shortcuts.", "on": "v", "good": "v", "set": {"knote": "Targets signed before building turn an argument into a check."}}]),
16: ("Trim the history, keep a summary", "A follow-up whose key fact was said first",
     [row("The chat", [("t1", "Turn 1", "\"take g = 9.8\""), ("t2", "Turns 2-8", "other questions"), ("q", "Now", "\"how long does it take to fall?\"")], arrows=True),
      row("What is sent", [("full", "Everything", "492 tokens · 2 s ✓"), ("l6", "Last 6 turns", "230 tokens · 1.98 s ✗"), ("sm", "Summary + last 6", "320 tokens · 2 s ✓")], cols=3)],
     [{"say": "In the first message the student says: our school uses g equals nine point eight.", "on": "t1", "hot": "t1"},
      {"say": "Seven turns later they ask how long a stone takes to fall nineteen point six metres.", "on": "t2 q", "hot": "q"},
      {"say": "Send the whole chat and the answer is two seconds. Right, but every turn costs more.", "on": "full", "good": "full"},
      {"say": "Keep only the last six turns and the nine point eight is gone. The tutor uses ten, and answers one point nine eight. Wrong.", "on": "l6", "bad": "l6"},
      {"say": "A short summary of the early turns keeps the fact, and still sends far less.", "on": "sm", "good": "sm", "set": {"knote": "Summarise, don't cut. Test follow-ups on their own."}}]),
18: ("Route to Haiku, by what the question needs", "Not by how long it is",
     [row("A short JEE question", [("q", "x² − 5|x| + 6 = 0", "how many real solutions? · 52 characters")], cols=1),
      row("Two routers", [("len", "By length", "short → Haiku"), ("top", "By topic and level", "hard, |x| → Sonnet")], cols=2),
      row("On the hard questions", [("lr", "By length", "85.4% right"), ("tr", "By topic", "95.8% right, same as today")], cols=2)],
     [{"say": "Here is a hard JEE question. It is only fifty-two characters long.", "on": "q", "hot": "q"},
      {"say": "A router that sends short questions to Haiku sends it to the small model.", "on": "len", "bad": "len"},
      {"say": "A router that looks at the level and the topic sees a hard question with an absolute value, and keeps it on Sonnet.", "on": "top", "good": "top"},
      {"say": "By length, hard questions drop to eighty-five percent.", "on": "lr", "bad": "lr"},
      {"say": "By topic, they stay at ninety-six, exactly as today, and the bill is still a fifth of today's.", "on": "tr", "good": "tr", "set": {"knote": "Route by what means difficulty, then prove it on the hard questions."}}]),
21: ("The cache that never hit", "The first attempt made the bill bigger",
     [row("Date first", [("d1", "Today is 19:42:07", "changes every request"), ("p1", "Persona + syllabus", "cache point")], arrows=True),
      row("Every request", [("w", "Writes the cache", "1.25 × the price"), ("r", "Reads the cache", "never")], cols=2),
      row("The bill", [("b0", "No cache", "$87,726"), ("b1", "Date first", "$98,501"), ("b2", "Stable first", "$49,652")], cols=3)],
     [{"say": "The first attempt put the date and time at the very top, then the syllabus with the cache point.", "on": "d1 p1", "hot": "d1"},
      {"say": "The cache matches the start of the prompt exactly. With the time first, no two requests start the same.", "on": "d1", "bad": "d1"},
      {"say": "So every request writes the cache, at a quarter more than the normal price, and none reads it.", "on": "w r", "bad": "w r"},
      {"say": "The bill went up, from eighty-eight to ninety-eight thousand dollars. And every answer was still right.", "on": "b0 b1", "bad": "b1"},
      {"say": "Move the date after the cache point and the bill falls to fifty thousand.", "on": "b2", "good": "b2", "set": {"knote": "Read cache_read_input_tokens in the usage. If it's zero, the cache isn't working."}}]),
30: ("3 September: the night the cache broke", "Chat cost per 1,000 requests, by day",
     [row("Every night", [("h", "Cache hit rate", "from the usage logs"), ("b", "Last 28 days", "about 99%"), ("z", "Far below normal", "page someone")], arrows=True),
      row("September 2027", [("d2", "2 September", "$2.83 per 1,000 · 98.7% hits"), ("d3", "3 September", "$8.48 per 1,000 · 0% hits"), ("a", "Alarm", "the same night")], cols=3)],
     [{"say": "Every night a query reads the usage logs: what share of chat requests read the cache? Normally about ninety-nine percent.", "on": "h b d2", "hot": "h"},
      {"say": "On the third of September someone adds today's date to the top of the system prompt, to answer how many days to my exam.", "on": "d3", "bad": "d3"},
      {"say": "Every answer is still right. But the hit rate falls to zero, and chat costs three times as much.", "on": "d3", "bad": "d3"},
      {"say": "The check compares tonight with the last four weeks. Far below normal, so it pages someone.", "on": "z", "hot": "z"},
      {"say": "The alarm fires the same night. Without it, the invoice shows it twenty-six days and fifteen thousand dollars later.", "on": "a", "good": "a", "set": {"knote": "A prompt edit can triple the bill without one wrong answer. Watch the meter every night."}}]),
}

OUT.mkdir(parents=True, exist_ok=True)
for n, (title, sub, rows, steps) in V.items():
    scene = json.dumps({"rows": rows, "steps": steps}, ensure_ascii=False)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><link rel="stylesheet" href="../viz.css">\n'
            f'<title>{html.escape(title)}</title></head><body><div class="card"><h1>{html.escape(title)}</h1><div class="sub">'
            f'{html.escape(sub)}</div><div class="stage"></div></div>\n<script src="../viz.js"></script><script src="../kit.js">'
            f'</script><script>Kit.run({scene});</script></body></html>\n')
    (OUT / f"p6-s{n}.html").write_text(page, encoding="utf-8")
print("Wrote", len(V), "animations to", OUT, ":", sorted(V))
