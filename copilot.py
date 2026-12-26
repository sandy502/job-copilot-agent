import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from tracker import init_db, job_exists, save_job, update_status
from scorer import score_job

PROFILE_DIR = "./browser_profile"
URLS_FILE = Path("urls.txt")

with open("profile.json", encoding="utf-8") as f:
    PROFILE = json.load(f)


def load_urls(fallback: list[str]) -> list[str]:
    if URLS_FILE.exists():
        lines = [
            line.strip()
            for line in URLS_FILE.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        if lines:
            return lines
    return fallback


def run_copilot(job_urls: list[str], min_score: int = 70):
    init_db()
    with sync_playwright() as p:
        # Persistent context keeps your manual login session saved locally
        browser = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False,
            viewport={"width": 1280, "height": 850},
        )
        page = browser.new_page()

        try:
            for url in job_urls:
                if job_exists(url):
                    print(f"[SKIP] Already tracked: {url}")
                    continue

                print(f"\n[OPENING] {url}")
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(2000)

                jd_text = page.inner_text("body")
                title = page.title()

                print("[SCORING] Calling Gemini API...")
                try:
                    result = score_job(jd_text, PROFILE)
                except Exception as e:
                    print(f" -> Scoring failed: {e}")
                    save_job(url, "Unknown", title, "Unknown", 0, str(e), status="error")
                    continue

                score = int(result.get("score", 0))
                reason = result.get("reason", "")
                pitch = result.get("short_pitch", "")

                print(f" -> Score: {score}/100 | {reason}")
                if score < min_score:
                    save_job(url, "Unknown", title, "Unknown", score, reason, status="skipped_low_score")
                    print(" -> Skipped (below threshold).")
                    continue

                print(f" -> Tailored Pitch:\n    {pitch}\n")

                # Attempt basic resume upload if a file input is present
                resume_path = PROFILE.get("resume_path", "")
                file_inputs = page.locator('input[type="file"]')
                if resume_path and Path(resume_path).exists() and file_inputs.count() > 0:
                    try:
                        file_inputs.first.set_input_files(resume_path)
                        print(" -> Uploaded resume PDF automatically.")
                    except Exception as e:
                        print(f" -> Could not auto-upload resume: {e}")

                save_job(url, "Unknown", title, "Unknown", score, reason, status="reviewed")

                # Pause for human review & manual Submit
                user_choice = input(
                    "Review & click Apply/Submit in the browser.\n"
                    "Then press [y] applied, [s] skipped, [q] quit: "
                ).strip().lower()

                if user_choice == "y":
                    update_status(url, "applied")
                elif user_choice == "s":
                    update_status(url, "skipped")
                elif user_choice == "q":
                    break
        finally:
            browser.close()


if __name__ == "__main__":
    # First-time login: put Naukri/LinkedIn URLs in urls.txt (or here), sign in once, then press q
    sample_urls = [
        "https://www.naukri.com",
        "https://www.linkedin.com",
    ]
    urls_to_run = load_urls(sample_urls)
    run_copilot(urls_to_run, min_score=70)