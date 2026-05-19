import argparse
import sys

from dotenv import load_dotenv

from github_scraper import scrape_jobs as scrape_github_jobs
from glassdoor_scraper import scrape_jobs as scrape_glassdoor_jobs
from github_lists_scraper import scrape_jobs as scrape_github_list_jobs
from indeed_scraper import scrape_jobs as scrape_indeed_jobs
from linkedin_scraper import scrape_jobs as scrape_linkedin_jobs
from company_boards_scraper import scrape_jobs as scrape_company_board_jobs
from utils import dedupe_jobs, export_jobs


KEYWORD = "software engineer"
LOCATION = "United States"
NUM_PAGES = 5


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape internship job postings.")
    parser.add_argument("--keyword", default=KEYWORD)
    parser.add_argument("--location", default=LOCATION)
    parser.add_argument("--pages", type=int, default=NUM_PAGES)
    parser.add_argument("--skip-linkedin", action="store_true")
    parser.add_argument("--skip-indeed", action="store_true")
    parser.add_argument("--skip-glassdoor", action="store_true")
    parser.add_argument("--skip-github", action="store_true")
    parser.add_argument("--skip-github-lists", action="store_true")
    parser.add_argument("--skip-company-boards", action="store_true")
    return parser.parse_args()


def run_scraper(name: str, scraper, keyword: str, location: str, num_pages: int) -> list[dict]:
    try:
        jobs = scraper(keyword=keyword, location=location, num_pages=num_pages)
        print(f"{name}: {len(jobs)} jobs")
        return jobs
    except Exception as exc:
        print(f"{name}: failed: {exc}")
        return []


def safe_print(value: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(value.encode(encoding, errors="replace").decode(encoding, errors="replace"))


def main() -> None:
    load_dotenv()
    args = parse_args()

    all_jobs = []
    if not args.skip_linkedin:
        all_jobs.extend(run_scraper("LinkedIn", scrape_linkedin_jobs, args.keyword, args.location, args.pages))
    if not args.skip_indeed:
        all_jobs.extend(run_scraper("Indeed", scrape_indeed_jobs, args.keyword, args.location, args.pages))
    if not args.skip_glassdoor:
        all_jobs.extend(run_scraper("Glassdoor", scrape_glassdoor_jobs, args.keyword, args.location, args.pages))
    if not args.skip_github:
        all_jobs.extend(run_scraper("GitHub-style", scrape_github_jobs, args.keyword, args.location, args.pages))
    if not args.skip_github_lists:
        all_jobs.extend(run_scraper("Curated GitHub lists", scrape_github_list_jobs, args.keyword, args.location, args.pages))
    if not args.skip_company_boards:
        all_jobs.extend(run_scraper("Company boards", scrape_company_board_jobs, args.keyword, args.location, args.pages))

    jobs = dedupe_jobs(all_jobs)
    export_jobs(jobs, csv_path="jobs.csv", json_path="jobs.json")

    print(f"Total unique jobs: {len(jobs)}")
    print("Wrote jobs.csv and jobs.json")
    print("First 5 jobs:")
    for job in jobs[:5]:
        safe_print(f"- [{job['site']}] {job['title']} at {job['company']} ({job['location']})")


if __name__ == "__main__":
    main()
