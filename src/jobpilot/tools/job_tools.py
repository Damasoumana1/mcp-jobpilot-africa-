from __future__ import annotations

from jobpilot.mcp_app import mcp
from jobpilot.models.job import Job
from jobpilot.models.job_analysis import JobAnalysis, JobAnalysisRequest
from jobpilot.services.job_analysis_service import analyze_job, list_job_analyses
from jobpilot.services.job_service import get_job, search_jobs
from jobpilot.geography import COUNTRIES, REGIONS
from jobpilot.services.source_service import (
    GreenhouseRequest,
    LeverRequest,
    RemoteFeedRequest,
    check_expired_jobs,
    find_duplicate_jobs,
    import_greenhouse,
    import_lever,
    import_remote_feed,
    refresh_configured_sources,
)
from jobpilot.services.scheduler_service import run_autonomous_cycle, scheduler_manager
from jobpilot.services.job_alert_service import (
    find_personalized_job_alerts,
    get_job_alert_preferences,
    list_job_alert_history,
    update_job_alert_preferences,
)


@mcp.tool(name="import_greenhouse_jobs")
def import_greenhouse_jobs_tool(board: str, company: str, save: bool = False) -> dict:
    """Preview African-country postings from a public Greenhouse board; save explicitly.

    Only country names in the location are used. Remote-only/unknown locations
    are skipped. No application is submitted and closures are not inferred.
    """
    return import_greenhouse(GreenhouseRequest(board=board, company=company, save=save))


@mcp.tool(name="import_lever_jobs")
def import_lever_jobs_tool(site: str, company: str, save: bool = False) -> dict:
    """Preview African tech postings from a public Lever ATS portal; save explicitly.

    Extracts postings from https://api.lever.co/v0/postings/{site}?mode=json.
    Matches African countries or remote eligibility.
    """
    return import_lever(LeverRequest(site=site, company=company, save=save))


@mcp.tool(name="import_remote_jobs")
def import_remote_jobs_tool(category: str = "software-dev", limit: int = 30, save: bool = False) -> dict:
    """Preview or import worldwide and African remote jobs from Remotive API.

    Filters jobs eligible for candidates based anywhere or in African countries.
    """
    return import_remote_feed(RemoteFeedRequest(category=category, limit=limit, save=save))


@mcp.tool(name="refresh_configured_job_sources")
def refresh_configured_job_sources_tool() -> dict:
    """Refresh every Greenhouse source configured through GREENHOUSE_SOURCES.

    Each source is processed independently; a failure is logged and does not
    stop the remaining sources.
    """
    return refresh_configured_sources()


@mcp.tool(name="trigger_autonomous_discovery_cycle")
def trigger_autonomous_discovery_cycle_tool() -> dict:
    """Run an autonomous discovery cycle immediately.

    Fetches jobs across configured Greenhouse boards, Lever portals, and Remotive remote feed,
    saves compliant African and remote roles, and evaluates personalized matches for candidate alerts.
    """
    return run_autonomous_cycle(trigger_type="mcp_tool")


@mcp.tool(name="get_autonomous_scheduler_status")
def get_autonomous_scheduler_status_tool() -> dict:
    """Retrieve status of the autonomous background scraper and alert dispatcher."""
    return scheduler_manager.get_status()


@mcp.tool(name="check_expired_jobs")
def check_expired_jobs_tool(verify_urls: bool = False, limit: int = 50) -> dict:
    """Detect and mark expired jobs based on closing dates or HTTP 404/410 responses."""
    return check_expired_jobs(verify_urls=verify_urls, limit=limit)


@mcp.tool(name="find_duplicate_jobs")
def find_duplicate_jobs_tool() -> list[dict]:
    """Find potential duplicate active postings across imported job sources."""
    return find_duplicate_jobs()


@mcp.tool(name="get_job_alert_preferences")
def get_job_alert_preferences_tool(candidate_id: str) -> dict:
    """Retrieve personalized job-alert preferences for a candidate."""
    return get_job_alert_preferences(candidate_id)


