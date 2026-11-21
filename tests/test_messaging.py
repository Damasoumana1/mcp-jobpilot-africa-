from __future__ import annotations

from starlette.testclient import TestClient

from jobpilot.services.messaging_service import (
    link_messaging_account,
    list_messaging_subscriptions,
    parse_telegram_update,
    parse_whatsapp_update,
)
from jobpilot.web import app


def test_parse_provider_webhooks():
    telegram = parse_telegram_update({
        "message": {"chat": {"id": 12345}, "text": "offres"},
    })
    whatsapp = parse_whatsapp_update({
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "from": "2250700000000",
                        "text": {"body": "matching"},
                    }]
                }
            }]
        }]
    })

    assert telegram == ("12345", "offres")
    assert whatsapp == ("2250700000000", "matching")


def test_messaging_link_and_webhook_command():
    client = TestClient(app)
    client.post(
        "/api/auth/register",
        json={
            "email": "messaging@example.com",
            "password": "A-secure-passphrase",
            "full_name": "Messaging Candidate",
        },
    )
    client.post(
        "/api/candidates",
        json={
            "id": "CAND-MESSAGING",
            "full_name": "Messaging Candidate",
            "country": "Senegal",
            "skills": ["Python"],
        },
    )

    linked = client.post(
        "/api/messaging/link",
        json={
            "candidate_id": "CAND-MESSAGING",
            "provider": "telegram",
            "external_id": "12345",
        },
    )
    assert linked.status_code == 201
    assert list_messaging_subscriptions("CAND-MESSAGING")[0]["provider"] == "telegram"

    response = client.post(
        "/api/messaging/telegram/webhook",
        json={"message": {"chat": {"id": 12345}, "text": "offres"}},
    )
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_whatsapp_verification(monkeypatch):
    monkeypatch.setenv("WHATSAPP_VERIFY_TOKEN", "test-token")
    client = TestClient(app)
    response = client.get(
        "/api/messaging/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "test-token",
            "hub.challenge": "challenge-value",
        },
    )
    assert response.status_code == 200
    assert response.text == "challenge-value"


def test_untrusted_messaging_link_is_rejected():
    client = TestClient(app)
    response = client.post(
        "/api/messaging/link",
        json={
            "candidate_id": "DAMA-001",
            "provider": "telegram",
            "external_id": "12345",
        },
    )
    assert response.status_code == 401
