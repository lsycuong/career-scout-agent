# Career Scout Agent

A multi-persona autonomous job discovery, evaluation, and application-assistance system built for technical generalists who operate across software engineering, UI/UX design, and AI automation.

![Preview](docs/screenshots/preview.png)

## Key Capabilities

- **Multi-Source Ingestion (`hunter/sources.py`)**: Aggregates live remote and freelance opportunities from **JobSpy** (LinkedIn, Indeed), **RemoteOK**, **WeWorkRemotely RSS**, and **Reddit** (`[Hiring]`) into a deduplicated SQLite store (`data/jobs.db`).
- **Multi-Persona Routing & Engagement Classification (`hunter/evaluator.py`)**: Evaluates each listing with any OpenAI-compatible LLM, assigns it to the best-matching profile (`dev_fullstack`, `design_uiux`, `ai_automation`), classifies engagement structure (`quick_task`, `one_off_project`, `monthly_retainer`, `hourly_contract`, `bounty_contest`, `equity_commission`), scores fit (`1.0–5.0`), and drafts concise English outreach proposals.
- **Human-in-the-Loop Browser Pre-fill (`hunter/browser_assist.py`)**: Launches `browser-use` in non-headless mode to fill external ATS/application forms from the matched persona profile and **halts before the final Submit button** for manual review.
- **Control Center UI (`web_ui.py`)**: Local Starlette + Tailwind dashboard (`http://127.0.0.1:8787`) for scanning, filtering by persona/engagement type/score/status, editing Markdown profiles, and triggering browser pre-fill (Vietnamese dashboard labels with English proposal drafts).

## Repository Structure

```text
career-scout-agent/
├── hunter/
│   ├── __init__.py
│   ├── sources.py          # Multi-source job fetchers (JobSpy, RemoteOK, WWR, Reddit)
│   ├── evaluator.py        # LLM persona router, engagement classifier & proposal drafter
│   ├── storage.py          # SQLite persistence & filtered query helpers (data/jobs.db)
│   ├── notifier.py         # Markdown digest (data/latest_report.md) & Telegram alert dispatcher
│   └── browser_assist.py   # browser-use human-in-the-loop form filler
├── profiles/               # Persona truth files (dev_fullstack, design_uiux, ai_automation)
├── docs/ARCHITECTURE.md    # System design, Mermaid data flow & endpoint/CLI reference
├── config.yaml             # Queries, LLM parameters, scoring thresholds & exclusion keywords
├── pyproject.toml          # Project metadata & Python >=3.12 dependencies
├── requirements.txt        # Pinned minimum package requirements
├── .env.example            # Environment variable template (OpenAI-compatible API & Telegram)
├── run_hunter.py           # CLI entrypoint (run / scan / eval / report / apply)
├── web_ui.py               # Local web control center (http://127.0.0.1:8787)
└── start_ui.bat            # Windows launcher for web_ui.py
```

## Quick Start

```powershell
# 1. Create virtual environment (Python >= 3.12) and install dependencies
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 2. Configure environment variables
cp .env.example .env   # Set OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL (optional: TELEGRAM_*)

# 3. Run scan + evaluation
.\.venv\Scripts\python.exe run_hunter.py run --limit 15

# 4. Launch the local Control Center (or run start_ui.bat)
.\.venv\Scripts\python.exe web_ui.py
```

## Verification

Run the local checks matching `.github/workflows/ci.yml`:

```powershell
.\.venv\Scripts\python.exe -m compileall -q hunter run_hunter.py web_ui.py
.\.venv\Scripts\python.exe -c "import yaml; yaml.safe_load(open('config.yaml', encoding='utf-8'))"
```

## License

Source-available for viewing and evaluation only. Modification, redistribution, or commercial use requires prior written permission from [Le Sy Cuong](mailto:lesycuong0167@gmail.com) — see [LICENSE](LICENSE).
