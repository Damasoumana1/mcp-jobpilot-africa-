from __future__ import annotations

from jobpilot.database.connection import get_connection
from jobpilot.geography import country_key


SECTOR_ALIASES = {
    "ai": "artificial intelligence",
    "ml": "machine learning",
    "nlp": "natural language processing",
    "py": "python",
    "js": "javascript",
    "ts": "typescript",
    "k8s": "kubernetes",
    "postgres": "postgresql",
}


def _semantic_similarity(candidate: dict, job: dict) -> int:
    """Return a lightweight cosine-similarity score without external model dependencies."""
    import math
    import re
    from collections import Counter

    def value(record, field: str) -> str:
        if hasattr(record, "keys"):
            try:
                return str(record[field] or "")
            except (KeyError, IndexError):
                return ""
        return str(record.get(field) or "")

    candidate_text = " ".join(
        value(candidate, field)
        for field in ("summary", "education", "languages", "country", "city")
    )
    job_text = " ".join(
        value(job, field)
        for field in ("title", "company", "description", "employment_type", "country")
    )

    def vectorize(text: str) -> Counter:
        words = re.findall(r"[a-z0-9+#.-]+", text.lower())
        expanded = []
        for word in words:
            cleaned = re.sub(r"[^a-z0-9+#]", "", word)
            if len(cleaned) < 2:
                continue
            expanded.append(cleaned)
            alias = SECTOR_ALIASES.get(cleaned)
            if alias:
                expanded.extend(alias.split())
        return Counter(expanded)

    candidate_vector = vectorize(candidate_text)
    job_vector = vectorize(job_text)
    shared = set(candidate_vector) & set(job_vector)
    if not shared:
        return 0

    dot_product = sum(candidate_vector[token] * job_vector[token] for token in shared)
    candidate_norm = math.sqrt(sum(value * value for value in candidate_vector.values()))
    job_norm = math.sqrt(sum(value * value for value in job_vector.values()))
    if candidate_norm == 0 or job_norm == 0:
        return 0
    return max(0, min(100, int(round((dot_product / (candidate_norm * job_norm)) * 100))))


def match_candidate_to_job(candidate_id: str, job_id: str) -> dict:
    """Compare candidate skills with job requirements using weighted scoring and location checks."""
    conn = get_connection()
    try:
        candidate = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")
        job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")

        job_skill_rows = conn.execute(
            """
            SELECT s.name, js.is_required
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            WHERE js.job_id = ?
            """,
            (job_id,),
        ).fetchall()

        cand_skill_rows = conn.execute(
            """
            SELECT s.name
            FROM candidate_skills cs
            JOIN skills s ON s.id = cs.skill_id
            WHERE cs.candidate_id = ?
            """,
            (candidate_id,),
        ).fetchall()
    finally:
        conn.close()

    candidate_skills = {row["name"] for row in cand_skill_rows}
    job_skills_dict = {row["name"]: bool(row["is_required"]) for row in job_skill_rows}

    cand_country = country_key(candidate["country"])
    job_country = country_key(job["country"])
    is_remote = bool(job["remote_allowed"]) or job_country == "remote"
    relocation_needed = bool(not is_remote and cand_country and job_country and cand_country != job_country)
    remote_compatible = not relocation_needed

    # Fallback if no skills are defined in job_skills
    if not job_skills_dict:
        return {
            "candidate_id": candidate_id,
            "job_id": job_id,
            "match_score": 100,
            "matching_skills": sorted(candidate_skills),
            "missing_skills": [],
            "recommendations": ["Aucune compétence préalable exigée pour cette opportunité."],
            "relocation_needed": relocation_needed,
            "remote_compatible": remote_compatible,
            "mandatory_skills_met": True,
            "semantic_score": _semantic_similarity(candidate, job),
        }

    matching_skills = sorted([s for s in job_skills_dict if s in candidate_skills])
    missing_skills = sorted([s for s in job_skills_dict if s not in candidate_skills])

    mandatory_skills = {s for s, req in job_skills_dict.items() if req}
    mandatory_missing = mandatory_skills - candidate_skills
    mandatory_skills_met = len(mandatory_missing) == 0

    # Weighted scoring: mandatory skills count 2x, optional skills 1x
    total_points = sum(2 if req else 1 for req in job_skills_dict.values()) or 1
    earned_points = sum(2 if job_skills_dict[s] else 1 for s in matching_skills)
    skill_score = int(round((earned_points / total_points) * 100))
    semantic_score = _semantic_similarity(candidate, job)
    match_score = int(round((skill_score * 0.85) + (semantic_score * 0.15)))

    # Location & Remote compatibility check
    recommendations: list[str] = []
    if relocation_needed:
        recommendations.append(f"Poste sur site situé en/au {job['country']}. Une mobilité ou relocalisation est requise.")
    if not mandatory_skills_met:
        recommendations.append(f"Priorisez l'acquisition des compétences clés : {', '.join(sorted(mandatory_missing)[:2])}.")
    if missing_skills:
        for skill in missing_skills[:2]:
            if skill not in mandatory_missing:
                recommendations.append(f"Renforcez vos connaissances en {skill} via un projet personnel.")
    if semantic_score >= 60:
        recommendations.append("Votre profil présente une forte proximité sémantique avec la description du poste.")
    elif semantic_score > 0:
        recommendations.append("Quelques éléments de votre profil sont proches du poste; ajoutez des exemples concrets dans votre résumé.")

    recommendations.extend([
        "Préparez des exemples concrets pour valoriser vos compétences acquises lors de l'entretien.",
        "Mettez en avant votre esprit d'initiative et vos workflows d'automatisation.",
    ])

    return {
        "candidate_id": candidate_id,
        "job_id": job_id,
        "match_score": max(0, min(match_score, 100)),
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "recommendations": recommendations[:4],
        "relocation_needed": relocation_needed,
        "remote_compatible": remote_compatible,
        "mandatory_skills_met": mandatory_skills_met,
        "semantic_score": semantic_score,
    }
