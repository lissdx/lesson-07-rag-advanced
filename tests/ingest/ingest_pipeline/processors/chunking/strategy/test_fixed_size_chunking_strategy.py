"""Tests of the fixed_size chunking strategy on a real document, with the network blocked."""

import socket
from pathlib import Path

import pytest

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.fixed_size_chunking_strategy import (
    FixedSizeChunkingStrategy,
)
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
DOCUMENT_TEXT = (REPOSITORY_ROOT / "data" / "manager_playbook" / "promotion.md").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def blocked_network(monkeypatch):
    """Chunking needs no network (Requirement 4.4): any connection fails the test."""

    def refuse(*args, **kwargs):
        raise AssertionError("chunking tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def test_fixed_size_chunking_strategy_chunk_returns_chunks_of_at_most_chunk_size_words():
    fixed_size_settings = SETTINGS.ingest.chunking.fixed_size
    chunk_texts = FixedSizeChunkingStrategy(fixed_size_settings).chunk(DOCUMENT_TEXT)
    assert len(chunk_texts) > 1
    # Chonkie's word tokenizer counts the parts between spaces.
    assert all(len(text.split(" ")) <= fixed_size_settings.chunk_size for text in chunk_texts)


def test_fixed_size_chunking_strategy_chunk_repeats_the_overlap_in_the_next_chunk():
    fixed_size_settings = SETTINGS.ingest.chunking.fixed_size
    first, second, *_ = FixedSizeChunkingStrategy(fixed_size_settings).chunk(DOCUMENT_TEXT)
    overlap = first.split(" ")[-fixed_size_settings.chunk_overlap :]
    assert second.split(" ")[: fixed_size_settings.chunk_overlap] == overlap
