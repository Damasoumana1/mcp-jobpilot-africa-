from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from jobpilot.database.connection import get_connection
from jobpilot.services.job_service import search_jobs
from jobpilot.services.matching_service import match_candidate_to_job


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_job_alert_preferences(candidate_id: str) -> dict:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM job_alert_preferences WHERE candidate_id = ?",
            (candidate_id,),
        ).fetchone()
        if not row:
            return {
                "candidate_id": candidate_id,
                "country": None,
                "region": None,
                "keywords": [],
                "remote_only": False,
                "min_match_score": 0,
                "frequency": "daily",
                "enabled": True,
            }
        result = dict(row)
        result["keywords"] = json.loads(result["keywords"] or "[]")
        result["remote_only"] = bool(result["remote_only"])
        result["enabled"] = bool(result["enabled"])
        return result
    finally:
        conn.close()


def update_job_alert_preferences(
    candidate_id: str,
    *,
    country: str | None = None,
    region: str | None = None,
    keywords: list[str] | None = None,
    remote_only: bool | None = None,
    min_match_score: int | None = None,
    frequency: str | None = None,
    enabled: bool | None = None,
) -> dict:
    if frequency not in {None, "daily", "weekly"}:
        raise ValueError("Frequency must be 'daily' or 'weekly'")
    if min_match_score is not None and not 0 <= min_match_score <= 100:
        raise ValueError("Minimum match score must be between 0 and 100")

    current = get_job_alert_preferences(candidate_id)
    if country is not None:
        current["country"] = country or None
    if region is not None:
        current["region"] = region or None
    if keywords is not None:
        current["keywords"] = [keyword.strip() for keyword in keywords if keyword.strip()]
    if remote_only is not None:
        current["remote_only"] = remote_only
    if min_match_score is not None:
        current["min_match_score"] = min_match_score
    if frequency is not None:
        current["frequency"] = frequency
    if enabled is not None:
        current["enabled"] = enabled

    conn = get_connection()
    try:
        if not conn.execute("SELECT 1 FROM candidates WHERE id = ?", (candidate_id,)).fetchone():
            raise ValueError("Candidate not found")
        now = _utc_now().isoformat()
        conn.execute(
            """
            INSERT INTO job_alert_preferences
                (candidate_id, country, region, keywords, remote_only,
                 min_match_score, frequency, enabled, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(candidate_id) DO UPDATE SET
                country=excluded.country,
                region=excluded.region,
                keywords=excluded.keywords,
                remote_only=excluded.remote_only,
                min_match_score=excluded.min_match_score,
                frequency=excluded.frequency,
                enabled=excluded.enabled,
                updated_at=excluded.updated_at
            """,
            (
                candidate_id,
                current["country"],
                current["region"],
                json.dumps(current["keywords"], ensure_ascii=False),
                current["remote_only"],
                current["min_match_score"],
                current["frequency"],
                current["enabled"],
                now,
            ),
        )
        conn.commit()
        return get_job_alert_preferences(candidate_id)
    finally:
        conn.close()


def list_job_alert_history(candidate_id: str, limit: int = 50) -> list[dict]:
    limit = max(1, min(limit, 100))
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT h.*, j.title, j.company, j.country, j.application_url
            FROM job_alert_history h
            JOIN jobs j ON j.id = h.job_id
            WHERE h.candidate_id = ?
            ORDER BY h.delivered_at DESC, h.id DESC
            LIMIT ?
            """,
            (candidate_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def action_job_alert(candidate_id: str, job_id: str, action: str) -> dict:
    if action not in {"saved", "ignored", "dismissed"}:
        raise ValueError("Action must be 'saved', 'ignored' or 'dismissed'")
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT 1 FROM job_alert_history WHERE candidate_id = ? AND job_id = ?",
            (candidate_id, job_id),
        ).fetchone()
        if not row:
            raise ValueError("Alert not found")
        conn.execute(
            """
            UPDATE job_alert_history
            SET status = ?, actioned_at = ?
            WHERE candidate_id = ? AND job_id = ?
            """,
            (action, _utc_now().isoformat(), candidate_id, job_id),
        )
        conn.commit()
        return {"candidate_id": candidate_id, "job_id": job_id, "status": action}
    finally:
        conn.close()


def find_personalized_job_alerts(candidate_id: str, preview: bool = False) -> dict:
    preferences = get_job_alert_preferences(candidate_id)
    if not preferences["enabled"]:
        return {"candidate_id": candidate_id, "sent": 0, "alerts": []}

    if not preview:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT delivered_at
                FROM job_alert_history
                WHERE candidate_id = ? AND delivered_at IS NOT NULL
                ORDER BY delivered_at DESC
                LIMIT 1
                """,
                (candidate_id,),
            ).fetchone()
        finally:
            conn.close()
        if row:
            try:
                last_delivery = datetime.fromisoformat(row["delivered_at"])
            except (TypeError, ValueError):
                last_delivery = None
            if last_delivery:
                interval = timedelta(days=1 if preferences["frequency"] == "daily" else 7)
                if _utc_now() - last_delivery < interval:
                    return {"candidate_id": candidate_id, "sent": 0, "alerts": []}

    jobs = search_jobs(
        keywords=preferences["keywords"] or None,
        country=preferences["country"],
        remote_only=preferences["remote_only"],
        region=preferences["region"],
    )

    conn = get_connection()
    try:
        dismissed_ids = {
            row["job_id"]
            for row in conn.execute(
                """
                SELECT job_id FROM job_alert_history
                WHERE candidate_id = ? AND status IN ('ignored', 'dismissed')
                """,
                (candidate_id,),
            ).fetchall()
        }
    finally:
        conn.close()

    alerts = []
    for job in jobs:
        if job["id"] in dismissed_ids:
            continue
        match = match_candidate_to_job(candidate_id, job["id"])
        if match["match_score"] < preferences["min_match_score"]:
            continue
        alerts.append({
            "job_id": job["id"],
            "title": job["title"],
            "company": job["company"],
            "country": job["country"],
            "match_score": match["match_score"],
            "application_url": job["application_url"],
        })

    alerts.sort(key=lambda alert: alert["match_score"], reverse=True)
    if preview:
        return {"candidate_id": candidate_id, "sent": 0, "alerts": alerts}

    conn = get_connection()
    try:
        now = _utc_now()
        sent = 0
        for alert in alerts:
            existing = conn.execute(
                "SELECT status FROM job_alert_history WHERE candidate_id = ? AND job_id = ?",
                (candidate_id, alert["job_id"]),
            ).fetchone()
            if existing:
                continue
            conn.execute(
                """
                INSERT INTO job_alert_history
                    (candidate_id, job_id, match_score, status, delivered_at)
                VALUES (?, ?, ?, 'delivered', ?)
                """,
                (candidate_id, alert["job_id"], alert["match_score"], now.isoformat()),
            )
            sent += 1
        conn.commit()
    finally:
        conn.close()
    return {"candidate_id": candidate_id, "sent": sent, "alerts": alerts}
