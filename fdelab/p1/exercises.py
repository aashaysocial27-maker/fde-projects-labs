"""Checks for the ✏️ exercises in Project 1's notebook. Each prints what passed and what to fix."""
from __future__ import annotations

from . import checks as C
from . import domain as D


def check_gstin_checksum(fn):
    """Your gstin_checksum(first14) must agree with the GSTN algorithm on every supplier and on a typo."""
    cases = [s.gstin for s in D.SUPPLIERS] + [D.BUYER_GSTIN]
    try:
        bad = [g for g in cases if fn(g[:14]) != g[14]]
    except NotImplementedError:
        print("✏️ Not written yet: fill in gstin_checksum, then run this cell again.")
        return fn
    if bad:
        print(f"❌ {len(bad)} of {len(cases)} GSTINs give the wrong 15th character, e.g. {bad[0]}: "
              f"expected {bad[0][14]}, got {fn(bad[0][:14])}. Hint: odd positions (counting from 0) weigh 2, and "
              "each product adds (product // 36) + (product % 36).")
    else:
        print(f"✅ All {len(cases)} GSTINs check out. A typo in any one character now gets caught.")
    return fn


def check_total(fn):
    """Your total_ok(inv) must accept a correct invoice, allow ₹1 of round-off, and catch a wrong total."""
    good = {"subtotal": 1000.0, "cgst": 90.0, "sgst": 90.0, "igst": None, "total": 1180.0}
    cases = [(good, True, "a correct invoice"), (dict(good, total=1180.6), True, "60 paise of round-off"),
             (dict(good, total=1270.0), False, "a total ₹90 too high"),
             ({"subtotal": 5000.0, "cgst": None, "sgst": None, "igst": 900.0, "total": 5900.0}, True, "IGST only"),
             (dict(good, total=None), False, "no total read")]
    try:
        bad = [(why, want) for inv, want, why in cases if bool(fn(inv)) != want]
    except NotImplementedError:
        print("✏️ Not written yet: fill in total_ok, then run this cell again.")
        return fn
    except Exception as e:
        print(f"❌ It crashed: {type(e).__name__}: {e}. Tip: a missing tax is None; treat it as 0.")
        return fn
    if bad:
        for why, want in bad:
            print(f"❌ {why}: should be {'accepted' if want else 'caught'}")
    else:
        print("✅ All 5 cases right: your check behaves like the pipeline's.")
    return fn


def check_choice(summary: dict, targets: dict) -> bool:
    """Does this setup meet every target the client signed off?"""
    ok = True
    rows = [("invoices with no person", summary["auto (no person) %"], ">=", targets["auto_pct"], "%"),
            ("escaped errors on the test set", summary["escaped errors"], "<=", targets["escaped"], ""),
            ("model cost per invoice", round(summary["model cost per invoice $"] * 88, 2), "<=", targets["rupees"], " ₹")]
    for name, got, op, want, unit in rows:
        good = got >= want if op == ">=" else got <= want
        ok &= good
        print(f"{'✅' if good else '❌'} {name}: {got}{unit} (target {op} {want}{unit})")
    print("\n🎉 This setup meets the client's targets." if ok else "\nNot yet: try another model, strategy or threshold.")
    return ok


def check_sql(df_result) -> bool:
    cols = [c.lower() for c in df_result.columns]
    if len(df_result) != 3 or not any("auto" in c for c in cols):
        print("❌ Expected 3 rows (one per format) and a column with 'auto' in its name, e.g. auto_pct.")
        return False
    print("✅ Right shape. Phone photos are the least automated: that's where better capture pays off.")
    return True
