# Career Scout Agent — Architecture

## Data Flow

```mermaid
flowchart LR
  S["Sources (sources.py)<br/>JobSpy · RemoteOK · WWR · Reddit"] -->|insert_jobs| DB[("SQLite<br/>data/jobs.db")]
  DB -->|fetch_pending_jobs| E["Evaluator (evaluator.py)<br/>Keyword Guard + OpenAI LLM"]
  P["Persona Profiles<br/>profiles/*.md"] --> E
  E -->|save_evaluation| DB
  DB -->|fetch_top_jobs| N["Notifier (notifier.py)<br/>data/latest_report.md + Telegram"]
  DB <-->|REST / JSON| UI["Control Center (web_ui.py)<br/>http://127.0.0.1:8787"]
  UI -->|POST /api/apply/id| B["Browser Assist (browser_assist.py)<br/>browser-use (stop before Submit)"]
```

## Pipeline Flow

1. **Ingest (`hunter/sources.py` → `hunter/storage.py`)**: Normalizes disparate job schemas into a unified record (`url`, `source`, `persona_hint`, `title`, `company`, `location`, `salary`, `description` capped at 6,000 chars) and inserts with `INSERT OR IGNORE` on `url` into `data/jobs.db`.
2. **Pre-filter & Score (`hunter/evaluator.py`)**:
   - Deterministic keyword guard (`filters.exclude_keywords` in `config.yaml`) scores matching listings `0.0` before spending LLM tokens.
   - OpenAI-compatible LLM routes each pending job across `profiles/*.md`, classifies `engagement_type` (`quick_task`, `one_off_project`, `monthly_retainer`, `hourly_contract`, `bounty_contest`, `equity_commission`), assigns a `1.0–5.0` score, writes a concise Vietnamese summary (`summary_vi`), and generates an English `proposal_draft` when `score >= scoring.min_score_to_draft` (`3.5`, setting `status = "drafted"` vs `"evaluated"`).
   - Model selection: `hunter/evaluator.py` reads `llm.model` from `config.yaml` first (falling back to `OPENAI_MODEL`), while `hunter/browser_assist.py` reads `OPENAI_MODEL` directly.
3. **Review & Dispatch (`web_ui.py`, `hunter/notifier.py`)**:
   - `web_ui.py` serves a single-page Starlette + Tailwind dashboard on `127.0.0.1:8787` backed by background worker threads (`_run_bg`) and REST endpoints.
   - `hunter/notifier.py` writes `data/latest_report.md` and sends up to 10 high-score matches per eval run via Telegram Bot API when `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set.
4. **Form Pre-fill (`hunter/browser_assist.py`)**: Runs `browser_use.Agent` (`Browser(headless=False)`, `max_steps=20`) with a strict instruction to stop prior to clicking the final Submit button.

## Core Endpoints / Commands / Controls

### CLI Commands (`run_hunter.py`)

| Command | Arguments / Flags | Behavior |
|---|---|---|
| `run_hunter.py run` | `--skip-jobspy`, `--limit N` | Runs `cmd_scan` then `cmd_eval` (default `limit` from `config.yaml`: `25`) |
| `run_hunter.py scan` | `--skip-jobspy` | Fetches RemoteOK, WeWorkRemotely RSS, Reddit `[Hiring]`, and JobSpy (unless `--skip-jobspy`) into `data/jobs.db` |
| `run_hunter.py eval` | `--limit N` | Evaluates up to `N` `new` jobs, writes `data/latest_report.md`, and dispatches Telegram alerts |
| `run_hunter.py report` | — | Prints a Rich table of top jobs (`score >= min_score_to_draft`, max `25`) and refreshes `data/latest_report.md` |
| `run_hunter.py apply` | `<job_id>` | Launches `browser_assist.launch_browser_apply` for `job_id` using its matched persona file |

### Web Control Center Endpoints (`web_ui.py` on `http://127.0.0.1:8787`)

| Method & Path | Payload / Query Params | Behavior |
|---|---|---|
| `GET /` | — | Serves the single-page Control Center HTML UI |
| `GET /api/jobs` | `status`, `persona`, `engagement_type`, `min_score`, `q` | Returns `{stats, jobs}` (up to `250` rows ordered by `score DESC, id DESC`) |
| `GET /api/task-status` | — | Returns background task state `{running, label, last_msg}` |
| `POST /api/scan` | `{"skip_jobspy": bool}` | Starts `cmd_scan` in a background thread |
| `POST /api/eval` | `{"limit": int}` | Starts `cmd_eval` in a background thread (UI sends `limit: 15`) |
| `POST /api/eval/{job_id}` | — | Synchronously evaluates a single job and returns `{job}` |
| `POST /api/jobs/{job_id}/status` | `{"status": "..."}` | Updates status (`new`, `evaluated`, `drafted`, `applied`, `skipped`) |
| `POST /api/apply/{job_id}` | — | Spawns `run_hunter.py apply <job_id>` subprocess |
| `GET /api/profiles` | — | Reads all `profiles/*.md` files |
| `POST /api/profiles/{name}` | `{"content": "..."}` | Writes `profiles/{name}.md` (`dev_fullstack`, `design_uiux`, `ai_automation`) |

### Configuration & Environment Controls

| Location | Keys | Purpose |
|---|---|---|
| `config.yaml` | `llm.model`, `llm.temperature`, `llm.max_tokens` | LLM model, sampling temperature (`0.2`), and max output tokens (`900`) |
| `config.yaml` | `scoring.min_score_to_draft`, `scoring.max_jobs_to_eval_per_run` | Draft/report threshold (`3.5`) and per-run evaluation cap (`25`) |
| `config.yaml` | `filters.exclude_keywords` | Deterministic pre-LLM exclusion list |
| `config.yaml` | `personas.*`, `sources.*` | Profile paths, JobSpy queries/sites, RemoteOK tags, WWR RSS feeds, Reddit subreddits |
| `.env` | `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL` | OpenAI-compatible API credentials and fallback model |
| `.env` | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Optional Telegram Bot API credentials for high-fit alerts |
| `start_ui.bat` | — | Windows helper that opens `http://127.0.0.1:8787` and starts `web_ui.py` |