@mcp.tool(name="update_job_alert_preferences")
def update_job_alert_preferences_tool(
    candidate_id: str,
    country: str | None = None,
    region: str | None = None,
    keywords: list[str] | None = None,
    remote_only: bool | None = None,
    min_match_score: int | None = None,
    frequency: str | None = None,
    enabled: bool | None = None,
) -> dict:
    """Configure country, region, skills, remote work and alert frequency."""
    return update_job_alert_preferences(
        candidate_id,
        country=country,
        region=region,
        keywords=keywords,
        remote_only=remote_only,
        min_match_score=min_match_score,
        frequency=frequency,
        enabled=enabled,
    )


@mcp.tool(name="preview_job_alerts")
def preview_job_alerts_tool(candidate_id: str) -> dict:
    """Preview personalized matching opportunities without recording delivery."""
    return find_personalized_job_alerts(candidate_id, preview=True)


@mcp.tool(name="run_personalized_job_alerts")
def run_personalized_job_alerts_tool(candidate_id: str) -> dict:
    """Record newly matched job alerts for a candidate."""
    return find_personalized_job_alerts(candidate_id)


@mcp.tool(name="get_geography")
def get_geography_tool() -> dict:
    """List all 55 AU members, FR/EN names, aliases, codes and five regions.

    Coverage does not imply that jobs are currently available in every country.
    """
    return {"countries": COUNTRIES, "regions": REGIONS}


@mcp.tool(name="analyze_job_offer")
def analyze_job_offer_tool(
    candidate_id: str, job_text: str, title: str = "", company: str = "",
    source_url: str | None = None, save: bool = False,
) -> JobAnalysis:
    """Explain skill mentions against a candidate profile; optionally save a report.

    Source URL is metadata only. Coverage is not a hiring probability; availability,
    eligibility and whether skills are mandatory must be reviewed by the candidate.
    """
    request = JobAnalysisRequest(candidate_id=candidate_id, job_text=job_text,
                                 title=title, company=company, source_url=source_url)
    return analyze_job(request, save=save)


@mcp.tool(name="list_job_analyses")
def list_job_analyses_tool(candidate_id: str) -> list[JobAnalysis]:
    """Retrieve the latest 100 saved offer analyses for a candidate."""
    return list_job_analyses(candidate_id)


@mcp.tool(name="search_jobs")
def search_jobs_tool(
    keywords: list[str] | str | None = None,
    country: str | None = None,
    remote_only: bool = False,
    min_duration_months: int | None = None,
    region: str | None = None,
) -> list[Job]:
    """Search internship and early-career opportunities across Africa by keyword, location and remote status."""
    parsed_keywords = keywords
    if isinstance(keywords, str):
        parsed_keywords = [k.strip() for k in keywords.split(",") if k.strip()]

    raw_jobs = search_jobs(
        keywords=parsed_keywords,
        country=country,
        remote_only=remote_only,
        min_duration_months=min_duration_months,
        region=region,
    )
    return [Job.model_validate(job) for job in raw_jobs]


@mcp.tool(name="get_job")
def get_job_tool(job_id: str) -> Job:
    """Return the complete details of a specific job opportunity including required skills."""
    job = get_job(job_id)
    if job is None:
        raise ValueError(f"Job '{job_id}' not found")
    return Job.model_validate(job)


@mcp.tool(name="create_job")
def create_job_tool(
    job_id: str,
    title: str,
    company: str,
    country: str | None = None,
    remote_allowed: bool = False,
    employment_type: str = "internship",
    duration_months: int | None = None,
    compensation: str | None = None,
    description: str | None = None,
    application_url: str | None = None,
    closing_date: str | None = None,
    skills: list[str] | str | None = None,
) -> Job:
    """Register or update a job opportunity in the JobPilot database."""
    from jobpilot.services.job_service import create_job
    parsed_skills = skills
    if isinstance(skills, str):
        parsed_skills = [s.strip() for s in skills.split(",") if s.strip()]

    raw_job = create_job(
        id=job_id,
        title=title,
        company=company,
        country=country,
        remote_allowed=remote_allowed,
        employment_type=employment_type,
        duration_months=duration_months,
        compensation=compensation,
        description=description,
        application_url=application_url,
        closing_date=closing_date,
        skills=parsed_skills,
    )
    return Job.model_validate(raw_job)
