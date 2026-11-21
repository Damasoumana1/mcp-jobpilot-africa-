from starlette.testclient import TestClient

from jobpilot.services.job_alert_service import (
    action_job_alert,
    find_personalized_job_alerts,
    get_job_alert_preferences,
)
from jobpilot.web import app


def test_job_alert_preferences_preview_history_and_action():
    client = TestClient(app)
    client.post(
        "/api/auth/register",
        json={
            "email": "alerts@example.com",
            "password": "A-secure-passphrase",
            "full_name": "Alert Candidate",
        },
    )
    client.post(
        "/api/candidates",
        json={
            "id": "CAND-ALERT",
            "full_name": "Alert Candidate",
            "country": "Senegal",
            "skills": ["Python"],
        },
    )

    updated = client.put(
        "/api/job-alerts/preferences",
        json={
            "candidate_id": "CAND-ALERT",
            "remote_only": True,
            "keywords": ["Python"],
            "min_match_score": 40,
            "frequency": "daily",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["remote_only"] is True
    assert updated.json()["keywords"] == ["Python"]

    preview = client.post(
        "/api/job-alerts/preview",
        json={"candidate_id": "CAND-ALERT"},
    )
    assert preview.status_code == 200
    assert isinstance(preview.json()["alerts"], list)

    run = client.post(
        "/api/job-alerts/run",
        json={"candidate_id": "CAND-ALERT"},
    )
    assert run.status_code == 200
    first_run = run.json()
    if first_run["alerts"]:
        job_id = first_run["alerts"][0]["job_id"]
        action = client.post(
            "/api/job-alerts/action",
            json={
                "candidate_id": "CAND-ALERT",
                "job_id": job_id,
                "action": "saved",
            },
        )
        assert action.status_code == 200
        assert action.json()["status"] == "saved"

    history = client.get(
        "/api/job-alerts/history",
        params={"candidate_id": "CAND-ALERT"},
    )
    assert history.status_code == 200
    assert isinstance(history.json(), list)


def test_alert_preferences_reject_invalid_frequency():
    from jobpilot.services.job_alert_service import update_job_alert_preferences

    try:
        update_job_alert_preferences(
            "DAMA-001",
            frequency="hourly",
        )
    except ValueError as exc:
        assert "Frequency" in str(exc)
    else:
        raise AssertionError("Invalid frequency should be rejected")


def test_alert_api_requires_authentication():
    client = TestClient(app)
    assert client.get(
        "/api/job-alerts/history",
        params={"candidate_id": "DAMA-001"},
    ).status_code == 401
