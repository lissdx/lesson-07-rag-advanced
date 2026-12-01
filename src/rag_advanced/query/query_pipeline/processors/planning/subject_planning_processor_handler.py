"""SubjectPlanningProcessorHandler, which plans the subjects of each search query; its filter fails open."""

from yapypl import ProcessorHandler

from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import (
    PlannedQuestionMessage,
    PlannedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage
from rag_advanced.settings import QueryDefaults, Subjects

_ALL_SUBJECTS = "all"


class SubjectPlanningProcessorHandler(ProcessorHandler[QuestionMessage, PlannedQuestionMessage]):
    """Plans each search query; an answer that is empty or breaks the rules leaves it without a subject filter."""

    def __init__(
        self,
        query_defaults_settings: QueryDefaults,
        subjects_settings: Subjects,
        subject_planning_strategy: SubjectPlanningStrategy,
    ) -> None:
        super().__init__(name="subject-planning", description="picks the subjects of each search query")
        self._subject_names = frozenset(subjects_settings.names)
        planner_max_subjects = query_defaults_settings.planner_max_subjects
        self._max_subjects = (
            len(subjects_settings.names) if planner_max_subjects == _ALL_SUBJECTS else planner_max_subjects
        )
        self._subject_planning_strategy = subject_planning_strategy

    def handle(self, message: QuestionMessage) -> PlannedQuestionMessage:
        search_queries = tuple(self._planned(text) for text in message.search_queries)
        return PlannedQuestionMessage(metadata=message.metadata, rewriting=message.rewriting, search_queries=search_queries)

    def _planned(self, text: str) -> PlannedSearchQuery:
        answer = tuple(self._subject_planning_strategy.plan(text, self._max_subjects))
        if not answer:
            return PlannedSearchQuery(text=text, subjects=(), no_subjects_reason="the planner picked no subject")
        valid = (
            len(answer) <= self._max_subjects
            and len(set(answer)) == len(answer)
            and all(name in self._subject_names for name in answer)
        )
        if not valid:
            reason = (
                f"the planner returned {answer!r}; "
                f"expected different names of [subjects], at most {self._max_subjects}"
            )
            return PlannedSearchQuery(text=text, subjects=(), no_subjects_reason=reason)
        return PlannedSearchQuery(text=text, subjects=answer, no_subjects_reason=None)
