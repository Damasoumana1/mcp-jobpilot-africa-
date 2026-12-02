from __future__ import annotations

from starlette.testclient import TestClient

from jobpilot.database.connection import init_db
from jobpilot.services import source_service
from jobpilot.services.candidate_service import get_candidate, upsert_candidate
from jobpilot.services.job_service import create_job, search_jobs
from jobpilot.services.recruiter_service import (
    search_discoverable_candidates,
    set_candidate_recruiter_visibility,
)
from jobpilot.services.resume_variant_service import (
    delete_resume_variant,
    list_resume_variants,
    save_resume_variant,
    tailor_resume_for_job,
)
from jobpilot.services.security_service import (
    SlidingWindowRateLimiter,
    list_audit_logs,
    rate_limiter,
)
from jobpilot.services.source_service import check_expired_jobs, find_duplicate_jobs
from jobpilot.web import app


def setup_module():
    init_db()


def test_pwa_manifest_sw_and_security_headers():
    client = TestClient(app)

    res_manifest = client.get("/manifest.webmanifest")
    assert res_manifest.status_code == 200
    assert res_manifest.json()["short_name"] == "JobPilot Africa"

    res_sw = client.get("/sw.js")
    assert res_sw.status_code == 200
    assert "jobpilot-africa" in res_sw.text

    res_icon = client.get("/icon.svg")
    assert res_icon.status_code == 200
    assert "<svg" in res_icon.text

    # Baseline HTTP security headers
    assert res_manifest.headers.get("x-content-type-options") == "nosniff"
    assert res_manifest.headers.get("x-frame-options") == "DENY"


def test_resume_variants_and_tailoring_diff():
    upsert_candidate(
        candidate_id="VAR-CAND-01",
        full_name="Amina Diallo",
        country="Senegal",
        summary="Junior developer.",
        skills=["Python", "SQL", "Git"],
    )
    create_job(
        id="VAR-JOB-01",
        title="Backend Python Engineer",
        company="Wave",
        country="Senegal",
        skills=["Python", "Docker", "PostgreSQL"],
    )

    variant = save_resume_variant(
        candidate_id="VAR-CAND-01",
        label="CV Backend Python",
        target_role="Backend Engineer",
        summary="Focused on APIs and SQL databases.",
        skills=["Python", "FastAPI", "SQL"],
        is_default=True,
    )
    assert variant["label"] == "CV Backend Python"
    assert len(list_resume_variants("VAR-CAND-01")) == 1

    tailored = tailor_resume_for_job(
        candidate_id="VAR-CAND-01",
        job_id="VAR-JOB-01",
        variant_id=variant["id"],
        language="fr",
    )
    assert tailored["matched_skills"] == ["Python"]
    assert set(tailored["missing_keywords"]) == {"Docker", "PostgreSQL"}
    assert tailored["prioritized_skills"][0] == "Python"
    assert any(item["field"] == "summary" for item in tailored["diff"])

    # Base candidate profile remains untouched
    base = get_candidate("VAR-CAND-01")
    assert base["summary"] == "Junior developer."

    assert delete_resume_variant("VAR-CAND-01", variant["id"]) is True
    assert list_resume_variants("VAR-CAND-01") == []


def test_recruiter_opt_in_privacy_and_ats_export():
    upsert_candidate(
        candidate_id="PRIV-CAND-OFF",
        full_name="Hidden Talent",
        country="Kenya",
        skills=["Python"],
    )
    upsert_candidate(
        candidate_id="PRIV-CAND-ON",
        full_name="Visible Talent",
        country="Kenya",
        skills=["Python", "React"],
    )
    set_candidate_recruiter_visibility("PRIV-CAND-ON", True)

    pool = search_discoverable_candidates(country="Kenya", skill="Python")
    ids = {c["id"] for c in pool}
    assert "PRIV-CAND-ON" in ids
    assert "PRIV-CAND-OFF" not in ids

    client = TestClient(app)
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "recruiter@wave.africa",
            "password": "Strong-Recruiter-Password-123",
            "full_name": "Wave Recruiter",
        },
    )
    assert reg.status_code == 201

    job_res = client.post(
        "/api/recruiter/jobs",
        json={
            "id": "REC-JOB-1",
            "title": "Platform Engineer",
            "company": "Wave",
            "country": "Senegal",
            "skills": ["Python", "Kubernetes"],
        },
    )
    assert job_res.status_code == 201

    export_res = client.get("/api/recruiter/jobs/REC-JOB-1/export")
    assert export_res.status_code == 200
    assert "application_id,job_id,job_title" in export_res.text

    audit_res = client.get("/api/audit-logs")
    assert audit_res.status_code == 200
    actions = {entry["action"] for entry in audit_res.json()}
    assert "recruiter.job_saved" in actions
    assert "recruiter.export_ats" in actions


def test_rate_limiter_enforces_429(monkeypatch):
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.allow("10.0.0.1", now=100.0) == (True, 0)
    assert limiter.allow("10.0.0.1", now=101.0) == (True, 0)
    allowed, retry = limiter.allow("10.0.0.1", now=102.0)
    assert allowed is False
    assert retry >= 1

    monkeypatch.setenv("FORCE_RATE_LIMIT_IN_TESTS", "1")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "1")
    rate_limiter.max_requests = 2
    rate_limiter.reset()
    client = TestClient(app)
    assert client.get("/api/geography").status_code == 200
    assert client.get("/api/geography").status_code == 200
    blocked = client.get("/api/geography")
    assert blocked.status_code == 429
    rate_limiter.max_requests = 120
    rate_limiter.reset()


def test_expired_jobs_and_duplicates(monkeypatch):
    create_job(
        id="EXP-JOB-1",
        title="Old Internship",
        company="Acme Africa",
        country="Ghana",
        closing_date="2020-01-01",
    )
    create_job(
        id="EXP-JOB-2",
        title="Dead Link Role",
        company="Acme Africa",
        country="Ghana",
        application_url="https://example.org/removed-job",
    )
    create_job(
        id="DUP-JOB-1",
        title="Cloud Engineer",
        company="Kigali Tech",
        country="Rwanda",
    )
    create_job(
        id="DUP-JOB-2",
        title="Cloud Engineer",
        company="Kigali Tech",
        country="Rwanda",
    )

    dups = find_duplicate_jobs()
    assert any(set(d["job_ids"]) >= {"DUP-JOB-1", "DUP-JOB-2"} for d in dups)

    monkeypatch.setattr(
        source_service,
        "_check_url_status",
        lambda url: 404 if "removed-job" in url else 200,
    )
    res = check_expired_jobs(verify_urls=True, limit=50)
    assert "EXP-JOB-1" in res["expired_ids"]
    assert "EXP-JOB-2" in res["expired_ids"]

    active_ids = {j["id"] for j in search_jobs(country="Ghana")}
    assert "EXP-JOB-1" not in active_ids
    assert "EXP-JOB-2" not in active_ids
