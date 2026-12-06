"""MySQL connection, tables aur queries."""
import os
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"), encoding="utf-8-sig")

DB_NAME = "gesturex"

TABLES = (
    """CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(150) NOT NULL UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS gestures (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(50) NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS mappings (
        id INT AUTO_INCREMENT PRIMARY KEY,
        mode VARCHAR(20) NOT NULL,
        gesture_id INT NOT NULL,
        action VARCHAR(50) NOT NULL,
        UNIQUE (mode, gesture_id),
        FOREIGN KEY (gesture_id) REFERENCES gestures(id))""",
    """CREATE TABLE IF NOT EXISTS settings (
        name VARCHAR(50) PRIMARY KEY,
        value VARCHAR(100) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS logs (
        id INT AUTO_INCREMENT PRIMARY KEY,
        event VARCHAR(50) NOT NULL,
        detail VARCHAR(255),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
)

DEFAULT_MAPPINGS = (
    # UNIFIED: teeno modes ek saath (default)
    ("UNIFIED", "Khula haath", "move"),
    ("UNIFIED", "Angutha + index", "left click"),
    ("UNIFIED", "Angutha + beech wali", "right click"),
    ("UNIFIED", "Index + beech wali chipki", "scroll"),
    ("UNIFIED", "Ek ungli", "volume up"),
    ("UNIFIED", "Index + beech wali alag (V)", "volume down"),
    ("UNIFIED", "Mutthi", "play/pause"),
    ("UNIFIED", "Left swipe", "next slide"),
    ("UNIFIED", "Right swipe", "previous slide"),
    # purane alag modes
    ("MOUSE", "Khula haath", "move"),
    ("MOUSE", "Angutha + index", "left click"),
    ("MOUSE", "Angutha + beech wali", "right click"),
    ("MOUSE", "Do ungli", "scroll"),
    ("MOUSE", "Mutthi", "pause"),
    ("MEDIA", "Ek ungli", "volume up"),
    ("MEDIA", "Do ungli", "volume down"),
    ("MEDIA", "Khula haath", "play/pause"),
    ("PRESENTATION", "Left swipe", "next slide"),
    ("PRESENTATION", "Right swipe", "previous slide"),
)


def _connect(database=None):
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=database,
        connection_timeout=5,
    )


@contextmanager
def cursor(database=DB_NAME):
    """Cursor deta hai; sab theek raha to commit, warna kuch save nahi."""
    connection = _connect(database)
    try:
        cur = connection.cursor(dictionary=True)
        yield cur
        connection.commit()
        cur.close()
    finally:
        connection.close()


def init_db():
    """Database, tables aur shuru ka data banata hai (dobara chalana safe)."""
    with cursor(database=None) as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")

    with cursor() as cur:
        for statement in TABLES:
            cur.execute(statement)
        for mode, gesture, action in DEFAULT_MAPPINGS:
            cur.execute("INSERT IGNORE INTO gestures (name) VALUES (%s)", (gesture,))
            cur.execute(
                "INSERT IGNORE INTO mappings (mode, gesture_id, action) "
                "SELECT %s, id, %s FROM gestures WHERE name = %s",
                (mode, action, gesture))


def fetch_all(query, params=()):
    with cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def execute(query, params=()):
    with cursor() as cur:
        cur.execute(query, params)


def add_log(event, detail=None):
    execute("INSERT INTO logs (event, detail) VALUES (%s, %s)",
            (event, detail[:255] if detail else None))