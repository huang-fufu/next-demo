import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "app.db"

conn=sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = conn.execute(
    """
    SELECT id, text, score, label, pinyin, created_at
    FROM analyses
    ORDER BY id
    """
).fetchall()

conn.close()

print(f"数据库文件: {DB_PATH}")
print(f"共 {len(rows)} 条记录\n")

for row in rows:
    print(f"#{row['id']}  创建时间(UTC): {row['created_at']}")
    print(f"  原文: {row['text']}")
    print(f"  分数: {row['score']}   判断: {row['label']}")
    print(f"  拼音: {row['pinyin']}")
    print("-" * 40)