import json
import re
import uuid
from pathlib import Path

import pymupdf
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from analysis import analyze_pages
from compare import compare_documents
from explain import explain_risks, summarize
from policy import load_policy, save_policy
from qa import answer_question
from risk import detect_risks

app = FastAPI(title="Contract Analyzer")

# Lets the React app talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("data/uploads")
PARSED_DIR = Path("data/parsed")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PARSED_DIR.mkdir(parents=True, exist_ok=True)


class Policy(BaseModel):
    min_payment_days: int = Field(ge=1, le=365)
    require_confidentiality: bool
    require_termination: bool


def extract_pages(pdf_path: Path) -> list[dict]:
    """Return the text of each page, keeping page numbers for citations."""
    pages = []
    with pymupdf.open(pdf_path) as pdf:
        for index, page in enumerate(pdf):
            pages.append({"page": index + 1, "text": page.get_text()})
    return pages


def load_document(doc_id: str) -> dict:
    # Only allow hex IDs so nobody can request ../../secret files
    if not re.fullmatch(r"[0-9a-f]{32}", doc_id):
        raise HTTPException(status_code=400, detail="Invalid document ID")
    path = PARSED_DIR / f"{doc_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Document not found")
    return json.loads(path.read_text())


@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files for now")

    doc_id = uuid.uuid4().hex
    pdf_path = UPLOAD_DIR / f"{doc_id}.pdf"
    pdf_path.write_bytes(await file.read())

    pages = extract_pages(pdf_path)
    total_chars = sum(len(p["text"].strip()) for p in pages)

    result = {
        "doc_id": doc_id,
        "filename": file.filename,
        "page_count": len(pages),
        "pages": pages,
        # almost no text usually means a scanned PDF that needs OCR
        "needs_ocr": total_chars < 50,
    }
    (PARSED_DIR / f"{doc_id}.json").write_text(json.dumps(result))

    return {
        "doc_id": doc_id,
        "page_count": len(pages),
        "needs_ocr": result["needs_ocr"],
    }


@app.get("/documents/{doc_id}")
def get_document(doc_id: str):
    return load_document(doc_id)


@app.get("/documents/{doc_id}/analysis")
def get_analysis(doc_id: str):
    doc = load_document(doc_id)
    result = analyze_pages(doc["pages"])
    return {"doc_id": doc_id, "filename": doc["filename"], **result}


@app.get("/documents/{doc_id}/risks")
def get_risks(doc_id: str):
    doc = load_document(doc_id)
    analysis = analyze_pages(doc["pages"])
    risks = detect_risks(analysis["clauses"], load_policy())
    return {"doc_id": doc_id, "filename": doc["filename"], "risks": risks}


@app.get("/documents/{doc_id}/report")
def get_report(doc_id: str):
    doc = load_document(doc_id)
    analysis = analyze_pages(doc["pages"])
    policy = load_policy()
    risks = detect_risks(analysis["clauses"], policy)
    return {
        "doc_id": doc_id,
        "filename": doc["filename"],
        "policy": policy,
        "summary": summarize(risks),
        "findings": explain_risks(risks),
    }


@app.get("/documents/{doc_id}/ask")
def ask(doc_id: str, question: str):
    doc = load_document(doc_id)
    analysis = analyze_pages(doc["pages"])
    return answer_question(question, analysis["clauses"])


@app.get("/compare")
def compare(old_id: str, new_id: str):
    old_doc = load_document(old_id)
    new_doc = load_document(new_id)
    result = compare_documents(old_doc, new_doc, load_policy())
    return {
        "old_filename": old_doc["filename"],
        "new_filename": new_doc["filename"],
        **result,
    }


@app.get("/policy")
def get_policy():
    return load_policy()


@app.put("/policy")
def update_policy(policy: Policy):
    return save_policy(policy.model_dump())