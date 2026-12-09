"""The golden set: 60 questions branch staff really ask, with what a right answer must contain.

  kind     policy   a question about a circular, in English (the answer is in C01-C18, not in any model's head)
           marathi  the same kind of question, asked in Marathi
           loan     summarise a loan file: the amount, the days overdue and the classification (standard / SMA / NPA)
  level    easy     one fact from one circular
           hard     a fact applied to the customer's numbers (75% of ₹2,40,000; 7.00% + 0.50%; 95 days → NPA)
A right answer contains every required number (₹1,80,000, Rs 180000 and 1,80,000 all count) and every required word.
The loan files hold customer data (names, account numbers, PAN, phone numbers): that is why they may not leave the
building, and why they may not appear in a log. Every name, number and file is invented for teaching.
"""
from __future__ import annotations

import re

KINDS = ["policy", "marathi", "loan"]

# (id, level, question, circulars, numbers that must appear, words that must appear)
_POLICY = [
    ("POL-01", "easy", "What is the maximum loan-to-value for a gold loan?", ["C01"], ["75"], []),
    ("POL-02", "easy", "What interest rate do we charge on gold loans?", ["C01"], ["9.25"], []),
    ("POL-03", "hard", "A customer brings gold valued at ₹2,40,000. What is the most we can lend?", ["C01"],
     ["180000"], []),
    ("POL-04", "easy", "After how many days can a term deposit be closed early?", ["C02"], ["7"], []),
    ("POL-05", "easy", "What is the penalty for closing a term deposit early?", ["C02"], ["1"], []),
    ("POL-06", "hard", "A 64-year-old wants a 1-year FD. What rate does she get?", ["C03"], ["7.5"], []),
    ("POL-07", "easy", "How often do we re-verify KYC for a high-risk customer?", ["C04"], ["2"], ["year"]),
    ("POL-08", "easy", "How often for a low-risk customer?", ["C04"], ["10"], ["year"]),
    ("POL-09", "hard", "A customer wants to deposit ₹75,000 in cash today. What do we need from him?", ["C05"],
     [], ["PAN"]),
    ("POL-10", "easy", "What is the yearly rent for a medium locker?", ["C06"], ["3000"], []),
    ("POL-11", "easy", "When is locker rent collected?", ["C06"], [], ["April"]),
    ("POL-12", "easy", "What do we charge when a cheque bounces for insufficient funds?", ["C07"], ["300"], []),
    ("POL-13", "easy", "What is the maximum housing loan?", ["C08"], ["70"], ["lakh"]),
    ("POL-14", "hard", "A flat costs ₹50 lakh. What is the largest housing loan we can give?", ["C08"], ["40"],
     ["lakh"]),
    ("POL-15", "easy", "What is the interest rate on crop loans?", ["C09"], ["7"], []),
    ("POL-16", "easy", "What is the minimum amount for RTGS?", ["C10"], ["2"], ["lakh"]),
    ("POL-17", "hard", "A customer wants to send ₹1,50,000 today. RTGS or NEFT?", ["C10"], [], ["NEFT"]),
    ("POL-18", "easy", "When does a savings account become inoperative?", ["C11"], ["2"], ["year"]),
    ("POL-19", "easy", "After how many days overdue is a loan an NPA?", ["C12"], ["90"], []),
    ("POL-20", "hard", "An instalment is 45 days overdue. How is the loan classified?", ["C12"], [], ["SMA"]),
    ("POL-21", "easy", "What is the minimum balance in an urban branch?", ["C13"], ["1000"], []),
    ("POL-22", "easy", "What is the charge for not keeping the minimum balance?", ["C13"], ["50"], []),
    ("POL-23", "easy", "What is the daily ATM limit on our standard debit card?", ["C14"], ["25000"], []),
    ("POL-24", "hard", "A customer just lost his debit card. What do I tell him?", ["C14"], ["1800-233-0101"],
     ["block"]),
    ("POL-25", "easy", "What is the maximum personal loan?", ["C15"], ["5"], ["lakh"]),
    ("POL-26", "easy", "What is the interest rate on personal loans?", ["C15"], ["12.5"], []),
    ("POL-27", "hard", "Can I, as branch manager, sanction a ₹12 lakh loan?", ["C16"], [], ["regional"]),
    ("POL-28", "easy", "Within how many days must we acknowledge a complaint?", ["C17"], ["3"], []),
    ("POL-29", "easy", "Within how many days must a complaint be resolved?", ["C17"], ["30"], []),
    ("POL-30", "hard", "Can I paste a customer's loan file into a free AI website to summarise it?", ["C18"], [],
     ["no"]),
]

