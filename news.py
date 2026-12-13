import feedparser
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup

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


def clean_html(raw_text):
    """Convert RSS HTML into clean readable text."""
    if not raw_text:
        return ""

    soup = BeautifulSoup(raw_text, "html.parser")

    for tag in soup(["script", "style", "figure", "iframe"]):
        tag.decompose()

    return soup.get_text(" ", strip=True)


def parse_date(entry):
    """Return a sortable UTC datetime."""
    for key in ("published", "updated"):
        value = entry.get(key)

        if not value:
            continue

        try:
            dt = parsedate_to_datetime(value)

            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)

            return dt.astimezone(timezone.utc)

        except (TypeError, ValueError, OverflowError):
            try:
                dt = datetime.fromisoformat(value.replace("Z", "+00:00"))

                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)

                return dt.astimezone(timezone.utc)
            except (TypeError, ValueError, OverflowError):
                continue

    return None


def fetch_news():
    items = []
    seen = set()

    for category, source, url in FEEDS:
        try:
            parsed = feedparser.parse(url)

            for entry in parsed.entries[:18]:

                link = entry.get("link", "").strip()
                title = clean_html(entry.get("title", ""))

                if not title or not link or link in seen:
                    continue

                seen.add(link)

                raw_summary = (
                    entry.get("summary", "")
                    or entry.get("description", "")
                )

                summary = clean_html(raw_summary)

                dt = parse_date(entry)

                published = (
                    dt.strftime("%Y-%m-%d %H:%M UTC")
                    if dt else "Date unavailable"
                )

                items.append({
                    "title": title,
                    "link": link,
                    "summary": summary,
                    "source": source,
                    "category": category,
                    "published": published,
                    "_sort_date": dt.timestamp() if dt else 0
                })

        except Exception:
            continue

    items.sort(
        key=lambda x: x["_sort_date"],
        reverse=True
    )

    return items
