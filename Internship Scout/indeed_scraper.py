from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup

from utils import fetch_html, get_session, make_job, polite_sleep


BASE_URL = "https://www.indeed.com/jobs"


def build_url(keyword: str, location: str, page: int) -> str:
    params = {
        "q": keyword,
        "l": location,
        "start": page * 10,
    }
    return f"{BASE_URL}?{urlencode(params)}"


def scrape_jobs(keyword: str, location: str, num_pages: int = 5) -> list[dict]:
    session = get_session()
    jobs = []

    for page in range(num_pages):
        url = build_url(keyword, location, page)
        html = fetch_html(session, url)
        soup = BeautifulSoup(html, "html.parser")

        for card in soup.select("div.job_seen_beacon"):
            title_node = card.select_one("h2.jobTitle")
            company_node = card.select_one("span.companyName")
            location_node = card.select_one("div.companyLocation")
            link_node = card.select_one("a.jcs-JobTitle")

            href = link_node.get("href", "") if link_node else ""
            job_url = urljoin("https://www.indeed.com", href)
            job_id = ""
            if "jk=" in job_url:
                job_id = job_url.split("jk=", 1)[1].split("&", 1)[0]

            jobs.append(
                make_job(
                    site="Indeed",
                    job_id=job_id,
                    title=title_node.get_text(" ", strip=True) if title_node else "",
                    company=company_node.get_text(" ", strip=True) if company_node else "",
                    location=location_node.get_text(" ", strip=True) if location_node else "",
                    url=job_url,
                )
            )

        polite_sleep()

    return jobs
