import sqlite3
import os
import json

DB = "newsletters.db"

def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS newsletters (
                id INTEGER PRIMARY KEY,
                sender_email TEXT UNIQUE,
                display_name TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feed (
                id INTEGER PRIMARY KEY,
                sender_email TEXT,
                subject TEXT,
                summary TEXT,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE,
                description TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS topic_digests (
                id INTEGER PRIMARY KEY,
                topic_name TEXT,
                summary TEXT,
                email_count INTEGER DEFAULT 0,
                source_subjects TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

def register(sender_email, display_name=""):
    with sqlite3.connect(DB) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO newsletters (sender_email, display_name) VALUES (?, ?)",
            (sender_email, display_name or sender_email)
        )

def get_all():
    with sqlite3.connect(DB) as conn:
        return conn.execute("SELECT sender_email, display_name FROM newsletters").fetchall()

def save_summary(sender_email, subject, summary):
    with sqlite3.connect(DB) as conn:
        conn.execute(
            "INSERT INTO feed (sender_email, subject, summary) VALUES (?, ?, ?)",
            (sender_email, subject, summary)
        )

def get_feed(limit=20):
    with sqlite3.connect(DB) as conn:
        return conn.execute(
            "SELECT sender_email, subject, summary, fetched_at FROM feed ORDER BY fetched_at DESC LIMIT ?",
            (limit,)
        ).fetchall()

# --- Topics ---

def add_topic(name, description=""):
    with sqlite3.connect(DB) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO topics (name, description) VALUES (?, ?)",
            (name, description)
        )

def get_topics():
    with sqlite3.connect(DB) as conn:
        return conn.execute("SELECT name, description FROM topics").fetchall()

def delete_topic(name):
    with sqlite3.connect(DB) as conn:
        conn.execute("DELETE FROM topics WHERE name = ?", (name,))

def save_topic_digest(topic_name, summary, email_count, source_subjects):
    with sqlite3.connect(DB) as conn:
        conn.execute(
            "INSERT INTO topic_digests (topic_name, summary, email_count, source_subjects) VALUES (?, ?, ?, ?)",
            (topic_name, summary, email_count, json.dumps(source_subjects))
        )

def get_topic_digests(limit=20):
    with sqlite3.connect(DB) as conn:
        rows = conn.execute(
            "SELECT topic_name, summary, email_count, source_subjects, created_at FROM topic_digests ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [
            (name, summary, count, json.loads(subjects), created)
            for name, summary, count, subjects, created in rows
        ]

