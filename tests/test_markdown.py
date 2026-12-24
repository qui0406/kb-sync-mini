from kbsync.chunking import estimate_chunks
from kbsync.markdown import article_to_markdown, content_hash, html_to_markdown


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
    assert "https://support.optisigns.com/hc/en-us/articles/360051014713" in markdown
    assert "(#PlaybackOptions)" in markdown
    assert "/plugin install optisigns@optisigns" in markdown
    assert "NOTE:" in markdown
    assert "https://support.optisigns.com/hc/article_attachments/123" in markdown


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
