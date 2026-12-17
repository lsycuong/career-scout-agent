from typing import Any
import feedparser
import httpx
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) JobHunterBot/1.0"
}


def _clean_html(raw: str) -> str:
    if not raw:
        return ""
    return BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)


def fetch_jobspy_jobs(
    queries: list[tuple[str, str]],
    sites: list[str],
    location: str,
    results_wanted: int,
    hours_old: int,
) -> list[dict[str, Any]]:
    try:
        from jobspy import scrape_jobs
    except ImportError:
        return []

    collected: list[dict[str, Any]] = []
    for persona, query in queries:
        try:
            df = scrape_jobs(
                site_name=sites,
                search_term=query,
                location=location,
                results_wanted=results_wanted,
                hours_old=hours_old,
                is_remote=True,
                verbose=0,
            )
            if df is None or df.empty:
                continue
            for _, row in df.iterrows():
                url = str(row.get("job_url") or row.get("job_url_direct") or "").strip()
                if not url or url == "nan":
                    continue
                min_amt = row.get("min_amount")
                max_amt = row.get("max_amount")
                salary = ""
                if str(min_amt) != "nan" or str(max_amt) != "nan":
                    salary = f"{min_amt}-{max_amt} {row.get('currency', '')}".strip()
                collected.append(
                    {
                        "url": url,
                        "source": f"jobspy:{row.get('site', '')}",
                        "persona_hint": persona,
                        "title": str(row.get("title") or ""),
                        "company": str(row.get("company") or ""),
                        "location": str(row.get("location") or "Remote"),
                        "salary": salary,
                        "description": str(row.get("description") or ""),
                    }
                )
        except Exception as exc:
            print(f"[jobspy] warn query='{query}': {exc}")
    return collected


def fetch_remoteok_jobs(tag_map: dict[str, list[str]], limit: int = 20) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=20.0, headers=HEADERS, follow_redirects=True) as client:
            resp = client.get("https://remoteok.com/api")
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        print(f"[remoteok] warn: {exc}")
        return []

    items = [x for x in data if isinstance(x, dict) and x.get("position")]
    for item in items[: limit * 3]:
        tags = {str(t).lower() for t in (item.get("tags") or [])}
        pos = str(item.get("position") or "").lower()
        matched_persona = ""
        for persona, wanted in tag_map.items():
            if any(w in tags or w in pos for w in wanted):
                matched_persona = persona
                break
        if not matched_persona:
            continue
        url = str(item.get("url") or "").strip()
        if url.startswith("/"):
            url = f"https://remoteok.com{url}"
        salary = ""
        if item.get("salary_min") or item.get("salary_max"):
            salary = f"${item.get('salary_min', '')}-${item.get('salary_max', '')}"
        collected.append(
            {
                "url": url,
                "source": "remoteok",
                "persona_hint": matched_persona,
                "title": str(item.get("position") or ""),
                "company": str(item.get("company") or ""),
                "location": str(item.get("location") or "Remote"),
                "salary": salary,
                "description": _clean_html(str(item.get("description") or "")),
            }
        )
        if len(collected) >= limit:
            break
    return collected


def fetch_wwr_rss(feeds: list[str]) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    for url in feeds:
        try:
            parsed = feedparser.parse(url)
            persona_hint = "design_uiux" if "design" in url.lower() else "dev_fullstack"
            for entry in parsed.entries[:20]:
                collected.append(
                    {
                        "url": str(entry.get("link") or ""),
                        "source": "weworkremotely",
                        "persona_hint": persona_hint,
                        "title": str(entry.get("title") or ""),
                        "company": "",
                        "location": "Remote",
                        "salary": "",
                        "description": _clean_html(str(entry.get("summary") or "")),
                    }
                )
        except Exception as exc:
            print(f"[wwr] warn feed='{url}': {exc}")
    return collected


def fetch_reddit_hiring(sub_map: dict[str, list[str]], limit: int = 15) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    seen_subs: dict[str, str] = {}
    for persona, subs in sub_map.items():
        for sub in subs:
            seen_subs.setdefault(sub, persona)

    with httpx.Client(timeout=15.0, headers=HEADERS, follow_redirects=True) as client:
        for sub, persona in seen_subs.items():
            try:
                resp = client.get(f"https://www.reddit.com/r/{sub}/new.json?limit={limit}")
                if resp.status_code != 200:
                    continue
                children = resp.json().get("data", {}).get("children", [])
                for post in children:
                    d = post.get("data", {})
                    title = str(d.get("title") or "")
                    if "[hiring]" not in title.lower():
                        continue
                    collected.append(
                        {
                            "url": f"https://www.reddit.com{d.get('permalink', '')}",
                            "source": f"reddit:r/{sub}",
                            "persona_hint": persona,
                            "title": title,
                            "company": str(d.get("author") or ""),
                            "location": "Remote / Freelance",
                            "salary": "",
                            "description": str(d.get("selftext") or "")[:5000],
                        }
                    )
            except Exception as exc:
                print(f"[reddit] warn r/{sub}: {exc}")
    return collected
