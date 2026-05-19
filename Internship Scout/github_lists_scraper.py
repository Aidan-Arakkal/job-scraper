import re
from urllib.parse import urljoin

from utils import fetch_html, get_session, make_job, normalize_space, polite_sleep


SOURCES = [
    {
        "name": "vanshb03/Summer2027-Internships",
        "url": "https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/dev/README.md",
        "columns": ["company", "title", "location", "url", "posted_date"],
    },
    {
        "name": "speedyapply/2026-SWE-College-Jobs",
        "url": "https://raw.githubusercontent.com/speedyapply/2026-SWE-College-Jobs/main/README.md",
        "columns": ["company", "title", "location", "salary", "url", "posted_date"],
    },
    {
        "name": "sharunkumar/Summer-Internships Off-Season",
        "url": "https://raw.githubusercontent.com/sharunkumar/Summer-Internships/dev/README-Off-Season.md",
        "columns": ["company", "title", "location", "terms", "url", "posted_date"],
    },
]

LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
HTML_LINK_RE = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
GITHUB_RENDERED_LINK_RE = re.compile(r"【\d+†([^†]+)†([^】]+)】")


def _strip_markdown(value: str) -> str:
    value = re.sub(r"<br\s*/?>", " ", value, flags=re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    value = value.replace("**", "").replace("`", "")
    value = value.replace("&nbsp;", " ")
    value = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"【\d+†([^†]+)†[^】]+】", r"\1", value)
    return normalize_space(value)


def _first_link(value: str, base_url: str = "") -> str:
    markdown_links = LINK_RE.findall(value)
    if markdown_links:
        return urljoin(base_url, markdown_links[-1][1])

    html_links = HTML_LINK_RE.findall(value)
    if html_links:
        return urljoin(base_url, html_links[-1][0])

    rendered_links = GITHUB_RENDERED_LINK_RE.findall(value)
    for text, url in reversed(rendered_links):
        if "apply" in text.lower() or url:
            return urljoin(base_url, url)

    return ""


def _split_markdown_row(line: str) -> list[str]:
    row = line.strip()
    if not row.startswith("|") or not row.endswith("|"):
        return []
    cells = [cell.strip() for cell in row.strip("|").split("|")]
    if all(set(cell) <= {"-", ":", " "} for cell in cells):
        return []
    return cells


def _parse_table_rows(markdown: str) -> list[list[str]]:
    rows = []
    for line in markdown.splitlines():
        cells = _split_markdown_row(line)
        if len(cells) >= 4:
            rows.append(cells)
    return rows


def _job_from_row(source: dict, cells: list[str], row_index: int) -> dict | None:
    columns = source["columns"]
    if len(cells) < len(columns):
        return None

    mapped = dict(zip(columns, cells))
    company = _strip_markdown(mapped.get("company", ""))
    if not company or company.lower() == "company" or company in {"↳", "->"}:
        company = "Same company as previous row"

    title = _strip_markdown(mapped.get("title", ""))
    location = _strip_markdown(mapped.get("location", ""))
    posted_date = _strip_markdown(mapped.get("posted_date", ""))
    apply_url = _first_link(mapped.get("url", ""), source["url"])

    if not title or title.lower() in {"role", "position"}:
        return None

    return make_job(
        site=f"GitHub list: {source['name']}",
        job_id=f"{source['name']}:{row_index}:{company}:{title}:{location}",
        title=title,
        company=company,
        location=location,
        description=f"Curated listing from {source['name']}",
        posted_date=posted_date,
        url=apply_url or source["url"],
    )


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

    if keyword_terms and not any(term in haystack for term in keyword_terms):
        return False
    if location_terms and location.lower() not in {"united states", "usa", "us"}:
        return any(term in haystack for term in location_terms)
    return True


def scrape_jobs(keyword: str, location: str, num_pages: int = 5) -> list[dict]:
    session = get_session()
    jobs = []
    max_rows_per_source = max(25, num_pages * 100)

    for source in SOURCES:
        try:
            markdown = fetch_html(session, source["url"])
            rows = _parse_table_rows(markdown)
            source_jobs = []
            for index, cells in enumerate(rows[:max_rows_per_source]):
                job = _job_from_row(source, cells, index)
                if job and _matches(job, keyword, location):
                    source_jobs.append(job)
            print(f"{source['name']}: {len(source_jobs)} curated GitHub matches")
            jobs.extend(source_jobs)
        except Exception as exc:
            print(f"{source['name']}: skipped: {exc}")
        polite_sleep(0.5, 1.5)

    return jobs
