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

Each Markdown file starts with the article title and an `Article URL:` line so the assistant can cite sources.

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

![Playground answer for adding a YouTube video](docs/assistant-youtube.png)

File Search is attached to vector store `kb-sync-mini`. Extra screenshots: `docs/assistant-vector-store.png`, `docs/assistant-file-search.png`.

## Docker

```bash
docker build -t kb-sync-mini .
docker run --rm -e API_KEY="$OPENAI_API_KEY" kb-sync-mini
```

The container runs once and exits `0`.

## Daily job logs

Schedule the same image once per day on Railway, Render, or Fly.io. After the first cloud run, put the public log URL here:

- Daily job logs: _pending deployment_

## Tests

```bash
pytest -q
```
