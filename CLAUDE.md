# Standing rules (from the owner)

- Commit as: `git -c user.name="aashaysocial27-maker" -c user.email="357406235+aashaysocial27-maker@users.noreply.github.com" commit`
- End every commit message with:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01QwPgkKSKKkg6Zyo9xzKgBj
  ```
- No model names or IDs in commits, code comments or anything pushed. No pull requests unless asked. Never commit secrets.
- Push straight to `main`, retrying network errors with backoff. Commit and push in small steps.
- Never ask for credentials in the session. Supabase uploads and Cloud Run deploys are the owner's steps:
  prepare bundles (`scripts/build_spaces.py --cloudrun-zip --only <tracks>`, `scripts/build_labs.py`) and give simple steps.
- Keep the owner's personal details out of anything sent to outside services.
- Clients, people and data in the projects are invented; say so on the slides and in the playground.
- Other creators' screenshots are for inspiration only; never copy their content.

# This repo: FDE Projects (Track 8)

- Project N lives in `fdelab/pN/`, notebook source `tools/nblabs/projectNN.py`, deck `deck/pNN.py` (+ `narration_pNN_full.py`,
  `narration_pNN_simple.py`, `visuals_pNN.py`, `write_narration.py`), portfolio kit `docs/portfolio/pNN_<slug>.md`.
- Project 1 (The Invoice Mountain) is the template for every later project: same parts, same checks.
- Every code line in a notebook has a What/Why comment: `python tools/check_comments.py projectNN` must pass.
- Check before pushing: `python tools/build_notebooks.py && python tools/check_comments.py projectNN && pytest -q &&
  LLMLAB_OFFLINE=1 LLMLAB_NO_LAUNCH=1 python tools/run_notebooks.py`.
- Each project has its own separate playground (`fdelab/pN/playground.py` or `fdelab/playground_pN.py`), deployed as its own
  Cloud Run service by the owner.
