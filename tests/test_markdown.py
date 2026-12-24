from kbsync.chunking import estimate_chunks
from kbsync.markdown import article_to_markdown, content_hash, html_to_markdown
from kbsync.scraper import fetch_articles
from kbsync.store import classify_remote_file


SAMPLE_HTML = """
<h2>Creating a YouTube App</h2>
<p>Paste a public link. See <a href="/hc/en-us/articles/360051014713">YouTube guide</a>.</p>
<p>Jump to <a href="#PlaybackOptions">Playback Options</a>.</p>
<pre class="wysiwyg-code-block"><code>/plugin install optisigns@optisigns</code></pre>
<table>
  <tr><td><strong>NOTE</strong></td></tr>
  <tr><td>Files in Trash still count toward storage.</td></tr>
</table>
<img src="/hc/article_attachments/123" alt="demo">
"""


def test_html_to_markdown_keeps_headings_links_and_code():
    markdown = html_to_markdown(
        SAMPLE_HTML,
        "https://support.optisigns.com/hc/en-us/articles/1-demo",
    )
    assert "## Creating a YouTube App" in markdown
    assert "(/hc/en-us/articles/360051014713)" in markdown
    assert "(#PlaybackOptions)" in markdown
    assert "/plugin install optisigns@optisigns" in markdown
    assert "NOTE:" in markdown
    assert "(/hc/article_attachments/123)" in markdown
    assert "https://support.optisigns.com/hc/en-us/articles/360051014713" not in markdown


def test_article_markdown_includes_citation_url():
    article = {
        "id": 1,
        "title": "How to Use YouTube with OptiSigns",
        "html_url": "https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns",
        "updated_at": "2026-11-25T18:07:32Z",
        "body": "<p>Paste the video link.</p>",
    }
    markdown = article_to_markdown(article)
    assert markdown.startswith("# How to Use YouTube with OptiSigns")
    assert "Article URL: https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns" in markdown
    assert content_hash(markdown) == content_hash(markdown)


def test_estimate_chunks_uses_overlap_window():
    short = "hello world"
    assert estimate_chunks(short) == 1
    long_text = "token " * 900
    assert estimate_chunks(long_text) > 1


def test_classify_remote_file_detects_delta():
    digest = "abc123"
    assert classify_remote_file(None, digest) == "added"
    assert classify_remote_file({"content_hash": digest, "status": "completed"}, digest) == "skipped"
    assert classify_remote_file({"content_hash": "old", "status": "completed"}, digest) == "updated"
    assert classify_remote_file({"content_hash": digest, "status": "in_progress"}, digest) == "updated"


def test_fetch_articles_paginates_and_skips_drafts(monkeypatch):
    pages = {
        "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100": {
            "articles": [
                {"id": 1, "draft": False, "title": "One"},
                {"id": 2, "draft": True, "title": "Draft"},
            ],
            "next_page": "https://example.com/page2",
        },
        "https://example.com/page2": {
            "articles": [{"id": 3, "draft": False, "title": "Three"}],
            "next_page": None,
        },
    }

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url):
            return FakeResponse(pages[url])

    monkeypatch.setattr("kbsync.scraper.httpx.Client", FakeClient)
    articles = fetch_articles()
    assert [article["id"] for article in articles] == [1, 3]
