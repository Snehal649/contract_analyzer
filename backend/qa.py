from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MIN_SCORE = 0.05  # below this, we say "not found" instead of guessing

# Helps match everyday words to contract wording
SYNONYMS = {
    "expire": "term lasts months years end",
    "expiry": "term lasts months years end",
    "expires": "term lasts months years end",
    "cost": "payment pay amount usd",
    "price": "payment pay amount usd",
    "pay": "payment invoice days",
    "cancel": "terminate termination notice",
    "end": "terminate termination term",
    "renew": "renews automatically renewal",
    "risk": "liable liability damages",
    "penalty": "liable liability damages",
}


def expand(question: str) -> str:
    extra = [SYNONYMS[w] for w in question.lower().split() if w.strip("?.,") in SYNONYMS]
    return question + " " + " ".join(extra)


def answer_question(question: str, clauses: list[dict], top_k: int = 3) -> dict:
    if not question.strip():
        return {"question": question, "found": False, "matches": []}

    texts = [c["text"] for c in clauses]
    if not texts:
        return {"question": question, "found": False, "matches": []}

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform(texts + [expand(question)])
    except ValueError:
        return {"question": question, "found": False, "matches": []}

    scores = cosine_similarity(matrix[-1], matrix[:-1])[0]
    ranked = sorted(range(len(texts)), key=lambda i: scores[i], reverse=True)

    matches = []
    for i in ranked[:top_k]:
        if scores[i] >= MIN_SCORE:
            matches.append(
                {
                    "page": clauses[i]["page"],
                    "clause": clauses[i]["number"],
                    "title": clauses[i]["title"],
                    "text": clauses[i]["text"],
                    "score": round(float(scores[i]), 2),
                }
            )

    return {"question": question, "found": bool(matches), "matches": matches}