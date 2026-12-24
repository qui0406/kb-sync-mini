# kb-sync-mini

Daily job that scrapes a public help center, converts articles to Markdown, and syncs the delta into an OpenAI vector store for a support assistant.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.sample .env
```

Fill in `OPENAI_API_KEY` in `.env`. Do not commit `.env`.

## Run locally

```bash
python main.py
```

## Docker

```bash
docker build -t kb-sync-mini .
docker run --env-file .env kb-sync-mini
```

The container runs once and exits.

## Status

Project scaffold is in place. Scraper, vector-store upload, Docker image, and daily schedule land in the next commits.
