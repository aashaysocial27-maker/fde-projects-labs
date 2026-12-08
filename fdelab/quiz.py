"""Quick checks per project, marked in the notebook. Answers with explanations: docs/quiz_answers.md."""
from __future__ import annotations

QUIZ = {
    1: [
        ("Saraswati's CFO asks for '99% accuracy'. What should you agree instead?",
         ["99% field accuracy, measured on our test set", "Targets they can see: share of invoices with no person, "
          "escaped errors per 1,000, cost per invoice, and turnaround", "Whatever the model card says",
          "No numbers until it's live"], "b",
         "Accuracy hides where the errors go. Escaped errors (auto-approved and wrong) are what costs them money."),
        ("A scanned PDF arrives. Why does the regex template get nothing from it?",
         ["The regex is wrong", "A scan is only pixels: there is no text layer to match", "Scans are encrypted",
          "Regex can't read rupees"], "b", "That's why the pipeline reads page images with a vision model."),
        ("The printed total is ₹90 more than lines + tax. What should the model output?",
         ["The correct total it computed", "The printed total, exactly: the checks flag the mismatch and a person "
          "decides", "null", "The average"], "b", "Copy, never compute. A model that 'fixes' totals hides the "
                                                   "supplier's mistake."),
        ("Haiku reading once let 2 errors through at every threshold. What fixed it?",
         ["A higher threshold", "A second, independent reading: disagreements lower confidence", "A longer prompt",
          "Opus"], "b", "A threshold can only use signals you have. A misread that passes every check needs a new "
                        "signal, such as a second reading."),
        ("The cascade sends only doubtful invoices to Sonnet. Why is it cheaper than Sonnet on everything?",
         ["Sonnet is cheaper in batches", "Most invoices are easy: two Haiku readings cost a tenth of one Sonnet "
          "reading, and only the hard ones pay for Sonnet", "Haiku is more accurate", "It skips the checks"], "b",
         "About ₹0.49 an invoice, against ₹0.93 for Sonnet on everything, with the same zero escapes."),
        ("In September one supplier's auto rate fell from 74% to 14%. What most likely happened?",
         ["The model got worse", "The supplier changed its invoice design", "The rupee fell", "DuckDB is wrong"], "b",
         "The drift alarm compares each supplier with its own history: re-test that supplier's layout, then fix."),
        ("Nobody looks at 73% of invoices. How do you keep proving it's still right?",
         ["Trust the test set from the pilot", "Audit a random sample of auto-approved invoices every month and "
          "report the escaped-error rate with its range", "Ask the model how confident it was",
          "Wait for complaints"], "b", "0.5% is about 3,600 invoices a year at this volume: two hours a week."),
    ],
}

# The questions above are written with the right answer as b; this spreads the right answers over a-d.
_SPREAD = {1: "bacdacb"}
for _p, _letters in _SPREAD.items():
    for _i, _want in enumerate(_letters):
        _q, _opts, _ans, _why = QUIZ[_p][_i]
        _opts = list(_opts)
        _right = _opts.pop(ord(_ans) - 97)
        _opts.insert(ord(_want) - 97, _right)
        QUIZ[_p][_i] = (_q, _opts, _want, _why)


def show(project: int) -> None:
    print(f'Quick check · Project {project}: answer with letters, e.g. quiz.check({project}, "b a c ...")\n')
    for i, (q, opts, _, _) in enumerate(QUIZ[project], 1):
        print(f"{i}. {q}")
        for letter, o in zip("abcd", opts):
            print(f"   {letter}) {o}")
        print()


def answers(project: int) -> str:
    return " ".join(a for _, _, a, _ in QUIZ[project])


def check(project: int, given: str) -> int:
    g = given.replace(",", " ").split()
    if not g:
        print(f'Type your answers first, e.g. quiz.check({project}, "b a c")')
        return 0
    right = 0
    for i, (q, opts, ans, why) in enumerate(QUIZ[project]):
        mine = g[i].lower() if i < len(g) else "-"
        ok = mine == ans
        right += ok
        print(f"{'✅' if ok else '❌'} {i + 1}. {'right' if ok else f'you said {mine}; the answer is {ans}) {opts[ord(ans) - 97]}'}"
              f"\n   {why}")
    print(f"\n{right}/{len(QUIZ[project])}")
    return right


def markdown(with_answers: bool) -> str:
    out = ["# Quick checks: answers and explanations" if with_answers else "# Quick checks", ""]
    for p, qs in QUIZ.items():
        out += [f"## Project {p}", ""]
        for i, (q, opts, ans, why) in enumerate(qs, 1):
            out.append(f"{i}. {q}")
            if with_answers:
                out += [f"   **{ans}) {opts[ord(ans) - 97]}**. {why}", ""]
            else:
                out += [f"   - {letter}) {o}" for letter, o in zip("abcd", opts)] + [""]
    return "\n".join(out)