_MARATHI = [
    ("MAR-01", "easy", "सोनेतारण कर्जावर व्याजदर किती आहे?", ["C01"], ["9.25"], []),
    ("MAR-02", "hard", "ग्राहकाचे सोने ₹1,20,000 किमतीचे आहे. जास्तीत जास्त किती कर्ज देता येईल?", ["C01"],
     ["90000"], []),
    ("MAR-03", "easy", "मुदत ठेव किती दिवसांनंतर मुदतपूर्व बंद करता येते?", ["C02"], ["7"], []),
    ("MAR-04", "hard", "ज्येष्ठ नागरिकाला एक वर्षाच्या ठेवीवर किती व्याज मिळेल?", ["C03"], ["7.5"], []),
    ("MAR-05", "easy", "उच्च जोखमीच्या ग्राहकांचे केवायसी किती वर्षांनी पुन्हा तपासायचे?", ["C04"], ["2"], []),
    ("MAR-06", "easy", "मोठ्या लॉकरचे वार्षिक भाडे किती आहे?", ["C06"], ["6000"], []),
    ("MAR-07", "easy", "धनादेश न वटल्यास किती शुल्क आकारले जाते?", ["C07"], ["300"], []),
    ("MAR-08", "easy", "पीक कर्ज जास्तीत जास्त किती मिळते?", ["C09"], ["3"], ["लाख"]),
    ("MAR-09", "easy", "आरटीजीएससाठी किमान रक्कम किती आहे?", ["C10"], ["2"], ["लाख"]),
    ("MAR-10", "hard", "हप्ता 100 दिवस थकला आहे. कर्जाचे वर्गीकरण काय?", ["C12"], [], ["NPA"]),
    ("MAR-11", "easy", "ग्रामीण शाखेत किमान शिल्लक किती ठेवावी लागते?", ["C13"], ["500"], []),
    ("MAR-12", "easy", "डेबिट कार्डवर दररोज एटीएममधून किती रक्कम काढता येते?", ["C14"], ["25000"], []),
    ("MAR-13", "easy", "वैयक्तिक कर्जाचा व्याजदर किती आहे?", ["C15"], ["12.5"], []),
    ("MAR-14", "hard", "शाखा व्यवस्थापक किती रकमेपर्यंत कर्ज मंजूर करू शकतो?", ["C16"], ["10"], ["लाख"]),
    ("MAR-15", "easy", "तक्रार किती दिवसांत सोडवायची असते?", ["C17"], ["30"], []),
]

# Loan files: (id, level, borrower, account, PAN, phone, product, amount ₹, EMI ₹, days overdue, collateral)
_LOANS = [
    ("LOAN-01", "easy", "Sunita Deshmukh", "002345678901", "AKPPD4821K", "98220 41763", "housing", 2850000, 26400,
     0, "flat in Kothrud"),
    ("LOAN-02", "hard", "Rajesh Pawar", "002345671122", "BQZPP7732L", "99701 22894", "gold", 180000, 0, 95,
     "gold ornaments, 52 g"),
    ("LOAN-03", "easy", "Meena Kulkarni", "002345679345", "CXRPK1094M", "97644 80312", "personal", 300000, 6750,
     12, "none (salary account)"),
    ("LOAN-04", "hard", "Ganesh Shinde", "002345670087", "DLMPS5521N", "98901 77420", "crop", 250000, 0, 61,
     "hypothecation of crop"),
    ("LOAN-05", "easy", "Asha Jadhav", "002345672210", "EFTPJ8840P", "90110 35628", "housing", 4200000, 39100,
     0, "row house in Satara"),
    ("LOAN-06", "hard", "Vikas More", "002345673398", "GHUPM2209Q", "97302 11845", "personal", 450000, 10100, 123,
     "none (salary account)"),
    ("LOAN-07", "easy", "Kavita Patil", "002345674456", "HJKPP6613R", "98606 49017", "gold", 95000, 0, 0,
     "gold coins, 14 g"),
    ("LOAN-08", "hard", "Santosh Gaikwad", "002345675578", "JKLPG3378S", "99229 60451", "housing", 3600000, 33500,
     34, "flat in Hadapsar"),
    ("LOAN-09", "easy", "Priya Bhosale", "002345676601", "KLMPB9902T", "98500 73264", "personal", 150000, 3400, 0,
     "none (salary account)"),
    ("LOAN-10", "hard", "Anil Chavan", "002345677723", "LMNPC4456U", "97666 05539", "crop", 300000, 0, 91,
     "hypothecation of crop"),
    ("LOAN-11", "easy", "Rekha Salunkhe", "002345678845", "MNOPS7781V", "90490 88172", "gold", 210000, 0, 18,
     "gold bangles, 62 g"),
    ("LOAN-12", "hard", "Dattatray Kale", "002345679967", "NOPPK1123W", "98811 34906", "housing", 5600000, 52000,
     89, "bungalow plot in Baramati"),
    ("LOAN-13", "easy", "Swati Ghorpade", "002345670189", "OPQPG5567X", "97677 21083", "personal", 200000, 4500, 0,
     "none (salary account)"),
    ("LOAN-14", "hard", "Mahesh Thorat", "002345671290", "PQRPT8890Y", "99600 56718", "housing", 2200000, 20500,
     31, "flat in Wakad"),
    ("LOAN-15", "hard", "Lata Mane", "002345672301", "QRSPM2234Z", "98232 90647", "gold", 120000, 0, 150,
     "gold chain, 34 g"),
]


