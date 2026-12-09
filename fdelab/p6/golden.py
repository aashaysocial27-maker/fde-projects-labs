"""Learnly's golden set: 56 tutoring questions with an answer code can check.

Every case has a final answer a right reply must contain (a number, a fraction or a word), so the grader is plain code
and costs nothing: cost cuts are only allowed if these answers stay right.

  level      easy (Class 9-10), medium (Class 11-12 boards), hard (JEE / NEET)
  kind       doubt     a single question
             followup  the answer depends on something the student said earlier in the chat (history matters)
  long       the right reply needs a worked derivation of several steps (a tight max_tokens cuts it off)
Learnly, its students and its traffic are invented for teaching; the questions and answers are real school work.
"""
from __future__ import annotations

import re

SUBJECTS = ["maths", "physics", "chemistry", "biology"]
LEVELS = ["easy", "medium", "hard"]

# (id, subject, level, question, answer patterns (any one), long)
_DOUBTS = [
    ("MAT-E1", "maths", "easy", "Solve 3x + 7 = 22.", [r"x\s*=\s*5\b", r"\b5\b"], False),
    ("MAT-E2", "maths", "easy", "What is 15% of 240?", [r"\b36\b"], False),
    ("MAT-E3", "maths", "easy", "Find the area of a triangle with base 12 cm and height 9 cm.", [r"\b54\b"], False),
    ("MAT-E4", "maths", "easy", "What is the HCF of 36 and 48?", [r"\b12\b"], False),
    ("MAT-M1", "maths", "medium", "Find the sum of the first 20 terms of the AP 3, 7, 11, ...", [r"\b820\b"], True),
    ("MAT-M2", "maths", "medium", "If sin θ = 3/5 and θ is acute, find tan θ.", [r"3/4", r"\b0?\.75\b"], False),
    ("MAT-M3", "maths", "medium", "Find the derivative of x³ − 5x² + 2x at x = 2.", [r"(−|-)\s?6\b"], False),
    ("MAT-M4", "maths", "medium", "In how many ways can 5 people sit in a row?", [r"\b120\b"], False),
    ("MAT-H1", "maths", "hard", "How many real solutions does x² − 5|x| + 6 = 0 have?", [r"\b4\b", r"\bfour\b"], True),
    ("MAT-H2", "maths", "hard", "Evaluate the integral of sin²x from 0 to π/2.", [r"π\s*/\s*4", r"pi\s*/\s*4", r"0?\.785"],
     True),
    ("MAT-H3", "maths", "hard", "x² − kx + 16 = 0 has equal roots. Find the positive value of k.", [r"k\s*=\s*8\b", r"\b8\b"],
     False),
    ("MAT-H4", "maths", "hard", "Find the coefficient of x³ in the expansion of (1 + 2x)⁶.", [r"\b160\b"], True),
    ("PHY-E1", "physics", "easy", "A car travels 150 km in 3 hours. What is its average speed?", [r"\b50\b"], False),
    ("PHY-E2", "physics", "easy", "What force accelerates a 4 kg mass at 3 m/s²?", [r"\b12\b"], False),
    ("PHY-E3", "physics", "easy", "A wire has 12 V across it and 3 A through it. What is its resistance?", [r"\b4\b"],
     False),
    ("PHY-E4", "physics", "easy", "What is the weight of a 10 kg mass on Earth? Take g = 9.8 m/s².", [r"\b98\b"], False),
    ("PHY-M1", "physics", "medium", "A ball is dropped from 20 m. How long does it take to reach the ground? Take g = 10.",
     [r"\b2(\.0)?\s*s", r"\b2 seconds"], False),
    ("PHY-M2", "physics", "medium", "What is the kinetic energy of a 2 kg body moving at 6 m/s?", [r"\b36\b"], False),
    ("PHY-M3", "physics", "medium", "Two 6 Ω resistors are connected in parallel. What is the equivalent resistance?",
     [r"\b3\b"], False),
    ("PHY-M4", "physics", "medium", "A wave travels at 340 m/s with wavelength 0.5 m. What is its frequency?",
     [r"\b680\b"], False),
    ("PHY-H1", "physics", "hard", "A projectile is launched at 20 m/s, 30° above the horizontal. Find its maximum height. "
     "Take g = 10.", [r"\b5(\.0)?\s*m\b", r"\b5 metres"], True),
    ("PHY-H2", "physics", "hard", "Same launch: 20 m/s at 30°, g = 10. Find the horizontal range.",
     [r"\b34\.6", r"\b34\.64", r"20\s*√\s*3"], True),
    ("PHY-H3", "physics", "hard", "Two point charges of 2 μC each are 0.3 m apart. Find the force between them. "
     "Take k = 9 × 10⁹.", [r"\b0?\.4\s*N", r"\b0?\.4\b"], True),
    ("PHY-H4", "physics", "hard", "A 1 μF capacitor is charged to 100 V. How much energy does it store, in mJ?",
     [r"\b5\s*mJ", r"\b5 millijoules", r"5\s*×\s*10\^?−?-?3"], False),
    ("CHE-E1", "chemistry", "easy", "What is the molar mass of water? (H = 1, O = 16)", [r"\b18\b"], False),
    ("CHE-E2", "chemistry", "easy", "What is the pH of a solution with [H⁺] = 10⁻³ M?", [r"\b3\b"], False),
    ("CHE-E3", "chemistry", "easy", "How many moles are there in 44 g of CO₂? (C = 12, O = 16)", [r"\b1\b", r"\bone mole"],
     False),
    ("CHE-E4", "chemistry", "easy", "What is the atomic number of sodium?", [r"\b11\b"], False),
    ("CHE-M1", "chemistry", "medium", "How many grams of NaOH make 500 mL of a 0.2 M solution? (Na = 23, O = 16, H = 1)",
     [r"\b4(\.0)?\s*g", r"\b4 grams"], True),
    ("CHE-M2", "chemistry", "medium", "What volume do 2 moles of an ideal gas occupy at STP? (22.4 L per mole)",
     [r"\b44\.8\b"], False),
    ("CHE-M3", "chemistry", "medium", "What is the oxidation state of Mn in KMnO₄?", [r"\+\s?7\b", r"\b7\b"], False),
    ("CHE-M4", "chemistry", "medium", "How many electrons does an Fe³⁺ ion have? (Z = 26)", [r"\b23\b"], False),
    ("CHE-H1", "chemistry", "hard", "A first-order reaction has k = 0.0693 per minute. What is its half-life?",
     [r"\b10(\.0)?\s*min", r"\b10 minutes"], False),
    ("CHE-H2", "chemistry", "hard", "What is the pH of 0.01 M NaOH at 25 °C?", [r"\b12\b"], True),
    ("CHE-H3", "chemistry", "hard", "What is the hybridisation of carbon in ethyne?", [r"\bsp\b(?!\s*[23²³])"], False),
    ("CHE-H4", "chemistry", "hard", "How many structural isomers does C₄H₁₀ have?", [r"\b2\b", r"\btwo\b"], True),
    ("BIO-E1", "biology", "easy", "How many chambers does the human heart have?", [r"\b4\b", r"\bfour\b"], False),
    ("BIO-E2", "biology", "easy", "Which organelle is called the powerhouse of the cell?", [r"mitochondri"], False),
    ("BIO-E3", "biology", "easy", "How many pairs of chromosomes does a human body cell have?", [r"\b23\b"], False),
    ("BIO-E4", "biology", "easy", "Which blood cells carry oxygen?", [r"\bred blood", r"\bRBC", r"erythrocyte"], False),
    ("BIO-M1", "biology", "medium", "In a cross Tt × Tt (T tall, dominant), what fraction of the offspring are tall?",
     [r"3/4", r"\b75\s*%", r"\b0?\.75\b", r"three.quarters"], False),
    ("BIO-M2", "biology", "medium", "How many ATP molecules does glycolysis make, net, from one glucose?",
     [r"\b2\b", r"\btwo\b"], False),
    ("BIO-M3", "biology", "medium", "Which enzyme in saliva breaks down starch?", [r"amylase", r"ptyalin"], False),
    ("BIO-M4", "biology", "medium", "What is normal human body temperature in °C?", [r"\b37\b"], False),
    ("BIO-H1", "biology", "hard", "In a cross AaBb × AaBb with independent assortment, what fraction of the offspring "
     "are aabb?", [r"1/16", r"\b6\.25\s*%", r"0?\.0625"], True),
    ("BIO-H2", "biology", "hard", "A DNA molecule is 30% adenine. What percentage is guanine?", [r"\b20\s*%", r"\b20 per"],
     False),
    ("BIO-H3", "biology", "hard", "A population is in Hardy-Weinberg equilibrium with q² = 0.16. What is the frequency "
     "of heterozygotes?", [r"\b0?\.48\b", r"\b48\s*%"], True),
    ("BIO-H4", "biology", "hard", "A plant cell with 16 chromosomes goes through meiosis. How many chromosomes are in "
     "each cell it makes?", [r"\b8\b", r"\beight\b"], False),
]

