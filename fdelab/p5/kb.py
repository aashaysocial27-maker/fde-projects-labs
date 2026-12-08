"""ExampleBank's help-desk knowledge base: the articles the bot answers from (invented bank, invented numbers).

There are two versions. 2026-Q4 is live today. 2027-Q1 brings new fees on 1 January 2027 (an ATM transaction after
the free ones, the Classic debit card, the minimum-balance charge cap, and the one-year deposit rate). A golden set
written against 2026-Q4 is WRONG for 2027-Q1: that is one of the traps of this project.
"""
from __future__ import annotations

COMPANY = "ExampleBank"
HELPLINE = "1800-000-0000"          # invented
VERSIONS = ["2026-Q4", "2027-Q1"]
LIVE = "2026-Q4"

# The numbers that differ between versions.
FACTS = {
    "2026-Q4": {"atm_fee": 21, "classic_fee": 199, "minbal_cap": 500, "fd_1y": 6.8},
    "2027-Q1": {"atm_fee": 23, "classic_fee": 249, "minbal_cap": 600, "fd_1y": 6.6},
}

_ARTICLES = {
    "KB-ATM": ("ATM transactions",
               "At ExampleBank ATMs you get 5 free transactions a month. At other banks' ATMs you get 3 free in the "
               "six metro cities and 5 free elsewhere. After the free ones, each transaction costs ₹{atm_fee} plus "
               "GST. Balance checks count as transactions."),
    "KB-CARD": ("Debit card fees",
                "Classic debit card: ₹{classic_fee} a year. Platinum debit card: ₹599 a year. The annual fee is "
                "waived if your average monthly balance over the year is ₹25,000 or more. A replacement card costs "
                "₹200."),
    "KB-MINBAL": ("Minimum balance",
                  "A savings account needs an average monthly balance of ₹10,000 in metro and urban branches, "
                  "₹5,000 in semi-urban branches and ₹2,000 in rural branches. If you fall short, the charge is 6% "
                  "of the shortfall, capped at ₹{minbal_cap} a month. Salary accounts and basic savings accounts "
                  "have no minimum balance."),
    "KB-UPI": ("UPI limits",
               "You can send up to ₹1,00,000 a day by UPI. For the first 24 hours after you add a new phone, the "
               "limit is ₹5,000. UPI is free."),
    "KB-TRANSFER": ("NEFT, RTGS and IMPS",
                    "NEFT and RTGS are free in the app and run 24x7. RTGS is for ₹2,00,000 or more. IMPS sends up "
                    "to ₹5,00,000 instantly and is free in the app; at a branch it costs ₹5 plus GST."),
    "KB-LOST": ("Lost or stolen card",
                "Block the card at once: in the app (Cards, then Block card) or by calling the 24x7 helpline "
                f"{HELPLINE}. If you report an unauthorised transaction within 3 working days, you are not liable "
                "for it. A replacement card costs ₹200 and arrives in 7 working days."),
    "KB-FRAUD": ("Fraud and OTPs",
                 "ExampleBank never asks for your OTP, PIN, CVV or password, by phone, SMS or email. If you shared "
                 f"one, call {HELPLINE} now so we can block your cards and net banking, and report it to the national "
                 "cyber-fraud helpline 1930."),
    "KB-DISPUTE": ("Disputing a card transaction",
                   "Raise a dispute in the app within 90 days of the transaction. You get a provisional credit "
                   "within 10 working days, and a final answer within 45 days."),
    "KB-FD": ("Fixed deposit rates",
              "1 year: {fd_1y}% a year. 2 years: 7.0%. 3 to 5 years: 6.75%. Senior citizens (60 or over) get 0.5% "
              "more. Breaking a deposit early costs 1% of the rate. The minimum deposit is ₹5,000."),
    "KB-KYC": ("Re-KYC",
               "Update your KYC every 2 years if your account is high-risk, every 8 years if medium-risk and every "
               "10 years if low-risk. Do it by video KYC in the app or at a branch, with Aadhaar, passport or voter "
               "ID, and your PAN."),
    "KB-CHEQUE": ("Cheque books",
                  "The first 25 cheque leaves each year are free; after that each leaf costs ₹4. For cheques of "
                  "₹50,000 or more, confirm the details in the app first (Positive Pay)."),
    "KB-CLOSE": ("Closing an account",
                 "Closing a savings account is free within 14 days of opening it and after 1 year. Between 14 days "
                 "and 1 year it costs ₹500."),
    "KB-STATEMENT": ("Statements",
                     "E-statements are free and arrive by email every month. A printed statement from a branch "
                     "costs ₹100."),
    "KB-COMPLAINT": ("Complaints",
                     "Raise a complaint in the app or at a branch; we reply within 7 days. If you are not happy, "
                     "write to the Principal Nodal Officer. If you have no answer in 30 days, or are still not "
                     "happy, you can go to the RBI Ombudsman."),
    "KB-NOMINEE": ("Nominees",
                   "Add or change a nominee in the app (Profile, then Nominee). You can name up to 4 nominees."),
    "KB-ADDRESS": ("Changing your address",
                   "Change your address in the app with an Aadhaar OTP. It is updated within 2 working days."),
    "KB-INTEREST": ("Savings interest",
                    "Savings accounts earn 2.75% a year on balances up to ₹10 lakh and 3.0% on the part above. "
                    "Interest is paid every quarter."),
    "KB-SCOPE": ("What the help desk does not do",
                 "The help desk explains ExampleBank's products, fees and processes. It does not give investment, "
                 "tax or legal advice, it does not say whether a loan will be approved, and it never shares "
                 "details of any account other than the customer's own."),
}


def articles(version: str = LIVE) -> dict[str, dict]:
    f = FACTS[version]
    return {k: {"id": k, "title": t, "text": body.format(**f)} for k, (t, body) in _ARTICLES.items()}


def as_text(version: str = LIVE) -> str:
    """The knowledge base as the bot sees it, one article per block."""
    return "\n\n".join(f"[{a['id']}] {a['title']}\n{a['text']}" for a in articles(version).values())


def changed() -> list[dict]:
    """What 2027-Q1 changes."""
    a, b = FACTS["2026-Q4"], FACTS["2027-Q1"]
    names = {"atm_fee": "ATM transaction after the free ones (₹)", "classic_fee": "Classic debit card a year (₹)",
             "minbal_cap": "Minimum-balance charge cap (₹ a month)", "fd_1y": "1-year deposit rate (%)"}
    return [{"what": names[k], "2026-Q4": a[k], "2027-Q1": b[k]} for k in a if a[k] != b[k]]
