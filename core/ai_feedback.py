import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "db", "history.db")


def get_connection(db_path=DB_PATH):
    """Returns a connection to the SQLite database."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_feedback_table(db_path=DB_PATH):
    """Creates the ai_feedback table if it does not exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                code TEXT NOT NULL,
                lang TEXT NOT NULL,
                rating TEXT NOT NULL CHECK (rating IN ('helped', 'not_helped', 'wrong')),
                answer_text TEXT NOT NULL,
                symptoms TEXT
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ai_feedback_code ON ai_feedback (code)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ai_feedback_created ON ai_feedback (created_at)"
        )
        conn.commit()


def save_feedback(conn, code, lang, rating, answer_text, symptoms):
    """
    Inserts a feedback row into ai_feedback.
    rating must be one of: 'helped', 'not_helped', 'wrong'.
    VIN and other personal data are not stored.
    """
    allowed_ratings = ("helped", "not_helped", "wrong")
    if rating not in allowed_ratings:
        raise ValueError(f"rating must be one of {allowed_ratings}")

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with conn:
        conn.execute(
            """
            INSERT INTO ai_feedback (created_at, code, lang, rating, answer_text, symptoms)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (created_at, code.strip().upper(), lang, rating, answer_text, symptoms or ""),
        )