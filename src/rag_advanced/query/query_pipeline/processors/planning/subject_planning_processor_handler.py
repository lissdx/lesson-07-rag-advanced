"""SubjectPlanningProcessorHandler, which plans the subjects of each search query by its vector; its filter fails open.

The method is the one `evals/experiments/scripts/vector_planning.py` measured
(`evals/EXPERIMENTS.md`, section 7): the subject collection is searched with the
vector of the search query over every subject it holds, and the search query
takes the subjects within the sector `planner_sector` of the best one, filled up
to at least `planner_min_subjects` in the order of similarity, at most
`planner_max_subjects`. The planner reuses the vector that the query embedding
gave the search query, so it makes no embedding call of its own, and it calls no
model. Its rule of the sector is its own (stage 8 design D1): the vector tagging
of ingest has a rule of its own, with a minimum of its own, which may change
apart from this one.
"""

from collections.abc import Sequence

from yapypl import ProcessorHandler

from rag_advanced.db.collection_definition import CollectionKind, FoundSubject, collection_name_of
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.query.query_pipeline.shared.messages.embedded_question_message import (
    EmbeddedQuestionMessage,
    EmbeddedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import (
    PlannedEmbeddedSearchQuery,
    PlannedQuestionMessage,
    PlannedSearchQuery,
)
from rag_advanced.settings import QueryDefaults, Settings

NO_SUBJECT_REASON = "the subject collection returned no subject"
_ALL_SUBJECTS = "all"


class SubjectPlanningProcessorHandler(ProcessorHandler[EmbeddedQuestionMessage, PlannedQuestionMessage]):
    """Plans each search query by its vector: the sector of planner_sector around the best subject of the subject
    collection, filled up to planner_min_subjects, at most planner_max_subjects; with no subject found, no subject
    filter. Calls no model."""

    def __init__(
        self, query_defaults_settings: QueryDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None:
        super().__init__(name="subject-planning", description="picks the subjects of each search query by its vector")
        self._planner_sector = query_defaults_settings.planner_sector
        # Never above a numeric planner_max_subjects: the settings refuse it (QueryDefaults).
        self._planner_min_subjects = query_defaults_settings.planner_min_subjects
        planner_max_subjects = query_defaults_settings.planner_max_subjects
        self._max_subjects = subject_count if planner_max_subjects == _ALL_SUBJECTS else planner_max_subjects
        self._subject_database = subject_database
        # Every subject the collection holds, as the check before the run counted them: the limit of each search.
        self._subject_count = subject_count

    def handle(self, message: EmbeddedQuestionMessage) -> PlannedQuestionMessage:
        search_queries = tuple(self._planned(embedded) for embedded in message.search_queries)
        return PlannedQuestionMessage(metadata=message.metadata, rewriting=message.rewriting, search_queries=search_queries)

    def _planned(self, embedded: EmbeddedSearchQuery) -> PlannedEmbeddedSearchQuery:
        found_subjects = self._subject_database.search_by_vector(embedded.vector, self._subject_count)
        subjects = _planned_subjects(
            found_subjects, self._planner_sector, self._planner_min_subjects, self._max_subjects
        )
        search_query = PlannedSearchQuery(
            text=embedded.text, subjects=subjects, no_subjects_reason=None if subjects else NO_SUBJECT_REASON
        )
        return PlannedEmbeddedSearchQuery(search_query=search_query, vector=embedded.vector)


def vector_planner_name(settings: Settings) -> str:
    """The name of the planner of a run: its method, its subject collection and its sector."""
    subject_collection_name = collection_name_of(settings.weaviate, CollectionKind.SUBJECTS)
    return f"vector: {subject_collection_name}, sector {settings.query.defaults.planner_sector}"


def _planned_subjects(
    found_subjects: Sequence[FoundSubject], planner_sector: float, planner_min_subjects: int, max_subjects: int
) -> tuple[FoundSubject, ...]:
    """The sector around the best subject, filled up to planner_min_subjects, cut to max_subjects; the most similar
    first, equal similarities in the order of their names; empty when no subject was found."""
    ranked = sorted(found_subjects, key=lambda subject: (-subject.similarity, subject.name))
    if not ranked:
        return ()
    edge = ranked[0].similarity - planner_sector
    sector = [subject for subject in ranked if subject.similarity >= edge]
    planned = sector if len(sector) >= planner_min_subjects else ranked[:planner_min_subjects]
    return tuple(planned[:max_subjects])
