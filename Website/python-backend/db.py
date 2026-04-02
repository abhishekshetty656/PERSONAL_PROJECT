import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / 'data.db'

SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    wallet INTEGER NOT NULL DEFAULT 100,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    entry_fee INTEGER NOT NULL DEFAULT 10,
    prize_amount INTEGER NOT NULL DEFAULT 30,
    status TEXT NOT NULL DEFAULT 'open',
    result_score INTEGER,
    result_digit INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    match_id INTEGER NOT NULL,
    digits TEXT NOT NULL,
    amount INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, match_id),
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(match_id) REFERENCES matches(id)
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    type TEXT NOT NULL,
    amount INTEGER NOT NULL,
    balance_after INTEGER NOT NULL,
    description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
'''


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        conn.commit()

    # Seed admin and starter match if missing
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE email = ?', ('admin@iplgame.com',))
        if cursor.fetchone() is None:
            from werkzeug.security import generate_password_hash
            password_hash = generate_password_hash('Admin@123')
            cursor.execute(
                'INSERT INTO users (username, email, password_hash, wallet, role) VALUES (?, ?, ?, ?, ?)',
                ('admin', 'admin@iplgame.com', password_hash, 1000, 'admin')
            )
        cursor.execute('SELECT id FROM matches WHERE title = ?', ('IPL Match 1 – First Innings',))
        if cursor.fetchone() is None:
            cursor.execute(
                'INSERT INTO matches (title, description, entry_fee, prize_amount) VALUES (?, ?, ?, ?)',
                ('IPL Match 1 – First Innings', 'Predict the last digit of the first innings score.', 10, 30)
            )
        conn.commit()
