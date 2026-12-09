"""Narrated animations for the Project 8 deck ("Explain simply" mode), written into the site's public/visuals/fde/.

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
9: ("Word overlap vs the facts", "Three replies to one card refund: ₹1,240, 5-7 working days",
    [row("Replies", [("fr", "Right, friendly", "four warm sentences"), ("sh", "Right, short", "three sentences"), ("wr", "Wrong timeline", "says 2 working days")], cols=3),
     row("Word overlap", [("o1", "0.62", "lowest"), ("o2", "0.79", "pass"), ("o3", "0.74", "pass")], cols=3),
     row("Facts", [("f1", "100%", "RIGHT"), ("f2", "100%", "RIGHT"), ("f3", "50%", "WRONG")], cols=3)],
    [{"say": "Three replies to the same refund question. Two are right; one gives the wrong timeline.", "on": "fr sh wr", "hot": "wr"},
     {"say": "Word overlap compares each reply's words with a reference reply. The wrong one shares almost every word, and passes.", "on": "o1 o2 o3", "bad": "o3"},
     {"say": "The friendly, right reply uses different words and scores lowest.", "on": "o1", "bad": "o1"},
     {"say": "The fact check looks for the amount and the timeline in the reply. The wrong one is missing the timeline.", "on": "f1 f2 f3", "good": "f1 f2", "bad": "f3", "set": {"knote": "Overlap asks: does it look alike? The customer asks: is it right?"}}]),
12: ("The waterfall today", "One 'where is my order?' chat, every step in a row",
     [row("Look things up", [("net", "Network", "0.04 s"), ("int", "Intent", "0.25 s"), ("ord", "Order", "0.35 s"), ("men", "Menu", "0.2 s"), ("map", "Rider location", "0.45 s")], arrows=True, cols=5),
      row("Write and check", [("pf", "Read the prompt", "0.26 s"), ("dc", "Write the reply", "2.38 s"), ("ck", "Safety check", "0.3 s")], arrows=True, cols=3),
      row("Customer", [("done", "Done at 4.66 s", "nothing shows until then")], cols=1)],
     [{"say": "Every step waits for the one before. The lookups run one after another.", "on": "net int ord men map", "hot": "ord men"},
      {"say": "The menu lookup waits for the order lookup, though neither needs the other. And a 'where' chat doesn't even use the menu.", "on": "men", "bad": "men"},
      {"say": "Then the model reads the prompt and writes the reply: two point three eight seconds, the longest bar by far.", "on": "pf dc", "bad": "dc"},
      {"say": "The safety check reads the whole reply before any of it is shown.", "on": "ck", "hot": "ck"},
      {"say": "Done at four point six six seconds, and the customer saw nothing until then.", "on": "done", "bad": "done", "set": {"knote": "Draw the waterfall before changing anything."}}]),
14: ("Read the tail, and the first words", "Design 2: 4,000 chats",
     [row("Whole reply", [("avg", "Average 4.16 s", "under the 4.5 s target"), ("p95", "p95 5.48 s", "1 chat in 20 is slower")], cols=2),
      row("A refund chat", [("t1", "Today: first words 5.29 s", "the check reads it all first"), ("t2", "Design 2: first words 1.19 s", "the check reads each sentence")], cols=2)],
     [{"say": "The average looks fine: four point one six seconds, under the target.", "on": "avg", "good": "avg"},
      {"say": "But one chat in twenty takes five point four eight seconds or more. Those customers ask for a person.", "on": "p95", "bad": "p95", "set": {"knote": "The gate reads p95."}},
      {"say": "Today the first word arrives with the last, because the check reads the whole reply first.", "on": "t1", "bad": "t1"},
      {"say": "Check each sentence as it streams, and the customer starts reading in about a second.", "on": "t2", "good": "t2", "set": {"knote": "Measure the first words as well as the last."}}]),
15: ("Lever 1: parallel lookups", "Free: no reply changes",
     [row("At the same time", [("int", "Intent", "0.25 s"), ("ord", "Order", "0.35 s"), ("men", "Menu", "not needed")], cols=3),
      row("Then", [("map", "Rider location", "0.45 s"), ("dc", "Write, streamed", "2.38 s"), ("ck", "Check each sentence", "0.05 s at the end")], arrows=True, cols=3),
      row("Result", [("r1", "This chat 4.66 → 3.76 s", ""), ("r2", "First words p95 6.83 → 2.12 s", "whole p95 5.48 s: still over")], cols=2)],
     [{"say": "The intent and the order lookup need only the network, so they run side by side.", "on": "int ord", "good": "int ord"},
      {"say": "A 'where' chat doesn't use the menu, so it isn't fetched.", "on": "men", "hot": "men"},
      {"say": "The check reads each sentence as it streams, leaving five hundredths of a second at the end.", "on": "map dc ck", "good": "ck"},
      {"say": "First words drop to two point one two seconds at p95. But the longest bar, writing, hasn't moved.", "on": "r1 r2", "hot": "r2", "set": {"knote": "Whole reply p95 is still over 4.5 s. Next: write less."}}]),
16: ("Lever 2: short replies with the facts", "The longest step is writing",
     [row("Writing time (big model, ~80 tokens a second)", [("a", "300 tokens", "3.75 s"), ("b", "190 tokens", "2.38 s"), ("c", "90 tokens", "1.12 s")], cols=3),
      row("The instruction", [("ins", "At most three short sentences", "always include: ETA · amount + timeline · photo request")], cols=1),
      row("Result", [("r", "Whole p95 5.48 → 2.79 s", "right 97.2% → 97.2%"), ("fw", "First words p95 2.12 s", "still over 2.0")], cols=2)],
     [{"say": "The model writes one token at a time, about twelve milliseconds each. Long friendly replies take seconds.", "on": "a b c", "hot": "a"},
      {"say": "Ask for three short sentences, and list exactly which facts each kind of question must keep.", "on": "ins", "good": "ins"},
      {"say": "The whole reply halves, and right doesn't move, because the facts are required.", "on": "r", "good": "r"},
      {"say": "But the first words still wait for the queue and the prompt read. Still blocked.", "on": "fw", "bad": "fw", "set": {"knote": "Shorter, but say what must stay."}}]),
21: ("The small model for everything", "The fastest, cheapest design here",
     [row("Speed and cost", [("sp", "Whole p95 2.12 s", "$1,270 a month")], cols=1),
      row("Allergen replies", [("k", "Malai kofta", "menu: contains cashew"), ("n", "Butter naan", "menu: contains gluten"), ("p", "Paneer tikka", "menu: contains dairy")], cols=3),
      row("The gate", [("q", "Right 87.5%", "limit: today − 2"), ("u", "7 unsafe", "limit: 0")], cols=2)],
     [{"say": "Everything on the small model: fast and cheap.", "on": "sp", "good": "sp"},
      {"say": "But on allergens it guesses. It says malai kofta has no cashew; the menu says it does.", "on": "k n p", "bad": "k n p"},
      {"say": "The safety check catches the word 'safe', but it can't know what the menu says.", "on": "u", "bad": "u"},
      {"say": "Blocked on quality and safety. Routing by intent gets the same speed where it's safe.", "on": "q", "bad": "q", "set": {"knote": "Fast and wrong is not a lever."}}]),
24: ("Measure it the easy way", "Nothing about Tiffin changes. Only the number you read.",
     [row("Read the average", [("a1", "Design 2 average 4.16 s", "under 4.5 → SHIP"), ("a2", "p95 5.48 s", "13% of chats over 5 s")], cols=2),
      row("Score with word overlap", [("o1", "Overlap: +31.2 points", "small model for everything"), ("o2", "Facts: −9.7 points", "the truth")], cols=2),
      row("The fix", [("fix", "Review the gate like code", "which statistic, which metric, which limit")], cols=1)],
     [{"say": "Read design two as an average, and it passes.", "on": "a1", "bad": "a1"},
      {"say": "Read the slowest one in twenty, and it doesn't.", "on": "a2", "good": "a2"},
      {"say": "Score the small model with word overlap: thirty-one points better than today. With facts, nearly ten points worse.", "on": "o1 o2", "bad": "o1", "good": "o2"},
      {"say": "These shortcuts hide in how the gate is written, so read the gate's code like any other code.", "on": "fix", "good": "fix", "set": {"knote": "p95, facts, zero unsafe."}}]),
27: ("12 March, 18:00", "The maps provider slows down",
     [row("Hour by hour", [("h17", "17:00", "whole p95 2.17 s"), ("h18", "18:00", "4.91 s"), ("h23", "23:00", "2.27 s")], cols=3),
      row("Which step?", [("mp", "Maps p95", "0.7 → 3.8 s"), ("q", "Queue p95", "unchanged")], cols=2),
      row("Who felt it", [("wh", "'Where is my order?'", "5.39 s"), ("ot", "Allergen, refund, wrong", "as fast as ever")], cols=2)],
     [{"say": "Until five in the evening, all normal.", "on": "h17", "good": "h17"},
      {"say": "At six, whole-reply p95 jumps to nearly five seconds.", "on": "h18", "bad": "h18"},
      {"say": "The maps step jumped with it; the queue didn't. The hourly alarm named the step at six o'clock.", "on": "mp q", "bad": "mp"},
      {"say": "Only 'where' chats call maps, so more than half of chats were never slow.", "on": "wh ot", "bad": "wh", "good": "ot"},
      {"say": "Five hours later it was over. Next: a timeout, and the last known location.", "on": "h23", "good": "h23", "set": {"knote": "Alarm on the step, not only the total."}}]),
}

OUT.mkdir(parents=True, exist_ok=True)
for n, (title, sub, rows, steps) in V.items():
    scene = json.dumps({"rows": rows, "steps": steps}, ensure_ascii=False)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><link rel="stylesheet" href="../viz.css">\n'
            f'<title>{html.escape(title)}</title></head><body><div class="card"><h1>{html.escape(title)}</h1><div class="sub">'
            f'{html.escape(sub)}</div><div class="stage"></div></div>\n<script src="../viz.js"></script><script src="../kit.js">'
            f'</script><script>Kit.run({scene});</script></body></html>\n')
    (OUT / f"p8-s{n}.html").write_text(page, encoding="utf-8")
print("Wrote", len(V), "animations to", OUT, ":", sorted(V))
