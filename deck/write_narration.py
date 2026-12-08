# What: write Project 1 narration (full + simple) as site JSON. Why: the slide player reads these.
import json, os, sys  # What: stdlib only.
sys.path.insert(0, os.path.dirname(__file__))  # Why: import sibling narration modules.
from narration_p01_full import FULL  # What: full narration dict.
from narration_p01_simple import SIMPLE  # What: simple narration dict.
site = sys.argv[1] if len(sys.argv) > 1 else "/home/user/aibuilderlabs-site"  # What: site root.
full = {str(k): v for k, v in sorted(FULL.items())}  # What: "n" -> text.
simple = {str(k): {"say": s, "map": [list(p) for p in m]} for k, (s, m) in sorted(SIMPLE.items())}  # What: "n" -> {say, map}.
for sub, data in (("narration", full), ("narration-simple", simple)):  # What: write both files.
    p = os.path.join(site, "content", sub, "fde-invoice-mountain.json")  # What: output path.
    json.dump(data, open(p, "w"), ensure_ascii=False, indent=1)  # What: write JSON.
    print(p, len(data))  # What: report.
