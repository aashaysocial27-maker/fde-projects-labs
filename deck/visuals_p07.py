"""Narrated animations for the Project 7 deck ("Explain simply" mode), written into the site's public/visuals/fde/.

    python deck/visuals_p07.py ../aibuilderlabs-site/public/visuals/fde

Each animation belongs to one slide: p7-s<slide>.html. They use the site's shared Kit (rows of boxes + narrated steps).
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
9: ("What the pilot sends outside", "One loan-file summary, on the hosted API",
    [row("Inside the bank", [("st", "Branch staff", "asks for a summary"), ("lf", "Loan file", "name, account, PAN, mobile")], arrows=True),
     row("Leaves the building", [("ins", "Instructions", "the persona"), ("c", "Circular", "C12"), ("pii", "The whole loan file", "customer data")], arrows=True),
     row("Outside server", [("api", "api.hosted-ai.example", "not the bank's"), ("r", "C18", "customer data must not leave")], cols=2)],
    [{"say": "A branch officer asks for a summary of a loan file. The file holds a name, an account number, a PAN and a mobile number.", "on": "st lf", "hot": "lf"},
     {"say": "The pilot builds a prompt: the instructions, the circular, and the whole loan file.", "on": "ins c pii", "hot": "pii"},
     {"say": "And sends it to a server the bank doesn't control.", "on": "api", "bad": "api pii"},
     {"say": "Circular C18 says customer data must not leave the data centre. On the golden set, forty-five requests carry a PAN outside.", "on": "r", "bad": "r", "set": {"knote": "Some rules are not trade-offs. They decide the architecture before any model comparison."}}]),
12: ("Will it fit?", "Weights once, plus notes for every question in flight",
     [row("Four GPUs · 320 GB", [("res", "Reserved", "10%"), ("w16", "Weights fp16", "140 GB"), ("kv", "KV cache", "1.6 GB a question")], arrows=False, cols=3),
      row("Questions that fit", [("two", "2 GPUs, fp16", "room for 2"), ("four", "4 GPUs, fp16", "86"), ("i8", "4 GPUs, int8", "127")], cols=3)],
     [{"say": "Seventy billion parameters at two bytes each: a hundred and forty gigabytes of weights, loaded once.", "on": "w16", "hot": "w16"},
      {"say": "Every question in progress keeps a key and a value per layer per token: about one point six gigabytes for a five-thousand-token question.", "on": "kv", "hot": "kv"},
      {"say": "On two GPUs, the weights fit, and there is room for just two questions.", "on": "two", "bad": "two"},
      {"say": "On four, eighty-six. With eight-bit weights, a hundred and twenty-seven.", "on": "four i8", "good": "i8", "set": {"knote": "No room for notes means one student at a time."}}]),
13: ("Prefill and decode", "Two phases, two different limits",
     [row("One question", [("pf", "Prefill", "reads 4,500 tokens · ~0.8 s"), ("dc", "Decode", "250 steps × 30 ms ≈ 7.5 s")], arrows=True, cols=2),
      row("What limits it", [("cmp", "Compute", "2 × parameters per token"), ("bw", "Memory bandwidth", "every step reads all weights")], cols=2),
      row("At the peak", [("q", "One every second", "one question takes 8 s: the queue never empties")], cols=1)],
     [{"say": "First the model reads the whole prompt at once. That's prefill, limited by compute: about point eight seconds.", "on": "pf cmp", "hot": "pf"},
      {"say": "Then it writes one token at a time. Each step reads every weight once, so it's limited by memory bandwidth.", "on": "dc bw", "hot": "dc"},
      {"say": "Two hundred and fifty steps: seven and a half seconds for one answer.", "on": "dc", "bad": "dc"},
      {"say": "At month-end a new question arrives every second. One at a time, the queue never empties.", "on": "q", "bad": "q", "set": {"knote": "Share each weight read (batching). Don't recompute the same start (prefix caching)."}}]),
17: ("Retrieval: read the circulars", "The search runs inside the bank too",
     [row("Question", [("qe", "Gold worth ₹2,40,000", "how much can we lend?"), ("qm", "Same question in Marathi", "sone taaran")], cols=2),
      row("Search", [("s", "Staff words + Marathi terms", "top 3 circulars")], cols=1),
      row("Answer", [("c", "C01 · 75% of value", "in the prompt"), ("a", "₹1,80,000", "circular named")], arrows=True, cols=2)],
     [{"say": "Without the circulars, the open model guesses. With them, it reads the bank's own rule.", "on": "qe", "hot": "qe"},
      {"say": "The search matches the question to the circulars, using staff words and Marathi terms.", "on": "s", "hot": "s"},
      {"say": "The Marathi question finds the same circular.", "on": "qm", "hot": "qm"},
      {"say": "Circular C01 goes in the prompt: seventy-five percent of the value.", "on": "c", "hot": "c"},
      {"say": "One lakh eighty thousand rupees, with the circular named so staff can check.", "on": "a", "good": "a c", "set": {"knote": "Policy questions: 12% to 98%. The rates change by circular, so read the current one."}}]),
19: ("Continuous batching", "One weight read, many questions",
     [row("One at a time", [("o1", "Read all weights", "1 token for 1 question"), ("o2", "250 steps", "then the next question")], arrows=True, cols=2),
      row("Continuous batching", [("b1", "Read all weights", "1 token for each of 40"), ("b2", "Finished frees a slot", "a new question joins")], arrows=True, cols=2),
      row("Effect", [("g", "72 GPUs → 8", "p95 5.5 s: still over 3 s")], cols=1)],
     [{"say": "One at a time, every step reads all the weights to write one token for one question.", "on": "o1 o2", "bad": "o1"},
      {"say": "With continuous batching, the same read writes one token for every question in flight.", "on": "b1", "good": "b1"},
      {"say": "When a question finishes, its slot is freed and a waiting one joins straight away.", "on": "b2", "hot": "b2"},
      {"say": "From seventy-two GPUs to eight. But questions now wait for prefill, and the p95 is five and a half seconds.", "on": "g", "hot": "g", "set": {"knote": "Check it's on, size its memory, measure the peak with your own prompts."}}]),
20: ("Prefix caching", "Compute the shared start once, keep it",
     [row("A policy prompt", [("sh", "Persona, rules, instructions", "2,600 tokens · same every time"), ("var", "3 circulars + question", "1,900 tokens")], arrows=True, cols=2),
      row("Prefill", [("kept", "KV cache kept", "computed once"), ("new", "Computed fresh", "only the rest")], arrows=True, cols=2),
      row("Effect", [("e", "p95 5.5 s → 0.78 s", "8 GPUs → 4: every rule passes")], cols=1)],
     [{"say": "More than half of every prompt is the same: the persona, the rules and the instructions.", "on": "sh var", "hot": "sh"},
      {"say": "Prefix caching keeps its KV cache, so it's computed once.", "on": "kept", "good": "kept"},
      {"say": "Prefill only works on the circulars and the question.", "on": "new", "hot": "new"},
      {"say": "The first token at the peak drops from five and a half seconds to point seven eight, on four GPUs.", "on": "e", "good": "e", "set": {"knote": "Shared part first, byte-identical. A date at the top and every prefix is new."}}]),
24: ("Log full prompts for debugging", "Nothing crossed the firewall. The log did the leaking.",
     [row("Design 6 log line", [("ok", "time, id, kind, C12, 0.4 s", "no customer data")], cols=1),
      row("With full prompts", [("bad", "…name, account, PAN, mobile…", "the whole loan file")], cols=1),
      row("Who can read it", [("who", "40 people + a vendor", "kept for a year"), ("fix", "redact() + nightly scan", "safety net and proof")], cols=2)],
     [{"say": "Design six writes ids and timings only. Enough to debug most things.", "on": "ok", "good": "ok"},
      {"say": "A developer switches on full prompt logging to chase one wrong answer. Now the log holds the whole loan file.", "on": "bad", "bad": "bad"},
      {"say": "The central log system is searchable by forty people and a vendor, for a year. Forty-five lines with customer data: blocked.", "on": "who", "bad": "who"},
      {"say": "The fix: redact in the logger, and a nightly scan over everything to prove it.", "on": "fix", "good": "fix", "set": {"knote": "C18: not in any log in readable form."}}]),
30: ("28 September: a GPU failed", "Alarm on the cause, not only the symptom",
     [row("Sat 28 Sep, 09:00", [("gpu", "GPU fails", "server down to 2 GPUs"), ("hw", "Hardware alarm", "fires at once")], arrows=True, cols=2),
      row("Sun 29 Sep, first busy hour", [("slow", "p95 over 3 s", "5 slow hours, worst 6.1 s"), ("lat", "Latency alarm", "26 hours later")], arrows=True, cols=2),
      row("What to do with the day", [("dr", "Move load to the DR site", "or get the part")], cols=1)],
     [{"say": "A GPU fails on a Saturday morning. The model is split across pairs, so the server drops to two GPUs.", "on": "gpu", "bad": "gpu"},
      {"say": "The hardware alarm, fewer than four GPUs up, fires at once.", "on": "hw", "good": "hw"},
      {"say": "Nobody notices slow answers until the first busy hour, the next day: five hours over three seconds.", "on": "slow", "bad": "slow"},
      {"say": "The latency alarm fires twenty-six hours after the failure.", "on": "lat", "hot": "lat"},
      {"say": "The cause gave a day's warning: enough to move load to the DR site, or get the part.", "on": "dr", "good": "dr", "set": {"knote": "The symptom waits for a busy hour. The cause doesn't."}}]),
}

OUT.mkdir(parents=True, exist_ok=True)
for n, (title, sub, rows, steps) in V.items():
    scene = json.dumps({"rows": rows, "steps": steps}, ensure_ascii=False)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><link rel="stylesheet" href="../viz.css">\n'
            f'<title>{html.escape(title)}</title></head><body><div class="card"><h1>{html.escape(title)}</h1><div class="sub">'
            f'{html.escape(sub)}</div><div class="stage"></div></div>\n<script src="../viz.js"></script><script src="../kit.js">'
            f'</script><script>Kit.run({scene});</script></body></html>\n')
    (OUT / f"p7-s{n}.html").write_text(page, encoding="utf-8")
print("Wrote", len(V), "animations to", OUT, ":", sorted(V))
