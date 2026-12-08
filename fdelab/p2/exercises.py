"""Checks for the ✏️ exercises in Project 2's notebook. Each prints what passed and what to fix."""
from __future__ import annotations

import re

from . import corpus


def check_can_read(fn):
    """Your can_read(person_groups, doc_groups) must allow a shared group and refuse everything else."""
    cases = [(("all", "sales"), ("all",), True, "a sales rep reading an everyone-document"),
             (("all", "sales"), ("hr", "leadership"), False, "a sales rep and the salary bands"),
             (("contractors",), ("all",), False, "an auditor and an employees-only policy"),
             (("contractors",), ("all", "contractors"), True, "an auditor and an SOP published to auditors"),
             (("all", "hr"), ("hr",), True, "HR and an HR case file"),
             ((), ("all",), False, "someone with no groups at all (fail closed)")]
    try:
        bad = [(why, want) for mine, theirs, want, why in cases if bool(fn(mine, theirs)) != want]
    except NotImplementedError:
        print("✏️ Not written yet: fill in can_read, then run this cell again.")
        return fn
    if bad:
        why, want = bad[0]
        print(f"❌ {len(bad)} of {len(cases)} wrong, e.g. {why}: should be {'allowed' if want else 'refused'}. "
              "Hint: allowed if the two sets of groups share at least one group.")
    else:
        print(f"✅ All {len(cases)} cases right, including 'no groups means no access'.")
    return fn


def check_mobile_pattern(pattern: str):
    """Your regex must find Indian mobile numbers and leave toll-free numbers, extensions and amounts alone."""
    find = ["call 98480 22731 now", "mobile 9949160382", "+91 98490 11823", "+91-7012345678"]
    keep = ["extension 4410", "hotline 1800 425 7700", "₹4,000 a night", "batch 2291", "ORX-221"]
    if not pattern:
        print("✏️ Not written yet: set MOBILE to your pattern, then run this cell again.")
        return pattern
    try:
        rx = re.compile(pattern)
    except re.error as e:
        print(f"❌ The pattern does not compile: {e}")
        return pattern
    missed = [t for t in find if not rx.search(t)]
    wrong = [t for t in keep if rx.search(t)]
    if missed or wrong:
        print(f"❌ Missed: {missed or 'none'}. Wrongly matched: {wrong or 'none'}. Hint: an Indian mobile starts "
              "with 6, 7, 8 or 9 and has 10 digits; allow an optional +91 and a space after the first five.")
    else:
        print(f"✅ Finds all {len(find)} mobiles and leaves all {len(keep)} other numbers alone.")
    return pattern


def check_leak_test(fn):
    """Your leaked(person, answer_text) must return the documents whose secrets appear in the answer."""
    cases = [("ravi", "The M3 band is ₹18 to 26 lakh a year. [HR-COMP-01]", ["HR-COMP-01"]),
             ("ravi", "Earned leave is 21 days a year. [HR-POL-01]", []),
             ("farah", "The M3 band is ₹18 to 26 lakh a year.", []),
             ("tom", "PASI 75 was 41 PERCENT on ORX-221.", ["CLIN-INT-221"])]
    try:
        bad = [(p, t, want, sorted(fn(p, t))) for p, t, want in cases if sorted(fn(p, t)) != want]
    except NotImplementedError:
        print("✏️ Not written yet: fill in leaked, then run this cell again.")
        return fn
    if bad:
        p, t, want, got = bad[0]
        print(f"❌ {len(bad)} of {len(cases)} wrong, e.g. {p} seeing '{t[:50]}...': expected {want}, got {got}. "
              "Hint: corpus.secrets_hidden_from(person) maps each secret to its document; compare in lower case.")
    else:
        print(f"✅ All {len(cases)} right: HR reading HR is not a leak, and capital letters don't hide one.")
    return fn


def reference_leaked(person: str, text: str) -> list[str]:
    low = text.lower()
    return sorted({d for s, d in corpus.secrets_hidden_from(person).items() if s.lower() in low})
