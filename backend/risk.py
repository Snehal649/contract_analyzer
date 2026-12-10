import re



KEY = r"(?:liab\w*|damages|losses|responsib\w*|indemn\w*)"
LIMIT = (
    r"(?:without\s+(?:any\s+)?limit(?:ation)?s?\b"
    r"|\bunlimited\b"
    r"|\buncapped\b"
    r"|\bno\s+(?:upper\s+)?(?:limit|cap|ceiling)\b"
    r"|\bnot\s+(?:be\s+)?subject\s+to\s+any\s+(?:cap|limit\w*))"
)
UNLIMITED_PATTERN = re.compile(
    rf"\b{KEY}\b[^.;]{{0,60}}?{LIMIT}|{LIMIT}[^.;]{{0,60}}?\b{KEY}\b",
    re.IGNORECASE,
)


RENEWAL_PATTERN = re.compile(
    r"renews?\s+automatically"
    r"|automatically\s+(?:renews?|extends?)"
    r"|automatic(?:ally)?\s+(?:renew\w*|extension)"
    r"|auto-?renew\w*"
    r"|(?:renews?|continues?)\s+for\s+successive"
    r"|successive\s+(?:[\w]+[- ]){0,2}(?:terms?|periods?)"
    r"|\bevergreen\b"
    r"|\b(?:renews?|extends?)\b[^.;]{0,40}?\bautomatically\b"
    r"|\bextends?\s+(?:each|every)\s+(?:year|month|term)\b",
    re.IGNORECASE,
)

CLAUSE_RULES = [
    {
        "id": "unlimited_liability",
        "level": "High",
        "pattern": UNLIMITED_PATTERN,
        "reason": "Possible unlimited liability, which could expose the company "
        "to large financial obligations.",
        "review": "Check whether a liability cap is negotiable.",
    },
    {
        "id": "auto_renewal",
        "level": "Medium",
        "pattern": RENEWAL_PATTERN,
        "reason": "Automatic renewal may lock the company in if the notice "
        "deadline is missed.",
        "review": "Note the notice deadline and add it to the calendar.",
    },
]

# ---------- Payment deadlines ----------
PAYMENT_WORDS = re.compile(r"\b(pay|payment|invoice)\b", re.IGNORECASE)

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45,
    "forty five": 45, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}
WORDS = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))

# Matches "within 7 days", "within five (5) days", "due 14 days after",
# "payable in thirty days", "within ten business days"
PAYMENT_DAYS = re.compile(
    rf"\b(?:within|due(?:\s+(?:in|within))?|payable(?:\s+(?:in|within))?)\s+"
    rf"(?:(\d+)|({WORDS}))(?:\s*\(\s*(\d+)\s*\))?\s+"
    r"(?:business\s+|calendar\s+|working\s+)?days?\b",
    re.IGNORECASE,
)


def days_from_match(m) -> int:
    if m.group(3):
        return int(m.group(3))
    if m.group(1):
        return int(m.group(1))
    return NUMBER_WORDS[m.group(2).lower()]


# ---------- Expected clauses ----------
EXPECTED_CLAUSES = [
    {
        "id": "confidentiality",
        "policy_key": "require_confidentiality",
        "level": "Medium",
        "pattern": re.compile(r"confidential", re.IGNORECASE),
        "reason": "No confidentiality clause was found.",
        "review": "Confirm whether confidentiality is covered elsewhere.",
    },
    {
        "id": "termination",
        "policy_key": "require_termination",
        "level": "High",
        "pattern": re.compile(
            r"terminat|cancel\w*|\bend\s+(?:this|the)\s+(?:agreement|contract)\b",
            re.IGNORECASE,
        ),
        "reason": "No termination clause was found.",
        "review": "Confirm how either party can end the agreement.",
    },
]


def detect_risks(clauses: list[dict], policy: dict) -> list[dict]:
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

        if PAYMENT_WORDS.search(text):
            for m in PAYMENT_DAYS.finditer(text):
                days = days_from_match(m)
                if days < policy["min_payment_days"]:
                    risks.append(
                        {
                            "rule": "short_payment_term",
                            "level": "Medium",
                            "reason": f"Payment is due within {days} days. "
                            f"Company policy asks for at least "
                            f"{policy['min_payment_days']} days.",
                            "review": "Check this against the company payment policy.",
                            "evidence": text,
                            "trigger": m.group(0),
                            "page": clause["page"],
                            "clause": clause["number"],
                        }
                    )

    full_text = " ".join(c["text"] for c in clauses)
    for rule in EXPECTED_CLAUSES:
        if policy.get(rule["policy_key"], True) and not rule["pattern"].search(
            full_text
        ):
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