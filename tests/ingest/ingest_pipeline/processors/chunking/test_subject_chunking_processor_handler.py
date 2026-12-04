"""Tests of the chunking of the subject ingest, which gives each subject the text its vector is made of."""

from pathlib import Path

from rag_advanced.ingest.ingest_pipeline.feeder.subject_file_feeder_handler import SubjectFileFeederHandler
from rag_advanced.ingest.ingest_pipeline.processors.chunking.subject_chunking_processor_handler import (
    SubjectChunkingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_subject_vocabulary_message import (
    ChunkedSubjectVocabularyMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_vocabulary_message import SubjectVocabularyMessage
from rag_advanced.settings import IngestDefaults

REPOSITORY_ROOT = Path(__file__).parents[5]

# The texts that evals/experiments/scripts/create_subject_collection.py embedded into NovaOpsSubject (line 58).
EXPERIMENT_TEXTS = (
    "pay and benefits: compensation, insurance, retirement, perks, allowances",
    "time off and leave: vacation, holidays, sabbatical, parental/medical leave",
    "severance and termination: severance pay + the offboarding/termination process",
    "hiring and onboarding: recruiting, interviewing, new-hire onboarding",
    "careers titles and promotions: levels, titles, career growth, promotions",
    "performance and feedback: reviews, performance management, feedback, coaching, recognition",
    "managing people: 1:1s, manager standards, difficult conversations, boundaries",
    "devices security and systems: work devices, internal tools, access, moonlighting/conflicts",
    "company culture and norms: rituals, how we work, getting started, general guidance",
)


def test_subject_chunking_processor_handler_handle_returns_the_texts_the_experiment_embedded():
    subject_file = REPOSITORY_ROOT / "data" / "subjects.json"
    feeder = SubjectFileFeederHandler(
        IngestDefaults(
            source=subject_file.parent,
            subjects_source=subject_file,
            strategy="fixed_size",
            tagging_sector=0.04,
            tagging_min_subjects=3,
        )
    )
    (vocabulary,) = feeder.produce()
    chunked = SubjectChunkingProcessorHandler().handle(vocabulary)
    assert isinstance(chunked, ChunkedSubjectVocabularyMessage)
    assert tuple(subject_chunk.text for subject_chunk in chunked.subject_chunks) == EXPERIMENT_TEXTS
    assert [(chunk.name, chunk.description) for chunk in chunked.subject_chunks] == [
        (entry.name, entry.description) for entry in vocabulary.subjects
    ]


def test_subject_chunking_processor_handler_handle_keeps_a_name_without_an_underscore():
    vocabulary = SubjectVocabularyMessage(subjects=(SubjectEntry(name="travel", description="trips, expenses"),))
    chunked = SubjectChunkingProcessorHandler().handle(vocabulary)
    assert chunked.subject_chunks == (
        SubjectChunkMessage(name="travel", description="trips, expenses", text="travel: trips, expenses"),
    )
