"""
Resume Skill Gap Analyzer
--------------------------
Upload a resume -> enter a target job -> analyze the skill gap ->
get an ATS score, learning roadmap, rewritten resume, job openings,
and an HR mock-interview chat.

Run:
    streamlit run app.py
"""

import os
import streamlit as st
from dotenv import load_dotenv

from resume_parser import extract_text_from_pdf, clean_resume_text, ResumeParseError
from skill_analyzer import (
    configure_gemini,
    extract_resume_skills,
    get_target_role_skills,
    compute_skill_gap,
    generate_learning_roadmap,
)
from ats_scorer import compute_ats_score
from resumerewriter import (
    configure_gemini as configure_rewriter,
    generate_rewritten_resume,
    resume_text_to_pdf_bytes,
)
from job_search import configure_tavily, search_job_openings
from hr_chat import (
    configure_gemini as configure_hr_chat,
    start_hr_chat,
    send_hr_message,
)
from pdf_viewer import show_pdf_inline

load_dotenv()

st.set_page_config(
    page_title="Resume Skill Gap Analyzer",
    page_icon="🎯",
    layout="wide",
)

# ------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------

st.sidebar.title("⚙️ Setup")

gemini_env_key = os.getenv("GEMINI_API_KEY", "")
gemini_api_key = st.sidebar.text_input(
    "Gemini API Key",
    value=gemini_env_key,
    type="password",
)

tavily_env_key = os.getenv("TAVILY_API_KEY", "")
tavily_api_key = st.sidebar.text_input(
    "Tavily API Key",
    value=tavily_env_key,
    type="password",
)

st.sidebar.markdown("---")
st.sidebar.write(
    """
**How it works**

1. Upload your resume PDF
2. Enter the target job
3. Analyze your skill gap
4. Check ATS score
5. Rewrite and download the resume
6. Find job openings
7. Practice with an HR manager
"""
)

# ------------------------------------------------------------
# Main input
# ------------------------------------------------------------

st.title("🎯 Resume Skill Gap Analyzer")
st.caption(
    "Find the gap between your resume and your target job, "
    "then get a practical plan to improve it."
)

col1, col2 = st.columns(2)

with col1:
    resume_file = st.file_uploader(
        "Upload your resume",
        type=["pdf"],
    )

    if resume_file is not None:
        resume_bytes = resume_file.getvalue()
        st.session_state["resume_bytes"] = resume_bytes

        with st.expander("📄 Preview uploaded resume"):
            show_pdf_inline(resume_bytes, height=450)

with col2:
    target_job = st.text_input(
        "Target job title",
        placeholder="e.g. Data Analyst",
    )

    job_description = st.text_area(
        "Job description (optional)",
        placeholder="Paste a real job description here...",
        height=120,
    )

    job_location = st.text_input(
        "Preferred location (optional)",
        placeholder="e.g. Delhi, Remote",
    )

analyze_clicked = st.button(
    "🔍 Analyze Skill Gap",
    type="primary",
    use_container_width=True,
)

# ------------------------------------------------------------
# Main analysis pipeline
# ------------------------------------------------------------

if analyze_clicked:

    if not gemini_api_key:
        st.error("Please enter your Gemini API key.")
        st.stop()

    resume_bytes = st.session_state.get("resume_bytes")

    if not resume_bytes:
        st.error("Please upload a resume PDF.")
        st.stop()

    if not target_job.strip():
        st.error("Please enter a target job title.")
        st.stop()

    try:
        configure_gemini(gemini_api_key)
        configure_rewriter(gemini_api_key)
        configure_hr_chat(gemini_api_key)

        with st.spinner("Reading your resume..."):
            raw_text = extract_text_from_pdf(resume_bytes)
            resume_text = clean_resume_text(raw_text)

        with st.spinner("Extracting your skills..."):
            resume_skills = extract_resume_skills(resume_text)

        with st.spinner("Finding the skills needed for the target role..."):
            target_skills = get_target_role_skills(
                target_job,
                job_description,
            )

        gap = compute_skill_gap(
            resume_skills,
            target_skills,
        )

        missing_skills = (
            gap["missing_must_have"]
            + gap["missing_good_to_have"]
        )

        with st.spinner("Building your learning roadmap..."):
            roadmap = generate_learning_roadmap(
                missing_skills,
                target_job,
            )

        with st.spinner("Checking ATS-friendliness..."):
            ats_result = compute_ats_score(
                resume_text,
                resume_skills,
            )

        st.session_state["result"] = {
            "resume_text": resume_text,
            "resume_skills": resume_skills,
            "target_skills": target_skills,
            "gap": gap,
            "roadmap": roadmap,
            "target_job": target_job,
            "job_location": job_location,
            "ats_result": ats_result,
        }

        st.session_state.pop("rewritten_resume", None)
        st.session_state.pop("job_results", None)
        st.session_state.pop("hr_chat_session", None)
        st.session_state.pop("hr_chat_history", None)

        st.success("Analysis completed successfully.")

    except ResumeParseError as e:
        st.error(str(e))

    except Exception as e:
        st.error(f"Analysis failed: {e}")


