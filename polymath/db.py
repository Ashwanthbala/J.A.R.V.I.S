import sqlite3
from .config import DB_PATH


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize():
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL UNIQUE,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            published TEXT,
            summary TEXT,
            category_hint TEXT,
            collected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            analyzed_at TEXT,
            analysis_json TEXT
        )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_articles_analyzed ON articles(analyzed_at)")


def insert_article(article):
    with connect() as conn:
        cur = conn.execute("""
            INSERT OR IGNORE INTO articles(url, source, title, published, summary, category_hint)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (article["url"], article["source"], article["title"], article.get("published"),
              article.get("summary", ""), article.get("category_hint", "")))
        return cur.rowcount == 1


def get_unanalyzed(limit):
    with connect() as conn:
        return conn.execute("""
            SELECT * FROM articles WHERE analyzed_at IS NULL
            ORDER BY collected_at DESC LIMIT ?
        """, (limit,)).fetchall()


def mark_analyzed(article_id, analysis_json):
    with connect() as conn:
        conn.execute("UPDATE articles SET analyzed_at=CURRENT_TIMESTAMP, analysis_json=? WHERE id=?",
                     (analysis_json, article_id))