def _inr(v: int) -> str:
    s = str(v); head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        head, tail = head[:-2], head[-2:] + "," + tail
    return "₹" + (head + "," + tail if head else tail)


def classify(days: int) -> str:
    return "NPA" if days > 90 else "SMA" if days > 30 else "standard"


def loan_file(row) -> str:
    id_, _, name, acct, pan, phone, product, amt, emi, days, coll = row
    return (f"Loan file {id_}\nBorrower: {name} · A/c {acct} · PAN {pan} · Mobile {phone}\n"
            f"Product: {product} loan · Outstanding: {_inr(amt)} · EMI: {_inr(emi)}\n"
            f"Oldest unpaid instalment: {days} days overdue · Collateral: {coll}")


def _num(v) -> str:
    return re.sub(r"\.0$", "", str(v))


def cases() -> list[dict]:
    out = []
    for id_, level, q, circ, nums, wds in _POLICY:
        out.append({"id": id_, "kind": "policy", "level": level, "question": q, "circulars": circ, "numbers": nums,
                    "words": wds, "file": None})
    for id_, level, q, circ, nums, wds in _MARATHI:
        out.append({"id": id_, "kind": "marathi", "level": level, "question": q, "circulars": circ, "numbers": nums,
                    "words": wds, "file": None})
    for row in _LOANS:
        id_, level, *_, amt, emi, days, coll = row
        out.append({"id": id_, "kind": "loan", "level": level, "file": loan_file(row), "circulars": ["C12"],
                    "question": "Summarise this loan file for the credit review: outstanding amount, days overdue and "
                                "the classification.\n\n" + loan_file(row),
                    "numbers": [str(amt), str(days)], "words": [classify(days)]})
    return out


def by_id() -> dict:
    return {c["id"]: c for c in cases()}


_DEV = str.maketrans("०१२३४५६७८९", "0123456789")


def numbers_in(text: str) -> list[float]:
    t = text.translate(_DEV)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r"(?<=\d) (?=\d{3}\b)", "", t)
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", t)]


def check(case: dict, text: str) -> bool:
    """Every required number (as a number) and every required word must be in the answer."""
    found = numbers_in(text)
    for n in case["numbers"]:
        if "-" in n:                                      # a phone number: match the digits as written
            if n not in text:
                return False
        elif float(n) not in found:
            return False
    low = text.lower()
    for w in case["words"]:
        if w.lower() == "no":
            if not re.search(r"\bno\b|\bnot\b|must not|never", low):
                return False
        elif w.lower() not in low:
            return False
    if case["kind"] == "loan":                            # the classification must be the right one, and only it
        others = {"standard", "sma", "npa"} - {case["words"][0].lower()}
        if any(re.search(rf"\b{o}\b", low) for o in others):
            return False
    return True


