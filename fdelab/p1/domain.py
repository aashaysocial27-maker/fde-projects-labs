"""The client's world: who Saraswati Distributors is, its suppliers, and India's GST rules the checks rely on.

Every name, GSTIN and number is invented for teaching. The GSTIN checksum is the real public algorithm, so the
checks behave as they would on real invoices.
"""
from __future__ import annotations

from dataclasses import dataclass

ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

STATES = {"05": "Uttarakhand", "08": "Rajasthan", "18": "Assam", "23": "Madhya Pradesh", "24": "Gujarat",
          "27": "Maharashtra", "29": "Karnataka", "33": "Tamil Nadu", "36": "Telangana"}


def gstin_checksum(first14: str) -> str:
    """The 15th character of a GSTIN, from the first 14 (the public GSTN algorithm: base 36, weights 1 and 2)."""
    total = 0
    for i, ch in enumerate(first14.upper()):
        product = ALNUM.index(ch) * (2 if i % 2 else 1)
        total += product // 36 + product % 36
    return ALNUM[(36 - total % 36) % 36]


def make_gstin(state: str, pan: str, entity: str = "1") -> str:
    """A well-formed GSTIN: state code, PAN, entity number, 'Z', checksum."""
    body = f"{state}{pan}{entity}Z"
    return body + gstin_checksum(body)


def gstin_valid(g: str | None) -> bool:
    """True if the GSTIN has the right shape and its checksum matches."""
    if not g or len(g) != 15 or not g.isalnum():
        return False
    g = g.upper()
    if not g[:2].isdigit() or not g[2:7].isalpha() or not g[7:11].isdigit() or g[13] != "Z":
        return False
    try:
        return gstin_checksum(g[:14]) == g[14]
    except ValueError:
        return False


@dataclass(frozen=True)
class Supplier:
    code: str           # the ERP's vendor code
    name: str
    city: str
    state: str          # GST state code
    gstin: str
    layout: str         # which invoice design the supplier uses
    pays_in_days: int   # payment terms


BUYER_NAME = "Saraswati Distributors Pvt Ltd"
BUYER_CITY = "Pune"
BUYER_STATE = "27"
BUYER_GSTIN = make_gstin("27", "AAKCS4821M")

SUPPLIERS = [
    Supplier("V-1001", "Kaveri Foods Pvt Ltd", "Mysuru", "29", make_gstin("29", "AADCK7314Q"), "classic", 30),
    Supplier("V-1002", "Shree Ganesh Packaging", "Bhiwandi", "27", make_gstin("27", "ABFPG2290L"), "boxed", 15),
    Supplier("V-1003", "Nilgiri Hills Beverages", "Coimbatore", "33", make_gstin("33", "AAFCN5521D"), "modern", 45),
    Supplier("V-1004", "Deccan Spice & Masala Co.", "Hyderabad", "36", make_gstin("36", "AAGFD8812K"), "classic", 30),
    Supplier("V-1005", "Patel Agro Traders", "Rajkot", "24", make_gstin("24", "AEMPP4410B"), "kachha", 7),
    Supplier("V-1006", "Doon Valley Paper Mills", "Dehradun", "05", make_gstin("05", "AACCD3301H"), "boxed", 60),
    Supplier("V-1007", "Konkan Coastal Cashews", "Ratnagiri", "27", make_gstin("27", "AAJFK9036P"), "modern", 30),
    Supplier("V-1008", "Indus Soap Works", "Jaipur", "08", make_gstin("08", "AAACI6627R"), "bilingual", 30),
    Supplier("V-1009", "Brahmaputra Tea Estates", "Guwahati", "18", make_gstin("18", "AAECB1194F"), "classic", 45),
    Supplier("V-1010", "Malwa Flour Mills", "Indore", "23", make_gstin("23", "AAHFM7718C"), "bilingual", 15),
]
VENDORS = {s.gstin: s for s in SUPPLIERS}          # the client's vendor master, keyed by GSTIN
BY_CODE = {s.code: s for s in SUPPLIERS}

# What each supplier sells: description, HSN code, GST rate %, typical unit price (₹)
CATALOGUE = {
    "V-1001": [("Instant Rava Idli Mix 500g", "2106", 18, 62.0), ("Filter Coffee Powder 1kg", "0901", 5, 410.0),
               ("Ragi Malt 400g", "1901", 18, 88.0), ("Rice Papad 200g", "1905", 18, 34.0)],
    "V-1002": [("Corrugated Box 5-ply 18x12x12", "4819", 18, 21.5), ("BOPP Tape 48mm x 65m", "3919", 18, 38.0),
               ("Stretch Film Roll 20 micron", "3920", 18, 640.0), ("Shrink Sleeve Label (1000 pcs)", "3919", 18, 310.0)],
    "V-1003": [("Ginger Ale 300ml (24 pack)", "2202", 28, 540.0), ("Packaged Drinking Water 1L (12)", "2201", 18, 96.0),
               ("Mango Nectar 200ml (36)", "2202", 12, 612.0)],
    "V-1004": [("Turmeric Powder 200g", "0910", 5, 46.0), ("Garam Masala 100g", "0910", 5, 58.0),
               ("Red Chilli Powder 500g", "0904", 5, 118.0), ("Sambar Masala 100g", "0910", 5, 49.0)],
    "V-1005": [("Groundnut Oil 15L Tin", "1508", 5, 2380.0), ("Cumin Seeds 1kg", "0909", 5, 520.0),
               ("Toor Dal 30kg Bag", "0713", 0, 3550.0)],
    "V-1006": [("A4 Copier Paper 75gsm (500)", "4802", 12, 245.0), ("Kraft Paper Roll 120gsm", "4804", 12, 1860.0),
               ("Tissue Napkins (100)", "4818", 18, 42.0)],
    "V-1007": [("Cashew W320 10kg Tin", "0801", 5, 7450.0), ("Kokum Syrup 750ml", "2106", 12, 165.0),
               ("Dried Mango Slices 250g", "0813", 12, 140.0)],
    "V-1008": [("Neem Bath Soap 100g (4 pack)", "3401", 18, 92.0), ("Detergent Bar 250g", "3401", 18, 21.0),
               ("Dishwash Liquid 500ml", "3402", 18, 85.0)],
    "V-1009": [("Assam CTC Tea 1kg", "0902", 5, 380.0), ("Green Tea 100 bags", "0902", 5, 210.0),
               ("Orthodox Leaf Tea 250g", "0902", 5, 260.0)],
    "V-1010": [("Wheat Atta 10kg", "1101", 0, 395.0), ("Besan 1kg", "1106", 0, 96.0),
               ("Sooji 500g", "1103", 0, 31.0), ("Maida 1kg (branded)", "1101", 5, 52.0)],
}


def inter_state(supplier_gstin: str | None) -> bool:
    """A sale across state borders pays IGST; inside Maharashtra it pays CGST + SGST (half each)."""
    return bool(supplier_gstin) and supplier_gstin[:2] != BUYER_STATE
