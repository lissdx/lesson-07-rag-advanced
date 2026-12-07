"""The costly resources of the server's query runs, opened once when the server starts.

open_query_resources loads the key with load_secrets, as the command query does, opens the chunk and the subject
collections and the OpenAI client, creates the strategies with create_query_strategies, and counts the subjects for
the planner. It checks no collection: make dev-backend runs doctor first. Read by server/main.py.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from openai import OpenAI as OpenAIClient

from rag_advanced.db.chunk_database import ChunkDatabase
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.query.main import CheckedSubjectCollection, QueryStrategies, create_query_strategies
from rag_advanced.settings import Settings, load_secrets


@dataclass(frozen=True)
class QueryResources:
    """What every run of the server uses: the five strategies and the subject collection with its count."""

    query_strategies: QueryStrategies
    checked_subject_collection: CheckedSubjectCollection


@contextmanager
def open_query_resources(settings: Settings) -> Iterator[QueryResources]:
    """Open the resources once; close them in reverse order when the server stops, also after an error."""
    load_secrets(settings.base_dir)
    with (
        ChunkDatabase(settings.weaviate) as chunk_database,
        SubjectDatabase(settings.weaviate) as subject_database,
        OpenAIClient() as openai_client,
    ):
        yield QueryResources(
            query_strategies=create_query_strategies(settings, openai_client, chunk_database),
            checked_subject_collection=CheckedSubjectCollection(
                subject_database=subject_database, subject_count=subject_database.count_subjects()
            ),
        )
