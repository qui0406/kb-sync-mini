"""Entry point for the daily scrape-and-sync job."""

from kbsync.job import run


if __name__ == "__main__":
    raise SystemExit(run())
