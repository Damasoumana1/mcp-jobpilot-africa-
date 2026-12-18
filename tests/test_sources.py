import pytest
from pydantic import ValidationError
from starlette.testclient import TestClient

from jobpilot.database.connection import get_connection
from jobpilot.services import source_service
from jobpilot.services.job_service import create_job, get_job, search_jobs
from jobpilot.services.source_service import (
    GreenhouseRequest,
    LeverRequest,
    RemoteFeedRequest,
    import_greenhouse,
    import_lever,
    import_remote_feed,
    list_source_refresh_runs,
    refresh_configured_sources,
)
from jobpilot.web import app


def posting(job_id=123, location="Remote - Kenya", **changes):
    return {"id": job_id, "title": "Backend developer", "location": {"name": location},
            "content": "&lt;p&gt;Python and PostgreSQL&lt;/p&gt;", "absolute_url": "https://example.org/job", **changes}


def test_preview_then_idempotent_import_with_provenance(monkeypatch):
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting(), posting(), posting(124, "Remote - US"), posting(125, "Remote")]})
    request = GreenhouseRequest(board="test", company="Test")
    preview = import_greenhouse(request)
    assert preview["eligible"] == 1
    assert preview["skipped_location"] == 2
    assert get_job("GH-test-123") is None
    request.save = True
    import_greenhouse(request)
    first_seen = get_job("GH-test-123")["last_seen_at"]
    import_greenhouse(request)
    job = get_job("GH-test-123")
    assert job["source"] == "greenhouse"
    assert job["country"] == "Kenya"
    assert job["remote_allowed"] == 1
    assert "<p>" not in job["description"]
    assert set(job["skills"]) == {"PostgreSQL", "Python"}
    assert len([j for j in search_jobs() if j["id"] == job["id"]]) == 1
    conn = get_connection()
    try:
        assert conn.execute("SELECT first_seen_at FROM job_sources WHERE job_id=?", (job["id"],)).fetchone()[0] == first_seen
    finally:
        conn.close()


@pytest.mark.parametrize("board", ["../x", "https://localhost", "test?x=1", "", "a/b"])
def test_board_validation(board):
    with pytest.raises(ValidationError):
        GreenhouseRequest(board=board, company="Test")


def test_fetch_board_uses_bounded_non_redirecting_http(monkeypatch):
    captured = {}

    class Response:
        def raise_for_status(self):
            return None

        def iter_bytes(self, chunk_size):
            assert chunk_size == 64 * 1024
            yield b'{"jobs":[]}'

    class Stream:
        def __enter__(self):
            return Response()

        def __exit__(self, exc_type, exc, traceback):
            return False

    def stream(method, url, **kwargs):
        captured.update(method=method, url=url, **kwargs)
        return Stream()

    monkeypatch.setattr(source_service.httpx2, "stream", stream)

    assert source_service._fetch_board("test") == {"jobs": []}
    assert captured == {
        "method": "GET",
        "url": "https://boards-api.greenhouse.io/v1/boards/test/jobs?content=true",
        "timeout": 15,
        "follow_redirects": False,
    }


def test_invalid_source_does_not_partially_import(monkeypatch):
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting(), posting(124, title=None)]})
    with pytest.raises(ValueError):
        import_greenhouse(GreenhouseRequest(board="test", company="Test", save=True))
    assert get_job("GH-test-123") is None


def test_empty_response_does_not_remove_previous_import(monkeypatch):
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting()]})
    request = GreenhouseRequest(board="test", company="Test", save=True)
    import_greenhouse(request)
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": []})
    import_greenhouse(request)
    assert get_job("GH-test-123") is not None


def test_local_collision_rolls_back_entire_batch(monkeypatch):
    create_job(id="GH-test-124", title="Local job", company="Local", country="Kenya")
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting(), posting(124)]})
    with pytest.raises(ValueError, match="conflicts"):
        import_greenhouse(GreenhouseRequest(board="test", company="Test", save=True))
    assert get_job("GH-test-123") is None
    assert get_job("GH-test-124")["title"] == "Local job"


