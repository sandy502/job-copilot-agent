
## Architecture & Project Overview

The copilot is a lightweight, local-first Python pipeline that pairs a **persistent Chromium browser session** with **Gemini API scoring** and a **SQLite audit log**. You stay in control of every submission:

1. **Read & Deduplicate:** `copilot.py` loads job URLs from `urls.txt` (falling back to `sample_urls`) and skips any link already recorded in `tracker.db`.
2. **Capture Context:** Playwright opens the job page inside `./browser_profile/` (preserving logins/cookies) and extracts `page.inner_text("body")`.
3. **Score & Draft:** `scorer.py` sends the JD and `profile.json` to Gemini with model fallback and retry logic, returning a fit `score` (0–100), `reason`, and `short_pitch`.
4. **Stage & Pause:** If the score meets `min_score`, the script attempts a resume file upload when an `input[type="file"]` is present, saves the record as `reviewed`, and waits for your `[y]` / `[s]` / `[q]` decision before updating `tracker.db`.

### Directory Layout

```text
job-copilot/
├── .env                  # GEMINI_API_KEY (gitignored)
├── .gitignore            # Ignores venv, secrets, cookies, DB
├── browser_profile/      # Persistent Chromium user data dir (gitignored)
├── copilot.py            # Playwright runner + human-in-the-loop gate
├── profile.json          # Candidate answer bank & resume_path
├── resume.pdf            # Resume referenced by profile.json
├── scorer.py             # Gemini REST client with fallback & retries
├── tracker.py            # SQLite schema & CRUD helpers
├── tracker.db            # Local SQLite database (gitignored)
└── urls.txt              # One job URL per line (# comments allowed)

```

---

## Full Installation & Up-and-Running Guide

### 1. Prerequisites & Virtual Environment

From your project folder (`~/Desktop/job-copilot`), create an isolated environment and install dependencies:

```bash
cd ~/Desktop/job-copilot
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install playwright requests python-dotenv
python3 -m playwright install chromium

```

*Verification:* `which python3` points inside `.../job-copilot/venv/bin/python3`, and `python3 -c "import playwright, requests, dotenv; print('OK')"` prints `OK`.

### 2. Configure `.gitignore`

Prevent API keys, browser cookies, and local history from leaking into Git:

```bash
cat <<'EOF' > .gitignore
venv/
__pycache__/
.env
browser_profile/
tracker.db
*.pyc
EOF

```

*Verification:* `git status` (if initialized) does not list `.env`, `browser_profile/`, or `tracker.db`.

### 3. Add Your API Key (`.env`)

Get a free key from [Google AI Studio](https://aistudio.google.com/apikey) and write it without spaces around `=`:

```bash
cat <<'EOF' > .env
GEMINI_API_KEY="YOUR_KEY_HERE"
EOF

```

*Verification:* `grep -q '^GEMINI_API_KEY=' .env && echo "Key present"`.

### 4. Create `profile.json`

Store factual screening answers and an absolute path to your resume PDF:

```json
{
  "name": "Sandaly Singh",
  "experience_years": 3.2,
  "current_role": "Security Analyst",
  "skills": ["Microsoft Sentinel", "Google Chronicle", "CrowdStrike", "KQL", "YARA-L", "Python"],
  "notice_period": "Check company policy / negotiable",
  "work_mode_preference": "Non-rotational engineering / hybrid or remote",
  "resume_path": "/Users/sandalysingh/Desktop/job-copilot/resume.pdf"
}

```

*Verification:* `python3 -m json.tool profile.json > /dev/null && echo "Valid JSON"`.

### 5. Initialize SQLite (`tracker.py`)

```bash
python3 tracker.py

```

*Verification:* `ls -la tracker.db` confirms the database file exists.

### 6. Smoke-Test Gemini Scoring (`scorer.py`)

```bash
python3 -c 'import json; from scorer import score_job; print(score_job("Looking for a SOC Analyst with Microsoft Sentinel, KQL, and Python.", json.load(open("profile.json"))))'

```

*Verification:* A dictionary prints with integer `score`, `reason`, and `short_pitch`.

### 7. One-Time Browser Login & First Run (`copilot.py`)

```bash
python3 copilot.py

```

Log in manually to Naukri/LinkedIn in the Chromium window, then enter `q` in the terminal so cookies persist in `./browser_profile/`.

*Verification:* `ls -la browser_profile` shows Chromium profile directories/files.

---

## Configuration & Operational Reference

| File / Setting | Purpose | Notes & Gotchas |
| --- | --- | --- |
| `scorer.py` (`MODELS`) | Ordered Gemini model fallback list | Keep fast/available IDs first (such as `gemini-flash-lite-latest`, `gemini-flash-latest`, `gemini-2.5-flash-lite`); handle `404`/`429`/`503` and timeouts. |
| `copilot.py` (`min_score`) | Minimum fit threshold (default `70`) | Lower-scoring postings are logged as `skipped_low_score` without pausing for review. |
| `urls.txt` | Input queue | One direct job URL per line; `#` comments and blank lines are ignored. |
| `tracker.db` | Deduplication & status log | Tracks statuses such as `reviewed`, `applied`, `skipped`, `skipped_low_score`, and `error`. |

### Daily Workflow & Troubleshooting

* **Daily run:** Activate `venv`, populate 3–5 direct job URLs in `urls.txt`, run `python3 copilot.py`, verify the pre-filled fields/resume in Chromium, submit manually, and press `y` (applied), `s` (skipped), or `q` (quit).
* **Stale or leaked API key:** Revoke/rotate it in Google AI Studio and update `.env`.
* **404 / 503 / ReadTimeout:** Usually transient upstream load or a retired model ID; check available models via `ListModels` (`v1beta/models`) and keep short per-request timeouts with fallback.
* **Login wall on a job page:** Re-run `copilot.py` with `headless=False`, sign in inside `./browser_profile/`, and re-test the URL.
