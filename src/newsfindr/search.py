"""Find recent, dated news."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ddgs import DDGS
from ddgs.exceptions import DDGSException

log = logging.getLogger(__name__)
TRACKING = {"fbclid", "gclid"}


@dataclass(frozen=True)
class Article:
    url: str
    title: str
    publisher: str
    published: datetime
    snippet: str


def clean_url(raw: str) -> str | None:
    """Drop tracking parts, so that one article found twice has one address. Refuse anything but web links."""
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
        return None
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in TRACKING]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path, urlencode(query), ""))


def to_article(hit: dict) -> Article | None:
    """Keep a result only if it has a link, a title and a date."""
    url, title = clean_url(str(hit.get("url") or "")), str(hit.get("title") or "").strip()
    try:
        published = datetime.fromisoformat(str(hit.get("date")))
    except ValueError:
        return None
    if not url or not title:
        return None
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone.utc)
    publisher = str(hit.get("source") or urlsplit(url).hostname)
    return Article(url, title[:180], publisher[:80], published.astimezone(timezone.utc), str(hit.get("body") or "").strip()[:550])


def search_news(queries: list[str]) -> list[Article]:
    found: dict[str, Article] = {}
    with DDGS(timeout=15) as engine:
        for query in queries:
            try:
                hits = engine.news(query, timelimit="m", max_results=8)
            except DDGSException as error:
                log.warning("No results for %r: %s", query, error)
                continue
            for article in filter(None, map(to_article, hits)):
                found.setdefault(article.url, article)
    return list(found.values())
