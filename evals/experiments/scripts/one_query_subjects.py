"""One embedding request, then read only: every subject's similarity to one question, nearest first.

    uv --directory <repo> run python one_query_subjects.py "<question>"

Uses the project's settings, secrets loader, query embedding strategy and SubjectDatabase, as query does.
Prints no secret. Writes nothing.
"""

import sys

from openai import OpenAI as OpenAIClient

from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy_factory import (
    QueryEmbeddingStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

question = sys.argv[1]
settings = load_settings()
load_secrets(settings.base_dir)
with OpenAIClient() as openai_client:
    vector = QueryEmbeddingStrategyFactory.create(settings, openai_client).embed(question)
with SubjectDatabase(settings.weaviate) as subject_database:
    found = subject_database.search_by_vector(vector, subject_database.count_subjects())
for rank, subject in enumerate(sorted(found, key=lambda item: (-item.similarity, item.name)), start=1):
    print(f"{rank}  {subject.similarity:.4f}  {subject.name}")
