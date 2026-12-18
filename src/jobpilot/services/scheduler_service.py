"""Autonomous Background Scheduler for continuous job discovery, scraping and candidate alerts."""
from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any

from jobpilot.database.connection import get_connection
from jobpilot.services.job_alert_service import find_personalized_job_alerts
from jobpilot.services.messaging_service import (
    list_messaging_subscriptions,
    send_messaging_message,
)
from jobpilot.services.source_service import (
    GreenhouseRequest,
    LeverRequest,
    RemoteFeedRequest,
    configured_greenhouse_sources,
    configured_lever_sources,
    import_greenhouse,
    import_lever,
    import_remote_feed,
)

logger = logging.getLogger("jobpilot.scheduler")

# Out-of-the-box defaults so scraping works immediately without manual env vars
DEFAULT_GREENHOUSE_SOURCES = [
    {"board": "canonical", "company": "Canonical"},
    {"board": "moniepoint", "company": "Moniepoint"},
]
DEFAULT_LEVER_SOURCES = [
    {"site": "wave", "company": "Wave Mobile Money"},
]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def run_autonomous_cycle(trigger_type: str = "scheduled") -> dict[str, Any]:
    """Execute a complete autonomous cycle:
    1. Ingest from configured/default Greenhouse boards.
    2. Ingest from configured/default Lever boards.
    3. Ingest worldwide & African remote jobs from Remotive API.
    4. Match newly found jobs against candidate alert preferences and dispatch notifications.
    5. Persist the execution metrics.
    """
    started_at = _utc_now().isoformat()
    logger.info("Autonomous discovery cycle started (trigger: %s)", trigger_type)

    sources_checked = 0
    jobs_saved = 0
    errors: list[str] = []
    source_results: list[dict] = []

    # 1. Greenhouse
    gh_sources = configured_greenhouse_sources() or DEFAULT_GREENHOUSE_SOURCES
    for src in gh_sources:
        sources_checked += 1
        try:
            res = import_greenhouse(GreenhouseRequest(board=src["board"], company=src["company"], save=True))
            saved_count = len(res.get("offers", []))
            jobs_saved += saved_count
            source_results.append({
                "provider": "greenhouse",
                "board": src["board"],
                "company": src["company"],
                "saved": saved_count,
                "status": "ok",
            })
        except Exception as exc:  # noqa: BLE001
            logger.warning("Greenhouse source failed (%s): %s", src.get("board"), exc)
            errors.append(f"Greenhouse ({src.get('board')}): {exc}")
            source_results.append({
                "provider": "greenhouse",
                "board": src.get("board"),
                "status": "error",
                "error": str(exc),
            })

    # 2. Lever
    lever_sources = configured_lever_sources() or DEFAULT_LEVER_SOURCES
    for src in lever_sources:
        sources_checked += 1
        try:
            res = import_lever(LeverRequest(site=src["site"], company=src["company"], save=True))
            saved_count = len(res.get("offers", []))
            jobs_saved += saved_count
            source_results.append({
                "provider": "lever",
                "board": src["site"],
                "company": src["company"],
                "saved": saved_count,
                "status": "ok",
            })
        except Exception as exc:  # noqa: BLE001
            logger.warning("Lever source failed (%s): %s", src.get("site"), exc)
            errors.append(f"Lever ({src.get('site')}): {exc}")
            source_results.append({
                "provider": "lever",
                "board": src.get("site"),
                "status": "error",
                "error": str(exc),
            })

    # 3. Remotive Remote Feed
    sources_checked += 1
    try:
        rem_res = import_remote_feed(RemoteFeedRequest(category="software-dev", limit=30, save=True))
        saved_count = len(rem_res.get("offers", []))
        jobs_saved += saved_count
        source_results.append({
            "provider": "remotive",
            "board": "software-dev",
            "saved": saved_count,
            "status": "ok",
        })
    except Exception as exc:  # noqa: BLE001
        logger.warning("Remotive feed failed: %s", exc)
        errors.append(f"Remotive: {exc}")
        source_results.append({
            "provider": "remotive",
            "board": "software-dev",
            "status": "error",
            "error": str(exc),
        })

    # 4. Candidate Matching & Alert Notifications
    alerts_evaluated = 0
    alerts_sent = 0
    candidate_notifications: list[dict] = []

    conn = get_connection()
    try:
        candidates_with_alerts = conn.execute(
            """
            SELECT c.id, c.full_name
            FROM candidates c
            JOIN job_alert_preferences p ON p.candidate_id = c.id
            WHERE p.enabled = 1
            """
        ).fetchall()
    finally:
        conn.close()

    for cand in candidates_with_alerts:
        alerts_evaluated += 1
        cand_id = cand["id"]
        cand_name = cand["full_name"]
        try:
            alert_res = find_personalized_job_alerts(cand_id, preview=False)
            new_alerts_count = alert_res.get("sent", 0)
            if new_alerts_count > 0:
                alerts_sent += new_alerts_count
                # Dispatch messaging notification if candidate linked accounts
                subs = list_messaging_subscriptions(cand_id)
                top_alert = alert_res["alerts"][0] if alert_res["alerts"] else None
                if top_alert and subs:
                    message_text = (
                        f"🔔 JobPilot Africa • Nouvelles opportunités tech détectées !\n\n"
                        f"Bonjour {cand_name}, {new_alerts_count} offre(s) correspondant à votre profil ont été trouvées :\n"
                        f"👉 {top_alert['title']} chez {top_alert['company']} ({top_alert['country']})\n"
                        f"Score de matching : {top_alert['match_score']}%\n"
                        f"Lien : {top_alert.get('application_url') or 'Voir sur JobPilot'}"
                    )
                    for sub in subs:
                        send_messaging_message(sub["provider"], sub["external_id"], message_text)

                candidate_notifications.append({
                    "candidate_id": cand_id,
                    "new_alerts": new_alerts_count,
                })
        except Exception as exc:  # noqa: BLE001
            logger.warning("Alert dispatch failed for candidate %s: %s", cand_id, exc)
            errors.append(f"Alerts ({cand_id}): {exc}")

    finished_at = _utc_now().isoformat()
    status = "ok" if not errors else ("partial" if jobs_saved > 0 else "error")

    summary = {
        "trigger": trigger_type,
        "started_at": started_at,
        "finished_at": finished_at,
        "status": status,
        "sources_checked": sources_checked,
        "jobs_saved": jobs_saved,
        "alerts_evaluated": alerts_evaluated,
        "alerts_sent": alerts_sent,
        "candidate_notifications": candidate_notifications,
        "source_results": source_results,
        "errors": errors,
    }

    # 5. Persist run record in DB
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO autonomous_scheduler_runs
                (started_at, finished_at, status, sources_checked, jobs_saved,
                 alerts_evaluated, alerts_sent, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                started_at,
                finished_at,
                status,
                sources_checked,
                jobs_saved,
                alerts_evaluated,
                alerts_sent,
                json.dumps(summary, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    logger.info(
        "Autonomous cycle finished (%s): %d sources checked, %d jobs saved, %d alerts sent",
        status,
        sources_checked,
        jobs_saved,
        alerts_sent,
    )
    return summary


class AutonomousScheduler:
    """Manages the background asyncio task running periodic autonomous cycles."""

    def __init__(self) -> None:
        self.enabled: bool = os.getenv("AUTO_SCRAPE_ENABLED", "1").lower() in ("1", "true", "yes")
        try:
            self.interval_hours: int = max(1, min(int(os.getenv("AUTO_SCRAPE_INTERVAL_HOURS", "6")), 168))
        except ValueError:
            self.interval_hours = 6

        self._task: asyncio.Task | None = None
        self.last_run_at: str | None = None
        self.next_run_at: str | None = None
        self.last_summary: dict[str, Any] | None = None
        self.run_count: int = 0

    @property
    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    def get_status(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "is_running": self.is_running,
            "interval_hours": self.interval_hours,
            "last_run_at": self.last_run_at,
            "next_run_at": self.next_run_at,
            "run_count": self.run_count,
            "last_summary": self.last_summary,
        }

    def configure(self, enabled: bool | None = None, interval_hours: int | None = None) -> dict[str, Any]:
        if enabled is not None:
            self.enabled = bool(enabled)
        if interval_hours is not None:
            self.interval_hours = max(1, min(int(interval_hours), 168))
        if self.is_running and self.last_run_at:
            try:
                last_dt = datetime.fromisoformat(self.last_run_at)
                self.next_run_at = (last_dt + timedelta(hours=self.interval_hours)).isoformat()
            except (ValueError, TypeError):
                pass
        return self.get_status()

    async def trigger_now(self) -> dict[str, Any]:
        """Manually trigger an immediate cycle in a worker thread."""
        loop = asyncio.get_running_loop()
        summary = await loop.run_in_executor(None, run_autonomous_cycle, "manual")
        self.last_run_at = summary["finished_at"]
        self.next_run_at = (_utc_now() + timedelta(hours=self.interval_hours)).isoformat()
        self.last_summary = summary
        self.run_count += 1
        return summary

    async def start(self, initial_delay_seconds: float = 5.0) -> None:
        """Start the background periodic loop."""
        if not self.enabled:
            logger.info("Autonomous scheduler is disabled via AUTO_SCRAPE_ENABLED")
            return
        if self.is_running:
            return

        self._task = asyncio.create_task(self._run_loop(initial_delay_seconds))
        logger.info(
            "Autonomous scheduler started (every %d hours, initial delay: %.1fs)",
            self.interval_hours,
            initial_delay_seconds,
        )

    async def stop(self) -> None:
        """Gracefully stop the background scheduler task."""
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
            logger.info("Autonomous scheduler stopped")

    async def _run_loop(self, initial_delay: float) -> None:
        try:
            if initial_delay > 0:
                self.next_run_at = (_utc_now() + timedelta(seconds=initial_delay)).isoformat()
                await asyncio.sleep(initial_delay)

            while self.enabled:
                loop = asyncio.get_running_loop()
                summary = await loop.run_in_executor(None, run_autonomous_cycle, "scheduled")
                self.last_run_at = summary["finished_at"]
                self.next_run_at = (_utc_now() + timedelta(hours=self.interval_hours)).isoformat()
                self.last_summary = summary
                self.run_count += 1

                sleep_seconds = self.interval_hours * 3600
                await asyncio.sleep(sleep_seconds)
        except asyncio.CancelledError:
            logger.debug("Scheduler loop cancelled")
        except Exception as exc:  # noqa: BLE001
            logger.error("Scheduler loop terminated unexpectedly: %s", exc)


# Global singleton
scheduler_manager = AutonomousScheduler()
