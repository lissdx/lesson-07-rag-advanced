"""Tests of SubjectPlanningProcessorHandler, with a stub in place of the subject database."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import FoundSubject
from rag_advanced.query.query_pipeline.processors.planning.subject_planning_processor_handler import (
    NO_SUBJECT_REASON,
    SubjectPlanningProcessorHandler,
    vector_planner_name,
)
from rag_advanced.query.query_pipeline.shared.messages.embedded_question_message import (
    EmbeddedQuestionMessage,
    EmbeddedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import (
    PlannedEmbeddedSearchQuery,
    PlannedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import QueryDefaults, apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How do promotions work?"
QUESTION_VECTOR = (1.0, 0.0)
SUBJECT_COUNT = 9

CAREERS = FoundSubject("careers_titles_and_promotions", 0.47)
PERFORMANCE = FoundSubject("performance_and_feedback", 0.45)
MANAGING = FoundSubject("managing_people", 0.44)
PAY = FoundSubject("pay_and_benefits", 0.30)


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: answers each search with the subjects given for its vector, and records each
    request as (vector, limit)."""

    def __init__(self, answers: dict[tuple[float, ...], Sequence[FoundSubject]]) -> None:
        self.answers = answers
        self.requests: list[tuple[tuple[float, ...], int]] = []

    def search_by_vector(self, vector: Sequence[float], limit: int) -> list[FoundSubject]:
        self.requests.append((tuple(vector), limit))
        return list(self.answers[tuple(vector)])


def embedded_message(*search_queries: EmbeddedSearchQuery) -> EmbeddedQuestionMessage:
    request = {"question": QUESTION, "access_level": "employee"}
    metadata = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS).metadata
    return EmbeddedQuestionMessage(metadata=metadata, rewriting=None, search_queries=search_queries)


def query_defaults(planner_max_subjects="all", planner_sector=0.04, planner_min_subjects=1) -> QueryDefaults:
    """The run parameters of a test; a minimum of 1 by default, under which the planner keeps the sector alone, as
    the planner of stage 8 did."""
    return QueryDefaults(
        search="vector",
        rewriting=False,
        rewriting_max_queries=5,
        planner_max_subjects=planner_max_subjects,
        planner_sector=planner_sector,
        planner_min_subjects=planner_min_subjects,
        retrieve_n=10,
        top_k=3,
    )


def plan(found_subjects, planner_max_subjects="all", planner_sector=0.04, planner_min_subjects=1):
    """Plan the one search query QUESTION, whose search returns `found_subjects`; return its planned search query."""
    database = StubSubjectDatabase({QUESTION_VECTOR: found_subjects})
    handler = SubjectPlanningProcessorHandler(
        query_defaults(planner_max_subjects, planner_sector, planner_min_subjects), database, SUBJECT_COUNT
    )
    (planned,) = handler.handle(embedded_message(EmbeddedSearchQuery(QUESTION, QUESTION_VECTOR))).search_queries
    return planned.search_query


def test_subject_planning_processor_handler_searches_with_each_query_vector_and_the_subject_count():
    database = StubSubjectDatabase({(1.0, 0.0): (CAREERS,), (0.0, 1.0): (PAY,)})
    handler = SubjectPlanningProcessorHandler(query_defaults(), database, SUBJECT_COUNT)
    message = handler.handle(
        embedded_message(
            EmbeddedSearchQuery("promotion cycles", (1.0, 0.0)), EmbeddedSearchQuery("salary bands", (0.0, 1.0))
        )
    )
    assert database.requests == [((1.0, 0.0), SUBJECT_COUNT), ((0.0, 1.0), SUBJECT_COUNT)]
    assert message.search_queries == (
        PlannedEmbeddedSearchQuery(PlannedSearchQuery("promotion cycles", (CAREERS,), None), (1.0, 0.0)),
        PlannedEmbeddedSearchQuery(PlannedSearchQuery("salary bands", (PAY,), None), (0.0, 1.0)),
    )


def test_subject_planning_processor_handler_cuts_the_sector_to_planner_max_subjects():
    planned = plan((MANAGING, CAREERS, PAY, PERFORMANCE), planner_max_subjects=2)
    assert planned.subjects == (CAREERS, PERFORMANCE)


def test_subject_planning_processor_handler_keeps_the_whole_sector_for_all():
    planned = plan((PAY, MANAGING, PERFORMANCE, CAREERS))
    assert planned == PlannedSearchQuery(QUESTION, (CAREERS, PERFORMANCE, MANAGING), None)


def test_subject_planning_processor_handler_keeps_a_sector_of_one():
    planned = plan((CAREERS, FoundSubject("performance_and_feedback", 0.42), PAY))
    assert planned.subjects == (CAREERS,)


def test_subject_planning_processor_handler_keeps_the_subjects_of_the_best_similarity_for_a_sector_of_zero():
    tied = FoundSubject("performance_and_feedback", 0.47)
    planned = plan((PAY, tied, CAREERS, PERFORMANCE), planner_sector=0.0)
    assert planned.subjects == (CAREERS, tied)


def test_subject_planning_processor_handler_keeps_a_subject_exactly_at_the_edge_of_the_sector():
    best, edge, below = FoundSubject("a_best", 0.75), FoundSubject("b_edge", 0.5), FoundSubject("c_below", 0.49)
    planned = plan((below, edge, best), planner_sector=0.25)
    assert planned.subjects == (best, edge)