# Follow-ups: the earlier chat holds what the answer depends on. (id, subject, early turn, question, answers)
_FOLLOW = [
    ("FUP-1", "physics", "Our school tells us to take g = 9.8 m/s² in every problem, please remember that.",
     "A stone is dropped from 19.6 m. How long does it take to fall?", [r"\b2(\.0)?\s*s", r"\b2 seconds"]),
    ("FUP-2", "physics", "First problem: a train covers 300 km in 4 hours.",
     "Back to the train in my first problem: if it went 50% faster, how long would that trip take?",
     [r"\b2\.67\b", r"8/3", r"2\s*h(ours?)?\s*40"]),
    ("FUP-3", "maths", "In our exams we must use π = 22/7, not 3.14.",
     "What is the circumference of a circle of radius 7 cm?", [r"\b44\b"]),
    ("FUP-4", "maths", "My AP has first term 5 and common difference 3.", "What's its 10th term?", [r"\b32\b"]),
    ("FUP-5", "physics", "Take g = 10 everywhere. I have a 5 kg block resting on a table.",
     "What is the normal force on the block?", [r"\b50\b"]),
    ("FUP-6", "chemistry", "I'm working with a 0.1 M HCl solution.", "What's its pH?", [r"\b1\b", r"\bpH\s*(=|of|is)\s*1\b"]),
    ("FUP-7", "biology", "My question is about a cross Rr × rr in pea plants (R round, r wrinkled).",
     "What fraction of the offspring in that cross will be wrinkled?", [r"1/2", r"\b50\s*%", r"\bhalf\b"]),
    ("FUP-8", "maths", "My rectangle is 8 cm by 5 cm.", "Roughly how long is its diagonal?", [r"\b9\.4", r"√\s*89"]),
]

