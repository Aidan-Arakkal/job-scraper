# Internship Scout

A standalone web app plus a Python job-scraping system for Summer 2027 software engineering internship tracking.

## Web App

Open `index.html` in a browser, or run a local server:

```powershell
cd "C:\Users\aja65\Internship Scout"
python -m http.server 8000
```

Then open `http://localhost:8000`.

## Python Scraper Files

- `main.py` runs every scraper and exports `jobs.csv` and `jobs.json`.
- `linkedin_scraper.py` uses Playwright, extracts `data-job-id`, then loads `https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<JOB_ID>`.
- `indeed_scraper.py` uses Requests and BeautifulSoup with `div.job_seen_beacon`, `h2.jobTitle`, `span.companyName`, `div.companyLocation`, and `a.jcs-JobTitle`.
- `glassdoor_scraper.py` uses Playwright with `div.JobCard_jobCardContainer__`, `a.JobCard_jobTitle`, `span.EmpInfo`, and `div.JobCard_location`.
- `github_scraper.py` handles classic GitHub Jobs-style static boards with `div.position`, `h4.title`, `span.company`, and `a[href]`.
- `github_lists_scraper.py` reads curated internship repos, including `vanshb03/Summer2027-Internships`, `speedyapply/2026-SWE-College-Jobs`, and `sharunkumar/Summer-Internships`.
- `company_boards_scraper.py` pulls real public postings from Greenhouse and Lever company boards as a reliable fallback when aggregator sites block scraping.
- `utils.py` contains retry logic, user-agent rotation, polite sleep/jitter, normalization, deduping, and CSV/JSON export.

## Install Dependencies

```powershell
cd "C:\Users\aja65\Internship Scout"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```

If PowerShell blocks virtual environment activation, run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Configure Search

Edit these variables in `main.py`:

```python
KEYWORD = "software engineer"
LOCATION = "United States"
NUM_PAGES = 5
```

For a GitHub-style board that still uses the classic HTML shape, pass a custom `board_url` to `scrape_github_jobs()` or edit `DEFAULT_BOARD_URL` in `github_scraper.py`.

## LinkedIn Cookie Setup

LinkedIn may show different results depending on whether you are logged in. If your use case is permitted by LinkedIn's terms:

1. Copy `.env.example` to `.env`.
2. In your own logged-in browser session, inspect cookies for `linkedin.com`.
3. Copy the `li_at` value into `.env`:

```env
LINKEDIN_LI_AT=your_cookie_value_here
```

Keep `.env` private. Do not commit or share it.

## Run The Scraper

```powershell
cd "C:\Users\aja65\Internship Scout"
.\.venv\Scripts\Activate.ps1
python main.py
```

If LinkedIn, Indeed, or Glassdoor block the run, use the public company-board fallback:

```powershell
python main.py --skip-linkedin --skip-indeed --skip-glassdoor --skip-github --pages 5
```

For the curated GitHub internship lists only:

```powershell
python main.py --skip-linkedin --skip-indeed --skip-glassdoor --skip-github --skip-company-boards --keyword "software engineer" --location "United States" --pages 5
```

Outputs:

- `jobs.csv`
- `jobs.json`

The terminal prints counts per site and the first five jobs.

Example output shape:

```text
LinkedIn: 42 jobs
Indeed: 58 jobs
Glassdoor: 31 jobs
GitHub-style: 12 jobs
Total unique jobs: 137
Wrote jobs.csv and jobs.json
First 5 jobs:
- [LinkedIn] Software Engineer Intern at Example Co (United States)
- [Indeed] Software Engineering Intern, Summer 2027 at Example Labs (New York, NY)
- [Glassdoor] Backend Software Engineer Intern at Example Systems (Remote)
- [GitHub-style] Frontend Engineer Intern at Example Studio (United States)
- [LinkedIn] Platform Engineering Intern at Example Cloud (Seattle, WA)
```

## Rate-Limit Tips

- Keep `NUM_PAGES` low while testing.
- Increase `polite_sleep()` delays in `utils.py` for long runs.
- Cache prior results and dedupe instead of scraping the same pages repeatedly.
- Prefer official APIs or partner feeds when available.
- Stop scraping if a site returns repeated blocks, CAPTCHA pages, or access warnings.

## Security Notes

- Store cookies in `.env`, never in source code.
- Treat scraped descriptions as untrusted text.
- Do not automate job applications without explicit review of every submission.
- Respect robots.txt, site terms, authentication rules, and rate limits.
- This code does not include CAPTCHA bypass, stealth plugins, proxy abuse, or account-avoidance behavior.

## Deploy On A Server

1. Use a small Linux VPS or scheduled job runner.
2. Install Python 3.11+ and system browser dependencies.
3. Install packages with `pip install -r requirements.txt`.
4. Run `python -m playwright install --with-deps chromium` on Linux.
5. Put secrets in environment variables or a private `.env` file.
6. Schedule `python main.py` with cron, systemd timers, GitHub Actions, or a queue worker.
7. Save `jobs.csv` and `jobs.json` to object storage, a database, or a private dashboard.
