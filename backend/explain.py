# Plain-language explanations built from templates.
# Every explanation uses only the clause text found in the document.

TEMPLATES = {
    "unlimited_liability": {
        "what": "This clause appears to place no upper limit on liability.",
        "why": "If something goes wrong, the amount owed could be very large "
        "because nothing caps it.",
        "check": "Ask a legal reviewer whether a liability cap can be added "
        "or negotiated.",
    },
    "short_payment_term": {
        "what": "This clause sets a short deadline for payment.",
        "why": "A short deadline can be hard to meet if invoices need "
        "internal approval, and late payment may lead to penalties.",
        "check": "Compare the deadline with your company payment policy "
        "and approval times.",
    },
    "auto_renewal": {
        "what": "This clause renews the agreement automatically.",
        "why": "If the notice deadline is missed, the company may be bound "
        "for another term without meaning to.",
        "check": "Find the notice period, and set a reminder before it ends.",
    },
    "missing_confidentiality": {
        "what": "No confidentiality clause was found in this document.",
        "why": "Without one, shared business information may not be "
        "protected by the agreement.",
        "check": "Confirm whether confidentiality is covered in another "
        "document or add a clause.",
    },
    "missing_termination": {
        "what": "No termination clause was found in this document.",
        "why": "Without one, it may be unclear how either side can end "
        "the agreement.",
        "check": "Confirm how the agreement can be ended, or add a clause.",
    },
}

DEFAULT = {
    "what": "This item was flagged by a rule.",
    "why": "It may need a closer look.",
    "check": "Have a reviewer read the clause.",
}


def highlight(evidence, trigger):
    """Mark the words that triggered the flag, using >> << around them."""
    if not evidence or not trigger:
        return None
    return evidence.replace(trigger, f">>{trigger}<<", 1)


def explain_risks(risks):
    explained = []
    for risk in risks:
        template = TEMPLATES.get(risk["rule"], DEFAULT)
        if risk["page"] is not None:
            where = f"Page {risk['page']}, clause {risk['clause']}"
        else:
            where = "Not found in the document"
        explained.append(
            {
                "level": risk["level"],
                "rule": risk["rule"],
                "where": where,
                "what": template["what"],
                "why_it_matters": template["why"],
                "what_to_check": template["check"],
                "evidence": highlight(risk["evidence"], risk["trigger"]),
            }
        )
    return explained


def summarize(risks):
    counts = {"High": 0, "Medium": 0, "Low": 0}
    for risk in risks:
        counts[risk["level"]] += 1
    return {
        "counts": counts,
        "status": "Needs human review",
        "note": "These flags come from simple rules. They are not legal advice.",
    }