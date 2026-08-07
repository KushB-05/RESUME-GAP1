"""
resumerewriter.py
-----------------
Uses Gemini to rewrite a resume and FPDF2 to create a PDF.

The rewrite does not invent experience or skills.
The PDF code is deliberately simple so it remains easy to understand
and avoids common FPDF2 wrapping/Unicode errors.
"""

import re
from fpdf import FPDF
from google import genai

MODEL_NAME = "gemini-3.5-flash"

_client = None


def configure_gemini(api_key: str):
    """Configure Gemini for resume rewriting."""

    global _client

    if not api_key or not api_key.strip():
        raise ValueError("Gemini API key is missing.")

    _client = genai.Client(
        api_key=api_key.strip()
    )


def _get_client():
    if _client is None:
        raise RuntimeError(
            "Gemini is not configured."
        )

    return _client


def generate_rewritten_resume(
    resume_text: str,
    target_job: str,
    missing_must_have: list,
) -> str:
    """Generate a cleaner ATS-friendly resume."""

    missing_note = ""

    if missing_must_have:
        missing_note = (
            "The candidate is missing these skills: "
            + ", ".join(missing_must_have)
            + ". Do not claim they have these skills."
        )

    prompt = f"""
You are an expert resume writer.

Rewrite this resume for the target role:
{target_job}

Rules:
- Keep only information supported by the original resume.
- Do not invent employers, jobs, dates, degrees, skills,
  achievements, or numbers.
- Use clear sections such as SUMMARY, SKILLS, EXPERIENCE,
  EDUCATION, PROJECTS, and CERTIFICATIONS when appropriate.
- Use simple bullet points beginning with "-".
- Improve wording and make achievements clearer.
- Keep the result plain text.
- Do not use markdown tables.
- Return only the rewritten resume.

{missing_note}

ORIGINAL RESUME:
{resume_text}
"""

    response = _get_client().models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )

    text = getattr(response, "text", None)

    if not text:
        raise ValueError(
            "Gemini returned an empty rewritten resume."
        )

    return text.strip()


UNICODE_REPLACEMENTS = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2022": "-",
    "\u25cf": "-",
    "\u2026": "...",
    "\u00a0": " ",
    "\u2011": "-",
}


def _sanitize_for_pdf(text: str) -> str:
    """Convert common Unicode characters into safe PDF text."""

    for old, new in UNICODE_REPLACEMENTS.items():
        text = text.replace(old, new)

    return text.encode(
        "latin-1",
        errors="ignore",
    ).decode("latin-1")


def _break_long_tokens(
    line: str,
    max_length: int = 35,
) -> str:
    """Break very long words so FPDF2 can wrap them."""

    words = line.split()
    fixed_words = []

    for word in words:

        if len(word) <= max_length:
            fixed_words.append(word)
            continue

        pieces = [
            word[index:index + max_length]
            for index in range(
                0,
                len(word),
                max_length,
            )
        ]

        fixed_words.append(
            " ".join(pieces)
        )

    return " ".join(fixed_words)


def resume_text_to_pdf_bytes(
    resume_text: str,
) -> bytes:
    """Convert rewritten resume text into PDF bytes."""

    if not resume_text.strip():
        raise ValueError(
            "There is no rewritten resume to convert."
        )

    pdf = FPDF(
        orientation="P",
        unit="mm",
        format="A4",
    )

    pdf.set_margins(
        left=15,
        top=15,
        right=15,
    )

    pdf.set_auto_page_break(
        auto=True,
        margin=15,
    )

    pdf.add_page()
    pdf.set_font(
        "Helvetica",
        size=10,
    )

    for raw_line in resume_text.splitlines():

        line = raw_line.strip()

        if not line:
            pdf.ln(3)
            continue

        line = _sanitize_for_pdf(line)
        line = _break_long_tokens(line)

        is_heading = (
            line.isupper()
            and len(line) <= 45
        )

        if is_heading:
            pdf.set_font(
                "Helvetica",
                style="B",
                size=12,
            )
            pdf.ln(2)
        else:
            pdf.set_font(
                "Helvetica",
                size=10,
            )

        pdf.multi_cell(
            w=0,
            h=6,
            text=line,
            border=0,
            align="L",
        )

    output = pdf.output()

    return bytes(output)
