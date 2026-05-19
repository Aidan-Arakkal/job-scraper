from urllib.parse import quote_plus

from utils import fetch_html, get_session, make_job, normalize_space, polite_sleep


GREENHOUSE_COMPANIES = [
    "airbnb",
    "datadog",
    "figma",
    "roblox",
    "stripe",
]

LEVER_COMPANIES = [
    "anduril",
    "netflix",
    "notion",
    "scaleai",
]


def _matches(job: dict, keyword: str, location: str) -> bool:
    haystack = " ".join(
        [
            job.get("title", ""),
            job.get("company", ""),
            job.get("location", ""),
            job.get("description", ""),
        ]
    ).lower()
    keyword_terms = [term for term in keyword.lower().split() if term]
    location_terms = [term for term in location.lower().replace(",", " ").split() if term]
    has_keyword = all(term in haystack for term in keyword_terms)
    has_location = not location_terms or any(term in haystack for term in location_terms)
    return has_keyword and has_location


def _scrape_greenhouse(company: str, keyword: str, location: str) -> list[dict]:
    session = get_session()
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
    data = session.get(url, timeout=20).json()
    jobs = []

    for item in data.get("jobs", []):
        offices = item.get("offices") or []
        departments = item.get("departments") or []
        job_location = normalize_space(
            ", ".join(office.get("name", "") for office in offices if office.get("name"))
        )
        description = normalize_space(item.get("content", ""))
        title = item.get("title", "")
        department = ", ".join(dept.get("name", "") for dept in departments if dept.get("name"))

        job = make_job(
            site="Greenhouse",
            job_id=str(item.get("id", "")),
            title=title,
            company=company.title(),
            location=job_location,
            description=f"{department} {description}",
            posted_date=item.get("updated_at", ""),
            url=item.get("absolute_url", url),
        )
        if _matches(job, keyword, location):
            jobs.append(job)

    return jobs


def _scrape_lever(company: str, keyword: str, location: str) -> list[dict]:
    session = get_session()
    url = f"https://api.lever.co/v0/postings/{company}?mode=json"
    data = session.get(url, timeout=20).json()
    jobs = []

    for item in data:
        categories = item.get("categories") or {}
        lists = item.get("lists") or []
        description = " ".join(section.get("content", "") for section in lists)
        job_location = categories.get("location", "")

        job = make_job(
            site="Lever",
            job_id=item.get("id", ""),
            title=item.get("text", ""),
            company=company.title(),
            location=job_location,
            description=description,
            posted_date=str(item.get("createdAt", "")),
            url=item.get("hostedUrl", ""),
        )
        if _matches(job, keyword, location):
            jobs.append(job)

    return jobs


def scrape_jobs(keyword: str, location: str, num_pages: int = 5) -> list[dict]:
    jobs = []
    max_companies = max(1, num_pages)

    for company in GREENHOUSE_COMPANIES[:max_companies]:
        try:
            company_jobs = _scrape_greenhouse(company, keyword, location)
            print(f"Greenhouse/{company}: {len(company_jobs)} matches")
            jobs.extend(company_jobs)
        except Exception as exc:
            print(f"Greenhouse/{company}: skipped: {exc}")
        polite_sleep(0.5, 1.4)

    for company in LEVER_COMPANIES[:max_companies]:
        try:
            company_jobs = _scrape_lever(company, keyword, location)
            print(f"Lever/{company}: {len(company_jobs)} matches")
            jobs.extend(company_jobs)
        except Exception as exc:
            print(f"Lever/{company}: skipped: {exc}")
        polite_sleep(0.5, 1.4)

    return jobs
