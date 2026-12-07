import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).with_name("feedback.db")


def init_db(db_path: Path = DB_PATH) -> None:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analyzed_at TEXT NOT NULL,
                review TEXT NOT NULL,
                sentiment TEXT NOT NULL,
                score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
                theme TEXT NOT NULL
            )
            """
        )
        connection.commit()


def save_analysis(
    review: str,
    sentiment: str,
    score: int,
    theme: str,
    db_path: Path = DB_PATH,
) -> None:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            """
            INSERT INTO analyses (analyzed_at, review, sentiment, score, theme)
            VALUES (?, ?, ?, ?, ?)
            """,
            (datetime.now(timezone.utc).isoformat(timespec="seconds"), review, sentiment, score, theme),
        )
        connection.commit()


def list_analyses(db_path: Path = DB_PATH) -> list[dict]:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT analyzed_at, review, sentiment, score, theme
            FROM analyses
            ORDER BY id DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]
