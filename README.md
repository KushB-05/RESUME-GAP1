# Resume Skill Gap Analyzer

A Streamlit application that:

1. Reads a resume PDF
2. Extracts resume skills
3. Compares them with a target job
4. Calculates the skill gap
5. Generates a learning roadmap
6. Calculates an ATS score
7. Rewrites the resume
8. Generates a downloadable PDF
9. Searches for job openings
10. Provides an HR mock-interview chat

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## API keys

Set:

```text
GEMINI_API_KEY=your_key
TAVILY_API_KEY=your_key
```

or enter them in the Streamlit sidebar.

## Project style

The project is intentionally divided into small Python files and
simple functions so each part is easy to understand, test, and explain.
