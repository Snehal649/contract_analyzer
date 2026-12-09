import re
from difflib import SequenceMatcher

from analysis import PATTERNS, analyze_pages
from risk import PAYMENT_DAYS, PAYMENT_WORDS, days_from_match, detect_risks

SIMILARITY_LIMIT = 0.6  # how alike two clauses must be to count as the same


def strip_number(text: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*[.)]?\s*", "", text).strip()


def norm(text: str) -> str:
    return " ".join(text.lower().split())


def match_clauses(old: list[dict], new: list[dict]):
    """Pair up clauses by title first, then by text similarity."""
    pairs, used_new = [], set()

    new_by_title = {}
    for j, clause in enumerate(new):
        new_by_title.setdefault(norm(clause["title"]), []).append(j)

    unmatched_old = []
    for i, clause in enumerate(old):
        candidates = [
            j for j in new_by_title.get(norm(clause["title"]), []) if j not in used_new
        ]
        if candidates:
            used_new.add(candidates[0])
            pairs.append((i, candidates[0]))
        else:
            unmatched_old.append(i)

    removed = []
    for i in unmatched_old:
        best, best_score = None, SIMILARITY_LIMIT
        for j, clause in enumerate(new):
            if j in used_new:
                continue
            score = SequenceMatcher(
                None,
                norm(strip_number(old[i]["text"])),
                norm(strip_number(clause["text"])),
            ).ratio()
            if score > best_score:
                best, best_score = j, score
        if best is None:
            removed.append(i)
        else:
            used_new.add(best)
            pairs.append((i, best))

    added = [j for j in range(len(new)) if j not in used_new]
    pairs.sort(key=lambda p: p[1])
    return pairs, added, removed


def word_changes(old_text: str, new_text: str) -> list[dict]:
    a, b = old_text.split(), new_text.split()
    changes = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b).get_opcodes():
        if tag != "equal":
            changes.append({"from": " ".join(a[i1:i2]), "to": " ".join(b[j1:j2])})
    return changes


def value_changes(old_text: str, new_text: str) -> list[dict]:
    changes = []
    for kind in ("money", "duration", "date"):
        old_vals = sorted({m.group(0).strip() for m in PATTERNS[kind].finditer(old_text)})
        new_vals = sorted({m.group(0).strip() for m in PATTERNS[kind].finditer(new_text)})
        if old_vals != new_vals:
            changes.append({"type": kind, "from": old_vals, "to": new_vals})
    return changes


def first_payment_days(text: str):
    if not PAYMENT_WORDS.search(text):
        return None
    m = PAYMENT_DAYS.search(text)
    return days_from_match(m) if m else None


def business_impact(old_text: str, new_text: str, values: list[dict]) -> list[str]:
    notes = []
    old_days, new_days = first_payment_days(old_text), first_payment_days(new_text)
    if old_days is not None and new_days is not None and old_days != new_days:
        if new_days < old_days:
            notes.append(
                f"Payment deadline got shorter ({old_days} to {new_days} days). "
                "The finance team has less time to pay."
            )
        else:
            notes.append(
                f"Payment deadline got longer ({old_days} to {new_days} days). "
                "The finance team has more time to pay."
            )
    elif values:
        notes.append(
            "A number or date changed. Check whether the new value favours "
            "your company."
        )
    if not notes:
        notes.append("The wording changed. Have a reviewer read both versions.")
    return notes


def risk_rules(clauses: list[dict], policy: dict) -> dict:
    return {r["rule"]: r for r in detect_risks(clauses, policy)}


def compare_documents(old_doc: dict, new_doc: dict, policy: dict) -> dict:
    old = analyze_pages(old_doc["pages"])["clauses"]
    new = analyze_pages(new_doc["pages"])["clauses"]

    pairs, added_idx, removed_idx = match_clauses(old, new)

    modified, unchanged = [], 0
    for i, j in pairs:
        old_text, new_text = strip_number(old[i]["text"]), strip_number(new[j]["text"])
        if norm(old_text) == norm(new_text):
            unchanged += 1
            continue
        values = value_changes(old_text, new_text)
        modified.append(
            {
                "title": new[j]["title"],
                "old": {"page": old[i]["page"], "clause": old[i]["number"], "text": old[i]["text"]},
                "new": {"page": new[j]["page"], "clause": new[j]["number"], "text": new[j]["text"]},
                "word_changes": word_changes(old_text, new_text),
                "value_changes": values,
                "business_impact": business_impact(old_text, new_text, values),
            }
        )

    added = [
        {"title": new[j]["title"], "page": new[j]["page"], "clause": new[j]["number"], "text": new[j]["text"]}
        for j in added_idx
    ]
    removed = [
        {"title": old[i]["title"], "page": old[i]["page"], "clause": old[i]["number"], "text": old[i]["text"]}
        for i in removed_idx
    ]

    old_risks, new_risks = risk_rules(old, policy), risk_rules(new, policy)
    new_flags = [
        {"rule": k, "level": v["level"], "reason": v["reason"]}
        for k, v in new_risks.items()
        if k not in old_risks
    ]
    resolved_flags = [
        {"rule": k, "level": v["level"], "reason": v["reason"]}
        for k, v in old_risks.items()
        if k not in new_risks
    ]

    return {
        "summary": {
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
            "unchanged": unchanged,
            "new_risks": len(new_flags),
            "resolved_risks": len(resolved_flags),
            "status": "Needs human review",
        },
        "modified": modified,
        "added": added,
        "removed": removed,
        "new_risks": new_flags,
        "resolved_risks": resolved_flags,
    }