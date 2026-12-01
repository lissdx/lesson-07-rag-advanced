"""Tests of the splitter of ingest, which turns the chunks of a document into chunk messages."""

from datetime import date

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_document_message import ChunkedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.splitters.exploding.chunk_exploding_splitter_handler import (
    ChunkExplodingSplitterHandler,
)

METADATA = DocumentMetadata(
    source="manager_playbook/promotion.md",
    corpus="manager_playbook",
    audience=Audience.MANAGER,
    last_updated=date(2024, 8, 5),
)
SUBJECTS = ("careers_titles_and_promotions", "managing_people")


def test_chunk_exploding_splitter_handler_handle_returns_one_chunk_message_per_chunk_text_in_order():
    document = ChunkedDocumentMessage(metadata=METADATA, subjects=SUBJECTS, chunk_texts=("first", "second", "third"))
    assert ChunkExplodingSplitterHandler().handle(document) == [
        ChunkMessage(metadata=METADATA, subjects=SUBJECTS, text="first"),
        ChunkMessage(metadata=METADATA, subjects=SUBJECTS, text="second"),
        ChunkMessage(metadata=METADATA, subjects=SUBJECTS, text="third"),
    ]


def test_chunk_exploding_splitter_handler_handle_returns_nothing_for_a_document_without_chunks():
    document = ChunkedDocumentMessage(metadata=METADATA, subjects=SUBJECTS, chunk_texts=())
    assert ChunkExplodingSplitterHandler().handle(document) == []
