"""Tests of the splitter of ingest, which turns the tagged chunks of a document into chunk messages."""

from datetime import date

from rag_advanced.db.collection_definition import Audience, FoundSubject
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_chunk_text import TaggedChunkText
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
CAREER_SUBJECTS = (FoundSubject("careers_titles_and_promotions", 0.52), FoundSubject("managing_people", 0.47))
PAY_SUBJECTS = (FoundSubject("pay_and_benefits", 0.50), FoundSubject("devices_security_and_systems", 0.49))


def test_chunk_exploding_splitter_handler_handle_returns_one_embedded_chunk_message_per_chunk_with_its_own_subjects():
    document = TaggedDocumentMessage(
        metadata=METADATA,
        chunks=(
            TaggedChunkText("first", (1.0, 0.0), CAREER_SUBJECTS),
            TaggedChunkText("second", (0.0, 1.0), PAY_SUBJECTS),
            TaggedChunkText("third", (0.5, 0.5), CAREER_SUBJECTS),
        ),
    )
    assert ChunkExplodingSplitterHandler().handle(document) == [
        EmbeddedChunkMessage(
            chunk=ChunkMessage(metadata=METADATA, subjects=CAREER_SUBJECTS, text="first"), vector=(1.0, 0.0)
        ),
        EmbeddedChunkMessage(
            chunk=ChunkMessage(metadata=METADATA, subjects=PAY_SUBJECTS, text="second"), vector=(0.0, 1.0)
        ),
        EmbeddedChunkMessage(
            chunk=ChunkMessage(metadata=METADATA, subjects=CAREER_SUBJECTS, text="third"), vector=(0.5, 0.5)
        ),
    ]


def test_chunk_exploding_splitter_handler_handle_returns_nothing_for_a_document_without_chunks():
    document = TaggedDocumentMessage(metadata=METADATA, chunks=())
    assert ChunkExplodingSplitterHandler().handle(document) == []
