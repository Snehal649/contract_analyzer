# Contract Analyzer

A full-stack tool that reads contracts, splits them into clauses, flags possible risks with evidence, compares versions, and answers questions with page citations.

> **Important:** Flags come from simple rules and always need human review. This is not legal advice.

## Features

- **Many file types:** PDF (including scanned, via OCR), Word (.docx), text, HTML and images
- **Clause extraction:** numbered clauses with page references, plus parties, dates, amounts and durations
- **Risk flags with evidence:** short payment terms, unlimited liability, automatic renewal, missing confidentiality or termination clauses. The trigger words are highlighted in the clause text
- **Company policies:** the same contract is judged differently depending on settings such as minimum payment days
- **Version comparison:** added, removed and changed clauses, plus new and resolved risks
- **Cited question search:** TF-IDF search that returns matching clauses with page numbers, and says "nothing found" instead of guessing
- **Web dashboard:** React interface with Analyze and Compare tabs

## Screenshots

![Risk report](docs/risk-report.png)
![Compare versions](docs/compare.png)

## Tech stack

Python, FastAPI, PyMuPDF, scikit-learn, python-docx, Tesseract OCR, React (Vite)

## How to run

### Backend

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install fastapi uvicorn python-multipart pymupdf scikit-learn python-docx pytesseract pillow
uvicorn main:app --reload
```

API docs: http://127.0.0.1:8000/docs

Scanned PDFs and images need [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) installed. Everything else works without it.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Evaluation

The risk rules were tested on hand-built contracts, using `evaluate.py`, `evaluate_unseen.py` and `evaluate_fresh.py` in `backend`.

| Test set | Before fixes | After fixes |
|---|---|---|
| Original 8 cases | F1 0.89 | F1 1.00 |
| Unseen 11 cases | F1 0.36 | F1 1.00 (rules tuned on this set) |
| Fresh 12 cases | F1 0.80 (precision 1.00, recall 0.67) | F1 1.00 (rules tuned on this set) |

The "before" numbers are the honest ones: they measure wording the rules had not been tuned on. The "after" numbers only show that the known failures were fixed. These are small, hand-written sets and do not prove accuracy on real-world contracts.

## Limitations

- Rule-based (regular expressions), not a language model
- Only five risk types are checked
- English contracts only
- Word files have no page numbers (cited as page 1)
- OCR can misread digits, which could change a payment term
- Not tested yet on large real-world contracts

## Project structure

```
backend/    FastAPI app, extraction, risk rules, comparison, tests
frontend/   React dashboard
```

## Next steps

- Test on real contracts (CUAD dataset)
- More risk types: indemnity, governing law, IP ownership, non-compete
- Policy editor on the dashboard
- Document types (NDA, employment, lease)