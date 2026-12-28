import json

from psycopg import connect
from psycopg.rows import dict_row

from config import get_settings

def get_conn():
    return connect(get_settings().database_url, row_factory=dict_row)

def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                session_id TEXT NOT NULL,
                text       TEXT NOT NULL,
                score      DOUBLE PRECISION NOT NULL,
                label      TEXT NOT NULL,
                pinyin     TEXT,
                art        TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                session_id TEXT NOT NULL,
                event      TEXT NOT NULL,
                props      TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )

def save_analysis(text, score, label, pinyin, art, session_id):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO analyses (session_id, text, score, label, pinyin, art)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (session_id, text, score, label, pinyin, art),
        )


def list_analyses(session_id, limit=20):
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, text, score, label, pinyin,
                   to_char(created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS') AS created_at
            FROM analyses
            WHERE session_id = %s
            ORDER BY id DESC
            LIMIT %s
            """,
            (session_id, limit),
        ).fetchall()
        return rows

def save_event(event, props, session_id):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO events (session_id, event, props) VALUES (%s, %s, %s)",
            (session_id, event, json.dumps(props, ensure_ascii=False)),
        )
        