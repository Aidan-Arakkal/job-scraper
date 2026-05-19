import os
from pathlib import Path
from urllib.parse import quote_plus

from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from utils import make_job, polite_sleep, random_user_agent, retry


SEARCH_URL = "https://www.linkedin.com/jobs/search/?keywords={keyword}&location={location}&start={start}"
POSTING_API = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
DEBUG_DIR = Path("debug")


def _extract_job_ids(page) -> list[str]:
    ids = set()
    for element in page.locator("[data-job-id]").all():
        job_id = element.get_attribute("data-job-id")
        if job_id:
            ids.add(job_id)
    return list(ids)


def _save_debug_artifacts(page, page_num: int) -> None:
    DEBUG_DIR.mkdir(exist_ok=True)
    html_path = DEBUG_DIR / f"linkedin-page-{page_num}.html"
    screenshot_path = DEBUG_DIR / f"linkedin-page-{page_num}.png"
    html_path.write_text(page.content(), encoding="utf-8")
    page.screenshot(path=str(screenshot_path), full_page=True)
    print(f"LinkedIn debug saved: {html_path} and {screenshot_path}")


def _parse_posting_html(job_id: str, html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.select_one("h2.top-card-layout__title")
    company = soup.select_one("a.topcard__org-name-link, span.topcard__flavor")
    location = soup.select_one("span.topcard__flavor--bullet")
    description = soup.select_one("div.show-more-less-html__markup")
    posted = soup.select_one("span.posted-time-ago__text")

    return make_job(
        site="LinkedIn",
        job_id=job_id,
        title=title.get_text(" ", strip=True) if title else "",
        company=company.get_text(" ", strip=True) if company else "",
        location=location.get_text(" ", strip=True) if location else "",
        description=description.get_text(" ", strip=True) if description else "",
        posted_date=posted.get_text(" ", strip=True) if posted else "",
        url=f"https://www.linkedin.com/jobs/view/{job_id}",
    )


@retry()
def _load_posting(context, job_id: str) -> dict:
    page = context.new_page()
    page.goto(POSTING_API.format(job_id=job_id), wait_until="domcontentloaded", timeout=30000)
    html = page.content()
    page.close()
    return _parse_posting_html(job_id, html)


@retry()
def scrape_jobs(keyword: str, location: str, num_pages: int = 5) -> list[dict]:
    jobs = []
    li_at = os.getenv("LINKEDIN_LI_AT", "").strip()

    with sync_playwright() as playwright:
        headless = os.getenv("SCRAPER_HEADLESS", "true").lower() != "false"
        browser = playwright.chromium.launch(headless=headless)
        context = browser.new_context(user_agent=random_user_agent(), locale="en-US")

        if li_at:
            context.add_cookies(
                [
                    {
                        "name": "li_at",
                        "value": li_at,
                        "domain": ".linkedin.com",
                        "path": "/",
                        "httpOnly": True,
                        "secure": True,
                        "sameSite": "Lax",
                    }
                ]
            )

        search_page = context.new_page()
        job_ids = []

        for page_num in range(num_pages):
            start = page_num * 25
            url = SEARCH_URL.format(
                keyword=quote_plus(keyword),
                location=quote_plus(location),
                start=start,
            )
            search_page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                search_page.wait_for_selector("[data-job-id]", timeout=12000)
            except PlaywrightTimeoutError:
                print(f"LinkedIn page {page_num + 1}: no job cards found")
                if page_num == 0:
                    _save_debug_artifacts(search_page, page_num + 1)

            search_page.mouse.wheel(0, 2200)
            polite_sleep(0.8, 2.0)
            page_job_ids = _extract_job_ids(search_page)
            print(f"LinkedIn page {page_num + 1}: extracted {len(page_job_ids)} job IDs")
            job_ids.extend(page_job_ids)
            polite_sleep()

        for job_id in sorted(set(job_ids)):
            try:
                jobs.append(_load_posting(context, job_id))
            except Exception as exc:
                print(f"LinkedIn job {job_id}: skipped after error: {exc}")
            polite_sleep(0.8, 2.4)

        browser.close()

    return jobs
