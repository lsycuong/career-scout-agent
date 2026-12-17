import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.db"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            source TEXT NOT NULL,
            persona_hint TEXT,
            title TEXT NOT NULL,
            company TEXT,
            location TEXT,
            salary TEXT,
            description TEXT,
            matched_persona TEXT,
            engagement_type TEXT,
            score REAL,
            summary_vi TEXT,
            proposal_draft TEXT,
            status TEXT DEFAULT 'new',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            evaluated_at TEXT
        )
        """
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(jobs)").fetchall()}
    if "engagement_type" not in cols:
        conn.execute("ALTER TABLE jobs ADD COLUMN engagement_type TEXT")
    conn.commit()
    return conn


def insert_jobs(items: list[dict[str, Any]]) -> int:
    if not items:
        return 0
    conn = get_conn()
    inserted = 0
    with conn:
        for item in items:
            url = (item.get("url") or "").strip()
            title = (item.get("title") or "").strip()
            if not url or not title:
                continue
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO jobs
                (url, source, persona_hint, title, company, location, salary, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    url,
                    item.get("source", "unknown"),
                    item.get("persona_hint", ""),
                    title,
                    item.get("company", ""),
                    item.get("location", ""),
                    item.get("salary", ""),
                    (item.get("description") or "")[:6000],
                ),
            )
            inserted += cur.rowcount
    conn.close()
    return inserted


def fetch_pending_jobs(limit: int = 25) -> list[dict[str, Any]]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM jobs WHERE status = 'new' ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_evaluation(
    job_id: int,
    matched_persona: str,
    score: float,
    summary_vi: str,
    proposal_draft: str,
    status: str,
    engagement_type: str = "",
) -> None:
    conn = get_conn()
    with conn:
        conn.execute(
            """
            UPDATE jobs
            SET matched_persona = ?,
                engagement_type = ?,
                score = ?,
                summary_vi = ?,
                proposal_draft = ?,
                status = ?,
                evaluated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (matched_persona, engagement_type, score, summary_vi, proposal_draft, status, job_id),
        )
    conn.close()


def fetch_top_jobs(min_score: float = 3.5, limit: int = 30) -> list[dict[str, Any]]:
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT * FROM jobs
        WHERE score >= ?
        ORDER BY score DESC, id DESC
        LIMIT ?
        """,
        (min_score, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_job_by_id(job_id: int) -> dict[str, Any] | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_jobs(
    status: str = "",
    persona: str = "",
    engagement_type: str = "",
    min_score: float | None = None,
    q: str = "",
    limit: int = 200,
) -> list[dict[str, Any]]:
    conn = get_conn()
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if persona:
        clauses.append("COALESCE(NULLIF(matched_persona, ''), persona_hint) = ?")
        params.append(persona)
    if engagement_type:
        clauses.append("engagement_type = ?")
        params.append(engagement_type)
    if min_score is not None:
        clauses.append("COALESCE(score, 0) >= ?")
        params.append(min_score)
    if q:
        clauses.append("(title LIKE ? OR company LIKE ? OR description LIKE ?)")
        like = f"%{q}%"
        params.extend([like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT * FROM jobs
        {where}
        ORDER BY COALESCE(score, -1) DESC, id DESC
        LIMIT ?
    """
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_job_status(job_id: int, status: str) -> bool:
    conn = get_conn()
    with conn:
        cur = conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
    conn.close()
    return cur.rowcount > 0


def get_stats() -> dict[str, Any]:
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    by_status = dict(
        conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall()
    )
    high_fit = conn.execute(
        "SELECT COUNT(*) FROM jobs WHERE score >= 3.5"
    ).fetchone()[0]
    conn.close()
    return {
        "total": total,
        "high_fit": high_fit,
        "by_status": by_status,
    }
