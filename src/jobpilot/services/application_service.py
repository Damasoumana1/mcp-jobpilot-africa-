from __future__ import annotations

import uuid
from datetime import datetime

from jobpilot.database.connection import get_connection
from jobpilot.models.application import ApplicationUpdate


def create_application(candidate_id: str, job_id: str, status: str = "saved") -> dict:
    """Create an application record for a candidate and a job."""
    conn = get_connection()
    try:
        candidate = conn.execute("SELECT id FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")
        job = conn.execute("SELECT id FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")

        app_id = f"APP-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.utcnow().isoformat()

        conn.execute(
            """
            INSERT INTO applications (id, candidate_id, job_id, status, applied_at, next_action)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (app_id, candidate_id, job_id, status, now, "Review application details"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def create_application_if_absent(candidate_id: str, job_id: str) -> tuple[dict, bool]:
    """Create a saved application once per candidate/job pair."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        candidate = conn.execute("SELECT id FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")
        job = conn.execute("SELECT id FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")

        existing = conn.execute(
            """SELECT * FROM applications WHERE candidate_id = ? AND job_id = ?
               ORDER BY applied_at DESC, id LIMIT 1""",
            (candidate_id, job_id),
        ).fetchone()
        if existing:
            conn.commit()
            return dict(existing), False

        app_id = f"APP-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.utcnow().isoformat()
        conn.execute(
            """INSERT INTO applications (id, candidate_id, job_id, status, applied_at, next_action)
               VALUES (?, ?, ?, 'saved', ?, ?)""",
            (app_id, candidate_id, job_id, now, "Review application details"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
        return dict(row), True
    finally:
        conn.close()


def update_application_status(application_id: str, status: str, notes: str | None = None) -> dict:
    """Update the current status of an application."""
    fields = {"status": status}
    if notes is not None:
        fields["notes"] = notes
    return update_application(application_id, fields)


def update_application(application_id: str, changes: dict) -> dict:
    """Patch only supplied fields; explicit null clears a reminder or notes."""
    fields = ApplicationUpdate.model_validate(changes).model_dump(exclude_unset=True)
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not existing:
            raise ValueError(f"Application '{application_id}' not found")

        # Keys are restricted to the fields of ApplicationUpdate above.
        assignments = ", ".join(f"{field} = ?" for field in fields)
        conn.execute(f"UPDATE applications SET {assignments} WHERE id = ?", (*fields.values(), application_id))
        conn.commit()
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def list_applications(
    candidate_id: str | None = None,
    owner_user_id: str | None = None,
    public_only: bool = False,
) -> list[dict]:
    """List applications, optionally filtered by candidate or its owner."""
    conn = get_connection()
    try:
        if owner_user_id:
            query = """SELECT a.*, j.title AS job_title, j.company FROM applications a
                JOIN candidates c ON c.id = a.candidate_id
                LEFT JOIN jobs j ON j.id = a.job_id
                WHERE c.owner_user_id = ?"""
            params: tuple[str, ...] = (owner_user_id,)
            if candidate_id:
                query += " AND a.candidate_id = ?"
                params += (candidate_id,)
            rows = conn.execute(query + " ORDER BY a.applied_at DESC", params).fetchall()
        elif public_only:
            query = """SELECT a.*, j.title AS job_title, j.company FROM applications a
                JOIN candidates c ON c.id = a.candidate_id
                LEFT JOIN jobs j ON j.id = a.job_id
                WHERE c.owner_user_id IS NULL"""
            params = ()
            if candidate_id:
                query += " AND a.candidate_id = ?"
                params = (candidate_id,)
            rows = conn.execute(query + " ORDER BY a.applied_at DESC", params).fetchall()
        elif candidate_id:
            rows = conn.execute(
                """SELECT a.*, j.title AS job_title, j.company FROM applications a
                   LEFT JOIN jobs j ON j.id = a.job_id WHERE a.candidate_id = ? ORDER BY a.applied_at DESC""",
                (candidate_id,),
            ).fetchall()
        else:
            rows = conn.execute("""SELECT a.*, j.title AS job_title, j.company FROM applications a
                LEFT JOIN jobs j ON j.id = a.job_id ORDER BY a.applied_at DESC""").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def generate_cover_letter(candidate_id: str, job_id: str, tone: str = "professional", language: str = "fr") -> dict:
    """Generate a tailored cover letter, email subject, and LinkedIn outreach pitch (FR/EN)."""
    conn = get_connection()
    try:
        cand_row = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not cand_row:
            raise ValueError(f"Candidate '{candidate_id}' not found")
        job_row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job_row:
            raise ValueError(f"Job '{job_id}' not found")

        candidate = dict(cand_row)
        job = dict(job_row)

        skill_rows = conn.execute(
            """
            SELECT s.name
            FROM candidate_skills cs
            JOIN skills s ON s.id = cs.skill_id
            WHERE cs.candidate_id = ?
            """,
            (candidate_id,),
        ).fetchall()
        skills = [r["name"] for r in skill_rows]
    finally:
        conn.close()

    candidate_name = candidate["full_name"]
    company = job["company"]
    job_title = job["title"]
    skills_summary = ", ".join(skills[:4]) if skills else "Python et les architectures modernes"

    is_english = language.strip().lower().startswith("en")

    if is_english:
        email_subject = f"Application: {job_title} - {candidate_name}"
        cover_letter = (
            f"Dear Hiring Team at {company},\n\n"
            f"I am writing to express my strong enthusiasm for the {job_title} position. "
            f"Holding a background in {candidate['education'] or 'Software Engineering'} and passionate about accelerating Africa's tech ecosystem, "
            f"I have developed hands-on technical skills in {skills_summary}.\n\n"
            f"Your mission at {company} strongly aligns with my career ambitions. "
            f"My practical experience allows me to adapt quickly and deliver immediate value to your engineering team.\n\n"
            f"I would welcome the opportunity to discuss my background and how my skills can contribute to your goals.\n\n"
            f"Best regards,\n"
            f"{candidate_name}\n"
            f"{candidate.get('email', '')} | {candidate.get('country', '')}"
        )
        linkedin_pitch = (
            f"Hi! I'm {candidate_name}, a software engineer based in {candidate.get('country', 'Africa')}. "
            f"Passionate about {company}'s tech impact, I am interested in the {job_title} role. "
            f"With expertise in {skills_summary}, I would love to connect and learn more about your technical roadmap!"
        )
    else:
        email_subject = f"Candidature : {job_title} - {candidate_name}"
        cover_letter = (
            f"Madame, Monsieur l'équipe de recrutement chez {company},\n\n"
            f"C'est avec un grand enthousiasme que je vous adresse ma candidature pour l'opportunité de {job_title}. "
            f"Titulaire d'un {candidate['education'] or 'parcours technique solide'} et passionné(e) par l'écosystème tech en Afrique, "
            f"j'ai développé des compétences pratiques en {skills_summary}.\n\n"
            f"Votre mission chez {company} résonne particulièrement avec mon projet professionnel. "
            f"{job.get('description', '')[:200]}... "
            f"Mon expérience me permet de m'adapter rapidement et d'apporter une valeur immédiate à votre équipe d'ingénierie.\n\n"
            f"Je serais ravi(e) de convenir d'un échange afin de vous détailler mes réalisations et ma motivation.\n\n"
            f"Bien cordialement,\n"
            f"{candidate_name}\n"
            f"{candidate.get('email', '')} | {candidate.get('country', '')}"
        )
        linkedin_pitch = (
            f"Bonjour, je suis {candidate_name}, développeur basé en/au {candidate.get('country', 'Afrique')}. "
            f"Très intéressé par la trajectoire de {company}, le poste de {job_title} m'intéresse. "
            f"Spécialisé en {skills_summary}, seriez-vous ouvert à un court échange de 10 min pour discuter des défis techniques de l'équipe ?"
        )

    return {
        "candidate_id": candidate_id,
        "job_id": job_id,
        "company": company,
        "job_title": job_title,
        "email_subject": email_subject,
        "cover_letter": cover_letter,
        "linkedin_pitch": linkedin_pitch,
    }


def export_applications_csv(
    candidate_id: str | None = None,
    owner_user_id: str | None = None,
) -> str:
    """Export tracked applications to RFC 4180 compliant CSV."""
    import csv
    import io

    apps = list_applications(candidate_id=candidate_id, owner_user_id=owner_user_id)
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
    writer.writerow([
        "ID",
        "Candidat",
        "Entreprise",
        "Poste",
        "Statut",
        "Date_Candidature",
        "Prochaine_Action",
        "Date_Relance",
        "Notes",
    ])
    for app in apps:
        writer.writerow([
            app.get("id", ""),
            app.get("candidate_id", ""),
            app.get("company", ""),
            app.get("job_title", ""),
            app.get("status", ""),
            app.get("applied_at", ""),
            app.get("next_action", ""),
            app.get("follow_up_date", "") or "",
            app.get("notes", "") or "",
        ])
    return output.getvalue()