def test_api_preview_and_invalid_payload(monkeypatch):
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting()]})
    client = TestClient(app)
    res = client.post("/api/sources/greenhouse/import", json={"board": "test", "company": "Test"})
    assert res.status_code == 200
    assert res.json()["saved"] is False
    assert client.post("/api/sources/greenhouse/import", json={"board": "test", "company": "Test", "save": "false"}).status_code == 400
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"broken": True})
    assert client.post("/api/sources/greenhouse/import", json={"board": "test", "company": "Test"}).status_code == 502


def test_api_import_refreshes_catalogue_with_latest_board_and_provenance(monkeypatch):
    client = TestClient(app)
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting()]})
    payload = {"board": "test", "company": "Test"}
    preview = client.post("/api/sources/greenhouse/import", json=payload).json()
    assert preview["eligible"] == 1
    assert client.get("/api/jobs/GH-test-123").status_code == 404

    # The employer board may change after preview; the saved response is authoritative.
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": [posting(125), posting(126, "Remote - US")]})
    saved = client.post("/api/sources/greenhouse/import", json={**payload, "save": True})
    assert saved.status_code == 200
    assert saved.json()["saved"] is True
    assert saved.json()["fetched"] == 2
    assert saved.json()["skipped_location"] == 1
    assert saved.json()["offers"][0]["id"] == "GH-test-125"
    catalogue = client.get("/api/jobs").json()
    imported = [job for job in catalogue if job["id"] == "GH-test-125"]
    assert len(imported) == 1
    assert imported[0]["source"] == "greenhouse"
    assert imported[0]["source_location"] == "Remote - Kenya"
    assert imported[0]["last_seen_at"]
    assert client.get("/api/jobs/GH-test-123").status_code == 404


def test_configured_refresh_processes_sources_independently(monkeypatch):
    monkeypatch.setenv(
        "GREENHOUSE_SOURCES",
        '[{"board":"test","company":"Test"},{"board":"broken","company":"Broken"}]',
    )

    def fetch_board(board):
        if board == "broken":
            raise ValueError("Unable to read Greenhouse board")
        return {"jobs": [posting()]}

    monkeypatch.setattr(source_service, "_fetch_board", fetch_board)
    result = refresh_configured_sources()

    assert result["configured"] == 2
    assert result["successful"] == 1
    assert result["failed"] == 1
    assert result["results"][0]["status"] == "ok"
    assert result["results"][1]["status"] == "error"

    runs = list_source_refresh_runs()
    assert len(runs) == 2
    assert {run["status"] for run in runs} == {"ok", "error"}


def test_refresh_api_requires_authentication(monkeypatch):
    monkeypatch.setenv("GREENHOUSE_SOURCES", "[]")
    client = TestClient(app)
    assert client.post("/api/sources/refresh").status_code == 401
    assert client.get("/api/sources/runs").status_code == 401


def test_lever_preview_and_import(monkeypatch):
    sample_postings = [
        {
            "id": "lev-001",
            "text": "Senior Backend Engineer",
            "categories": {"location": "Lagos, Nigeria"},
            "workplaceType": "hybrid",
            "descriptionPlain": "We use Python, Docker and AWS for scalable payments.",
            "applyUrl": "https://jobs.lever.co/paystack/lev-001/apply",
            "hostedUrl": "https://jobs.lever.co/paystack/lev-001",
        },
        {
            "id": "lev-002",
            "text": "Frontend Engineer - Remote",
            "categories": {"location": "Remote"},
            "workplaceType": "remote",
            "description": "<p>React and TypeScript developer</p>",
            "applyUrl": "https://jobs.lever.co/paystack/lev-002/apply",
            "hostedUrl": "https://jobs.lever.co/paystack/lev-002",
        },
        {
            "id": "lev-003",
            "text": "US Sales Manager",
            "categories": {"location": "San Francisco, USA"},
            "workplaceType": "onsite",
            "descriptionPlain": "Sales manager for Americas.",
            "applyUrl": "https://jobs.lever.co/paystack/lev-003/apply",
            "hostedUrl": "https://jobs.lever.co/paystack/lev-003",
        },
    ]

    monkeypatch.setattr(source_service, "_fetch_lever", lambda _: sample_postings)
    req = LeverRequest(site="paystack", company="Paystack")
    preview = import_lever(req)
    assert preview["provider"] == "lever"
    assert preview["fetched"] == 3
    assert preview["eligible"] == 2
    assert preview["skipped_location"] == 1
    assert get_job("LEV-paystack-lev-001") is None

    req.save = True
    saved = import_lever(req)
    assert saved["saved"] is True
    job1 = get_job("LEV-paystack-lev-001")
    assert job1 is not None
    assert job1["company"] == "Paystack"
    assert job1["country"] == "Nigeria"
    assert job1["source"] == "lever"
    assert "Python" in job1["skills"]

    job2 = get_job("LEV-paystack-lev-002")
    assert job2 is not None
    assert job2["country"] == "Remote / Panafricain"
    assert job2["remote_allowed"] == 1
    assert "React" in job2["skills"]


