"""
resume_parser.py
----------------
Reads text from an uploaded PDF resume.
"""

import io
import re
import pdfplumber


class ResumeParseError(Exception):
    """Raised when a resume cannot be read properly."""
    pass


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from every page of a PDF."""

    if not file_bytes:
        raise ResumeParseError("The uploaded PDF is empty.")

    text_chunks = []

    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:

            if not pdf.pages:
                raise ResumeParseError(
                    "The PDF does not contain any pages."
                )

            for page in pdf.pages:
                page_text = page.extract_text() or ""
                text_chunks.append(page_text)

    except ResumeParseError:
        raise

    except Exception as e:
        raise ResumeParseError(
            f"Could not open or parse the PDF: {e}"
        )

    full_text = "\n".join(text_chunks).strip()

    if len(full_text) < 30:
        raise ResumeParseError(
            "No readable text was found. "
            "The PDF may be scanned or image-based."
        )

    return full_text


def clean_resume_text(text: str) -> str:
    """Clean unnecessary spaces and blank lines."""

    lines = []

    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()

        if line:
            lines.append(line)

    return "\n".join(lines)
