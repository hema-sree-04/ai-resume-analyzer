"""
resume_parser.py

Extracts plain text content from uploaded resume files. Supports PDF
(via PyMuPDF/fitz) and DOCX (via python-docx). This is the only module
that should know how to read raw resume bytes -- everything downstream
(ats_engine, gemini_service) works purely on extracted text.
"""

from __future__ import annotations

from pathlib import Path

import docx
import fitz  # PyMuPDF


class ResumeParsingError(Exception):
    """Raised when a resume file cannot be parsed into text."""


def extract_text_from_pdf(file_path: str | Path) -> str:
    """Extract all text from a PDF, page by page, using PyMuPDF."""
    try:
        text_chunks: list[str] = []
        with fitz.open(file_path) as doc:
            for page in doc:
                text_chunks.append(page.get_text())
        return "\n".join(text_chunks).strip()
    except Exception as exc:  # noqa: BLE001
        raise ResumeParsingError(f"Failed to parse PDF: {exc}") from exc


def extract_text_from_docx(file_path: str | Path) -> str:
    """Extract all paragraph and table text from a DOCX file."""
    try:
        document = docx.Document(str(file_path))
        parts: list[str] = [p.text for p in document.paragraphs if p.text.strip()]

        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text)

        return "\n".join(parts).strip()
    except Exception as exc:  # noqa: BLE001
        raise ResumeParsingError(f"Failed to parse DOCX: {exc}") from exc


def extract_resume_text(file_path: str | Path) -> str:
    """
    Dispatch to the correct extractor based on file extension.

    Raises:
        ResumeParsingError: if the extension is unsupported or parsing
            fails, or if the extracted text is empty (e.g. a scanned,
            image-only PDF with no embedded text layer).
    """
    suffix = Path(file_path).suffix.lower()

    if suffix == ".pdf":
        text = extract_text_from_pdf(file_path)
    elif suffix == ".docx":
        text = extract_text_from_docx(file_path)
    else:
        raise ResumeParsingError(f"Unsupported file extension: {suffix}")

    if not text:
        raise ResumeParsingError(
            "No readable text found in resume. If this is a scanned PDF, "
            "please upload a text-based PDF or DOCX instead."
        )

    return text
