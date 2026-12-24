# kb-sync-mini

Daily job that scrapes the public OptiSigns Help Center, converts articles to Markdown, and syncs only new or changed files into an OpenAI vector store.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.sample .env
```

Set `OPENAI_API_KEY` in `.env`. Never commit `.env`.

## Run locally

Scrape Markdown only:

```bash
SCRAPE_ONLY=1 python main.py
```

Full scrape + delta upload:

```bash
python main.py
```

The job logs `added`, `updated`, `skipped`, uploaded file count, and estimated embedded chunks.

## Chunking

OpenAI File Search chunks each Markdown file with a static strategy of **800 tokens** and **400 token overlap**. Chunk counts in the logs are estimated with `tiktoken` (`cl100k_base`) because the Vector Store API does not return a chunk total.

Each Markdown file starts with the article title and an `Article URL:` line so the assistant can cite sources. Relative article links, `#` anchors, headings, and code blocks are preserved.

## Assistant

In OpenAI Playground, attach File Search to the vector store printed by `main.py` and use this system prompt:

```
You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply.
```

Sample question: `How do I add a YouTube video?`

![Playground answer for adding a YouTube video, with the cited article URL](docs/assistant-youtube.png)

The cited source is `https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns`. Extra screenshots: `docs/assistant-citation.png`, `docs/assistant-vector-store.png`, `docs/assistant-file-search.png`.

## Docker

```bash
docker build -t kb-sync-mini .
docker run --rm -e API_KEY="$OPENAI_API_KEY" kb-sync-mini
```

The container runs once and exits `0`.

## Daily job logs

The job runs once per day at 17:00 UTC on Railway.

- Daily job logs: https://railway.com/project/c6ea6ef6-5f3a-4398-a42d-2715aeb5039a?environmentId=86b6512c-1dc6-4dfd-938a-5a0f54621528
- Last run artefact: `docs/railway-last-run.txt`

## Tests

```bash
pytest -q
```
