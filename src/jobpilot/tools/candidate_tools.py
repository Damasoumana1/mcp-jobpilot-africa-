from __future__ import annotations

from jobpilot.mcp_app import mcp
from jobpilot.models.candidate import Candidate
from jobpilot.models.matching import MatchResult
from jobpilot.services.candidate_service import get_candidate, upsert_candidate
from jobpilot.services.matching_service import match_candidate_to_job


@mcp.tool(name="get_candidate")
def get_candidate_tool(candidate_id: str) -> Candidate:
    """Retrieve full candidate details including skills, availability, and background."""
    data = get_candidate(candidate_id)
    if not data:
        raise ValueError(f"Candidate '{candidate_id}' not found")
    return Candidate.model_validate(data)


@mcp.tool(name="register_candidate")
def register_candidate_tool(
    candidate_id: str,
    full_name: str,
    country: str,
    city: str | None = None,
    email: str | None = None,
    availability_date: str | None = None,
    languages: str | None = None,
    education: str | None = None,
    summary: str | None = None,
    skills: list[str] | str | None = None,
) -> Candidate:
    """Create or update a candidate profile with skills and contact details."""
    parsed_skills = skills
    if isinstance(skills, str):
        parsed_skills = [s.strip() for s in skills.split(",") if s.strip()]

    data = upsert_candidate(
        candidate_id=candidate_id,
        full_name=full_name,
        country=country,
        city=city,
        email=email,
        availability_date=availability_date,
        languages=languages,
        education=education,
        summary=summary,
        skills=parsed_skills,
    )
    return Candidate.model_validate(data)


@mcp.tool(name="match_candidate_to_job")
def match_candidate_to_job_tool(candidate_id: str, job_id: str) -> MatchResult:
    """Compare a candidate profile against a job and return score, matched skills, gaps, and recommendations."""
    raw = match_candidate_to_job(candidate_id=candidate_id, job_id=job_id)
    return MatchResult.model_validate(raw)


@mcp.tool(name="parse_resume")
def parse_resume_tool(
    resume_text: str,
    candidate_id: str | None = None,
    auto_save: bool = False,
) -> dict:
    """Parse resume text, automatically extract technical skills, contact info, education and languages, and optionally update the candidate profile."""
    from jobpilot.services.resume_service import parse_resume
    return parse_resume(
        resume_text=resume_text,
        candidate_id=candidate_id,
        auto_save=auto_save,
    )


@mcp.tool(name="list_resume_variants")
def list_resume_variants_tool(candidate_id: str) -> list[dict]:
    """List saved resume variants for a candidate profile."""
    from jobpilot.services.resume_variant_service import list_resume_variants
    return list_resume_variants(candidate_id)


@mcp.tool(name="save_resume_variant")
def save_resume_variant_tool(
    candidate_id: str,
    label: str,
    target_role: str = "",
    summary: str = "",
    skills: list[str] | str | None = None,
    resume_text: str = "",
    is_default: bool = False,
) -> dict:
    """Create or update a named resume variant without overwriting the base profile."""
    from jobpilot.services.resume_variant_service import save_resume_variant
    parsed_skills = [s.strip() for s in skills.split(",") if s.strip()] if isinstance(skills, str) else skills
    return save_resume_variant(
        candidate_id=candidate_id,
        label=label,
        target_role=target_role,
        summary=summary,
        skills=parsed_skills,
        resume_text=resume_text,
        is_default=is_default,
    )


@mcp.tool(name="tailor_resume_for_job")
def tailor_resume_for_job_tool(
    candidate_id: str,
    job_id: str,
    variant_id: str | None = None,
    language: str = "fr",
) -> dict:
    """Adapt a candidate profile or resume variant for a specific job and return a diff."""
    from jobpilot.services.resume_variant_service import tailor_resume_for_job
    return tailor_resume_for_job(
        candidate_id=candidate_id,
        job_id=job_id,
        variant_id=variant_id,
        language=language,
    )


@mcp.tool(name="search_talent_pool")
def search_talent_pool_tool(
    keywords: str | None = None,
    country: str | None = None,
    skill: str | None = None,
) -> list[dict]:
    """Search candidates who explicitly opted in to recruiter discovery."""
    from jobpilot.services.recruiter_service import search_discoverable_candidates
    return search_discoverable_candidates(keywords=keywords, country=country, skill=skill)