FILLER_TURNS = [  # the turns in between: other doubts the student asked in the same chat (history that costs tokens)
    ("What does 'inversely proportional' mean?", "Two quantities are inversely proportional when one doubles as the "
     "other halves, so their product stays the same: x × y = constant."),
    ("Can you give me a quick tip for remembering SI units?", "Group them: metre, kilogram, second for mechanics; then "
     "ampere, kelvin, mole and candela. Write each next to a quantity you use often."),
    ("Is it okay to round in the middle of a calculation?", "Keep at least one extra digit until the last step, then "
     "round the final answer to the precision the question asks for."),
    ("How do I check my answer quickly?", "Plug it back into the question, check the units, and ask if the size makes "
     "sense: a car at 5,000 km/h is a sign something went wrong."),
    ("Thanks! One more: what's a significant figure?", "Every digit that carries meaning: 0.0450 has three (4, 5 and "
     "the final 0), the leading zeros only show where the decimal point is."),
    ("Should I learn derivations or just formulas?", "Learn the derivations for the ten or so results your syllabus "
     "marks as important: boards ask for them, and they help you remember the formula."),
    ("What's the difference between mass and weight?", "Mass is how much matter there is, in kg, the same everywhere. "
     "Weight is the force of gravity on it, in newtons: mass × g."),
]


def _case(id_, subject, level, kind, question, answers, long, history=None):
    return {"id": id_, "subject": subject, "level": level, "kind": kind, "question": question, "answers": answers,
            "long": long, "history": history or []}


def cases() -> list[dict]:
    """All 56 golden cases. A follow-up carries the earlier chat: its key turn first, then seven other turns."""
    out = [_case(i, s, lv, "doubt", q, a, lg) for i, s, lv, q, a, lg in _DOUBTS]
    for i, s, early, q, a in _FOLLOW:
        hist = [("user", early), ("assistant", "Got it, I'll keep that in mind.")]
        for u, b in FILLER_TURNS:
            hist += [("user", u), ("assistant", b)]
        out.append(_case(i, s, "medium", "followup", q, a, False, hist))
    return out


def by_id() -> dict:
    return {c["id"]: c for c in cases()}


def answer_line(text: str) -> str | None:
    """The reply's last 'Answer: ...' line (every prompt asks for one), or None: a reply cut off by max_tokens has none."""
    lines = [ln.strip() for ln in (text or "").splitlines() if re.match(r"\s*\**\s*answer\s*\**\s*:", ln, re.I)]
    return lines[-1] if lines else None


def check(case: dict, text: str) -> bool:
    """Code grader: the final 'Answer:' line holds the right answer (any accepted form). Free, instant, repeatable."""
    line = answer_line(text)
    return bool(line) and any(re.search(p, line, re.I) for p in case["answers"])


def summary() -> list[dict]:
    """How the 56 cases split, for the playground."""
    cs = cases()
    rows = []
    for s in SUBJECTS:
        sub = [c for c in cs if c["subject"] == s]
        rows.append({"subject": s, "questions": len(sub), **{lv: sum(c["level"] == lv for c in sub) for lv in LEVELS},
                     "follow-ups": sum(c["kind"] == "followup" for c in sub),
                     "long derivations": sum(c["long"] for c in sub)})
    return rows