def test_subject_planning_processor_handler_orders_equal_similarities_by_name():
    later, earlier = FoundSubject("time_off_and_leave", 0.40), FoundSubject("pay_and_benefits", 0.40)
    planned = plan((later, earlier))
    assert planned.subjects == (earlier, later)


def test_subject_planning_processor_handler_gives_the_same_subjects_for_the_same_message():
    database = StubSubjectDatabase({QUESTION_VECTOR: (PAY, MANAGING, PERFORMANCE, CAREERS)})
    handler = SubjectPlanningProcessorHandler(query_defaults(), database, SUBJECT_COUNT)
    message = embedded_message(EmbeddedSearchQuery(QUESTION, QUESTION_VECTOR))
    assert handler.handle(message) == handler.handle(message)


FAR_PERFORMANCE = FoundSubject("performance_and_feedback", 0.40)  # outside the sector of 0.04 around CAREERS
FAR_MANAGING = FoundSubject("managing_people", 0.35)


def test_subject_planning_processor_handler_fills_a_sector_smaller_than_the_minimum_by_similarity():
    planned = plan((PAY, FAR_MANAGING, FAR_PERFORMANCE, CAREERS), planner_min_subjects=3)
    assert planned.subjects == (CAREERS, FAR_PERFORMANCE, FAR_MANAGING)


def test_subject_planning_processor_handler_keeps_a_sector_larger_than_the_minimum_whole():
    hiring = FoundSubject("hiring_and_onboarding", 0.46)
    planned = plan((PAY, hiring, MANAGING, PERFORMANCE, CAREERS), planner_min_subjects=3)
    assert planned.subjects == (CAREERS, hiring, PERFORMANCE, MANAGING)


def test_subject_planning_processor_handler_keeps_a_sector_of_exactly_the_minimum():
    planned = plan((PAY, MANAGING, PERFORMANCE, CAREERS), planner_min_subjects=3)
    assert planned.subjects == (CAREERS, PERFORMANCE, MANAGING)


def test_subject_planning_processor_handler_keeps_every_subject_when_the_search_returns_fewer_than_the_minimum():
    planned = plan((PAY, CAREERS), planner_min_subjects=3)
    assert planned.subjects == (CAREERS, PAY)


def test_subject_planning_processor_handler_fills_equal_similarities_in_the_order_of_their_names():
    later, earlier = FoundSubject("time_off_and_leave", 0.30), FoundSubject("company_culture_and_norms", 0.30)
    planned = plan((later, CAREERS, PAY, earlier), planner_min_subjects=3)
    assert planned.subjects == (CAREERS, earlier, PAY)


def test_subject_planning_processor_handler_keeps_the_minimum_when_it_equals_planner_max_subjects():
    planned = plan((PAY, FAR_PERFORMANCE, CAREERS), planner_max_subjects=2, planner_min_subjects=2)
    assert planned.subjects == (CAREERS, FAR_PERFORMANCE)


def test_subject_planning_processor_handler_keeps_the_sector_alone_for_a_minimum_of_one():
    planned = plan((PAY, FAR_PERFORMANCE, CAREERS), planner_min_subjects=1)
    assert planned.subjects == (CAREERS,)


def test_subject_planning_processor_handler_drops_the_subject_filter_when_no_subject_is_found_whatever_the_minimum():
    planned = plan((), planner_min_subjects=3)
    assert planned == PlannedSearchQuery(QUESTION, (), NO_SUBJECT_REASON)


def test_subject_planning_processor_handler_gives_the_same_filled_subjects_for_the_same_message():
    database = StubSubjectDatabase({QUESTION_VECTOR: (PAY, FAR_PERFORMANCE, CAREERS)})
    handler = SubjectPlanningProcessorHandler(query_defaults(planner_min_subjects=3), database, SUBJECT_COUNT)
    message = embedded_message(EmbeddedSearchQuery(QUESTION, QUESTION_VECTOR))
    first = handler.handle(message)
    assert first == handler.handle(message)
    assert len(first.search_queries[0].search_query.subjects) == 3


def test_subject_planning_processor_handler_drops_the_subject_filter_when_no_subject_is_found():
    planned = plan(())
    assert planned == PlannedSearchQuery(QUESTION, (), NO_SUBJECT_REASON)
    assert NO_SUBJECT_REASON == "the subject collection returned no subject"


def test_subject_planning_processor_handler_keeps_the_metadata_the_rewriting_and_its_name():
    database = StubSubjectDatabase({QUESTION_VECTOR: (CAREERS,)})
    handler = SubjectPlanningProcessorHandler(query_defaults(), database, SUBJECT_COUNT)
    original = embedded_message(EmbeddedSearchQuery(QUESTION, QUESTION_VECTOR))
    message = handler.handle(original)
    assert (message.metadata, message.rewriting) == (original.metadata, original.rewriting)
    assert handler.name == "subject-planning"


@pytest.mark.parametrize(("parameters", "name"), [({}, "vector: NovaOpsSubject, sector 0.04"), ({"planner_sector": 0.06}, "vector: NovaOpsSubject, sector 0.06")])
def test_vector_planner_name_returns_the_method_the_subject_collection_and_the_sector(parameters, name):
    assert vector_planner_name(apply_parameters(SETTINGS, "query", parameters)) == name
