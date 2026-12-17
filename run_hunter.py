import argparse
from pathlib import Path
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from hunter.browser_assist import launch_browser_apply
from hunter.evaluator import evaluate_job, load_profiles
from hunter.notifier import notify_telegram, write_markdown_report
from hunter.sources import (
    fetch_jobspy_jobs,
    fetch_reddit_hiring,
    fetch_remoteok_jobs,
    fetch_wwr_rss,
)
from hunter.storage import (
    fetch_pending_jobs,
    fetch_top_jobs,
    get_job_by_id,
    insert_jobs,
    save_evaluation,
)

ROOT = Path(__file__).resolve().parent
console = Console()


def load_config() -> dict:
    with open(ROOT / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def cmd_scan(cfg: dict, skip_jobspy: bool = False) -> None:
    sources_cfg = cfg.get("sources", {})
    personas_cfg = cfg.get("personas", {})
    collected = []

    if sources_cfg.get("remoteok", {}).get("enabled"):
        tag_map = {k: v.get("remoteok_tags", []) for k, v in personas_cfg.items()}
        r_jobs = fetch_remoteok_jobs(tag_map, limit=sources_cfg["remoteok"].get("limit", 20))
        console.print(f"[cyan]RemoteOK:[/cyan] {len(r_jobs)} jobs")
        collected.extend(r_jobs)

    if sources_cfg.get("weworkremotely", {}).get("enabled"):
        w_jobs = fetch_wwr_rss(sources_cfg["weworkremotely"].get("feeds", []))
        console.print(f"[cyan]WeWorkRemotely:[/cyan] {len(w_jobs)} jobs")
        collected.extend(w_jobs)

    if sources_cfg.get("reddit", {}).get("enabled"):
        sub_map = {k: v.get("reddit_subs", []) for k, v in personas_cfg.items()}
        rd_jobs = fetch_reddit_hiring(sub_map, limit=sources_cfg["reddit"].get("limit", 15))
        console.print(f"[cyan]Reddit Hiring:[/cyan] {len(rd_jobs)} jobs")
        collected.extend(rd_jobs)

    if not skip_jobspy and sources_cfg.get("jobspy", {}).get("enabled"):
        js_cfg = sources_cfg["jobspy"]
        queries = [
            (p_name, q)
            for p_name, p_val in personas_cfg.items()
            for q in p_val.get("jobspy_queries", [])
        ]
        js_jobs = fetch_jobspy_jobs(
            queries=queries,
            sites=js_cfg.get("sites", ["indeed"]),
            location=js_cfg.get("location", "Remote"),
            results_wanted=js_cfg.get("results_wanted", 10),
            hours_old=js_cfg.get("hours_old", 72),
        )
        console.print(f"[cyan]JobSpy:[/cyan] {len(js_jobs)} jobs")
        collected.extend(js_jobs)

    inserted = insert_jobs(collected)
    console.print(f"[green]Inserted {inserted} new unique jobs into data/jobs.db[/green]")


def cmd_eval(cfg: dict, limit: int | None = None) -> None:
    profiles = load_profiles(cfg["personas"])
    llm_cfg = cfg.get("llm", {})
    scoring_cfg = cfg.get("scoring", {})
    min_score = float(scoring_cfg.get("min_score_to_draft", 3.5))
    max_eval = limit or int(scoring_cfg.get("max_jobs_to_eval_per_run", 25))
    exclude_kw = cfg.get("filters", {}).get("exclude_keywords", [])

    pending = fetch_pending_jobs(limit=max_eval)
    if not pending:
        console.print("[yellow]No pending jobs to evaluate.[/yellow]")
        return

    high_matches = []
    for job in pending:
        try:
            res = evaluate_job(job, profiles, llm_cfg, exclude_kw)
            status = "drafted" if res["score"] >= min_score else "evaluated"
            save_evaluation(
                job_id=job["id"],
                matched_persona=res["matched_persona"],
                engagement_type=res["engagement_type"],
                score=res["score"],
                summary_vi=res["summary_vi"],
                proposal_draft=res["proposal_draft"],
                status=status,
            )
            console.print(
                f"#{job['id']} [{res['score']:.1f}] ({res['matched_persona']} | {res['engagement_type']}) {job['title'][:55]}"
            )
            if res["score"] >= min_score:
                job.update(res)
                high_matches.append(job)
        except Exception as exc:
            console.print(f"[red]Error evaluating #{job['id']}: {exc}[/red]")

    top_jobs = fetch_top_jobs(min_score=min_score, limit=30)
    report_path = write_markdown_report(top_jobs)
    console.print(f"[green]Updated report:[/green] {report_path}")
    if high_matches:
        sent = notify_telegram(high_matches)
        if sent:
            console.print(f"[green]Sent {sent} alerts to Telegram[/green]")


def cmd_report(cfg: dict) -> None:
    min_score = float(cfg.get("scoring", {}).get("min_score_to_draft", 3.5))
    jobs = fetch_top_jobs(min_score=min_score, limit=25)
    table = Table(title=f"Top Jobs (score >= {min_score})")
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Score", style="green", width=6)
    table.add_column("Persona", style="magenta", width=15)
    table.add_column("Source", width=15)
    table.add_column("Title", width=45)
    for j in jobs:
        table.add_row(
            str(j["id"]),
            f"{j['score']:.1f}",
            str(j["matched_persona"] or ""),
            str(j["source"]),
            str(j["title"])[:45],
        )
    console.print(table)
    write_markdown_report(jobs)


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Multi-persona AI Job Hunter")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Scan all sources + evaluate with deepseek-v4-flash-0731")
    p_run.add_argument("--skip-jobspy", action="store_true")
    p_run.add_argument("--limit", type=int, default=None)

    p_scan = sub.add_parser("scan", help="Only scan job sources into SQLite")
    p_scan.add_argument("--skip-jobspy", action="store_true")

    p_eval = sub.add_parser("eval", help="Only evaluate pending jobs")
    p_eval.add_argument("--limit", type=int, default=None)

    sub.add_parser("report", help="Show top scored jobs & refresh data/latest_report.md")

    p_apply = sub.add_parser("apply", help="Open browser-use to prefill application form (stops before Submit)")
    p_apply.add_argument("job_id", type=int)

    args = parser.parse_args()
    cfg = load_config()

    if args.cmd == "run":
        cmd_scan(cfg, skip_jobspy=args.skip_jobspy)
        cmd_eval(cfg, limit=args.limit)
    elif args.cmd == "scan":
        cmd_scan(cfg, skip_jobspy=args.skip_jobspy)
    elif args.cmd == "eval":
        cmd_eval(cfg, limit=args.limit)
    elif args.cmd == "report":
        cmd_report(cfg)
    elif args.cmd == "apply":
        job = get_job_by_id(args.job_id)
        if not job:
            console.print(f"[red]Job #{args.job_id} not found[/red]")
            return
        persona = job.get("matched_persona") or "dev_fullstack"
        profile_file = cfg["personas"].get(persona, {}).get("profile_file", "profiles/dev_fullstack.md")
        launch_browser_apply(job, ROOT / profile_file)


if __name__ == "__main__":
    main()
