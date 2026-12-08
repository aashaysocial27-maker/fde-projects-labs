"""Shared pieces for the notebook sources."""
from __future__ import annotations

OWNER_REPO = "aashaysocial27-maker/fde-projects-labs"
REPO_URL = f"https://github.com/{OWNER_REPO}.git"

SETUP = f'''# Setup: run this cell first. It finds (or downloads) the course code and your API keys.

import os, sys, subprocess, pathlib   # What: Python's tools for files, folders and running commands. Why: the same setup must work in Colab and on a laptop.

REPO_URL = "{REPO_URL}"   # What: Where the course code lives. Why: Colab starts empty, so it needs to know where to fetch it.
KIT_URL = ""          # aibuilderlabs.in fills this in when you download the notebook from the site
# What: A download link for the course kit. Why: learners who get the notebook from the site download the code from there.

def _find_root():
    # What: Look for the course folder here or in any folder above. Why: on a laptop the notebook sits inside it.
    here = pathlib.Path.cwd()   # What: Start from the notebook's own folder. Why: the most likely place.
    for p in [here, *here.parents]:
        # What: Check this folder, then each one above it. Why: the notebook may be a folder or two down.
        if (p / "fdelab" / "__init__.py").exists():
            # What: The course folder is the one holding the fdelab code. Why: every copy of the course has it.
            return p

ROOT = _find_root()   # What: Find the course folder. Why: if it's already here, nothing needs downloading.
if ROOT is None:                                   # opened in Colab straight from GitHub or the site
    # What: Not found, so we're in Colab. Why: then the code must be fetched before anything else can run.
    ROOT = pathlib.Path("/content/fde-projects-labs")   # What: A folder in Colab's workspace. Why: Colab keeps this session's files there.
    if not ROOT.exists() and KIT_URL:              # the course kit, from the link in this notebook
        # What: Download the kit from the site's link. Why: it always matches the notebook you downloaded.
        import io, urllib.request, zipfile   # What: Tools to download and unzip. Why: the kit is one zip file.
        zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(KIT_URL).read())).extractall(ROOT)
        # What: Download the kit and unzip it into the course folder. Why: one download brings all the code and invoices.
    elif not ROOT.exists():
        # What: No kit link: copy the code from GitHub instead. Why: so the notebook also works opened from GitHub.
        subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(ROOT)], check=True)
os.chdir(ROOT)   # What: Move into the course folder. Why: the code finds the invoices and settings from there.
sys.path.insert(0, str(ROOT))   # What: Tell Python where the course code is. Why: so "from fdelab import ..." works.
if "google.colab" in sys.modules:
    # What: In Colab, install the packages the project needs. Why: Colab starts fresh every session.
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True)

import pandas as pd   # What: pandas, the table tool. Why: most results here are tables you compare at a glance.
pd.set_option("display.max_colwidth", 120)   # What: Show longer text in table cells. Why: reasons and notes are easier to read whole.
pd.set_option("display.width", 200)   # What: Use the notebook's full width for tables. Why: fewer wrapped columns.

from llmlab import keys, providers   # What: The course's key and spending helpers. Why: they find your Claude key and cap what you spend.
keys.load_all()            # Claude key from Colab Secrets (CLAUDE_API_KEY or ANTHROPIC_API_KEY); none is fine
# What: Load your Claude key if you saved one in Colab Secrets. Why: with a key the real model reads the invoices; without one a labelled stand-in does.
print("Claude key found: real model calls." if keys.has("claude") else "No Claude key: the simulated model answers (labelled 'simulated').")
# What: Say which mode is on. Why: you should always know whether the numbers come from the real model.
print(f"Real API calls stop once this session spends ${{providers.budget():.2f}}; change it with providers.set_budget(5).")
# What: Show the spending cap. Why: a loop over 60 invoices with a big model must never surprise you on the bill.
'''


def md(text):
    return ("md", text.strip("\n"))


def code(solution, student=None):
    return ("code", solution.strip("\n"), None if student is None else student.strip("\n"))


def colab_badge(nb_name: str) -> str:
    url = f"https://colab.research.google.com/github/{OWNER_REPO}/blob/main/notebooks/{nb_name}.ipynb"
    return f"[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)]({url})"


def quick_check(project: int) -> list:
    return [md(f"## Quick check\n\nSeven questions. Answer with letters, e.g. `quiz.check({project}, \"a b c d a b c\")`."),
            code(f'''from fdelab import quiz   # What: Load the quiz. Why: seven quick questions show whether the key ideas stuck.
quiz.show({project})   # What: Print the questions. Why: answer them before you look at the solutions.'''),
            code(f'''quiz.check({project}, quiz.answers({project}))   # What: Mark the right answers. Why: each comes with its explanation.''',
                 f'''quiz.check({project}, "")   # ✏️ your answers, e.g. "a b c d a b c"
# What: Mark your answers. Why: each one comes back with an explanation.''')]


def playground(tab: str, what: str, module: str = "fdelab.playground", name: str = "FDE Projects Playground",
               team: str = "the client's ops team") -> list:
    return [md(f"""
## See it in the playground

The **{name}** shows this project with buttons instead of code: open the **{tab}** tab. {what}
In Colab the cell prints a public link you can send to {team} (it works while this notebook runs).
"""), code(f'''from {module} import launch   # What: Load the playground. Why: show the pipeline to people who don't code.
app = launch()   # What: Start it. Why: in Colab it prints a link you can share for this session.
# To stop the app when you're done, run: app.close()''')]
