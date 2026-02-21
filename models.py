import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE = os.getenv("DATABASE", "database.db")


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database and create all tables."""
    conn = get_db()
    cursor = conn.cursor()

    # ── Users Table ──────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT    NOT NULL,
            email      TEXT    NOT NULL UNIQUE,
            password   TEXT    NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Job Descriptions Table ───────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            description TEXT    NOT NULL,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Candidates Table ─────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            filename    TEXT    NOT NULL,
            resume_text TEXT,
            embedding   TEXT,
            score       REAL    DEFAULT 0.0,
            job_id      INTEGER,
            uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES job_descriptions(id)
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully!")


def get_all_candidates():
    """Fetch all candidates ordered by score descending."""
    conn = get_db()
    candidates = conn.execute(
        "SELECT * FROM candidates ORDER BY score DESC"
    ).fetchall()
    conn.close()
    return candidates


def get_candidates_by_job(job_id):
    """Fetch candidates filtered by job id."""
    conn = get_db()
    candidates = conn.execute(
        "SELECT * FROM candidates WHERE job_id = ? ORDER BY score DESC",
        (job_id,)
    ).fetchall()
    conn.close()
    return candidates


def get_all_jobs():
    """Fetch all job descriptions."""
    conn = get_db()
    jobs = conn.execute(
        "SELECT * FROM job_descriptions ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return jobs


def get_job_by_id(job_id):
    """Fetch a single job description by id."""
    conn = get_db()
    job = conn.execute(
        "SELECT * FROM job_descriptions WHERE id = ?", (job_id,)
    ).fetchone()
    conn.close()
    return job


def get_candidate_by_id(candidate_id):
    """Fetch a single candidate by id."""
    conn = get_db()
    candidate = conn.execute(
        "SELECT * FROM candidates WHERE id = ?", (candidate_id,)
    ).fetchone()
    conn.close()
    return candidate


def delete_candidate_by_id(candidate_id):
    """Delete a candidate from the database."""
    conn = get_db()
    conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
    conn.commit()
    conn.close()


def delete_job_by_id(job_id):
    """Delete a job description from the database."""
    conn = get_db()
    conn.execute("DELETE FROM job_descriptions WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()