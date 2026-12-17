# Career Scout Agent

A multi-persona autonomous job discovery, evaluation, and application-assistance system built for technical generalists who operate across software engineering, UI/UX design, and AI automation.

## Key Capabilities

- **Multi-Source Ingestion (`hunter/sources.py`)**: Aggregates live remote and freelance opportunities from **JobSpy** (LinkedIn, Indeed), **RemoteOK**, **WeWorkRemotely RSS**, and **Reddit** (`[Hiring]`) into a deduplicated SQLite store (`data/jobs.db`).
- **Multi-Persona Routing & Engagement Classification (`hunter/evaluator.py`)**: Evaluates each listing with any OpenAI-compatible LLM, assigns it to the best-matching profile (`dev_fullstack`, `design_uiux`, `ai_automation`), classifies engagement structure (`quick_task`, `one_off_project`, `monthly_retainer`, `hourly_contract`, `bounty_contest`, `equity_commission`), scores fit (`1.0–5.0`), and drafts concise outreach proposals.
- **Human-in-the-Loop Browser Pre-fill (`hunter/browser_assist.py`)**: Launches `browser-use` to fill external ATS/application forms from the matched persona profile and **halts before the final Submit button** for manual review.
- **Control Center UI (`web_ui.py`)**: Local Starlette + Tailwind dashboard for scanning, filtering by persona/engagement type/score, editing Markdown profiles, and triggering browser pre-fill.

## Repository Structure

```text
career-scout-agent/
├── hunter/
│   ├── sources.py          # Multi-source job fetchers (JobSpy, RemoteOK, WWR, Reddit)
│   ├── evaluator.py        # LLM persona router, engagement classifier & proposal drafter
│   ├── storage.py          # SQLite persistence & filtered query helpers
│   ├── notifier.py         # Markdown digest & Telegram alert dispatcher
│   └── browser_assist.py   # browser-use human-in-the-loop form filler
├── profiles/               # Persona truth files (dev_fullstack, design_uiux, ai_automation)
├── profio/                 # Portfolio truth source & build prompts
├── docs/ARCHITECTURE.md    # System design & data flow
├── config.yaml             # Queries, scoring thresholds & exclusion keywords
├── run_hunter.py           # CLI entrypoint (scan / eval / report / apply)
└── web_ui.py               # Local web control center (http://127.0.0.1:8787)
```

## Quick Start

```powershell
# 1. Create virtual environment and install dependencies
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe python-jobspy browser-use openai httpx beautifulsoup4 feedparser python-dotenv pyyaml rich starlette uvicorn

# 2. Configure environment variables
cp .env.example .env   # Set OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL

# 3. Run scan + evaluation
.\.venv\Scripts\python.exe run_hunter.py run --limit 15

# 4. Launch the local Control Center
.\.venv\Scripts\python.exe web_ui.py
```

## License

Released under the [MIT License](LICENSE).
