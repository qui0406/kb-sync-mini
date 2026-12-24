"""Daily scrape, Markdown export, and delta upload."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from kbsync.chunking import estimate_chunks
from kbsync.config import ARTICLES_DIR, LOG_DIR, Settings, load_settings
from kbsync.markdown import article_to_markdown, slug_from_article
from kbsync.scraper import fetch_articles
from kbsync.store import VectorStoreSync


def run(settings: Settings | None = None) -> int:
    settings = settings or load_settings()
    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    articles = fetch_articles(limit=settings.article_limit)
    markdown_by_id: dict[int, str] = {}
    total_chunks = 0

    for article in articles:
        markdown = article_to_markdown(article)
        markdown_by_id[article["id"]] = markdown
        total_chunks += estimate_chunks(markdown)
        filename = f"{slug_from_article(article)}.md"
        (ARTICLES_DIR / filename).write_text(markdown, encoding="utf-8")

    print(f"scraped_articles={len(articles)}", flush=True)
    print(f"markdown_files={len(markdown_by_id)}", flush=True)
    print(f"estimated_chunks={total_chunks}", flush=True)

    summary = {
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "scraped_articles": len(articles),
        "estimated_chunks": total_chunks,
        "added": 0,
        "updated": 0,
        "skipped": 0,
        "uploaded_files": 0,
        "embedded_chunks": 0,
        "vector_store_id": "",
        "mode": "scrape_only" if settings.scrape_only else "sync",
    }

    if settings.scrape_only:
        print("sync_skipped=SCRAPE_ONLY")
        _write_run_log(summary)
        return 0

    if not settings.openai_api_key:
        print("error=missing OPENAI_API_KEY or API_KEY")
        return 1

    syncer = VectorStoreSync(settings)
    result = syncer.sync(articles, markdown_by_id)
    summary.update(result)
    summary["vector_store_id"] = syncer.vector_store_id

    print(f"vector_store_id={syncer.vector_store_id}", flush=True)
    print(f"added={result['added']}", flush=True)
    print(f"updated={result['updated']}", flush=True)
    print(f"skipped={result['skipped']}", flush=True)
    print(f"uploaded_files={result['uploaded_files']}", flush=True)
    print(f"embedded_chunks={result['embedded_chunks']}", flush=True)
    _write_run_log(summary)
    return 0


def _write_run_log(summary: dict) -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = LOG_DIR / f"run-{stamp}.json"
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    latest = LOG_DIR / "last-run.json"
    latest.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"run_log={path}")
