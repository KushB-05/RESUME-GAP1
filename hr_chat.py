"""
hr_chat.py
----------
Senior HR Manager mock-interview chat.

The chat uses the same Gemini API key as the main analysis.
"""

from google import genai
from google.genai import types

MODEL_NAME = "gemini-2.5-flash"

_client = None


def configure_gemini(api_key: str):
    """Configure Gemini for the HR chat."""

    global _client

    if not api_key or not api_key.strip():
        raise ValueError("Gemini API key is missing.")

    _client = genai.Client(api_key=api_key.strip())


def _get_client():
    if _client is None:
        raise RuntimeError("Gemini is not configured.")

    return _client


def start_hr_chat(
    resume_skills: dict,
    target_job: str,
    missing_skills: list,
):
    """Create an HR chat session."""

    resume_summary = (
        f"Current role: "
        f"{resume_skills.get('current_role', 'N/A')}\n"
        f"Experience: "
        f"{resume_skills.get('years_experience', 'N/A')}\n"
        f"Technical skills: "
        f"{', '.join(resume_skills.get('technical_skills', []))}\n"
        f"Tools: "
        f"{', '.join(resume_skills.get('tools_and_platforms', []))}"
    )

    system_instruction = f"""
You are a Senior HR Manager.

Target role:
{target_job}

Candidate profile:
{resume_summary}

Missing skills:
{', '.join(missing_skills) or 'No major missing skills'}

Give direct and practical interview and career advice.
Be honest and encouraging.
Ask follow-up questions when useful.
Do not invent facts about the candidate.
Keep answers concise.
"""

    chat = _get_client().chats.create(
        model=MODEL_NAME,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction
        ),
    )

    return chat


def send_hr_message(
    chat_session,
    user_message: str,
) -> str:
    """Send a message to the HR chat."""

    if not user_message.strip():
        return "Please enter a message."

    response = chat_session.send_message(
        user_message.strip()
    )

    text = getattr(
        response,
        "text",
        None,
    )

    if not text:
        raise ValueError(
            "Gemini returned an empty HR response."
        )

    return text.strip()
