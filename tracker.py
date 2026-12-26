import sqlite3
from datetime import datetime

DB_PATH = "tracker.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE,
            company TEXT,
            title TEXT,
            location TEXT,
            score INTEGER,
            reasoning TEXT,
            status TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def job_exists(url: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("SELECT 1 FROM applications WHERE url = ?", (url,))
    exists = cur.fetchone() is not None
    conn.close()
    return exists

def save_job(url, company, title, location, score, reasoning, status="pending"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT OR IGNORE INTO applications
        (url, company, title, location, score, reasoning, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (url, company, title, location, score, reasoning, status, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def update_status(url: str, status: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE applications SET status = ? WHERE url = ?", (status, url))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized.")