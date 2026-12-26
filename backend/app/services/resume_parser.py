import io
from pathlib import Path

import pdfplumber
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


def extract_resume_text(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file format: {ext}. Upload a PDF or DOCX resume.")

    if ext == ".pdf":
        text = _extract_pdf(content)
    else:
        text = _extract_docx(content)

    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(cleaned) < 40:
        raise ValueError(
            "Extracted resume text is too short. Avoid scanned image PDFs or Word templates "
            "using embedded content controls."
        )
    return cleaned


def _extract_pdf(content: bytes) -> str:
    chunks: list[str] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text(layout=True) or ""
            if page_text.strip():
                chunks.append(page_text)
    return "\n\n".join(chunks)


def _extract_docx(content: bytes) -> str:
    doc = Document(io.BytesIO(content))
    blocks: list[str] = []
    for item in doc.iter_inner_content():
        if isinstance(item, Paragraph):
            if item.text.strip():
                blocks.append(item.text.strip())
        elif isinstance(item, Table):
            for row in item.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
                if cells:
                    blocks.append(" | ".join(cells))
    return "\n".join(blocks)
