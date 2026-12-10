import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "data" / "intelligence_hub.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS saved_articles (
            id INTEGER PRIMARY KEY, title TEXT, link TEXT UNIQUE, source TEXT,
            category TEXT, saved_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY, topic TEXT, content TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS practice (
            id INTEGER PRIMARY KEY, topic TEXT, question TEXT, answer TEXT,
            feedback TEXT, created_at TEXT)""")

def save_article(article):
    with connect() as c:
        c.execute("INSERT OR IGNORE INTO saved_articles VALUES (NULL,?,?,?,?,?)",
                  (article["title"], article["link"], article.get("source",""),
                   article.get("category",""), datetime.utcnow().isoformat()))

def list_saved():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM saved_articles ORDER BY id DESC")]

def save_vocab(topic, content):
    with connect() as c:
        c.execute("INSERT INTO vocabulary(topic,content,created_at) VALUES (?,?,?)",
                  (topic, content, datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")))

def list_vocab():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM vocabulary ORDER BY id DESC LIMIT 30")]

def save_progress(topic, question, answer, feedback):
    with connect() as c:
        c.execute("INSERT INTO practice(topic,question,answer,feedback,created_at) VALUES (?,?,?,?,?)",
                  (topic, question, answer, feedback, datetime.utcnow().isoformat()))
