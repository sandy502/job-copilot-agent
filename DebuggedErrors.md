# Setup & Incident Resolution Log (`TROUBLESHOOTING.md`)

**Project:** Job Application Copilot (`job-copilot`)

**Last Updated:** December 26, 2026

**Scope:** Environment cleanup, `.env` configuration, Gemini REST API retries/fallbacks, and CLI verification during initial setup.

---

## Summary

During initial installation and verification of `job-copilot`, six setup and runtime issues occurred across environment cleanup, configuration, upstream model availability, network timeouts, and shell quoting. All six were resolved or mitigated, and the `score_job` smoke test passed with structured JSON output (`score`, `reason`, `short_pitch`).

Remaining pending items before full daily usage:

* Rotate the Gemini API key that appeared in an earlier console traceback.
* Initialize `tracker.db` (`python3 tracker.py`), complete the one-time browser login in `./browser_profile/`, and populate `urls.txt`.

---

## Incident Log

### INC-001: Stale Ollama Lookup During Cleanup

* **Category:** Environment / Cleanup
* **Symptom:** `ls: /usr/local/bin/ollama: No such file or directory` while verifying removal.
* **Root Cause:** The binary had already been removed, leaving no symlink at that path (or a cached shell lookup).
* **Resolution:** Cleared the shell command cache (`hash -r`), confirmed via `command -v ollama`, and verified `~/.ollama` was removed.
* **Status:** Resolved

### INC-002: Missing `GEMINI_API_KEY` at Runtime

* **Category:** Configuration
* **Symptom:** `ValueError: Missing GEMINI_API_KEY in .env file.`
* **Root Cause:** `.env` was absent, misnamed, outside the active working directory, or missing a valid key assignment.
* **Resolution:** Created `.env` inside `~/Desktop/job-copilot` with a Google AI Studio key formatted without spaces around `=`, then re-ran `scorer.py` from the project root.
* **Status:** Resolved

### INC-003: `503 Service Unavailable` on `gemini-3.8-flash`

* **Category:** Upstream API
* **Symptom:** `requests.exceptions.HTTPError: 503 Server Error: Service Unavailable` during `score_job`.
* **Root Cause:** Transient server load or unavailability on the selected Gemini endpoint.
* **Resolution:** Added retry and backoff handling for `429` and `503` responses inside `_call_gemini` (`scorer.py`).
* **Status:** Mitigated

### INC-004: Read Timeout After Retries

* **Category:** Network / Upstream API
* **Symptom:** `urllib3.exceptions.ReadTimeoutError` (`read timeout=30`) after `503` retry attempts.
* **Root Cause:** Repeated slow or stalled responses on `gemini-3.8-flash` exceeded the per-request read timeout.
* **Resolution:** Replaced single-model calls with ordered multi-model fallback in `scorer.py` and tightened request timeouts.
* **Status:** Resolved

### INC-005: `404` Model Errors & Fallback Timeout

* **Category:** Model Routing
* **Symptom:** `404` on `gemini-2.5-flash` and `gemini-2.0-flash`, followed by a timeout on `gemini-3.8-flash`.
* **Root Cause:** Hardcoded fallback model IDs were not all active or routable on the key's `v1beta` endpoint at test time.
* **Resolution:** Queried `v1beta/models` (`ListModels`) for the active key and reordered `MODELS` in `scorer.py` to prioritize available lightweight aliases.
* **Status:** Resolved

### INC-006: Shell Quoting `SyntaxError` in Diagnostic Command

* **Category:** Shell / CLI
* **Symptom:** `SyntaxError: unexpected character after line continuation character` when running the `ListModels` one-liner.
* **Root Cause:** Escaped double quotes (`\"`) inside a single-quoted `python3 -c '...'` invocation broke argument parsing.
* **Resolution:** Switched to string concatenation (`"..." + key`) inside the one-liner.
* **Status:** Resolved

---

## Operational Guidelines for Maintainers

* **Secrets hygiene:** Never commit `.env`, `browser_profile/`, or `tracker.db`, and avoid pasting raw tracebacks containing `?key=` query parameters into issue logs or chats. Rotate keys immediately if exposed.
* **Model resilience:** Keep `MODELS` aligned with `ListModels` output, use short per-request timeouts, and retry/fail over across `429`, `502`, `503`, and `504` responses.
* **Verification check:** Before batch runs, confirm `score_job` returns valid JSON (`score`, `reason`, `short_pitch`) from the active `venv`.
