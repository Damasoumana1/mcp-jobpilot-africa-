import pytest
from starlette.testclient import TestClient

from jobpilot.database.connection import get_connection, init_db
from jobpilot.services import scheduler_service, source_service, messaging_service
from jobpilot.services.candidate_service import upsert_candidate
from jobpilot.services.job_alert_service import update_job_alert_preferences
from jobpilot.services.messaging_service import link_messaging_account
from jobpilot.services.scheduler_service import (
    AutonomousScheduler,
    run_autonomous_cycle,
    scheduler_manager,
)
from jobpilot.web import app


@pytest.fixture(autouse=True)
def setup_clean_db():
    init_db()


def test_autonomous_cycle_success(monkeypatch):
    greenhouse_boards = []
    gh_mock = {
        "jobs": [
            {
                "id": 901,
                "title": "Software Engineer",
                "location": {"name": "Lagos, Nigeria"},
                "content": "<p>Python and SQL</p>",
                "absolute_url": "https://example.com/gh/901",
            }
        ]
    }
    lev_mock = [
        {
            "id": "lev-902",
            "text": "Frontend Lead",
            "categories": {"location": "Nairobi, Kenya"},
            "descriptionPlain": "React and TypeScript",
            "applyUrl": "https://example.com/lev/902",
        }
    ]
    rem_mock = {
        "jobs": [
            {
                "id": 903,
                "title": "Cloud Architect",
                "company_name": "Global Remote",
                "candidate_required_location": "Worldwide",
                "url": "https://example.com/rem/903",
                "description": "AWS and Docker developer",
            }
        ]
    }

    monkeypatch.setattr(
        source_service,
        "_fetch_board",
        lambda board: greenhouse_boards.append(board) or gh_mock,
    )
    monkeypatch.setattr(source_service, "_fetch_lever", lambda _: lev_mock)
    monkeypatch.setattr(source_service, "_fetch_remotive", lambda cat, lim: rem_mock)

    summary = run_autonomous_cycle(trigger_type="test_run")

    assert summary["trigger"] == "test_run"
    assert summary["status"] == "ok"
    assert summary["sources_checked"] >= 3
    assert summary["jobs_saved"] >= 3
    assert summary["errors"] == []
    assert "moniepoint" in greenhouse_boards

    # Check persistence in autonomous_scheduler_runs
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT status, sources_checked, jobs_saved FROM autonomous_scheduler_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert row is not None
        assert row["status"] == "ok"
        assert row["jobs_saved"] >= 3
    finally:
        conn.close()


def test_autonomous_cycle_matches_and_notifies_candidate(monkeypatch):
    # Setup a candidate with alert preferences
    upsert_candidate(
        candidate_id="SCHED-CAND-01",
        full_name="Kwame Mensah",
        country="Ghana",
        skills=["Python", "Docker"],
    )
    update_job_alert_preferences(
        candidate_id="SCHED-CAND-01",
        country="Ghana",
        keywords=["Python"],
        min_match_score=20,
        frequency="daily",
        enabled=True,
    )
    link_messaging_account("SCHED-CAND-01", "telegram", "tg_123456")

    # Mock messaging send
    sent_messages = []
    monkeypatch.setattr(
        scheduler_service,
        "send_messaging_message",
        lambda provider, ext_id, txt: sent_messages.append((provider, ext_id, txt)) or True,
    )

    # Mock source returns 1 matching job in Ghana
    gh_mock = {
        "jobs": [
            {
                "id": 950,
                "title": "Senior Python Developer",
                "location": {"name": "Accra, Ghana"},
                "content": "<p>Python, Docker, SQL</p>",
                "absolute_url": "https://example.com/gh/950",
            }
        ]
    }
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: gh_mock)
    monkeypatch.setattr(source_service, "_fetch_lever", lambda _: [])
    monkeypatch.setattr(source_service, "_fetch_remotive", lambda cat, lim: {"jobs": []})

    summary = run_autonomous_cycle(trigger_type="candidate_test")

    assert summary["alerts_evaluated"] >= 1
    assert summary["alerts_sent"] >= 1
    assert len(sent_messages) >= 1
    assert sent_messages[0][0] == "telegram"
    assert sent_messages[0][1] == "tg_123456"
    assert "Kwame Mensah" in sent_messages[0][2]


def test_autonomous_cycle_error_resilience(monkeypatch):
    def failing_fetch_board(_):
        raise OSError("Connection timeout to Greenhouse")

    monkeypatch.setattr(source_service, "_fetch_board", failing_fetch_board)
    monkeypatch.setattr(source_service, "_fetch_lever", lambda _: [])
    monkeypatch.setattr(source_service, "_fetch_remotive", lambda cat, lim: {"jobs": []})

    summary = run_autonomous_cycle(trigger_type="error_test")
    assert summary["status"] in ("error", "partial")
    assert len(summary["errors"]) >= 1


def test_scheduler_manager_configuration_and_trigger():
    scheduler = AutonomousScheduler()
    status = scheduler.get_status()
    assert "enabled" in status
    assert "interval_hours" in status

    updated = scheduler.configure(enabled=False, interval_hours=12)
    assert updated["enabled"] is False
    assert updated["interval_hours"] == 12


def test_scheduler_api_endpoints(monkeypatch):
    client = TestClient(app)

    # 1. GET status (public)
    res_status = client.get("/api/scheduler/status")
    assert res_status.status_code == 200
    data = res_status.json()
    assert "interval_hours" in data
    assert "is_running" in data

    # 2. Trigger requires auth
    res_unauth = client.post("/api/scheduler/run")
    assert res_unauth.status_code == 401

    # Register authenticated user
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "sched_user@example.com",
            "password": "A-secure-passphrase-123",
            "full_name": "Scheduler User",
        },
    )
    assert reg.status_code == 201

    # Mock fetchers for fast cycle
    monkeypatch.setattr(source_service, "_fetch_board", lambda _: {"jobs": []})
    monkeypatch.setattr(source_service, "_fetch_lever", lambda _: [])
    monkeypatch.setattr(source_service, "_fetch_remotive", lambda cat, lim: {"jobs": []})

    res_run = client.post("/api/scheduler/run")
    assert res_run.status_code == 200
    assert res_run.json()["trigger"] == "manual"

    # Configure endpoint
    res_conf = client.post("/api/scheduler/config", json={"interval_hours": 8})
    assert res_conf.status_code == 200
    assert res_conf.json()["interval_hours"] == 8
