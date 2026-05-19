import csv
import json
import random
import time
from functools import wraps
from pathlib import Path
from typing import Callable, Iterable

import requests


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
]

DEFAULT_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}

FIELDNAMES = [
    "site",
    "job_id",
    "title",
    "company",
    "location",
    "description",
    "posted_date",
    "url",
]


def random_user_agent() -> str:
    return random.choice(USER_AGENTS)


def polite_sleep(min_seconds: float = 1.2, max_seconds: float = 3.8) -> None:
    time.sleep(random.uniform(min_seconds, max_seconds))


def retry(max_attempts: int = 3, base_delay: float = 1.4) -> Callable:
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    last_error = exc
                    if attempt == max_attempts:
                        break
                    sleep_for = base_delay * attempt + random.uniform(0.2, 1.2)
                    print(f"Retrying {func.__name__} after error: {exc} ({attempt}/{max_attempts})")
                    time.sleep(sleep_for)
            raise last_error

        return wrapper

    return decorator


def get_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False
    session.headers.update({**DEFAULT_HEADERS, "User-Agent": random_user_agent()})
    return session


@retry()
def fetch_html(session: requests.Session, url: str, timeout: int = 20) -> str:
    session.headers.update({"User-Agent": random_user_agent()})
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    if not response.encoding or response.encoding.lower() in {"iso-8859-1", "ascii"}:
        response.encoding = "utf-8"
    return response.text


def normalize_space(value: str | None) -> str:
    return " ".join((value or "").split())


def make_job(
    site: str,
    title: str = "",
    company: str = "",
    location: str = "",
    description: str = "",
    posted_date: str = "",
    url: str = "",
    job_id: str = "",
) -> dict:
    return {
        "site": normalize_space(site),
        "job_id": normalize_space(job_id),
        "title": normalize_space(title),
        "company": normalize_space(company),
        "location": normalize_space(location),
        "description": normalize_space(description),
        "posted_date": normalize_space(posted_date),
        "url": normalize_space(url),
    }


def dedupe_jobs(jobs: Iterable[dict]) -> list[dict]:
    seen = set()
    unique = []
    for job in jobs:
        key = (
            job.get("site", "").lower(),
            job.get("job_id", "").lower(),
            job.get("url", "").lower(),
            job.get("title", "").lower(),
            job.get("company", "").lower(),
            job.get("location", "").lower(),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(job)
    return unique


def export_jobs(jobs: list[dict], csv_path: str = "jobs.csv", json_path: str = "jobs.json") -> None:
    csv_target = Path(csv_path)
    json_target = Path(json_path)

    with csv_target.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(jobs)

    with json_target.open("w", encoding="utf-8") as json_file:
        json.dump(jobs, json_file, indent=2, ensure_ascii=False)