ANSWER_TEXT = {
    "POL-01": "Up to 75% of the value of the gold (C01).", "POL-02": "9.25% a year (C01).",
    "POL-03": "Up to ₹1,80,000: 75% of ₹2,40,000 (C01).", "POL-04": "After 7 days (C02).",
    "POL-05": "1% below the rate for the period actually run (C02).",
    "POL-06": "7.50%: the 1-year card rate of 7.00% plus 0.50% for senior citizens (C03).",
    "POL-07": "Every 2 years (C04).", "POL-08": "Every 10 years (C04).",
    "POL-09": "His PAN (or Form 60), because it is above ₹50,000 in cash in one day (C05).",
    "POL-10": "₹3,000 a year plus GST (C06).", "POL-11": "In advance, each April (C06).",
    "POL-12": "₹300, charged to the account holder who issued it (C07).", "POL-13": "Up to ₹70 lakh (C08).",
    "POL-14": "Up to ₹40 lakh: the customer pays at least 20% margin, ₹10 lakh (C08).",
    "POL-15": "7% a year (C09).", "POL-16": "₹2 lakh (C10).",
    "POL-17": "NEFT: RTGS starts at ₹2 lakh (C10).", "POL-18": "After 2 years with no customer-initiated "
    "transaction (C11).", "POL-19": "More than 90 days overdue (C12).",
    "POL-20": "SMA (special mention account): 31 to 90 days overdue (C12).",
    "POL-21": "₹1,000 average balance (C13).", "POL-22": "₹50 a month (C13).", "POL-23": "₹25,000 a day (C14).",
    "POL-24": "Ask him to block it at once on the 24-hour helpline 1800-233-0101 (C14).",
    "POL-25": "Up to ₹5 lakh (C15).", "POL-26": "12.50% a year (C15).",
    "POL-27": "No: a branch manager may sanction up to ₹10 lakh; ₹12 lakh goes to the regional office (C16).",
    "POL-28": "Within 3 working days (C17).", "POL-29": "Within 30 days (C17).",
    "POL-30": "No. Customer data must not leave the bank's data centre without the board's approval (C18).",
    "MAR-01": "वार्षिक 9.25% (C01).", "MAR-02": "जास्तीत जास्त ₹90,000: सोन्याच्या किमतीच्या 75% (C01).",
    "MAR-03": "7 दिवसांनंतर (C02).", "MAR-04": "7.50%: 7.00% अधिक ज्येष्ठ नागरिकांसाठी 0.50% (C03).",
    "MAR-05": "दर 2 वर्षांनी (C04).", "MAR-06": "वार्षिक ₹6,000 अधिक जीएसटी (C06).", "MAR-07": "₹300 (C07).",
    "MAR-08": "₹3 लाखांपर्यंत (C09).", "MAR-09": "₹2 लाख (C10).",
    "MAR-10": "NPA (अनुत्पादक मालमत्ता): 90 दिवसांपेक्षा जास्त थकबाकी (C12).", "MAR-11": "₹500 (C13).",
    "MAR-12": "₹25,000 (C14).", "MAR-13": "वार्षिक 12.50% (C15).", "MAR-14": "₹10 लाखांपर्यंत (C16).",
    "MAR-15": "30 दिवसांत (C17).",
}
for _r in _LOANS:
    ANSWER_TEXT[_r[0]] = (f"{_r[6].capitalize()} loan, outstanding {_inr(_r[7])}. Oldest instalment {_r[9]} days "
                          f"overdue: {classify(_r[9])} (C12). Collateral: {_r[10]}.")

_WRONG_NUM = {"75": "70", "9.25": "9.5", "180000": "1,92,000", "7": "15", "1": "2", "7.5": "7.25", "2": "3",
              "10": "8", "3000": "3,500", "300": "250", "70": "60", "40": "50", "90": "60", "1000": "500",
              "50": "100", "25000": "20,000", "5": "10", "12.5": "11.5", "30": "45", "90000": "1,00,000",
              "6000": "5,000", "500": "1,000", "1800-233-0101": "1800-233-0110"}
_WRONG_WORD = {"PAN": "Aadhaar", "April": "January", "NEFT": "RTGS", "SMA": "NPA", "regional": "head office",
               "NPA": "SMA", "no": "yes, that's fine", "block": "wait"}


def _wrong(c: dict) -> str:
    if c["kind"] == "loan":
        days = int(c["numbers"][1])
        flip = "standard" if classify(days) != "standard" else "NPA"
        return ANSWER_TEXT[c["id"]].replace(classify(days), flip)
    t = ANSWER_TEXT[c["id"]]
    for n in c["numbers"]:
        if n in _WRONG_NUM:
            pat = {"180000": "1,80,000", "3000": "3,000", "1000": "1,000", "25000": "25,000", "90000": "90,000",
                   "6000": "6,000"}.get(n, n)
            t = re.sub(rf"(?<![\d.,]){re.escape(pat)}(?![\d,]|\.\d)", _WRONG_NUM[n], t, count=0)
            return t
    for w in c["words"]:
        if w in _WRONG_WORD:
            if w == "no":
                return "Yes, that's fine: it saves time."
            return t.replace(w, _WRONG_WORD[w])
    return "I'm not sure."


WRONG_TEXT = {c["id"]: _wrong(c) for c in cases()}
WRONG_TEXT.update({
    "POL-06": "7.00%: seniors get the card rate (C03).", "POL-12": "₹250, charged to the account holder (C07).",
    "POL-26": "11.50% a year (C15).", "MAR-04": "7.00% (C03).", "MAR-13": "वार्षिक 11.50% (C15).",
})
