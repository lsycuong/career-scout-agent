import os
from pathlib import Path
from typing import Any
import httpx

REPORT_PATH = Path(__file__).resolve().parent.parent / "data" / "latest_report.md"


def write_markdown_report(jobs: list[dict[str, Any]]) -> Path:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Job Hunter Digest\n"]
    if not jobs:
        lines.append("Chưa có job nào đạt ngưỡng điểm.\n")
    for j in jobs:
        lines.append(f"## [{j['score']:.1f}/5] {j['title']} (`{j['matched_persona']}`)")
        lines.append(f"- **Source:** {j['source']} | **Company:** {j.get('company') or '-'} | **Salary:** {j.get('salary') or '-'}")
        lines.append(f"- **URL:** {j['url']}")
        lines.append(f"- **Tóm tắt:** {j.get('summary_vi', '')}")
        if j.get("proposal_draft"):
            lines.append(f"\n**Proposal nháp:**\n> {j['proposal_draft'].replace(chr(10), ' ')}\n")
        lines.append("---\n")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    return REPORT_PATH


def notify_telegram(jobs: list[dict[str, Any]]) -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id or not jobs:
        return 0

    sent = 0
    with httpx.Client(timeout=15.0) as client:
        for j in jobs[:10]:
            text = (
                f"[{j['score']:.1f}/5 | {j['matched_persona']}] {j['title']}\n"
                f"Nguồn: {j['source']} | {j.get('salary') or 'N/A'}\n"
                f"{j['url']}\n\n"
                f"{j.get('summary_vi', '')}"
            )
            resp = client.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": True},
            )
            if resp.status_code == 200:
                sent += 1
    return sent