# ------------------------------------------------------------
# Results
# ------------------------------------------------------------

if "result" in st.session_state:

    result = st.session_state["result"]

    resume_text = result["resume_text"]
    resume_skills = result["resume_skills"]
    target_skills = result["target_skills"]
    gap = result["gap"]
    roadmap = result["roadmap"]
    ats_result = result["ats_result"]
    target_job = result["target_job"]

    tab_gap, tab_ats, tab_rewrite, tab_jobs, tab_chat = st.tabs(
        [
            "📊 Skill Gap",
            "✅ ATS Score",
            "📝 Rewritten Resume",
            "🔗 Job Openings",
            "💬 Chat with HR",
        ]
    )

    # --------------------------------------------------------
    # TAB 1 - Skill Gap
    # --------------------------------------------------------

    with tab_gap:

        st.subheader(
            f"Skill Match: {gap['match_percentage']}% for {target_job}"
        )

        st.progress(
            min(gap["match_percentage"] / 100, 1.0)
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Matched skills",
            len(gap["matched_skills"]),
        )

        c2.metric(
            "Missing must-have",
            len(gap["missing_must_have"]),
        )

        c3.metric(
            "Missing good-to-have",
            len(gap["missing_good_to_have"]),
        )

        st.markdown("---")

        left, right = st.columns(2)

        with left:
            st.markdown("### 📄 Your Profile")
            st.write(
                f"**Current role:** "
                f"{resume_skills.get('current_role', 'N/A')}"
            )
            st.write(
                f"**Experience:** "
                f"{resume_skills.get('years_experience', 'N/A')}"
            )
            st.write(
                "**Technical skills:** "
                + ", ".join(
                    resume_skills.get("technical_skills", [])
                )
            )
            st.write(
                "**Tools & platforms:** "
                + ", ".join(
                    resume_skills.get("tools_and_platforms", [])
                )
            )

        with right:
            st.markdown(
                f"### 🎯 Target: "
                f"{target_skills.get('role', target_job)}"
            )
            st.write(
                "**Must-have skills:** "
                + ", ".join(
                    target_skills.get("must_have_skills", [])
                )
            )
            st.write(
                "**Good-to-have skills:** "
                + ", ".join(
                    target_skills.get("good_to_have_skills", [])
                )
            )

        st.markdown("---")
        st.markdown("### ✅ Matched Skills")

        if gap["matched_skills"]:
            st.success(", ".join(gap["matched_skills"]))
        else:
            st.info("No matching skills were found.")

        st.markdown("### ❌ Missing Skills")

        missing1, missing2 = st.columns(2)

        with missing1:
            st.markdown("**Must-have**")
            for skill in gap["missing_must_have"]:
                st.markdown(f"- 🔴 {skill}")

        with missing2:
            st.markdown("**Good-to-have**")
            for skill in gap["missing_good_to_have"]:
                st.markdown(f"- 🟡 {skill}")

        st.markdown("---")
        st.markdown("### 🗺️ Learning Roadmap")

        if not roadmap:
            st.info("No missing skills found.")
        else:
            for item in roadmap:
                priority = item.get("priority", "Medium")
                icon = "🔴" if priority == "High" else "🟡"

                with st.expander(
                    f"{icon} {item.get('skill', 'Skill')} "
                    f"— {item.get('estimated_time', '')}"
                ):
                    st.write(
                        item.get("why_it_matters", "")
                    )

                    st.markdown("**Steps:**")
                    for step in item.get("learning_steps", []):
                        st.markdown(f"- {step}")

                    st.markdown("**Resources:**")
                    for resource in item.get(
                        "suggested_resources", []
                    ):
                        st.markdown(f"- {resource}")

    # --------------------------------------------------------
    # TAB 2 - ATS
    # --------------------------------------------------------

    with tab_ats:

        st.subheader(
            f"ATS-Friendliness Score: {ats_result['score']}/100"
        )

        st.progress(
            ats_result["score"] / 100
        )

        st.markdown("### Breakdown")

        for item in ats_result["breakdown"]:
            st.write(
                f"**{item['category']}: "
                f"{item['points']}/{item['max_points']}**"
            )
            st.caption(item["feedback"])

        st.markdown("### 🚀 Quick Wins")

        if ats_result["quick_wins"]:
            for win in ats_result["quick_wins"]:
                st.markdown(f"- {win}")
        else:
            st.success("No major issues detected.")

    # --------------------------------------------------------
    # TAB 3 - Rewritten Resume
    # --------------------------------------------------------

    with tab_rewrite:

        st.subheader("📝 AI-Rewritten Resume")

        st.caption(
            "The rewrite improves structure and wording without "
            "inventing skills, experience, employers, or education."
        )

        if st.button("✨ Generate Rewritten Resume"):

            with st.spinner("Rewriting your resume..."):

                try:
                    rewritten = generate_rewritten_resume(
                        resume_text,
                        target_job,
                        gap["missing_must_have"],
                    )

                    st.session_state["rewritten_resume"] = rewritten

                except Exception as e:
                    st.error(
                        f"Could not rewrite the resume: {e}"
                    )

        if "rewritten_resume" in st.session_state:

            rewritten = st.session_state["rewritten_resume"]

            st.text_area(
                "Preview",
                rewritten,
                height=450,
            )

            try:
                pdf_bytes = resume_text_to_pdf_bytes(
                    rewritten
                )

                safe_job_name = (
                    "".join(
                        char
                        if char.isalnum()
                        else "_"
                        for char in target_job
                    )
                    .strip("_")
                    .lower()
                )

                st.download_button(
                    "⬇️ Download Rewritten Resume as PDF",
                    data=pdf_bytes,
                    file_name=f"resume_{safe_job_name}.pdf",
                    mime="application/pdf",
                    type="primary",
                )

            except Exception as e:
                st.error(
                    f"Could not create the PDF: {e}"
                )

    # --------------------------------------------------------
    # TAB 4 - Job Openings
    # --------------------------------------------------------

    with tab_jobs:

        st.subheader("🔗 Job Openings")

        st.caption(
            "Searches job sites using Tavily when a valid API key "
            "is available. If Tavily is unavailable, search links "
            "are provided instead."
        )

        if st.button("🔍 Find Job Openings"):

            with st.spinner(
                f"Searching for {target_job} jobs..."
            ):

                client = None

                if tavily_api_key:
                    try:
                        client = configure_tavily(
                            tavily_api_key
                        )

                        results = search_job_openings(
                            client,
                            target_job,
                            result.get("job_location", ""),
                        )

                        st.session_state["job_results"] = results
                        st.session_state["job_search_fallback"] = False

                    except Exception as e:
                        st.warning(
                            "Tavily search is currently unavailable. "
                            "Showing direct job-search links instead."
                        )
                        st.session_state["job_results"] = []
                        st.session_state["job_search_fallback"] = True
                        st.session_state["job_error"] = str(e)

                else:
                    st.session_state["job_results"] = []
                    st.session_state["job_search_fallback"] = True

        if st.session_state.get("job_search_fallback"):

            st.info(
                "Tavily could not be used right now. "
                "You can still search the main job platforms directly."
            )

            search_links = search_job_openings(
                None,
                target_job,
                result.get("job_location", ""),
            )

            for job in search_links:
                st.markdown(
                    f"**{job['title']}**"
                )
                st.markdown(
                    f"[Search jobs →]({job['url']})"
                )

        elif "job_results" in st.session_state:

            results = st.session_state["job_results"]

            if not results:
                st.info(
                    "No listings found. Try another job title "
                    "or location."
                )

            for job in results:

                with st.container(border=True):
                    st.markdown(
                        f"**{job['title']}**"
                    )
                    st.caption(
                        job.get("snippet", "")
                    )
                    st.markdown(
                        f"[Apply →]({job['url']})"
                    )

    # --------------------------------------------------------
    # TAB 5 - HR Chat
    # --------------------------------------------------------

    with tab_chat:

        st.subheader("💬 Chat with a Senior HR Manager")

        st.caption(
            "Practice interview questions and get career advice "
            "based on your resume and skill gap."
        )

        if "hr_chat_session" not in st.session_state:

            if st.button("Start Chat"):

                try:
                    st.session_state["hr_chat_session"] = (
                        start_hr_chat(
                            resume_skills,
                            target_job,
                            gap["missing_must_have"],
                        )
                    )

                    st.session_state["hr_chat_history"] = []

                    st.rerun()

                except Exception as e:
                    st.error(
                        f"Could not start HR chat: {e}"
                    )

        else:

            for role, message in st.session_state.get(
                "hr_chat_history", []
            ):
                with st.chat_message(role):
                    st.write(message)

            user_message = st.chat_input(
                "Ask the HR manager something..."
            )

            if user_message:

                st.session_state["hr_chat_history"].append(
                    ("user", user_message)
                )

                try:
                    with st.spinner("Thinking..."):
                        reply = send_hr_message(
                            st.session_state["hr_chat_session"],
                            user_message,
                        )
                except Exception as e:
                    reply = f"Error getting response: {e}"

                st.session_state["hr_chat_history"].append(
                    ("assistant", reply)
                )

                st.rerun()
