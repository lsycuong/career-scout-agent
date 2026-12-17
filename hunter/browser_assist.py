import asyncio
import os
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent


async def _run_fill(job: dict[str, Any], profile_text: str) -> None:
    from browser_use import Agent, Browser, ChatOpenAI

    llm = ChatOpenAI(
        model=os.environ.get("OPENAI_MODEL", "deepseek-v4-flash-0731"),
        base_url=os.environ["OPENAI_BASE_URL"],
        api_key=os.environ["OPENAI_API_KEY"],
        temperature=0.2,
    )

    browser = Browser(headless=False)
    task = f"""
Navigate to: {job['url']}

Locate the job application form (or 'Apply' button if needed).
Fill in the candidate details strictly using this profile (never invent fake experience):
{profile_text}

If a cover letter / proposal / 'why us' field exists, use this draft:
{job.get('proposal_draft', '')}

CRITICAL GUARDRAIL:
- Fill all fields and stop BEFORE clicking the final Submit button.
- Report what was filled and leave the browser open for human review.
"""
    agent = Agent(task=task, llm=llm, browser=browser)
    await agent.run(max_steps=20)


def launch_browser_apply(job: dict[str, Any], profile_path: Path) -> None:
    profile_text = profile_path.read_text(encoding="utf-8")
    asyncio.run(_run_fill(job, profile_text))
