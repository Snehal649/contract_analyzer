import re

# A clause starts with "1." or "1)" or "1.1" followed by a capital letter
CLAUSE_START = re.compile(r"^(\d+(?:\.\d+)+|\d+[.)])\s+([A-Z].*)$")

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)

DATE = re.compile(
    rf"\b(?:\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTHS})\s+\d{{4}}"
    rf"|(?:{MONTHS})\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}"
    rf"|\d{{4}}-\d{{2}}-\d{{2}})\b"
)

MONEY = re.compile(
    r"(?<![A-Za-z])(?:USD|US\$|\$|INR|Rs\.?|₹|EUR|€|GBP|£)\s?"
    r"\d+(?:,\d{2,3})*(?:\.\d+)?"
    r"(?:\s(?i:million|billion|thousand|lakh|crore))?"
)

DURATION = re.compile(
    r"\b\d+\s+(?:business\s+|calendar\s+)?(?:days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)

COMPANY = re.compile(
    r"\b(?:[A-Z][A-Za-z&-]*\s+){1,4}"
    r"(?:Pvt\.?\s+Ltd\.?|Private\s+Limited|Ltd\.?|Limited|LLC|LLP|Inc\.?"
    r"|Corp\.?|Corporation|GmbH)"
    r"(?=[\s,;:()\"']|$)"
)

PATTERNS = {
    "company": COMPANY,
    "date": DATE,
    "money": MONEY,
    "duration": DURATION,
}


def split_clauses(pages: list[dict]) -> list[dict]:
    """Split page text into numbered clauses, remembering the start page."""
    clauses = []
    current = None

    for page in pages:
        for raw_line in page["text"].splitlines():
            line = raw_line.strip()
            if not line:
                continue

            match = CLAUSE_START.match(line)
            if match:
                if current:
                    clauses.append(current)
                current = {
                    "number": match.group(1).rstrip(".)"),
                    "title": match.group(2).split(".")[0][:60],
                    "page": page["page"],
                    "lines": [line],
                }
            else:
                if current is None:
                    # text before the first numbered clause
                    current = {
                        "number": "0",
                        "title": "Preamble",
                        "page": page["page"],
                        "lines": [],
                    }
                current["lines"].append(line)

    if current:
        clauses.append(current)

    for clause in clauses:
        clause["text"] = " ".join(clause.pop("lines"))
    return clauses


def clean_company(name: str) -> str:
    return re.sub(r"^(The|This|And)\s+", "", name.strip())


def analyze_pages(pages: list[dict]) -> dict:
    """Find clauses and key details, each with page and clause reference."""
    clauses = split_clauses(pages)
    findings = []

    for clause in clauses:
        for kind, pattern in PATTERNS.items():
            for match in pattern.finditer(clause["text"]):
                value = match.group(0).strip()
                if kind == "company":
                    value = clean_company(value)
                findings.append(
                    {
                        "type": kind,
                        "value": value,
                        "page": clause["page"],
                        "clause": clause["number"],
                    }
                )

    return {"clauses": clauses, "findings": findings}