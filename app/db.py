"""SQLite: история вскрытий и агрегаты.

Путь к базе задаётся переменной окружения CRYPTO_DB (по умолчанию
cipher.db рядом с проектом). set_path() нужен тестам: они подсовывают
временный файл, чтобы не засорять проект.
"""
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.environ.get("CRYPTO_DB", "cipher.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    cipher TEXT NOT NULL,
    lang TEXT NOT NULL,
    key TEXT NOT NULL DEFAULT '',
    confidence REAL NOT NULL DEFAULT 0,
    text_len INTEGER NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    plaintext TEXT NOT NULL DEFAULT ''
);
"""


def set_path(path):
    """Переназначает базу (для тестов)."""
    global DB_PATH
    DB_PATH = path


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(_SCHEMA)
    return conn


def add_report(cipher, lang, key, confidence, text_len, duration_ms, plaintext):
    conn = _conn()
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO reports (created_at, cipher, lang, key, confidence,"
        " text_len, duration_ms, plaintext) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (created, cipher, lang, key or "", float(confidence), text_len,
         int(duration_ms), plaintext))
    conn.commit()
    report_id = cur.lastrowid
    conn.close()
    return report_id


def get_history(limit=20):
    conn = _conn()
    rows = conn.execute(
        "SELECT id, created_at, cipher, lang, key, confidence, text_len "
        "FROM reports ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    keys = ("id", "created_at", "cipher", "lang", "key", "confidence", "text_len")
    return [dict(zip(keys, row)) for row in rows]


def get_stats():
    conn = _conn()
    total = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
    by_cipher = dict(conn.execute(
        "SELECT cipher, COUNT(*) FROM reports GROUP BY cipher").fetchall())
    avg = conn.execute(
        "SELECT AVG(confidence), AVG(duration_ms) FROM reports").fetchone()
    conn.close()
    return {"total": total, "by_cipher": by_cipher,
            "avg_confidence": avg[0], "avg_duration_ms": avg[1]}
