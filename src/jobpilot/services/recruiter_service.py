"""Recruiter workspace: opt-in talent discovery, owned job management and ATS export."""
from __future__ import annotations

import csv
import io

from jobpilot.database.connection import get_connection
from jobpilot.geography import country_key, resolve_country
from jobpilot.services.candidate_service import get_candidate


def set_candidate_recruiter_visibility(
    candidate_id: str,
    open_to_recruiters: bool,
    owner_user_id: str | None = None,
) -> dict:
    """Update explicit opt-in consent for recruiter talent search."""
    candidate = get_candidate(candidate_id, owner_user_id=owner_user_id, public_only=owner_user_id is None)
    if not candidate:
        raise ValueError(f"Candidate '{candidate_id}' not found")

    conn = get_connection()
    try:
        with conn:
            conn.execute(
                "UPDATE candidates SET open_to_recruiters = ? WHERE id = ?",
                (1 if open_to_recruiters else 0, candidate_id),
            )
        return {
            "candidate_id": candidate_id,
            "open_to_recruiters": bool(open_to_recruiters),
        }
    finally:
        conn.close()


def search_discoverable_candidates(
    keywords: str | None = None,
    country: str | None = None,
    skill: str | None = None,
) -> list[dict]:
    """Search ONLY candidates who explicitly opted in (open_to_recruiters = 1).

    Email addresses and private internal identifiers are masked unless disclosed directly.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM candidates WHERE COALESCE(open_to_recruiters, 0) = 1"
        ).fetchall()
        results = []
        kw_lower = keywords.strip().lower() if keywords else ""
        skill_lower = skill.strip().lower() if skill else ""

        for row in rows:
            item = dict(row)
            skill_rows = conn.execute(
                """
                SELECT s.name FROM candidate_skills cs
                JOIN skills s ON s.id = cs.skill_id
                WHERE cs.candidate_id = ?
                """,
                (item["id"],),
            ).fetchall()
            skills = [s["name"] for s in skill_rows]

            if country and country.lower() != "all":
                if resolve_country(country):
                    if country_key(item.get("country")) != country_key(country):
                        continue
                elif (item.get("country") or "").lower() != country.lower():
                    continue

            if skill_lower and not any(skill_lower in s.lower() for s in skills):
                continue

            if kw_lower:
                haystack = " ".join([
                    item.get("full_name") or "",
                    item.get("summary") or "",
                    item.get("education") or "",
                    " ".join(skills),
                ]).lower()
                if kw_lower not in haystack:
                    continue

            results.append({
                "id": item["id"],
                "full_name": item["full_name"],
                "country": item["country"],
                "city": item.get("city"),
                "languages": item.get("languages"),
                "education": item.get("education"),
                "summary": item.get("summary"),
                "availability_date": item.get("availability_date"),
                "skills": skills,
                "open_to_recruiters": True,
            })
        return results
    finally:
        conn.close()


def list_recruiter_jobs(owner_user_id: str | None = None) -> list[dict]:
    """List jobs managed by the recruiter (or all local jobs if no owner filter)."""
    conn = get_connection()
    try:
        if owner_user_id:
            rows = conn.execute(
                """
                SELECT j.*, COUNT(a.id) AS applicants_count
                FROM jobs j
                LEFT JOIN applications a ON a.job_id = j.id
                WHERE j.owner_user_id = ?
                GROUP BY j.id
                ORDER BY j.title
                """,
                (owner_user_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT j.*, COUNT(a.id) AS applicants_count
                FROM jobs j
                LEFT JOIN applications a ON a.job_id = j.id
                GROUP BY j.id
                ORDER BY j.title
                """
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def create_recruiter_job(
    job_id: str,
    title: str,
    company: str,
    owner_user_id: str,
    country: str | None = None,
    remote_allowed: bool = False,
    employment_type: str | None = "full-time",
    description: str | None = None,
    application_url: str | None = None,
    skills: list[str] | None = None,
) -> dict:
    """Create or update a job owned by an authenticated recruiter."""
    conn = get_connection()
    try:
        with conn:
            existing = conn.execute(
                "SELECT owner_user_id FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
            if existing and existing["owner_user_id"] and existing["owner_user_id"] != owner_user_id:
                raise ValueError("Cannot overwrite a job owned by another recruiter")

            conn.execute(
                """
                INSERT INTO jobs (
                    id, title, company, country, remote_allowed, employment_type,
                    description, application_url, owner_user_id, is_expired
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    company = excluded.company,
                    country = excluded.country,
                    remote_allowed = excluded.remote_allowed,
                    employment_type = excluded.employment_type,
                    description = excluded.description,
                    application_url = excluded.application_url
                """,
                (
                    job_id,
                    title.strip(),
                    company.strip(),
                    country,
                    1 if remote_allowed else 0,
                    employment_type,
                    description,
                    application_url,
                    owner_user_id,
                ),
            )
            if skills is not None:
                conn.execute("DELETE FROM job_skills WHERE job_id = ?", (job_id,))
                for skill in skills:
                    clean = skill.strip()
                    if not clean:
                        continue
                    conn.execute("INSERT OR IGNORE INTO skills(name, category) VALUES (?, 'technical')", (clean,))
                    conn.execute(
                        """
                        INSERT INTO job_skills(job_id, skill_id, required_level, is_required)
                        SELECT ?, id, 'intermediate', 1 FROM skills WHERE name = ?
                        """,
                        (job_id, clean),
                    )
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def export_job_applicants_ats(job_id: str, owner_user_id: str) -> str:
    """Export applicants for a recruiter-owned job as ATS-compatible CSV."""
    conn = get_connection()
    try:
        job = conn.execute(
            "SELECT id, title, company, owner_user_id FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")
        if job["owner_user_id"] and job["owner_user_id"] != owner_user_id:
            raise ValueError("Forbidden: job belongs to another recruiter")

        rows = conn.execute(
            """
            SELECT a.id AS application_id, a.status, a.applied_at, a.notes,
                   c.id AS candidate_id, c.full_name, c.country, c.education
            FROM applications a
            JOIN candidates c ON c.id = a.candidate_id
            WHERE a.job_id = ?
            ORDER BY a.id DESC
            """,
            (job_id,),
        ).fetchall()

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "application_id",
            "job_id",
            "job_title",
            "company",
            "candidate_id",
            "candidate_name",
            "country",
            "education",
            "status",
            "applied_at",
            "notes",
        ])
        for r in rows:
            writer.writerow([
                r["application_id"],
                job["id"],
                job["title"],
                job["company"],
                r["candidate_id"],
                r["full_name"],
                r["country"],
                r["education"] or "",
                r["status"],
                r["applied_at"] or "",
                r["notes"] or "",
            ])
        return buf.getvalue()
    finally:
        conn.close()
