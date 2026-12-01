"""Tests of the sentence_packing chunking strategy on a real document, with the network blocked."""

import socket
from pathlib import Path

import pytest

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.sentence_packing_chunking_strategy import (
    SentencePackingChunkingStrategy,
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


def test_sentence_packing_chunking_strategy_chunk_returns_chunks_of_at_most_chunk_size_characters():
    sentence_packing_settings = SETTINGS.ingest.chunking.sentence_packing
    chunk_texts = SentencePackingChunkingStrategy(sentence_packing_settings).chunk(DOCUMENT_TEXT)
    assert len(chunk_texts) > 1
    assert all(len(text) <= sentence_packing_settings.chunk_size for text in chunk_texts)


def test_sentence_packing_chunking_strategy_chunk_ends_every_chunk_but_the_last_at_a_sentence_delimiter():
    sentence_packing_settings = SETTINGS.ingest.chunking.sentence_packing
    *chunk_texts, _last = SentencePackingChunkingStrategy(sentence_packing_settings).chunk(DOCUMENT_TEXT)
    assert all(text.endswith(sentence_packing_settings.delim) for text in chunk_texts)


def test_sentence_packing_chunking_strategy_chunk_keeps_the_whole_text():
    sentence_packing_settings = SETTINGS.ingest.chunking.sentence_packing
    chunk_texts = SentencePackingChunkingStrategy(sentence_packing_settings).chunk(DOCUMENT_TEXT)
    assert "".join(chunk_texts) == DOCUMENT_TEXT
