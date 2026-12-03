"""SubjectVocabularyMessage, every subject of the subject file."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry


@dataclass(frozen=True)
class SubjectVocabularyMessage(Message):
    """Every subject of the subject file, in the order of the file."""

    subjects: tuple[SubjectEntry, ...]
