import json
import os
import re
from pathlib import Path
from typing import Any
from openai import OpenAI

ROOT_DIR = Path(__file__).resolve().parent.parent


def load_profiles(personas_cfg: dict[str, Any]) -> dict[str, str]:
    profiles: dict[str, str] = {}
    for name, cfg in personas_cfg.items():
        path = ROOT_DIR / cfg["profile_file"]
        if path.exists():
            profiles[name] = path.read_text(encoding="utf-8")
    return profiles


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        brace = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace:
            cleaned = brace.group(1)
    return json.loads(cleaned)


def evaluate_job(
    job: dict[str, Any],
    profiles: dict[str, str],
    llm_cfg: dict[str, Any],
    exclude_keywords: list[str],
) -> dict[str, Any]:
    haystack = f"{job.get('title', '')} {job.get('description', '')}".lower()
    for kw in exclude_keywords:
        if kw.lower() in haystack:
            return {
                "matched_persona": job.get("persona_hint") or "skipped",
                "engagement_type": "quick_task",
                "score": 0.0,
                "summary_vi": f"Loại tự động (chứa từ khóa cấm: {kw})",
                "proposal_draft": "",
            }

    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ["OPENAI_BASE_URL"],
    )

    profiles_blob = "\n\n---\n\n".join(
        f"PERSONA_KEY: {k}\n{v}" for k, v in profiles.items()
    )

    prompt = f"""You are a strict job-matching & proposal agent for Le Sy Cuong.
Below are his real profiles (ONLY cite projects/skills explicitly listed here; never invent facts):

{profiles_blob}

Evaluate this job posting:
- Source: {job.get('source')}
- Title: {job.get('title')}
- Company: {job.get('company')}
- Location: {job.get('location')}
- Salary: {job.get('salary')}
- URL: {job.get('url')}
- Description:
{job.get('description', '')[:3500]}

Return ONLY valid JSON with these exact keys:
{{
  "matched_persona": "one of {list(profiles.keys())}",
  "engagement_type": "strictly one of: quick_task (small fix/feature/upgrade on existing project, short-term), one_off_project (build full project/MVP end-to-end for fixed price), monthly_retainer (full-time or part-time ongoing monthly salary/retainer), hourly_contract (flexible hourly contract without fixed full-time commitment), bounty_contest (one-off bounty, hackathon, paid trial, or competition), equity_commission (equity-only, rev-share, or commission-only with no upfront cash)",
  "score": <float 1.0 to 5.0, where >=3.5 means strong fit & high ROI with AI-assisted delivery>,
  "summary_vi": "<2-3 concise Vietnamese sentences: yêu cầu chính, hình thức trả tiền/thời lượng, mức phù hợp & lưu ý>",
  "proposal_draft": "<if score >= 3.5, write a crisp <120-word English outreach/proposal referencing 1-2 matching projects from the selected persona; otherwise empty string>"
}}"""

    resp = client.chat.completions.create(
        model=llm_cfg.get("model", os.environ.get("OPENAI_MODEL", "deepseek-v4-flash-0731")),
        messages=[{"role": "user", "content": prompt}],
        temperature=float(llm_cfg.get("temperature", 0.2)),
        max_tokens=int(llm_cfg.get("max_tokens", 900)),
    )
    content = resp.choices[0].message.content or "{}"
    data = _extract_json(content)
    valid_types = {
        "quick_task",
        "one_off_project",
        "monthly_retainer",
        "hourly_contract",
        "bounty_contest",
        "equity_commission",
    }
    eng = str(data.get("engagement_type") or "monthly_retainer").strip()
    if eng not in valid_types:
        eng = "monthly_retainer"
    return {
        "matched_persona": str(data.get("matched_persona") or job.get("persona_hint") or "dev_fullstack"),
        "engagement_type": eng,
        "score": float(data.get("score") or 1.0),
        "summary_vi": str(data.get("summary_vi") or ""),
        "proposal_draft": str(data.get("proposal_draft") or ""),
    }
