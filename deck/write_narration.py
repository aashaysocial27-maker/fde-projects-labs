# What: write a project's narration (full + simple) as site JSON. Why: the slide player reads these.
# Use: python deck/write_narration.py [project number] [site root]   (default: every project that has narration)
import importlib, json, os, sys  # What: stdlib only.
sys.path.insert(0, os.path.dirname(__file__))  # Why: import sibling narration modules.
SLUGS = {1: "invoice-mountain", 2: "ask-anything", 3: "talk-to-the-1998-database", 4: "refunds-without-regret",
         5: "prove-it-before-you-ship-it", 6: "halve-the-ai-bill",
         7: "nothing-leaves-the-building", 8: "is-it-good-and-is-it-fast"}  # What: project -> site slug. Why: file names in content/.
args = sys.argv[1:]  # What: optional project number and site root.
site = next((a for a in args if not a.isdigit()), "/home/user/aibuilderlabs-site")  # What: site root.
nums = [int(a) for a in args if a.isdigit()] or sorted(SLUGS)  # What: which projects to write.
for n in nums:  # What: one project at a time.
    full = importlib.import_module(f"narration_p{n:02d}_full").FULL  # What: full narration dict.
    simple = importlib.import_module(f"narration_p{n:02d}_simple").SIMPLE  # What: simple narration dict.
    data = {"narration": {str(k): v for k, v in sorted(full.items())},  # What: "n" -> text.
            "narration-simple": {str(k): {"say": s, "map": [list(p) for p in m]} for k, (s, m) in sorted(simple.items())}}
    for sub, d in data.items():  # What: write both files.
        p = os.path.join(site, "content", sub, f"fde-{SLUGS[n]}.json")  # What: output path.
        json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)  # What: write JSON.
        print(p, len(d))  # What: report.
