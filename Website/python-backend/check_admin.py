import sqlite3
from pathlib import Path
path = Path(__file__).resolve().parent / 'data.db'
print('exists', path.exists())
with sqlite3.connect(path) as conn:
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    rows = cur.execute('SELECT id, username, email, role, wallet FROM users').fetchall()
    for row in rows:
        print(dict(row))
