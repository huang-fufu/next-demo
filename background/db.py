
import json
import sqlite3
from pathlib import Path
from config import get_settings

DB_PATH = Path(__file__).parent / get_settings().db_path

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                text       TEXT NOT NULL,
                score      REAL NOT NULL,
                label      TEXT NOT NULL,
                pinyin     TEXT,
                art        TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
            
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                event      TEXT NOT NULL,
                props      TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        conn.close()

def save_analysis(text, score, label, pinyin, art, session_id):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO analyses (session_id, text, score, label, pinyin, art)
            VALUES (?, ?, ?, ?, ?,?)
            """,
            (session_id, text, score, label, pinyin, art),
        )
        conn.commit()
    finally:
        conn.close()


def list_analyses(session_id, limit=20):
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT id, text, score, label, pinyin, created_at
            FROM analyses
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def save_event(event, props, session_id):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO events (session_id, event, props) VALUES (?, ?, ?)",
            (session_id, event, json.dumps(props, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
