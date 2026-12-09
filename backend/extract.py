import html
import io
import re
from pathlib import Path

import pymupdf
from PIL import Image, ImageSequence

OCR_MIN_CHARS = 20  # a PDF page with less text than this is treated as scanned

TEXT_TYPES = {".txt", ".md", ".csv", ".log"}
HTML_TYPES = {".html", ".htm"}
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
SUPPORTED = {".pdf", ".docx"} | TEXT_TYPES | HTML_TYPES | IMAGE_TYPES

TESSERACT_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def ocr_image(image) -> str:
    """Read text from an image. Raises RuntimeError if OCR is not set up."""
    try:
        import pytesseract
    except ImportError:
        raise RuntimeError("Run: pip install pytesseract pillow")

    if TESSERACT_PATH.exists():
        pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)
    try:
        return pytesseract.image_to_string(image.convert("RGB"))
    except pytesseract.TesseractNotFoundError:
        raise RuntimeError(
            "This file needs OCR, but Tesseract is not installed. "
            "Install Tesseract and try again."
        )


def read_pdf(path: Path) -> list[dict]:
    pages = []
    with pymupdf.open(path) as pdf:
        for index, page in enumerate(pdf):
            text = page.get_text()
            if len(text.strip()) < OCR_MIN_CHARS:  # scanned page, use OCR
                pix = page.get_pixmap(dpi=200)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                text = ocr_image(image)
            pages.append({"page": index + 1, "text": text})
    return pages


def read_docx(path: Path) -> list[dict]:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(path)
    lines = []
    for child in doc.element.body.iterchildren():
        if child.tag.endswith("}p"):
            lines.append(Paragraph(child, doc).text)
        elif child.tag.endswith("}tbl"):
            for row in Table(child, doc).rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
    # Word files do not store page numbers, so everything counts as page 1
    return [{"page": 1, "text": "\n".join(lines)}]


def read_text(path: Path) -> list[dict]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return [{"page": 1, "text": text}]


def read_html(path: Path) -> list[dict]:
    text = read_text(path)[0]["text"]
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|h[1-6]|li|tr)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return [{"page": 1, "text": "\n".join(line for line in lines if line)}]


def read_image(path: Path) -> list[dict]:
    pages = []
    with Image.open(path) as img:
        for number, frame in enumerate(ImageSequence.Iterator(img), start=1):
            pages.append({"page": number, "text": ocr_image(frame)})
    return pages


def extract_pages(path: Path) -> list[dict]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return read_pdf(path)
    if ext == ".docx":
        return read_docx(path)
    if ext in TEXT_TYPES:
        return read_text(path)
    if ext in HTML_TYPES:
        return read_html(path)
    if ext in IMAGE_TYPES:
        return read_image(path)
    raise RuntimeError(f"Unsupported file type: {ext}")