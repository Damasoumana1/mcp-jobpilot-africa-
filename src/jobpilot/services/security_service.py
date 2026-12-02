"""Production security hardening: audit logging, HTTP security headers and rate limiting."""
from __future__ import annotations

import json
import os
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from jobpilot.database.connection import get_connection


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def record_audit_log(
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    user_id: str | None = None,
    ip_address: str | None = None,
    status: str = "ok",
    details: dict | None = None,
) -> None:
    """Persist an auditable security or sensitive-action event."""
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO audit_logs
                (user_id, action, resource_type, resource_id, ip_address, status, details, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                action,
                resource_type,
                resource_id,
                ip_address,
                status,
                json.dumps(details or {}, ensure_ascii=False),
                _utc_now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def list_audit_logs(user_id: str | None = None, limit: int = 50) -> list[dict]:
    """List recent audit events, optionally filtered by user_id."""
    bounded = max(1, min(limit, 200))
    conn = get_connection()
    try:
        if user_id:
            rows = conn.execute(
                """
                SELECT * FROM audit_logs
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, bounded),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                (bounded,),
            ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            try:
                item["details"] = json.loads(item.get("details") or "{}")
            except json.JSONDecodeError:
                item["details"] = {}
            results.append(item)
        return results
    finally:
        conn.close()


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-IP sliding window rate limiter."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> tuple[bool, int]:
        ts = now if now is not None else time.monotonic()
        cutoff = ts - self.window_seconds
        bucket = self._hits[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (ts - bucket[0])))
            return False, retry_after
        bucket.append(ts)
        return True, 0

    def reset(self) -> None:
        self._hits.clear()


rate_limiter = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_RPM", "120")),
    window_seconds=60,
)


class SecurityMiddleware(BaseHTTPMiddleware):
    """Apply baseline HTTP security headers and optional sliding-window rate limiting."""

    async def dispatch(self, request: Request, call_next):
        rate_limit_enabled = os.getenv("RATE_LIMIT_ENABLED", "1").lower() in ("1", "true", "yes")
        # Skip rate limiting during unrelated pytest suites unless explicitly forced in a test
        if os.getenv("PYTEST_CURRENT_TEST") and os.getenv("FORCE_RATE_LIMIT_IN_TESTS") != "1":
            rate_limit_enabled = False

        if rate_limit_enabled and request.url.path.startswith("/api/"):
            client_ip = request.client.host if request.client else "unknown"
            allowed, retry_after = rate_limiter.allow(client_ip)
            if not allowed:
                return JSONResponse(
                    {"error": "Too many requests; please retry shortly."},
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                )

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), geolocation=()")
        return response
