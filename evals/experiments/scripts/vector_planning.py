"""VectorSubjectPlanning: the subjects of a search query chosen by vector, from the collection NovaOpsSubject.

The search query is embedded with the embedding model of the query pipeline; a near_vector search over
NovaOpsSubject returns all nine subjects with their distances; the planner keeps every subject within DELTA of
the best one (a sector around the query), at most max_subjects, best first. No LLM call; no special case for
broad subjects.
"""

from openai import OpenAI as OpenAIClient
from weaviate.classes.query import MetadataQuery

from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)

SUBJECT_COLLECTION = "NovaOpsSubject"
SUBJECT_VECTOR = "subject"
DELTA = 0.04


class VectorSubjectPlanning(SubjectPlanningStrategy):
    def __init__(self, openai_client: OpenAIClient, embedding_model: str, weaviate_client, delta: float = DELTA) -> None:
        self._openai_client = openai_client
        self._embedding_model = embedding_model
        self._subjects = weaviate_client.collections.get(SUBJECT_COLLECTION)
        self._delta = delta

    def scored(self, search_query: str) -> list[tuple[float, str]]:
        vector = self._openai_client.embeddings.create(model=self._embedding_model, input=[search_query]).data[0].embedding
        result = self._subjects.query.near_vector(
            near_vector=vector,
            target_vector=SUBJECT_VECTOR,
            limit=9,
            return_properties=["name"],
            return_metadata=MetadataQuery(distance=True),
        )
        return [(1 - item.metadata.distance, item.properties["name"]) for item in result.objects]

    def plan(self, search_query: str, max_subjects: int) -> tuple[str, ...]:
        scored = self.scored(search_query)
        best = scored[0][0]
        return tuple(name for score, name in scored if score >= best - self._delta)[:max_subjects]
