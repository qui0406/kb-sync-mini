"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ARTICLES_DIR = ROOT / "data" / "articles"
LOG_DIR = ROOT / "logs"

HELP_CENTER_API = (
    "https://support.optisigns.com/api/v2/help_center/en-us/articles.json"
)
HELP_CENTER_ORIGIN = "https://support.optisigns.com"

CHUNK_SIZE_TOKENS = 800
CHUNK_OVERLAP_TOKENS = 400
VECTOR_STORE_NAME = "kb-sync-mini"


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    vector_store_id: str
    model: str
    article_limit: int
    scrape_only: bool


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("API_KEY") or ""
    limit_raw = os.getenv("ARTICLE_LIMIT", "0").strip() or "0"
    scrape_only = os.getenv("SCRAPE_ONLY", "").strip().lower() in {"1", "true", "yes"}
    return Settings(
        openai_api_key=api_key,
        vector_store_id=os.getenv("OPENAI_VECTOR_STORE_ID", "").strip(),
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
        article_limit=max(int(limit_raw), 0),
        scrape_only=scrape_only,
    )
