"""Estimate OpenAI File Search chunk counts for logging."""

from __future__ import annotations

import tiktoken

from kbsync.config import CHUNK_OVERLAP_TOKENS, CHUNK_SIZE_TOKENS

_ENCODING = None


def count_tokens(text: str) -> int:
    global _ENCODING
    if _ENCODING is None:
        _ENCODING = tiktoken.get_encoding("cl100k_base")
    return len(_ENCODING.encode(text))


def estimate_chunks(text: str) -> int:
    tokens = count_tokens(text)
    if tokens <= 0:
        return 0
    if tokens <= CHUNK_SIZE_TOKENS:
        return 1
    stride = CHUNK_SIZE_TOKENS - CHUNK_OVERLAP_TOKENS
    remaining = tokens - CHUNK_SIZE_TOKENS
    return 1 + (remaining + stride - 1) // stride
