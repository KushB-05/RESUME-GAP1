"""
job_search.py
-------------
Searches job openings with Tavily.

If Tavily is unavailable, the app can still show direct
search links for common job platforms.
"""

from urllib.parse import quote_plus
from tavily import TavilyClient


def configure_tavily(api_key: str):
    """Create a Tavily client."""

    if not api_key or not api_key.strip():
        raise ValueError(
            "Tavily API key is missing."
        )

    return TavilyClient(
        api_key=api_key.strip()
    )


def _make_search_links(
    job_title: str,
    location: str = "",
) -> list:
    """Create fallback links without using an API."""

    query = job_title

    if location.strip():
        query += f" {location}"

    encoded = quote_plus(query)

    return [
        {
            "title": "LinkedIn Jobs",
            "url": (
                "https://www.linkedin.com/jobs/search/"
                f"?keywords={encoded}"
            ),
            "snippet": "Search LinkedIn jobs.",
        },
        {
            "title": "Indeed",
            "url": (
                "https://www.indeed.com/jobs"
                f"?q={encoded}"
            ),
            "snippet": "Search Indeed jobs.",
        },
        {
            "title": "Naukri",
            "url": (
                "https://www.naukri.com/"
                f"{quote_plus(job_title)}-jobs"
            ),
            "snippet": "Search Naukri jobs.",
        },
        {
            "title": "Glassdoor",
            "url": (
                "https://www.glassdoor.co.in/"
                "Job/jobs.htm?sc.keyword="
                f"{encoded}"
            ),
            "snippet": "Search Glassdoor jobs.",
        },
    ]


def search_job_openings(
    client,
    job_title: str,
    location: str = "",
) -> list:
    """
    Return job results from Tavily.

    When client is None, return direct search links.
    """

    if client is None:
        return _make_search_links(
            job_title,
            location,
        )

    query = f"{job_title} jobs apply"

    if location.strip():
        query += f" {location}"

    response = client.search(
        query=query,
        search_depth="basic",
        max_results=10,
        include_domains=[
            "linkedin.com",
            "indeed.com",
            "naukri.com",
            "glassdoor.com",
        ],
    )

    results = []

    for item in response.get(
        "results",
        [],
    ):

        url = item.get("url", "")

        if not url:
            continue

        results.append({
            "title": item.get(
                "title",
                "Job Listing",
            ),
            "url": url,
            "snippet": (
                item.get(
                    "content",
                    "",
                )
                or ""
            )[:300],
        })

    return results
