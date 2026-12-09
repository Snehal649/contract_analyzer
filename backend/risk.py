import re

# Each rule: what to look for, how risky it is, and why
CLAUSE_RULES = [
    {
        "id": "unlimited_liability",
        "level": "High",
        "pattern": re.compile(
            r"without\s+limit(?:ation)?|unlimited\s+liability|no\s+limit",
            re.IGNORECASE,
        ),
        "reason": "Possible unlimited liability, which could expose the company "
        "to large financial obligations.",
        "review": "Check whether a liability cap is negotiable.",
    },
    {
        "id": "auto_renewal",
        "level": "Medium",
        "pattern": re.compile(
            r"renews?\s+automatically|automatic(?:ally)?\s+renew|auto-?renew",
            re.IGNORECASE,
        ),
        "reason": "Automatic renewal may lock the company in if the notice "
        "deadline is missed.",
        "review": "Note the notice deadline and add it to the calendar.",
    },
]

PAYMENT_WORDS = re.compile(r"\b(pay|payment|invoice)\b", re.IGNORECASE)
PAYMENT_DAYS = re.compile(r"within\s+(\d+)\s+(?:business\s+|calendar\s+)?days?", re.IGNORECASE)
SHORT_PAYMENT_LIMIT = 15  # days; each company can change this later

# Clauses we expect to see in a vendor agreement
EXPECTED_CLAUSES = [
    {
        "id": "confidentiality",
        "level": "Medium",
        "pattern": re.compile(r"confidential", re.IGNORECASE),
        "reason": "No confidentiality clause was found.",
        "review": "Confirm whether confidentiality is covered elsewhere.",
    },
    {
        "id": "termination",
        "level": "High",
        "pattern": re.compile(r"terminat", re.IGNORECASE),
        "reason": "No termination clause was found.",
        "review": "Confirm how either party can end the agreement.",
    },
]


def detect_risks(clauses: list[dict]) -> list[dict]:
    risks = []

    for clause in clauses:
        text = clause["text"]

        for rule in CLAUSE_RULES:
            match = rule["pattern"].search(text)
            if match:
                risks.append(
                    {
                        "rule": rule["id"],
                        "level": rule["level"],
                        "reason": rule["reason"],
                        "review": rule["review"],
                        "evidence": text,
                        "trigger": match.group(0),
                        "page": clause["page"],
                        "clause": clause["number"],
                    }
                )

        # Short payment terms
        if PAYMENT_WORDS.search(text):
            for m in PAYMENT_DAYS.finditer(text):
                days = int(m.group(1))
                if days <= SHORT_PAYMENT_LIMIT:
                    risks.append(
                        {
                            "rule": "short_payment_term",
                            "level": "Medium",
                            "reason": f"Payment is due within {days} days, "
                            "which may be tight for the finance team.",
                            "review": "Check this against the company payment policy.",
                            "evidence": text,
                            "trigger": m.group(0),
                            "page": clause["page"],
                            "clause": clause["number"],
                        }
                    )

    # Missing clauses
    full_text = " ".join(c["text"] for c in clauses)
    for rule in EXPECTED_CLAUSES:
        if not rule["pattern"].search(full_text):
            risks.append(
                {
                    "rule": "missing_" + rule["id"],
                    "level": rule["level"],
                    "reason": rule["reason"],
                    "review": rule["review"],
                    "evidence": None,
                    "trigger": None,
                    "page": None,
                    "clause": None,
                }
            )

    order = {"High": 0, "Medium": 1, "Low": 2}
    risks.sort(key=lambda r: order[r["level"]])
    return risks