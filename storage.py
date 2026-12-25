"""SQLite storage: users, family links, check results, reports, reported numbers.

Privacy: check results keep only risk level and scam type, never the message.
Reports keep a redacted copy (numbers and @usernames masked). Reported phone
numbers are stored as SHA-256 hashes.
"""

import hashlib
import os
import re
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", "sakta.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id    INTEGER PRIMARY KEY,
    lang       TEXT NOT NULL DEFAULT 'ru',
    first_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS family (
    user_id     INTEGER NOT NULL,
    guardian_id INTEGER NOT NULL,
    created     TEXT NOT NULL,
    PRIMARY KEY (user_id, guardian_id)
);
CREATE TABLE IF NOT EXISTS checks (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ts     TEXT NOT NULL,
    risk   TEXT NOT NULL,
    type   TEXT NOT NULL,
    input  TEXT NOT NULL,
    source TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    ts            TEXT NOT NULL,
    redacted_text TEXT NOT NULL,
    type          TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reported_numbers (
    number_hash TEXT PRIMARY KEY,
    reports     INTEGER NOT NULL DEFAULT 1,
    last_ts     TEXT NOT NULL
);
"""

# Any digit run with spaces, dashes or brackets; kept if it is a 9-digit Kyrgyz number.
PHONE_RE = re.compile(r"\+?\d[\d\s\-()]{7,16}\d")
LONG_DIGITS_RE = re.compile(r"\d[\d\s\-]{5,}\d")
USERNAME_RE = re.compile(r"@\w{3,}")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def connect(path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(path or DB_PATH)
    conn.executescript(SCHEMA)
    return conn


# ---------- users ----------

def touch_user(conn, user_id: int) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, lang, first_seen) VALUES (?, 'ru', ?)",
        (user_id, now()),
    )
    conn.commit()


def get_lang(conn, user_id: int) -> str:
    row = conn.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return row[0] if row else "ru"


def set_lang(conn, user_id: int, lang: str) -> None:
    touch_user(conn, user_id)
    conn.execute("UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id))
    conn.commit()


# ---------- family ----------

def link_family(conn, user_id: int, guardian_id: int) -> bool:
    """Link a guardian to a user. Returns False if someone tries to link themselves."""
    if user_id == guardian_id:
        return False
    conn.execute(
        "INSERT OR IGNORE INTO family (user_id, guardian_id, created) VALUES (?, ?, ?)",
        (user_id, guardian_id, now()),
    )
    conn.commit()
    return True


def guardians(conn, user_id: int) -> list[int]:
    rows = conn.execute("SELECT guardian_id FROM family WHERE user_id = ?", (user_id,)).fetchall()
    return [r[0] for r in rows]


# ---------- checks ----------

def save_check(conn, risk: str, scam_type: str, input_kind: str, source: str) -> int:
    cur = conn.execute(
        "INSERT INTO checks (ts, risk, type, input, source) VALUES (?, ?, ?, ?, ?)",
        (now(), risk, scam_type, input_kind, source),
    )
    conn.commit()
    return cur.lastrowid


# ---------- reports and numbers ----------

def normalize_number(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("996"):
        digits = digits[3:]
    if digits.startswith("0"):
        digits = digits[1:]
    return digits


def hash_number(raw: str) -> str:
    return hashlib.sha256(normalize_number(raw).encode()).hexdigest()


def find_numbers(text: str) -> list[str]:
    return [m.group(0) for m in PHONE_RE.finditer(text) if len(normalize_number(m.group(0))) == 9]


def redact(text: str) -> str:
    text = USERNAME_RE.sub("@***", text)
    return LONG_DIGITS_RE.sub("***", text)


def save_report(conn, text: str, scam_type: str) -> None:
    conn.execute(
        "INSERT INTO reports (ts, redacted_text, type) VALUES (?, ?, ?)",
        (now(), redact(text), scam_type),
    )
    for number in find_numbers(text):
        conn.execute(
            """INSERT INTO reported_numbers (number_hash, reports, last_ts) VALUES (?, 1, ?)
               ON CONFLICT(number_hash) DO UPDATE SET reports = reports + 1, last_ts = excluded.last_ts""",
            (hash_number(number), now()),
        )
    conn.commit()


def is_reported_number(conn, raw: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM reported_numbers WHERE number_hash = ?", (hash_number(raw),)
    ).fetchone()
    return row is not None
