from analysis import analyze_pages
from policy import DEFAULT_POLICY
from risk import detect_risks

HEADER = (
    "SERVICE AGREEMENT\n\n"
    'This Agreement is made on 1 January 2026 between Acme Corp ("Client") '
    'and Beta Supplies Pvt Ltd ("Vendor").\n\n'
)

PAY_OK = "1. Payment\nClient shall pay Vendor USD 50,000 within 30 days of invoice."
LIAB_CAP = "3. Liability\nThe Vendor's liability shall not exceed the fees paid."
TERM = "4. Termination\nEither party may terminate this Agreement with 60 days written notice."
CONF = "5. Confidentiality\nEach party shall keep the other party's information confidential."


def contract(*clauses):
    return HEADER + "\n\n".join(clauses)


# Each case: the contract text, and the risk rules a human reviewer would expect
CASES = [
    {
        "name": "Clean contract",
        "text": contract(
            PAY_OK,
            "2. Term\nThis Agreement lasts 12 months.",
            LIAB_CAP,
            TERM,
            CONF,
        ),
        "expected": set(),
        "values": {
            "company": ["Acme Corp", "Beta Supplies Pvt Ltd"],
            "date": ["1 January 2026"],
            "money": ["USD 50,000"],
            "duration": ["30 days", "12 months", "60 days"],
        },
    },
    {
        "name": "Several risks",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 50,000 within 7 days of invoice.",
            "2. Term and Renewal\nThis Agreement lasts 12 months and renews automatically "
            "unless either party gives 30 days written notice.",
            "3. Liability\nThe Vendor shall be liable for all damages without limitation.",
            TERM,
        ),
        "expected": {
            "short_payment_term",
            "auto_renewal",
            "unlimited_liability",
            "missing_confidentiality",
        },
        "values": {
            "money": ["USD 50,000"],
            "duration": ["7 days", "12 months", "30 days", "60 days"],
        },
    },
    {
        "name": "No termination clause",
        "text": contract(PAY_OK, LIAB_CAP, "4. Confidentiality\nEach party shall keep information confidential."),
        "expected": {"missing_termination"},
        "values": {},
    },
    {
        "name": "Payment in business days",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 20,000 within 10 business days of invoice.",
            LIAB_CAP,
            TERM,
            CONF,
        ),
        "expected": {"short_payment_term"},
        "values": {},
    },
    {
        "name": "Payment written in words",
        "text": contract(
            "1. Payment\nClient shall pay Vendor USD 20,000 within five (5) days of invoice.",
            LIAB_CAP,
            TERM,
            CONF,
        ),
        "expected": {"short_payment_term"},
        "values": {},
    },
    {
        "name": "Unlimited liability wording",
        "text": contract(
            PAY_OK,
            "3. Liability\nThe Supplier accepts unlimited liability for all losses.",
            TERM,
            CONF,
        ),
        "expected": {"unlimited_liability"},
        "values": {},
    },
    {
        "name": "Harmless use of 'no limit'",
        "text": contract(
            PAY_OK,
            "3. Users\nThe Supplier's liability is limited. There is no limit on the number of users.",
            TERM,
            CONF,
        ),
        "expected": set(),
        "values": {},
    },
    {
        "name": "Automatically renews wording",
        "text": contract(
            PAY_OK,
            "2. Renewal\nThis Agreement automatically renews each year.",
            LIAB_CAP,
            TERM,
            CONF,
        ),
        "expected": {"auto_renewal"},
        "values": {},
    },
]


def run():
    tp = fp = fn = 0
    found_values = total_values = 0

    print("RISK DETECTION")
    print("-" * 60)
    for case in CASES:
        pages = [{"page": 1, "text": case["text"]}]
        analysis = analyze_pages(pages)
        risks = detect_risks(analysis["clauses"], DEFAULT_POLICY)
        found = {r["rule"] for r in risks}
        expected = case["expected"]

        case_tp = found & expected
        case_fp = found - expected
        case_fn = expected - found
        tp += len(case_tp)
        fp += len(case_fp)
        fn += len(case_fn)

        status = "OK  " if not case_fp and not case_fn else "FAIL"
        print(f"{status} {case['name']}")
        if case_fp:
            print(f"       false alarm: {sorted(case_fp)}")
        if case_fn:
            print(f"       missed:      {sorted(case_fn)}")

        # Extraction check
        have = {(f["type"], f["value"]) for f in analysis["findings"]}
        for kind, values in case["values"].items():
            for value in values:
                total_values += 1
                if (kind, value) in have:
                    found_values += 1
                else:
                    print(f"       value not extracted: {kind} = {value}")

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

    print()
    print("RESULTS")
    print("-" * 60)
    print(f"Test contracts:      {len(CASES)}")
    print(f"Correct flags (TP):  {tp}")
    print(f"False alarms (FP):   {fp}")
    print(f"Missed flags (FN):   {fn}")
    print(f"Precision:           {precision:.2f}")
    print(f"Recall:              {recall:.2f}")
    print(f"F1 score:            {f1:.2f}")
    if total_values:
        print(f"Value extraction:    {found_values}/{total_values} found")


if __name__ == "__main__":
    run()