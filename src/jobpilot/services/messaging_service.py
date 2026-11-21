from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from jobpilot.database.connection import get_connection


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def link_messaging_account(candidate_id: str, provider: str, external_id: str) -> dict:
    if provider not in {"telegram", "whatsapp"}:
        raise ValueError("Unsupported messaging provider")
    external_id = external_id.strip()
    if not external_id:
        raise ValueError("A messaging account identifier is required")

    conn = get_connection()
    try:
        if not conn.execute("SELECT 1 FROM candidates WHERE id = ?", (candidate_id,)).fetchone():
            raise ValueError("Candidate not found")
        now = _utc_now()
        conn.execute(
            """
            INSERT INTO messaging_subscriptions
                (candidate_id, provider, external_id, enabled, created_at, updated_at)
            VALUES (?, ?, ?, TRUE, ?, ?)
            ON CONFLICT(candidate_id, provider, external_id)
            DO UPDATE SET enabled = TRUE, updated_at = excluded.updated_at
            """,
            (candidate_id, provider, external_id, now, now),
        )
        conn.commit()
        return {
            "candidate_id": candidate_id,
            "provider": provider,
            "external_id": external_id,
            "enabled": True,
        }
    finally:
        conn.close()


def unlink_messaging_account(candidate_id: str, provider: str, external_id: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "DELETE FROM messaging_subscriptions WHERE candidate_id = ? AND provider = ? AND external_id = ?",
            (candidate_id, provider, external_id),
        )
        conn.commit()
    finally:
        conn.close()


def list_messaging_subscriptions(candidate_id: str) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT candidate_id, provider, external_id, enabled, created_at, updated_at
            FROM messaging_subscriptions
            WHERE candidate_id = ?
            ORDER BY provider, external_id
            """,
            (candidate_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def find_messaging_candidate(provider: str, external_id: str) -> str | None:
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT candidate_id
            FROM messaging_subscriptions
            WHERE provider = ? AND external_id = ? AND enabled = TRUE
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (provider, external_id),
        ).fetchone()
        return row["candidate_id"] if row else None
    finally:
        conn.close()


def log_messaging_action(candidate_id: str | None, provider: str, external_id: str, action: str, payload: dict | None = None) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO messaging_action_log
                (candidate_id, provider, external_id, action, payload, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_id,
                provider,
                external_id,
                action,
                json.dumps(payload, ensure_ascii=False) if payload is not None else None,
                _utc_now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def verify_telegram_webhook(request) -> bool:
    configured = os.getenv("TELEGRAM_WEBHOOK_SECRET")
    if not configured:
        return True
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    return hmac.compare_digest(supplied, configured)


def verify_whatsapp_webhook(request, body: bytes) -> bool:
    secret = os.getenv("WHATSAPP_APP_SECRET")
    if not secret:
        return True
    supplied = request.headers.get("X-Hub-Signature-256", "")
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(supplied, expected)


def _telegram_send(chat_id: str, text: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        return False
    endpoint = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    request = urllib.request.Request(endpoint, data=data, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return 200 <= response.status < 300
    except Exception:
        return False


def _whatsapp_send(phone_number: str, text: str) -> bool:
    token = os.getenv("WHATSAPP_ACCESS_TOKEN")
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    if not token or not phone_number_id:
        return False
    endpoint = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": phone_number,
        "type": "text",
        "text": {"body": text},
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return 200 <= response.status < 300
    except Exception:
        return False


def send_messaging_message(provider: str, external_id: str, text: str) -> bool:
    if provider == "telegram":
        return _telegram_send(external_id, text)
    if provider == "whatsapp":
        return _whatsapp_send(external_id, text)
    raise ValueError("Unsupported messaging provider")


def parse_telegram_update(payload: dict) -> tuple[str, str] | None:
    message = payload.get("message") or payload.get("edited_message")
    if not isinstance(message, dict):
        return None
    chat = message.get("chat") or {}
    text = message.get("text")
    chat_id = chat.get("id")
    if text is None or chat_id is None:
        return None
    return str(chat_id), str(text)


def parse_whatsapp_update(payload: dict) -> tuple[str, str] | None:
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value") or {}
            messages = value.get("messages") or []
            if not messages:
                continue
            message = messages[0]
            phone = message.get("from")
            text = (message.get("text") or {}).get("body")
            if phone and text:
                return str(phone), str(text)
    return None
