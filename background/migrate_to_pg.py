import sqlite3

from psycopg import connect

from config import get_settings
from db import init_db

settings = get_settings()
init_db()  # 确保 PG 里两张表存在

src = sqlite3.connect("app.db")
src.row_factory = sqlite3.Row

with connect(settings.database_url) as dst:
    # 清空目标表，避免重复执行后数据翻倍
    dst.execute("TRUNCATE analyses, events RESTART IDENTITY")

    analyses = src.execute(
        "SELECT id, session_id, text, score, label, pinyin, art, created_at FROM analyses ORDER BY id"
    ).fetchall()
    for r in analyses:
        dst.execute(
            """
            INSERT INTO analyses (id, session_id, text, score, label, pinyin, art, created_at)
            OVERRIDING SYSTEM VALUE
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                r["id"], r["session_id"], r["text"], r["score"], r["label"],
                r["pinyin"], r["art"], f"{r['created_at']}+00:00",
            ),
        )

    events = src.execute(
        "SELECT id, session_id, event, props, created_at FROM events ORDER BY id"
    ).fetchall()
    for r in events:
        dst.execute(
            """
            INSERT INTO events (id, session_id, event, props, created_at)
            OVERRIDING SYSTEM VALUE
            VALUES (%s, %s, %s, %s, %s)
            """,
            (r["id"], r["session_id"], r["event"], r["props"], f"{r['created_at']}+00:00"),
        )

    # 自增序列对齐到当前最大 id，之后新插入才不会撞主键
    dst.execute("SELECT setval(pg_get_serial_sequence('analyses', 'id'), (SELECT COALESCE(MAX(id), 1) FROM analyses))")
    dst.execute("SELECT setval(pg_get_serial_sequence('events', 'id'), (SELECT COALESCE(MAX(id), 1) FROM events))")

print(f"analyses 迁移 {len(analyses)} 条，events 迁移 {len(events)} 条")