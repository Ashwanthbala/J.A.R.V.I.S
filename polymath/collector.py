import re
import html
import feedparser
from .config import load_feeds
from .db import insert_article


def clean_text(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def collect():
    total = 0
    for feed in load_feeds():
        parsed = feedparser.parse(feed["url"])
        if parsed.bozo and not parsed.entries:
            print(f"[WARN] Could not read {feed['name']}: {parsed.bozo_exception}")
            continue
        for entry in parsed.entries:
            url = entry.get("link", "").strip()
            title = clean_text(entry.get("title", ""))
            if not url or not title:
                continue
            article = {
                "url": url,
                "source": feed["name"],
                "title": title,
                "published": entry.get("published", entry.get("updated", "")),
                "summary": clean_text(entry.get("summary", entry.get("description", ""))),
                "category_hint": feed.get("category_hint", "")
            }
            if insert_article(article):
                total += 1
    return total
