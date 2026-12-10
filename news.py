import feedparser
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    ("Pakistan", "Dawn", "https://www.dawn.com/feeds/home"),
    ("Pakistan", "The News International", "https://www.thenews.com.pk/rss/1/1"),
    ("Pakistan", "Business Recorder", "https://www.brecorder.com/feeds/latest-news"),
    ("World", "Reuters World", "https://feeds.reuters.com/Reuters/worldNews"),
    ("World", "BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("World", "Associated Press", "https://apnews.com/hub/world-news?output=rss"),
    ("World", "UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
    ("Economy", "IMF", "https://www.imf.org/en/News/RSS"),
]
CATEGORIES = ["Pakistan", "World", "Economy"]

def _date(entry):
    for key in ("published", "updated"):
        value = entry.get(key)
        if value:
            try:
                dt = parsedate_to_datetime(value)
                return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            except Exception:
                return value
    return "Date unavailable"

def fetch_news():
    items, seen = [], set()
    for category, source, url in FEEDS:
        try:
            parsed = feedparser.parse(url)
            for entry in parsed.entries[:18]:
                link = entry.get("link", "")
                title = entry.get("title", "").strip()
                if not title or not link or link in seen:
                    continue
                seen.add(link)
                summary = entry.get("summary", "") or entry.get("description", "")
                # RSS summaries may contain markup; Streamlit escapes normal text output.
                items.append({
                    "title": title, "link": link, "summary": summary,
                    "source": source, "category": category,
                    "published": _date(entry)
                })
        except Exception:
            continue
    items.sort(key=lambda x: x["published"], reverse=True)
    return items
