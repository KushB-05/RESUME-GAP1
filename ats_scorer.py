"""
ats_scorer.py
-------------
Simple rule-based ATS score.
"""

import re

MAX_SCORE = 100

SECTION_HEADERS = [
    "experience",
    "work experience",
    "professional experience",
    "education",
    "skills",
    "projects",
    "summary",
    "objective",
    "certifications",
    "achievements",
]

ACTION_VERBS = [
    "led",
    "built",
    "created",
    "developed",
    "designed",
    "implemented",
    "managed",
    "improved",
    "increased",
    "reduced",
    "launched",
    "delivered",
    "achieved",
    "optimized",
    "automated",
    "analyzed",
    "coordinated",
    "spearheaded",
    "streamlined",
]

EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
)

PHONE_RE = re.compile(
    r"(\+?\d{1,3}[-.\s]?)?"
    r"\(?\d{2,4}\)?[-.\s]?"
    r"\d{3,4}[-.\s]?\d{3,4}"
)

LINKEDIN_RE = re.compile(
    r"linkedin\.com/in/[A-Za-z0-9\-_/]+",
    re.IGNORECASE,
)

BULLET_RE = re.compile(
    r"^[•\-\*]\s+",
    re.MULTILINE,
)

NUMBER_RE = re.compile(
    r"\b\d+(?:\.\d+)?%?\b"
)


def compute_ats_score(
    resume_text: str,
    resume_skills: dict,
) -> dict:
    """Calculate a deterministic ATS score."""

    breakdown = []
    quick_wins = []

    text_lower = resume_text.lower()

    # Contact information
    points = 0
    feedback = []

    if EMAIL_RE.search(resume_text):
        points += 6
    else:
        feedback.append("No email address detected.")
        quick_wins.append(
            "Add an email address near the top."
        )

    if PHONE_RE.search(resume_text):
        points += 5
    else:
        feedback.append("No phone number detected.")

    if LINKEDIN_RE.search(resume_text):
        points += 4
    else:
        feedback.append("No LinkedIn URL detected.")
        quick_wins.append(
            "Add your LinkedIn profile URL."
        )

    breakdown.append({
        "category": "Contact Info",
        "points": points,
        "max_points": 15,
        "feedback": " ".join(feedback)
        or "Contact information looks complete.",
    })

    # Section structure
    found_sections = []

    for header in SECTION_HEADERS:
        if header in text_lower:
            found_sections.append(header)

    core_sections = set()

    for header in found_sections:
        if "experience" in header:
            core_sections.add("experience")
        else:
            core_sections.add(header)

    points = min(
        20,
        len(core_sections) * 5,
    )

    missing = {
        "experience",
        "education",
        "skills",
    } - core_sections

    if missing:
        quick_wins.append(
            "Add clear headers for: "
            + ", ".join(sorted(missing))
        )

    breakdown.append({
        "category": "Section Structure",
        "points": points,
        "max_points": 20,
        "feedback": (
            "Detected sections: "
            + ", ".join(sorted(core_sections))
            if core_sections
            else "No standard sections detected."
        ),
    })

    # Bullets
    bullet_count = len(
        BULLET_RE.findall(resume_text)
    )

    points = min(15, bullet_count)

    if bullet_count < 5:
        quick_wins.append(
            "Use more bullet points for achievements."
        )

    breakdown.append({
        "category": "Bullet Formatting",
        "points": points,
        "max_points": 15,
        "feedback": (
            f"{bullet_count} bullet points detected."
        ),
    })

    # Action verbs
    verb_hits = sum(
        1
        for verb in ACTION_VERBS
        if re.search(
            rf"\b{verb}\b",
            text_lower,
        )
    )

    points = min(
        15,
        verb_hits * 2,
    )

    if verb_hits < 4:
        quick_wins.append(
            "Start more achievement bullets "
            "with strong action verbs."
        )

    breakdown.append({
        "category": "Action Verbs",
        "points": points,
        "max_points": 15,
        "feedback": (
            f"{verb_hits} distinct action verbs detected."
        ),
    })

    # Quantified impact
    number_matches = NUMBER_RE.findall(
        resume_text
    )

    points = min(
        15,
        len(number_matches),
    )

    if len(number_matches) < 3:
        quick_wins.append(
            "Add numbers, percentages, time saved, "
            "or measurable results where appropriate."
        )

    breakdown.append({
        "category": "Quantified Impact",
        "points": points,
        "max_points": 15,
        "feedback": (
            f"{len(number_matches)} numeric data points detected."
        ),
    })

    # Length
    word_count = len(
        resume_text.split()
    )

    if 350 <= word_count <= 900:
        points = 10
        feedback = (
            f"{word_count} words - good length."
        )

    elif word_count < 350:
        points = max(
            0,
            int(word_count / 35),
        )
        feedback = (
            f"{word_count} words - resume may be too short."
        )
        quick_wins.append(
            "Add more useful detail to your experience."
        )

    else:
        points = max(
            0,
            10 - int(
                (word_count - 900) / 100
            ),
        )
        feedback = (
            f"{word_count} words - resume may be too long."
        )
        quick_wins.append(
            "Trim unnecessary content."
        )

    breakdown.append({
        "category": "Length",
        "points": points,
        "max_points": 10,
        "feedback": feedback,
    })

    # Skills
    skill_count = (
        len(
            resume_skills.get(
                "technical_skills",
                [],
            )
        )
        + len(
            resume_skills.get(
                "tools_and_platforms",
                [],
            )
        )
    )

    points = min(10, skill_count)

    breakdown.append({
        "category": "Skills Keywords",
        "points": points,
        "max_points": 10,
        "feedback": (
            f"{skill_count} technical skills/tools detected."
        ),
    })

    total = sum(
        item["points"]
        for item in breakdown
    )

    return {
        "score": min(
            MAX_SCORE,
            total,
        ),
        "breakdown": breakdown,
        "quick_wins": quick_wins[:6],
    }
