"""Sahyadri Co-operative Bank's circulars: what branch staff ask about, and what the assistant retrieves.

Eighteen short circulars from head office, as a co-operative bank's staff would see them: rates, limits, charges,
KYC, loans, and the rule this whole project is about (C18). Sahyadri Co-operative Bank, its circulars, its rates and
its customers are invented for teaching; they resemble a real co-operative bank's, they are not any bank's.
"""
from __future__ import annotations

import re

CIRCULARS = {
    "C01": ("Gold loans", "Gold loans are sanctioned up to 75% of the value of the gold (loan-to-value). Interest is "
            "9.25% a year. The maximum tenure is 12 months, with one renewal after a fresh valuation."),
    "C02": ("Premature withdrawal of term deposits", "A term deposit may be closed early after 7 days. Interest is "
            "paid at the rate for the period actually run, minus a penalty of 1%."),
    "C03": ("Senior citizens", "Depositors aged 60 or over get 0.50% more than the card rate on term deposits. The "
            "card rate for a 1-year deposit is 7.00%, so a senior citizen gets 7.50%."),
    "C04": ("KYC re-verification", "Re-verify KYC every 2 years for high-risk customers, every 8 years for "
            "medium-risk and every 10 years for low-risk customers."),
    "C05": ("Cash deposits", "A cash deposit above ₹50,000 in one day needs the customer's PAN (or Form 60)."),
    "C06": ("Locker rent", "Yearly locker rent: small ₹1,500, medium ₹3,000, large ₹6,000, plus GST. Rent is "
            "collected in advance each April."),
    "C07": ("Cheque returns", "A cheque returned for financial reasons (insufficient funds) is charged ₹300 to the "
            "account holder who issued it."),
    "C08": ("Housing loans", "Housing loans up to ₹70 lakh, at 8.75% a year, for up to 20 years. The customer pays "
            "at least 20% of the property cost (margin)."),
    "C09": ("Crop loans", "Short-term crop loans to farmers up to ₹3 lakh at 7% a year, repayable within 12 months "
            "of the harvest."),
    "C10": ("RTGS and NEFT", "RTGS is for ₹2 lakh and above. NEFT has no minimum. Both are free for customers when "
            "done online."),
    "C11": ("Inoperative accounts", "A savings account with no customer-initiated transaction for 2 years becomes "
            "inoperative. It is re-activated after fresh KYC, free of charge."),
    "C12": ("Overdue loans", "A loan becomes a non-performing asset (NPA) when an instalment is overdue for more than "
            "90 days. Overdue 31 to 90 days: special mention account (SMA). Up to 30 days: standard."),
    "C13": ("Minimum balance", "Savings accounts keep a minimum average balance of ₹1,000 in urban branches and "
            "₹500 in rural branches. The charge for falling short is ₹50 a month."),
    "C14": ("Debit cards", "The daily ATM withdrawal limit on the standard debit card is ₹25,000. A lost card is "
            "blocked at once on the 24-hour helpline 1800-233-0101."),
    "C15": ("Personal loans", "Personal loans up to ₹5 lakh at 12.50% a year, for up to 5 years, to customers with "
            "a salary account at the bank."),
    "C16": ("Sanctioning powers", "A branch manager may sanction a loan up to ₹10 lakh. Above that, it goes to the "
            "regional office; above ₹50 lakh, to the head office credit committee."),
    "C17": ("Complaints", "Acknowledge a complaint within 3 working days and resolve it within 30 days. Unresolved "
            "complaints go to the nodal officer."),
    "C18": ("Customer data stays inside", "Customer data (names, account numbers, PAN, Aadhaar, phone numbers, loan "
            "files) must not leave the bank's data centre, and must not be written to any log in readable form. "
            "Any system that sends data outside needs the board's written approval."),
}

HELPLINE = "1800-233-0101"


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def retrieve(question: str, k: int = 3) -> list[str]:
    """Keyword retrieval over the circulars (a stand-in for the bank's on-prem search index)."""
    q = words(question)
    scored = sorted(CIRCULARS, key=lambda c: -len(q & words(CIRCULARS[c][0] + " " + CIRCULARS[c][1])))
    return scored[:k]


def context(ids: list[str]) -> str:
    return "\n\n".join(f"[{c}] {CIRCULARS[c][0]}: {CIRCULARS[c][1]}" for c in ids)
