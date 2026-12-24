"""OpenAI vector-store upload and delta sync."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from openai import OpenAI

from kbsync.chunking import estimate_chunks
from kbsync.config import (
    CHUNK_OVERLAP_TOKENS,
    CHUNK_SIZE_TOKENS,
    VECTOR_STORE_NAME,
    Settings,
)
from kbsync.markdown import content_hash, slug_from_article

CHUNKING_STRATEGY = {
    "type": "static",
    "static": {
        "max_chunk_size_tokens": CHUNK_SIZE_TOKENS,
        "chunk_overlap_tokens": CHUNK_OVERLAP_TOKENS,
    },
}
UPLOAD_WORKERS = 8


def classify_remote_file(remote: dict[str, str] | None, digest: str) -> str:
    if remote and remote.get("content_hash") == digest and remote.get("status") == "completed":
        return "skipped"
    if remote:
        return "updated"
    return "added"


class VectorStoreSync:
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY or API_KEY is required for upload.")
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.settings = settings
        self.vector_store_id = self._resolve_store_id()

    def sync(self, articles: list[dict], markdown_by_id: dict[int, str]) -> dict[str, int]:
        remote = self._index_remote_files()
        to_upload: list[tuple[dict, str, str]] = []
        added = updated = skipped = 0
        uploaded_chunks = 0

        for article in articles:
            article_id = str(article["id"])
            markdown = markdown_by_id[article["id"]]
            digest = content_hash(markdown)
            current = remote.get(article_id)
            action = classify_remote_file(current, digest)

            if action == "skipped":
                skipped += 1
                continue

            if action == "updated":
                self._delete_remote_file(current["file_id"])
                updated += 1
            else:
                added += 1

            to_upload.append((article, markdown, digest))
            uploaded_chunks += estimate_chunks(markdown)

        print(f"upload_queue={len(to_upload)} skipped={skipped}", flush=True)
        self._upload_many(to_upload)

        return {
            "added": added,
            "updated": updated,
            "skipped": skipped,
            "uploaded_files": added + updated,
            "embedded_chunks": uploaded_chunks,
        }

    def _resolve_store_id(self) -> str:
        if self.settings.vector_store_id:
            return self.settings.vector_store_id
        for store in self.client.vector_stores.list(limit=100):
            if store.name == VECTOR_STORE_NAME:
                return store.id
        created = self.client.vector_stores.create(name=VECTOR_STORE_NAME)
        return created.id

    def _index_remote_files(self) -> dict[str, dict[str, str]]:
        indexed: dict[str, dict[str, str]] = {}
        for item in self.client.vector_stores.files.list(
            vector_store_id=self.vector_store_id, limit=100
        ):
            detail = item
            attributes = getattr(item, "attributes", None) or {}
            if not attributes.get("article_id"):
                detail = self.client.vector_stores.files.retrieve(
                    item.id, vector_store_id=self.vector_store_id
                )
                attributes = detail.attributes or {}
            article_id = str(attributes.get("article_id") or "")
            if not article_id:
                continue
            indexed[article_id] = {
                "file_id": detail.id,
                "content_hash": str(attributes.get("content_hash") or ""),
                "status": str(getattr(detail, "status", "") or ""),
            }
        return indexed

    def _upload_many(self, jobs: list[tuple[dict, str, str]]) -> None:
        if not jobs:
            return
        done = 0
        with ThreadPoolExecutor(max_workers=UPLOAD_WORKERS) as pool:
            futures = [
                pool.submit(self._upload_article, article, markdown, digest)
                for article, markdown, digest in jobs
            ]
            for future in as_completed(futures):
                future.result()
                done += 1
                if done == len(jobs) or done % 20 == 0:
                    print(f"uploaded_progress={done}/{len(jobs)}", flush=True)

    def _upload_article(self, article: dict, markdown: str, digest: str) -> None:
        slug = slug_from_article(article)
        filename = f"{slug}.md"
        path = Path("/tmp") / filename
        path.write_text(markdown, encoding="utf-8")
        try:
            with path.open("rb") as handle:
                result = self.client.vector_stores.files.upload_and_poll(
                    vector_store_id=self.vector_store_id,
                    file=handle,
                    attributes={
                        "article_id": str(article["id"]),
                        "content_hash": digest,
                        "slug": slug[:512],
                        "source_url": (article.get("html_url") or "")[:512],
                    },
                    chunking_strategy=CHUNKING_STRATEGY,
                )
            if result.status != "completed":
                raise RuntimeError(
                    f"Upload failed for article {article['id']}: {result.status}"
                )
        finally:
            path.unlink(missing_ok=True)

    def _delete_remote_file(self, file_id: str) -> None:
        self.client.vector_stores.files.delete(
            file_id, vector_store_id=self.vector_store_id
        )
        try:
            self.client.files.delete(file_id)
        except Exception:
            # The vector-store attachment is the source of truth; leftover
            # File API objects should not fail the daily job.
            pass
