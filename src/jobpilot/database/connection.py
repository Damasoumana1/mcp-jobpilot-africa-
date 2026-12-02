from __future__ import annotations

import sqlite3
from pathlib import Path

from jobpilot.config import ensure_data_dir, get_database_path


def get_connection() -> sqlite3.Connection:
    ensure_data_dir()
    db_path = get_database_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    ensure_data_dir()
    db_path = get_database_path()
    conn = sqlite3.connect(db_path)
    try:
        schema_sql = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        # Upgrade existing installations without replacing application records.
        columns = {row[1] for row in conn.execute("PRAGMA table_info(applications)")}
        if "follow_up_date" not in columns:
            conn.execute("ALTER TABLE applications ADD COLUMN follow_up_date TEXT")
        candidate_columns = {row[1] for row in conn.execute("PRAGMA table_info(candidates)")}
        if "owner_user_id" not in candidate_columns:
            conn.execute("ALTER TABLE candidates ADD COLUMN owner_user_id TEXT")
        if "open_to_recruiters" not in candidate_columns:
            conn.execute("ALTER TABLE candidates ADD COLUMN open_to_recruiters BOOLEAN NOT NULL DEFAULT FALSE")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_candidates_owner ON candidates(owner_user_id)")
        job_columns = {row[1] for row in conn.execute("PRAGMA table_info(jobs)")}
        if "owner_user_id" not in job_columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN owner_user_id TEXT")
        if "is_expired" not in job_columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN is_expired BOOLEAN NOT NULL DEFAULT FALSE")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS interview_simulations (
                id TEXT PRIMARY KEY,
                candidate_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                score INTEGER NOT NULL,
                star_score INTEGER NOT NULL,
                relevance_score INTEGER NOT NULL,
                clarity_score INTEGER NOT NULL,
                feedback TEXT NOT NULL,
                strengths TEXT NOT NULL,
                improvements TEXT NOT NULL,
                model_answer TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_interview_simulations_candidate ON interview_simulations(candidate_id, created_at)"
        )
        sim_columns = {row[1] for row in conn.execute("PRAGMA table_info(interview_simulations)")}
        if "score" not in sim_columns and "overall_score" in sim_columns:
            conn.execute("ALTER TABLE interview_simulations ADD COLUMN score INTEGER NOT NULL DEFAULT 0")
        if "feedback" not in sim_columns and "evaluation_json" in sim_columns:
            conn.execute("ALTER TABLE interview_simulations ADD COLUMN feedback TEXT NOT NULL DEFAULT ''")
            conn.execute("ALTER TABLE interview_simulations ADD COLUMN strengths TEXT NOT NULL DEFAULT '[]'")
            conn.execute("ALTER TABLE interview_simulations ADD COLUMN improvements TEXT NOT NULL DEFAULT '[]'")
            conn.execute("ALTER TABLE interview_simulations ADD COLUMN model_answer TEXT NOT NULL DEFAULT ''")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS autonomous_scheduler_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL,
                status TEXT NOT NULL,
                sources_checked INTEGER DEFAULT 0,
                jobs_saved INTEGER DEFAULT 0,
                alerts_evaluated INTEGER DEFAULT 0,
                alerts_sent INTEGER DEFAULT 0,
                details TEXT NOT NULL DEFAULT '{}'
            )
            """
        )
        conn.commit()
    finally:
        conn.close()