def test_lever_api_endpoint(monkeypatch):
    sample = [
        {
            "id": "lev-10",
            "text": "Mobile Dev",
            "categories": {"location": "Dakar, Senegal"},
            "applyUrl": "https://jobs.lever.co/wave/lev-10/apply",
            "descriptionPlain": "Kotlin and Flutter",
        }
    ]
    monkeypatch.setattr(source_service, "_fetch_lever", lambda _: sample)
    client = TestClient(app)
    res = client.post("/api/sources/lever/import", json={"site": "wave", "company": "Wave"})
    assert res.status_code == 200
    assert res.json()["eligible"] == 1
    assert res.json()["saved"] is False

    # Validation failure: invalid site token
    bad = client.post("/api/sources/lever/import", json={"site": "wave!invalid", "company": "Wave"})
    assert bad.status_code == 400


def test_remotive_preview_and_import(monkeypatch):
    feed_payload = {
        "jobs": [
            {
                "id": 8801,
                "title": "Fullstack Python Engineer",
                "company_name": "Acme Global",
                "candidate_required_location": "Worldwide",
                "url": "https://remotive.com/jobs/8801",
                "description": "<p>Python, Django, Vue and PostgreSQL developer</p>",
            },
            {
                "id": 8802,
                "title": "Data Analyst Africa",
                "company_name": "Fintech Hub",
                "candidate_required_location": "Egypt or Remote",
                "url": "https://remotive.com/jobs/8802",
                "description": "SQL and Python skills required.",
            },
            {
                "id": 8803,
                "title": "Local Store Manager",
                "company_name": "US Local",
                "candidate_required_location": "USA / Canada only",
                "url": "https://remotive.com/jobs/8803",
                "description": "Must live in California.",
            },
        ]
    }

    monkeypatch.setattr(source_service, "_fetch_remotive", lambda cat, lim: feed_payload)
    req = RemoteFeedRequest(category="software-dev", limit=20)
    preview = import_remote_feed(req)
    assert preview["provider"] == "remotive"
    assert preview["fetched"] == 3
    assert preview["eligible"] == 2
    assert preview["skipped_location"] == 1
    assert get_job("REM-8801") is None

    req.save = True
    saved = import_remote_feed(req)
    assert saved["saved"] is True
    job_global = get_job("REM-8801")
    assert job_global is not None
    assert job_global["country"] == "Remote / Panafricain"
    assert job_global["source"] == "remotive"
    assert "Python" in job_global["skills"]

    job_egypt = get_job("REM-8802")
    assert job_egypt is not None
    assert job_egypt["country"] == "Egypt"
    assert job_egypt["source"] == "remotive"


def test_remotive_api_endpoint(monkeypatch):
    feed_payload = {
        "jobs": [
            {
                "id": 9901,
                "title": "Cloud Architect",
                "company_name": "Cloud Africa",
                "candidate_required_location": "Global",
                "url": "https://remotive.com/jobs/9901",
                "description": "AWS, Kubernetes, Terraform",
            }
        ]
    }
    monkeypatch.setattr(source_service, "_fetch_remotive", lambda cat, lim: feed_payload)
    client = TestClient(app)
    res = client.post("/api/sources/remote/import", json={"category": "software-dev", "limit": 10})
    assert res.status_code == 200
    data = res.json()
    assert data["eligible"] == 1
    assert data["saved"] is False

    # Invalid limit (must be between 1 and 100)
    bad = client.post("/api/sources/remote/import", json={"category": "software-dev", "limit": 200})
    assert bad.status_code == 400

