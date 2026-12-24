"""Convert Zendesk article HTML into clean Markdown."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString
from markdownify import markdownify as to_markdown

from kbsync.config import HELP_CENTER_ORIGIN

CALLOUT_LABELS = {"NOTE", "TIP", "IMPORTANT", "WARNING"}
SLUG_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def slug_from_article(article: dict) -> str:
    html_url = article.get("html_url") or ""
    tail = html_url.rstrip("/").split("/")[-1]
    if tail:
        return SLUG_RE.sub("-", tail).strip("-")
    title = article.get("title") or f"article-{article.get('id', 'unknown')}"
    return SLUG_RE.sub("-", title).strip("-").lower()


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def html_to_markdown(html: str, page_url: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    _unwrap_noise(soup)
    _rewrite_urls(soup, page_url)
    _promote_callout_tables(soup)
    markdown = to_markdown(
        str(soup),
        heading_style="ATX",
        bullets="-",
        strip=["script", "style"],
    )
    return _normalize_markdown(markdown)


def article_to_markdown(article: dict) -> str:
    title = (article.get("title") or "Untitled").strip()
    url = article.get("html_url") or ""
    updated = article.get("updated_at") or ""
    body = html_to_markdown(article.get("body") or "", url or HELP_CENTER_ORIGIN)
    parts = [
        f"# {title}",
        "",
        f"Article URL: {url}",
    ]
    if updated:
        parts.append(f"Updated at: {updated}")
    parts.extend(["", body, ""])
    return "\n".join(parts)


def _unwrap_noise(soup: BeautifulSoup) -> None:
    for tag in soup.find_all(["span", "font"]):
        tag.unwrap()
    for tag in soup.find_all(["script", "style", "noscript"]):
        tag.decompose()
    for anchor in soup.find_all("a", attrs={"name": True}):
        if not anchor.get("href") and not anchor.get_text(strip=True):
            anchor.decompose()


def _rewrite_urls(soup: BeautifulSoup, page_url: str) -> None:
    base = page_url or HELP_CENTER_ORIGIN
    for tag, attr in (("a", "href"), ("img", "src")):
        for node in soup.find_all(tag):
            value = node.get(attr)
            if not value:
                continue
            # Keep in-page anchors relative; absolutize everything else so
            # citations and related-article links stay usable.
            if attr == "href" and value.startswith("#"):
                continue
            node[attr] = urljoin(base, value)


def _promote_callout_tables(soup: BeautifulSoup) -> None:
    for table in list(soup.find_all("table")):
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue
        first_text = rows[0].get_text(" ", strip=True).upper()
        if first_text not in CALLOUT_LABELS:
            continue
        body_text = " ".join(
            cell.get_text(" ", strip=True) for cell in rows[1].find_all(["td", "th"])
        )
        quote = soup.new_tag("blockquote")
        quote.append(NavigableString(f"{first_text}: {body_text}"))
        table.replace_with(quote)


def _normalize_markdown(markdown: str) -> str:
    text = markdown.replace("\xa0", " ")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"
