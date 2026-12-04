"""Tests of the splitter of ingest, which turns the embedded chunks of a tagged document into chunk messages."""

from datetime import date

from rag_advanced.db.collection_definition import Audience, FoundSubject
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_document_message import TaggedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.splitters.exploding.chunk_exploding_splitter_handler import (
    ChunkExplodingSplitterHandler,
)

METADATA = DocumentMetadata(
    source="manager_playbook/promotion.md",
    corpus="manager_playbook",
    audience=Audience.MANAGER,
    last_updated=date(2024, 8, 5),
)
SUBJECTS = (FoundSubject("careers_titles_and_promotions", 0.52), FoundSubject("managing_people", 0.47))


def test_chunk_exploding_splitter_handler_handle_returns_one_embedded_chunk_message_per_chunk_in_order():
    document = TaggedDocumentMessage(
        metadata=METADATA,
        chunks=(
            EmbeddedChunkText("first", (1.0, 0.0)),
            EmbeddedChunkText("second", (0.0, 1.0)),
            EmbeddedChunkText("third", (0.5, 0.5)),
        ),
        subjects=SUBJECTS,
    )
    assert ChunkExplodingSplitterHandler().handle(document) == [
        EmbeddedChunkMessage(chunk=ChunkMessage(metadata=METADATA, subjects=SUBJECTS, text="first"), vector=(1.0, 0.0)),
        EmbeddedChunkMessage(chunk=ChunkMessage(metadata=METADATA, subjects=SUBJECTS, text="second"), vector=(0.0, 1.0)),
        EmbeddedChunkMessage(chunk=ChunkMessage(metadata=METADATA, subjects=SUBJECTS, text="third"), vector=(0.5, 0.5)),
    ]


def test_chunk_exploding_splitter_handler_handle_returns_nothing_for_a_document_without_chunks():
    document = TaggedDocumentMessage(metadata=METADATA, chunks=(), subjects=SUBJECTS)
    assert ChunkExplodingSplitterHandler().handle(document) == []
