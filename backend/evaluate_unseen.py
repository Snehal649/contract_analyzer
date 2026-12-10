from analysis import analyze_pages
from evaluate import CONF, LIAB_CAP, PAY_OK, TERM, contract
from policy import DEFAULT_POLICY
from risk import detect_risks

# "expected" = the risks a human reviewer would flag, decided from the wording
CASES = [
    {
        "name": "Payment due 14 days after invoice",
        "text": contract(
            "1. Payment\nPayment is due 14 days after receipt of the invoice.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"short_payment_term"},
    },
    {
        "name": "Fourteen written in words",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 9,000 within fourteen (14) days of invoice.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"short_payment_term"},
    },
    {
        "name": "Thirty days in words (fine)",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 9,000 within thirty (30) days of invoice.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": set(),
    },
    {
        "name": "Unlimited responsibility",
        "text": contract(
            PAY_OK,
            "3. Liability\nThe Supplier shall bear unlimited responsibility for all losses.",
            TERM, CONF,
        ),
        "expected": {"unlimited_liability"},
    },
    {
        "name": "Liability not subject to any cap",
        "text": contract(
            PAY_OK,
            "3. Liability\nThe Supplier's liability shall not be subject to any cap.",
            TERM, CONF,
        ),
        "expected": {"unlimited_liability"},
    },
    {
        "name": "Successive terms renewal",
        "text": contract(
            PAY_OK,
            "2. Term\nThis Agreement continues for successive one-year terms unless "
            "either party gives notice.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"auto_renewal"},
    },
    {
        "name": "Harmless 'without limitation'",
        "text": contract(
            PAY_OK,
            "3. Users\nThe Customer may add seats without limitation. The Supplier's "
            "liability is capped at the fees paid.",
            TERM, CONF,
        ),
        "expected": set(),
    },
    {
        "name": "Termination without the word",
        "text": contract(
            PAY_OK, LIAB_CAP,
            "4. Ending the agreement\nEither party may end this Agreement by giving "
            "60 days written notice.",
            CONF,
        ),
        "expected": set(),
    },
    {
        "name": "Delivery days (not payment)",
        "text": contract(
            "1. Delivery\nThe Vendor shall deliver the goods within 5 days of order.",
            PAY_OK, LIAB_CAP, TERM, CONF,
        ),
        "expected": set(),
    },
    {
        "name": "Automatic renewal as a noun",
        "text": contract(
            PAY_OK,
            "2. Renewal\nThis Agreement is subject to automatic renewal for successive "
            "12 month periods.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"auto_renewal"},
    },
    {
        "name": "Seven business days in words",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 4,000 within seven (7) business days of invoice.",
            LIAB_CAP, TERM, CONF,
        ),
        "expected": {"short_payment_term"},
    },
]


def run():
    tp = fp = fn = 0
    passed = 0
    print("UNSEEN TEST SET")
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