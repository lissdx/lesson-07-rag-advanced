"""SubjectTaggingProcessorHandler, which tags each document with one to three subjects."""

from yapypl import ProcessorHandler

from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_message import DocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_document_message import TaggedDocumentMessage
from rag_advanced.settings import Subjects

_MAX_SUBJECTS = 3


class SubjectTaggingError(Exception):
    """The tagging model returned an answer that is not one to three different names of [subjects]."""


class SubjectTaggingProcessorHandler(ProcessorHandler[DocumentMessage, TaggedDocumentMessage]):
    """Tags a document with the subjects its strategy picks, after checking them against [subjects]."""

    def __init__(self, subjects_settings: Subjects, subject_tagging_strategy: SubjectTaggingStrategy) -> None:
        super().__init__(name="subject-tagging", description="tags each document with one to three subjects")
        self._subject_names = frozenset(subjects_settings.names)
        self._subject_tagging_strategy = subject_tagging_strategy

    def handle(self, message: DocumentMessage) -> TaggedDocumentMessage:
        answer = tuple(self._subject_tagging_strategy.tag(message.text))
        valid = (
            1 <= len(answer) <= _MAX_SUBJECTS
            and len(set(answer)) == len(answer)
            and all(name in self._subject_names for name in answer)
        )
        if not valid:
            raise SubjectTaggingError(
                f"{message.metadata.source}: the tagging model returned {answer!r}; "
                "expected one to three different names of [subjects]"
            )
        return TaggedDocumentMessage(metadata=message.metadata, text=message.text, subjects=answer)
