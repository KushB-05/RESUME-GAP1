"""
skill_analyzer.py
-----------------
Contains the main LLM-based skill analysis.

Workflow:
    1. Extract skills from the resume.
    2. Find skills required for the target role.
    3. Compare both skill sets.
    4. Generate a learning roadmap.
"""

import json
import re
from google import genai

MODEL_NAME = "gemini-3.5-flash"

_client = None


def configure_gemini(api_key: str):
    """Create the Gemini client."""

    global _client

    if not api_key or not api_key.strip():
        raise ValueError("Gemini API key is missing.")

    _client = genai.Client(api_key=api_key.strip())


def _get_client():
    """Return the configured Gemini client."""

    if _client is None:
        raise RuntimeError(
            "Gemini is not configured. "
            "Call configure_gemini() first."
        )

    return _client


def _call_model(prompt: str) -> str:
    """Send a prompt to Gemini and return plain text."""

    response = _get_client().models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )

    text = getattr(response, "text", None)

    if not text:
        raise ValueError(
            "Gemini returned an empty response."
        )

    return text.strip()


def _call_json(prompt: str):
    """Ask Gemini for JSON and safely parse the response."""

    raw = _call_model(prompt)

    cleaned = raw.strip()

    if cleaned.startswith("```"):
        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"\s*```$",
            "",
            cleaned,
        ).strip()

    try:
        return json.loads(cleaned)

    except json.JSONDecodeError:
        object_match = re.search(
            r"\{.*\}",
            cleaned,
            re.DOTALL,
        )

        array_match = re.search(
            r"\[.*\]",
            cleaned,
            re.DOTALL,
        )

        match = object_match or array_match

        if not match:
            raise ValueError(
                f"Gemini did not return valid JSON:\n{raw}"
            )

        return json.loads(match.group(0))


def extract_resume_skills(resume_text: str) -> dict:
    """Extract skills and profile information from the resume."""

    prompt = f"""
You are an expert technical recruiter.

Read the resume below and extract only information supported
by the resume.

Return ONLY valid JSON with this exact structure:

{{
    "current_role": "",
    "years_experience": "",
    "technical_skills": [],
    "soft_skills": [],
    "tools_and_platforms": []
}}

Rules:
- Do not invent skills.
- Keep the lists concise.
- Normalize common names such as ReactJS -> React.
- If something is unknown, use an empty value.

RESUME:
{resume_text}
"""

    result = _call_json(prompt)

    return {
        "current_role": result.get("current_role", ""),
        "years_experience": result.get(
            "years_experience", ""
        ),
        "technical_skills": result.get(
            "technical_skills", []
        ),
        "soft_skills": result.get(
            "soft_skills", []
        ),
        "tools_and_platforms": result.get(
            "tools_and_platforms", []
        ),
    }


def get_target_role_skills(
    job_title: str,
    job_description: str = "",
) -> dict:
    """Find skills normally required for a target job."""

    extra_context = ""

    if job_description.strip():
        extra_context = f"""
JOB DESCRIPTION:
{job_description}
"""

    prompt = f"""
You are an experienced technical hiring manager.

Identify practical skills normally required for:

TARGET ROLE:
{job_title}

{extra_context}

Return ONLY valid JSON:

{{
    "role": "{job_title}",
    "must_have_skills": [],
    "good_to_have_skills": [],
    "typical_tools": []
}}

Rules:
- Keep must-have skills to about 12.
- Keep good-to-have skills to about 10.
- Prefer technical and practical skills.
- Do not use vague buzzwords.
"""

    result = _call_json(prompt)

    return {
        "role": result.get("role", job_title),
        "must_have_skills": result.get(
            "must_have_skills", []
        ),
        "good_to_have_skills": result.get(
            "good_to_have_skills", []
        ),
        "typical_tools": result.get(
            "typical_tools", []
        ),
    }


def _normalize(skill: str) -> str:
    """Normalize a skill for comparison."""

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(skill).lower(),
    )


def compute_skill_gap(
    resume_skills: dict,
    target_skills: dict,
) -> dict:
    """Compare resume skills with target-role skills."""

    candidate_skills = (
        resume_skills.get("technical_skills", [])
        + resume_skills.get("tools_and_platforms", [])
    )

    candidate_normalized = {
        _normalize(skill)
        for skill in candidate_skills
    }

    matched = []
    missing_must_have = []
    missing_good_to_have = []

    for skill in target_skills.get(
        "must_have_skills", []
    ):
        if _normalize(skill) in candidate_normalized:
            matched.append(skill)
        else:
            missing_must_have.append(skill)

    for skill in target_skills.get(
        "good_to_have_skills", []
    ):
        if _normalize(skill) in candidate_normalized:
            matched.append(skill)
        else:
            missing_good_to_have.append(skill)

    total = (
        len(target_skills.get("must_have_skills", []))
        + len(target_skills.get("good_to_have_skills", []))
    )

    percentage = (
        len(matched) / total * 100
        if total
        else 0
    )

    return {
        "matched_skills": matched,
        "missing_must_have": missing_must_have,
        "missing_good_to_have": missing_good_to_have,
        "match_percentage": round(percentage, 1),
    }


def generate_learning_roadmap(
    missing_skills: list,
    job_title: str,
) -> list:
    """Generate a practical roadmap for missing skills."""

    if not missing_skills:
        return []

    skills = ", ".join(missing_skills)

    prompt = f"""
You are a career coach.

The candidate wants to become a:
{job_title}

Missing skills:
{skills}

Create a practical learning roadmap.

Return ONLY a JSON array:

[
    {{
        "skill": "",
        "priority": "High",
        "why_it_matters": "",
        "learning_steps": [],
        "suggested_resources": [],
        "estimated_time": ""
    }}
]

Rules:
- One object per missing skill.
- Use High or Medium priority.
- Give 3-5 practical learning steps.
- Give real resource names.
- Do not invent URLs.
"""

    result = _call_json(prompt)

    if isinstance(result, list):
        return result

    if isinstance(result, dict):
        for value in result.values():
            if isinstance(value, list):
                return value

    return []
