"""Multiple resume variants and job-targeted CV tailoring with transparent diff."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from jobpilot.database.connection import get_connection
from jobpilot.services.candidate_service import get_candidate
from jobpilot.services.job_service import get_job


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_variant(row) -> dict:
    data = dict(row)
    try:
        data["skills"] = json.loads(data.pop("skills_json", "[]") or "[]")
    except json.JSONDecodeError:
        data["skills"] = []
    data["is_default"] = bool(data.get("is_default", False))
    return data


def list_resume_variants(candidate_id: str) -> list[dict]:
    """Return all saved resume variants for a candidate."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT * FROM candidate_resume_variants
            WHERE candidate_id = ?
            ORDER BY is_default DESC, updated_at DESC
            """,
            (candidate_id,),
        ).fetchall()
        return [_row_to_variant(row) for row in rows]
    finally:
        conn.close()


def save_resume_variant(
    candidate_id: str,
    label: str,
    target_role: str = "",
    summary: str = "",
    skills: list[str] | None = None,
    resume_text: str = "",
    is_default: bool = False,
    variant_id: str | None = None,
) -> dict:
    """Create or update a named resume variant linked to a candidate."""
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise ValueError(f"Candidate '{candidate_id}' not found")
    clean_label = label.strip()
    if not clean_label:
        raise ValueError("Variant label is required")

    now = _utc_now()
    vid = variant_id or f"CV-{uuid.uuid4().hex[:10].upper()}"
    clean_skills = [s.strip() for s in (skills or []) if s and s.strip()]

    conn = get_connection()
    try:
        with conn:
            if is_default:
                conn.execute(
                    "UPDATE candidate_resume_variants SET is_default = 0 WHERE candidate_id = ?",
                    (candidate_id,),
                )
            conn.execute(
                """
                INSERT INTO candidate_resume_variants (
                    id, candidate_id, label, target_role, summary,
                    skills_json, resume_text, is_default, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    label = excluded.label,
                    target_role = excluded.target_role,
                    summary = excluded.summary,
                    skills_json = excluded.skills_json,
                    resume_text = excluded.resume_text,
                    is_default = excluded.is_default,
                    updated_at = excluded.updated_at
                """,
                (
                    vid,
                    candidate_id,
                    clean_label,
                    target_role.strip(),
                    summary.strip(),
                    json.dumps(clean_skills, ensure_ascii=False),
                    resume_text.strip(),
                    1 if is_default else 0,
                    now,
                    now,
                ),
            )
        row = conn.execute(
            "SELECT * FROM candidate_resume_variants WHERE id = ?",
            (vid,),
        ).fetchone()
        return _row_to_variant(row)
    finally:
        conn.close()


def delete_resume_variant(candidate_id: str, variant_id: str) -> bool:
    """Delete a resume variant belonging to the candidate."""
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "DELETE FROM candidate_resume_variants WHERE id = ? AND candidate_id = ?",
                (variant_id, candidate_id),
            )
        return cursor.rowcount > 0
    finally:
        conn.close()


def tailor_resume_for_job(
    candidate_id: str,
    job_id: str,
    variant_id: str | None = None,
    language: str = "fr",
) -> dict:
    """Tailor a candidate profile or resume variant for a specific job without overwriting it.

    Returns tailored summary, prioritized skills matching the job, missing keywords,
    and an explicit field-by-field diff.
    """
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise ValueError(f"Candidate '{candidate_id}' not found")
    job = get_job(job_id)
    if not job:
        raise ValueError(f"Job '{job_id}' not found")

    base_summary = candidate.get("summary") or ""
    base_skills = list(candidate.get("skills") or [])
    base_label = candidate.get("full_name") or candidate_id

    if variant_id:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM candidate_resume_variants WHERE id = ? AND candidate_id = ?",
                (variant_id, candidate_id),
            ).fetchone()
        finally:
            conn.close()
        if not row:
            raise ValueError(f"Resume variant '{variant_id}' not found")
        variant = _row_to_variant(row)
        base_summary = variant["summary"] or base_summary
        if variant["skills"]:
            base_skills = variant["skills"]
        base_label = variant["label"]

    job_skills = list(job.get("skills") or [])
    job_skill_lower = {s.lower() for s in job_skills}
    base_skill_lower = {s.lower() for s in base_skills}

    matched_skills = [s for s in base_skills if s.lower() in job_skill_lower]
    other_skills = [s for s in base_skills if s.lower() not in job_skill_lower]
    prioritized_skills = matched_skills + other_skills
    missing_keywords = [s for s in job_skills if s.lower() not in base_skill_lower]

    fr = language.lower().startswith("fr")
    matched_text = ", ".join(matched_skills[:5]) or (
        "génie logiciel" if fr else "software engineering"
    )
    if fr:
        tailored_summary = (
            f"Candidat ciblant le poste de {job['title']} chez {job['company']} "
            f"avec une maîtrise confirmée en {matched_text}. "
            f"{base_summary}".strip()
        )
    else:
        tailored_summary = (
            f"Candidate targeting {job['title']} at {job['company']} "
            f"with hands-on experience in {matched_text}. "
            f"{base_summary}".strip()
        )

    diff = [
        {
            "field": "target_role",
            "before": variant_id and base_label or "",
            "after": job["title"],
        },
        {
            "field": "summary",
            "before": base_summary,
            "after": tailored_summary,
        },
        {
            "field": "skills_order",
            "before": base_skills,
            "after": prioritized_skills,
        },
    ]

    return {
        "candidate_id": candidate_id,
        "job_id": job_id,
        "variant_id": variant_id,
        "source_label": base_label,
        "job_title": job["title"],
        "company": job["company"],
        "matched_skills": matched_skills,
        "missing_keywords": missing_keywords,
        "prioritized_skills": prioritized_skills,
        "tailored_summary": tailored_summary,
        "diff": diff,
    }
