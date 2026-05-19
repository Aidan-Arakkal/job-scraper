from urllib.parse import quote_plus

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from utils import make_job, polite_sleep, random_user_agent, retry


SEARCH_URL = "https://www.glassdoor.com/Job/jobs.htm?sc.keyword={keyword}&p={page}"


@retry()
def scrape_jobs(keyword: str, location: str, num_pages: int = 5) -> list[dict]:
    jobs = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(user_agent=random_user_agent(), locale="en-US")
        page = context.new_page()

        for page_num in range(1, num_pages + 1):
            url = SEARCH_URL.format(keyword=quote_plus(keyword), page=page_num)
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_selector("div.JobCard_jobCardContainer__", timeout=15000)
            except PlaywrightTimeoutError:
                print(f"Glassdoor page {page_num}: no job cards found")

            cards = page.locator("div.JobCard_jobCardContainer__").all()
            for card in cards:
                title_node = card.locator("a.JobCard_jobTitle").first
                company_node = card.locator("span.EmpInfo").first
                location_node = card.locator("div.JobCard_location").first

                title = title_node.inner_text(timeout=2000) if title_node.count() else ""
                company = company_node.inner_text(timeout=2000) if company_node.count() else ""
                job_location = location_node.inner_text(timeout=2000) if location_node.count() else location
                href = title_node.get_attribute("href") if title_node.count() else ""
                job_url = href if href and href.startswith("http") else f"https://www.glassdoor.com{href or ''}"
                job_id = job_url.rstrip("/").split("/")[-1] if job_url else ""

                jobs.append(
                    make_job(
                        site="Glassdoor",
                        job_id=job_id,
                        title=title,
                        company=company,
                        location=job_location,
                        url=job_url,
                    )
                )

            polite_sleep()

        browser.close()

    return jobs
