import json
import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")
MODELS = [
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
    "gemini-2.5-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
]


def _call_gemini(prompt: str, json_mode: bool = False) -> str:
    if not API_KEY:
        raise ValueError("Missing GEMINI_API_KEY in .env file.")

    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    if json_mode:
        payload["generationConfig"] = {"responseMimeType": "application/json"}

    last_error = None
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            resp = requests.post(
                f"{url}?key={API_KEY}",
                json=payload,
                timeout=20,
            )
            if resp.status_code in (404, 429, 503):
                print(f" -> {model} unavailable ({resp.status_code}), trying next...")
                time.sleep(1)
                continue
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except requests.exceptions.RequestException as e:
            print(f" -> {model} failed ({e}), trying next...")
            last_error = e
            continue

    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")


def score_job(jd_text: str, profile: dict) -> dict:
    prompt = f"""
You are a technical recruiter evaluating a candidate fit.
Return ONLY valid JSON with these keys:
- "score": integer 0 to 100
- "reason": 1 sentence explaining the score
- "short_pitch": 2-sentence tailored note for the hiring manager

Candidate Profile:
{json.dumps(profile, indent=2)}

Job Description:
{jd_text[:3500]}
"""
    text = _call_gemini(prompt, json_mode=True)
    return json.loads(text)


def answer_question(question: str, profile: dict) -> str:
    prompt = f"""
Answer this job application screening question concisely and honestly in 1 short sentence or value based strictly on the candidate profile.
Candidate Profile: {json.dumps(profile)}
Question: {question}
Answer:
"""
    return _call_gemini(prompt, json_mode=False)