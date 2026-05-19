from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup

from utils import fetch_html, get_session, make_job, polite_sleep


DEFAULT_BOARD_URL = "https://jobs.github.com/positions"


def build_url(board_url: str, keyword: str, location: str, page: int) -> str:
    params = {
        "description": keyword,
        "location": location,
        "page": page + 1,
    }
    separator = "&" if "?" in board_url else "?"
    return f"{board_url}{separator}{urlencode(params)}"


def scrape_jobs(
    keyword: str,
    location: str,
    num_pages: int = 5,
    board_url: str = DEFAULT_BOARD_URL,
) -> list[dict]:
    session = get_session()
    jobs = []

    for page in range(num_pages):
        url = build_url(board_url, keyword, location, page)
        html = fetch_html(session, url)
        soup = BeautifulSoup(html, "html.parser")

        for card in soup.select("div.position"):
            title_node = card.select_one("h4.title")
            company_node = card.select_one("span.company")
            link_node = card.select_one("a[href]")

            href = link_node.get("href", "") if link_node else ""
            job_url = urljoin(board_url, href)
            job_id = job_url.rstrip("/").split("/")[-1] if job_url else ""

            jobs.append(
                make_job(
                    site="GitHub-style",
                    job_id=job_id,
                    title=title_node.get_text(" ", strip=True) if title_node else "",
                    company=company_node.get_text(" ", strip=True) if company_node else "",
                    location=location,
                    url=job_url,
                )
            )

        polite_sleep()

    return jobs
