from analysis import analyze_pages
from evaluate import CONF, LIAB_CAP, PAY_OK, TERM, contract
from policy import DEFAULT_POLICY
from risk import detect_risks

# Expected results were decided from the wording, BEFORE running the code
CASES = [
    {
        "name": "Net 10 payment terms",
        "text": contract(
            "1. Payment\nInvoices are payable within 10 days of the invoice date.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"short_payment_term"},
    },
    {
        "name": "Payment in 45 days (fine)",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 5,000 within 45 days of invoice.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": set(),
    },
    {
        "name": "Due upon receipt style",
        "text": contract(
            "1. Payment\nClient shall pay each invoice within three (3) working days of receipt.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"short_payment_term"},
    },
    {
        "name": "Liability with no ceiling",
        "text": contract(
            PAY_OK,
            "3. Liability\nThe Vendor's total liability under this Agreement has no ceiling.",
            TERM, CONF,
        ),
        "expected": {"unlimited_liability"},
    },
    {
        "name": "Uncapped damages",
        "text": contract(
            PAY_OK,
            "3. Liability\nThe Vendor is liable for uncapped damages arising from any breach.",
            TERM, CONF,
        ),
        "expected": {"unlimited_liability"},
    },
    {
        "name": "Liability capped (fine)",
        "text": contract(
            PAY_OK,
            "3. Liability\nThe Vendor's total liability shall not exceed USD 100,000.",
            TERM, CONF,
        ),
        "expected": set(),
    },
    {
        "name": "Evergreen renewal",
        "text": contract(
            PAY_OK,
            "2. Term\nThis Agreement is evergreen and extends each year on its anniversary "
            "unless cancelled.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"auto_renewal"},
    },
    {
        "name": "Renews each year automatically",
        "text": contract(
            PAY_OK,
            "2. Term\nThe Agreement will renew each year automatically.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"auto_renewal"},
    },
    {
        "name": "Fixed term, no renewal (fine)",
        "text": contract(
            PAY_OK,
            "2. Term\nThis Agreement lasts 12 months and then expires.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": set(),
    },
    {
        "name": "No confidentiality clause",
        "text": contract(PAY_OK, LIAB_CAP, TERM),
        "expected": {"missing_confidentiality"},
    },
    {
        "name": "Missing both clauses",
        "text": contract(PAY_OK, LIAB_CAP),
        "expected": {"missing_confidentiality", "missing_termination"},
    },
    {
        "name": "Harmless 'unlimited' wording",
        "text": contract(
            PAY_OK,
            "3. Support\nThe Customer receives unlimited email support. Liability is "
            "limited to the fees paid.",
            TERM, CONF,
        ),
        "expected": set(),
    },
]


def run():
    tp = fp = fn = passed = 0
    print("FRESH HELD-OUT SET")
    print("-" * 60)
    for case in CASES:
        analysis = analyze_pages([{"page": 1, "text": case["text"]}])
        found = {r["rule"] for r in detect_risks(analysis["clauses"], DEFAULT_POLICY)}
        expected = case["expected"]

        tp += len(found & expected)
        fp += len(found - expected)
        fn += len(expected - found)

        ok = found == expected
        passed += ok
        print(("OK   " if ok else "FAIL ") + case["name"])
        if found - expected:
            print(f"       false alarm: {sorted(found - expected)}")
        if expected - found:
            print(f"       missed:      {sorted(expected - found)}")

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

    print()
    print("RESULTS")
    print("-" * 60)
    print(f"Cases passed:        {passed}/{len(CASES)}")
    print(f"Correct flags (TP):  {tp}")
    print(f"False alarms (FP):   {fp}")
    print(f"Missed flags (FN):   {fn}")
    print(f"Precision:           {precision:.2f}")
    print(f"Recall:              {recall:.2f}")
    print(f"F1 score:            {f1:.2f}")


if __name__ == "__main__":
    run()