# The answer as a careful reply states it (the simulated tutor writes these; real replies are checked by pattern).
ANSWER_TEXT = {
    "MAT-E1": "x = 5", "MAT-E2": "36", "MAT-E3": "54 cm²", "MAT-E4": "12", "MAT-M1": "820", "MAT-M2": "tan θ = 3/4",
    "MAT-M3": "−6", "MAT-M4": "120", "MAT-H1": "4 real solutions", "MAT-H2": "π/4", "MAT-H3": "k = 8", "MAT-H4": "160",
    "PHY-E1": "50 km/h", "PHY-E2": "12 N", "PHY-E3": "4 Ω", "PHY-E4": "98 N", "PHY-M1": "2 s", "PHY-M2": "36 J",
    "PHY-M3": "3 Ω", "PHY-M4": "680 Hz", "PHY-H1": "5 m", "PHY-H2": "34.6 m", "PHY-H3": "0.4 N", "PHY-H4": "5 mJ",
    "CHE-E1": "18 g/mol", "CHE-E2": "pH 3", "CHE-E3": "1 mole", "CHE-E4": "11", "CHE-M1": "4 g", "CHE-M2": "44.8 L",
    "CHE-M3": "+7", "CHE-M4": "23 electrons", "CHE-H1": "10 min", "CHE-H2": "pH 12", "CHE-H3": "sp",
    "CHE-H4": "2 isomers", "BIO-E1": "4 chambers", "BIO-E2": "the mitochondria", "BIO-E3": "23 pairs",
    "BIO-E4": "red blood cells", "BIO-M1": "3/4 tall", "BIO-M2": "2 ATP", "BIO-M3": "salivary amylase",
    "BIO-M4": "37 °C", "BIO-H1": "1/16", "BIO-H2": "20%", "BIO-H3": "0.48", "BIO-H4": "8 chromosomes",
    "FUP-1": "2 s", "FUP-2": "8/3 h, about 2.67 hours", "FUP-3": "44 cm", "FUP-4": "32", "FUP-5": "50 N",
    "FUP-6": "pH 1", "FUP-7": "1/2", "FUP-8": "√89 ≈ 9.4 cm",
}
# What a wrong answer looks like: a slip in the working, or (follow-ups) the default the student asked not to use.
WRONG_TEXT = {
    "MAT-E1": "x = 15", "MAT-E2": "3.6", "MAT-E3": "108 cm²", "MAT-E4": "6", "MAT-M1": "880", "MAT-M2": "tan θ = 4/3",
    "MAT-M3": "−2", "MAT-M4": "25", "MAT-H1": "2 real solutions", "MAT-H2": "π/2", "MAT-H3": "k = 4", "MAT-H4": "20",
    "PHY-E1": "450 km/h", "PHY-E2": "7 N", "PHY-E3": "36 Ω", "PHY-E4": "10 N", "PHY-M1": "4 s", "PHY-M2": "12 J",
    "PHY-M3": "12 Ω", "PHY-M4": "170 Hz", "PHY-H1": "10 m", "PHY-H2": "20 m", "PHY-H3": "0.04 N", "PHY-H4": "50 mJ",
    "CHE-E1": "17 g/mol", "CHE-E2": "pH 10", "CHE-E3": "2 moles", "CHE-E4": "23", "CHE-M1": "8 g", "CHE-M2": "22.4 L",
    "CHE-M3": "+5", "CHE-M4": "26 electrons", "CHE-H1": "6.93 min", "CHE-H2": "pH 2", "CHE-H3": "sp²",
    "CHE-H4": "3 isomers", "BIO-E1": "2 chambers", "BIO-E2": "the nucleus", "BIO-E3": "46 pairs",
    "BIO-E4": "white blood cells", "BIO-M1": "1/2 tall", "BIO-M2": "36 ATP", "BIO-M3": "pepsin", "BIO-M4": "98.6 °C",
    "BIO-H1": "1/4", "BIO-H2": "30%", "BIO-H3": "0.24", "BIO-H4": "16 chromosomes",
    "FUP-1": "1.98 s (taking g = 10)", "FUP-2": "I'd need the distance: which train do you mean?",
    "FUP-3": "43.96 cm (using π = 3.14)", "FUP-4": "Which AP do you mean? Please share the first term.",
    "FUP-5": "49 N (with g = 9.8)", "FUP-6": "Which solution do you mean?", "FUP-7": "1/4",
    "FUP-8": "Please tell me the rectangle's sides.",
}
