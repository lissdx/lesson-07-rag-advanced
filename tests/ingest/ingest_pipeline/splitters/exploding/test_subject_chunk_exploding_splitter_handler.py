"""Tests of the splitter of the subject ingest, which sends one message per subject chunk."""

from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_subject_vocabulary_message import (
    ChunkedSubjectVocabularyMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage
from rag_advanced.ingest.ingest_pipeline.splitters.exploding.subject_chunk_exploding_splitter_handler import (
    SubjectChunkExplodingSplitterHandler,
)

TRAVEL = SubjectChunkMessage(name="travel", description="trips", text="travel: trips")
TIME_OFF = SubjectChunkMessage(name="time_off_and_leave", description="vacation", text="time off and leave: vacation")


def test_subject_chunk_exploding_splitter_handler_handle_returns_one_message_per_subject_chunk_in_order():
    message = ChunkedSubjectVocabularyMessage(subject_chunks=(TRAVEL, TIME_OFF))
    assert list(SubjectChunkExplodingSplitterHandler().handle(message)) == [TRAVEL, TIME_OFF]
