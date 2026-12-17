# Career Scout Agent — Architecture

## Pipeline Flow

1. **Ingest (`hunter/sources.py`)**: Normalizes disparate job schemas into a unified record (`url`, `source`, `persona_hint`, `title`, `company`, `location`, `salary`, `description`) and inserts with `INSERT OR IGNORE` on `url` into `data/jobs.db`.
2. **Pre-filter & Score (`hunter/evaluator.py`)**:
   - Deterministic keyword guard (`filters.exclude_keywords` in `config.yaml`) drops mismatches before spending tokens.
   - OpenAI-compatible LLM routes the job across `profiles/*.md`, predicts `engagement_type`, assigns a `1.0–5.0` score, writes a concise summary, and generates an English proposal draft if `score >= min_score_to_draft`.
3. **Review & Dispatch (`web_ui.py`, `hunter/notifier.py`)**:
   - Exposes REST endpoints (`/api/jobs`, `/api/scan`, `/api/eval`, `/api/apply/{id}`, `/api/profiles`) over a single-page dashboard.
   - Optionally dispatches high-score matches to Telegram and writes `data/latest_report.md`.
4. **Form Pre-fill (`hunter/browser_assist.py`)**: Uses `browser-use` in non-headless mode with a strict instruction to stop prior to submitting any application.
