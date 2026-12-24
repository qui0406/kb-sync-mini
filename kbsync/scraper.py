"""Fetch Help Center articles from the public Zendesk API."""

from __future__ import annotations

from typing import Iterator

import httpx

from kbsync.config import HELP_CENTER_API

USER_AGENT = "kb-sync-mini/1.0 (help-center ingest)"
TIMEOUT = 30.0


def fetch_articles(limit: int = 0) -> list[dict]:
    articles: list[dict] = []
    with httpx.Client(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT}) as client:
        for article in _paginate(client):
            if article.get("draft"):
                continue
            articles.append(article)
            if limit and len(articles) >= limit:
                break
    return articles


def _paginate(client: httpx.Client) -> Iterator[dict]:
    url: str | None = f"{HELP_CENTER_API}?per_page=100"
    while url:
        response = client.get(url)
        response.raise_for_status()
        payload = response.json()
        for article in payload.get("articles") or []:
            yield article
        url = payload.get("next_page")
