"""Tests of SubjectPlanningProcessorHandler, with a stub in place of the planning strategy."""

from pathlib import Path

import pytest

from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)
from rag_advanced.query.query_pipeline.processors.planning.subject_planning_processor_handler import (
    SubjectPlanningProcessorHandler,
)
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import QueryDefaults, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How do promotions work?"


class StubSubjectPlanningStrategy(SubjectPlanningStrategy):
    """Returns the answer given for each search query and records each request as (search query, max_subjects)."""

    def __init__(self, answers: dict[str, tuple[str, ...]]) -> None:
        self.answers = answers
        self.requests: list[tuple[str, int]] = []

    def plan(self, search_query: str, max_subjects: int) -> tuple[str, ...]:
        self.requests.append((search_query, max_subjects))
        return self.answers[search_query]


def question_message(search_queries: tuple[str, ...] = (QUESTION,)) -> QuestionMessage:
    request = {"question": QUESTION, "access_level": "employee"}
    message = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS)
    return QuestionMessage(metadata=message.metadata, search_queries=search_queries, rewriting=None)


def query_defaults(planner_max_subjects) -> QueryDefaults:
    return QueryDefaults(
        search="vector",
        rewriting=False,
        rewriting_max_queries=5,
        planner_max_subjects=planner_max_subjects,
        retrieve_n=10,
        top_k=3,
    )


def plan(answers, planner_max_subjects="all", search_queries=(QUESTION,)):
    strategy = StubSubjectPlanningStrategy(answers)
    handler = SubjectPlanningProcessorHandler(query_defaults(planner_max_subjects), SETTINGS.subjects, strategy)
    return handler.handle(question_message(search_queries)), strategy


@pytest.mark.parametrize(
    "answer",
    [("careers_titles_and_promotions",), ("performance_and_feedback", "careers_titles_and_promotions")],
    ids=["one", "two-in-the-model-order"],
)
def test_subject_planning_processor_handler_keeps_a_valid_answer(answer):
    message, _ = plan({QUESTION: answer})
    assert message.search_queries == (PlannedSearchQuery(text=QUESTION, subjects=answer, no_subjects_reason=None),)


def test_subject_planning_processor_handler_drops_the_subject_filter_for_no_subject():
    message, _ = plan({QUESTION: ()})
    assert message.search_queries == (
        PlannedSearchQuery(text=QUESTION, subjects=(), no_subjects_reason="the planner picked no subject"),
    )


@pytest.mark.parametrize(
    ("answer", "planner_max_subjects", "reason"),
    [
        (
            ("pay_and_benefits", "pay_and_benefits"),
            "all",
            "the planner returned ('pay_and_benefits', 'pay_and_benefits'); "
            "expected different names of [subjects], at most 9",
        ),
        (
            ("stock_options",),
            "all",
            "the planner returned ('stock_options',); expected different names of [subjects], at most 9",
        ),
        (
            ("pay_and_benefits", "time_off_and_leave", "managing_people"),
            2,
            "the planner returned ('pay_and_benefits', 'time_off_and_leave', 'managing_people'); "
            "expected different names of [subjects], at most 2",
        ),
    ],
    ids=["a-repeated-name", "a-name-outside-the-vocabulary", "too-many-names"],
)
def test_subject_planning_processor_handler_drops_the_subject_filter_for_an_invalid_answer(
    answer, planner_max_subjects, reason
):
    message, _ = plan({QUESTION: answer}, planner_max_subjects)
    assert message.search_queries == (PlannedSearchQuery(text=QUESTION, subjects=(), no_subjects_reason=reason),)


@pytest.mark.parametrize(("planner_max_subjects", "asked"), [("all", 9), (2, 2)])
def test_subject_planning_processor_handler_asks_for_at_most_the_allowed_number(planner_max_subjects, asked):
    _, strategy = plan({QUESTION: ()}, planner_max_subjects)
    assert strategy.requests == [(QUESTION, asked)]


def test_subject_planning_processor_handler_plans_each_search_query():
    answers = {"side job policy": ("company_culture_and_norms",), "laptop return": ("devices_security_and_systems",)}
    message, strategy = plan(answers, search_queries=("side job policy", "laptop return"))
    assert [search_query.text for search_query in message.search_queries] == ["side job policy", "laptop return"]
    assert [search_query.subjects for search_query in message.search_queries] == [
        ("company_culture_and_norms",),
        ("devices_security_and_systems",),
    ]
    assert [text for text, _ in strategy.requests] == ["side job policy", "laptop return"]


def test_subject_planning_processor_handler_keeps_the_metadata_and_the_rewriting():
    original = question_message()
    strategy = StubSubjectPlanningStrategy({QUESTION: ()})
    handler = SubjectPlanningProcessorHandler(query_defaults("all"), SETTINGS.subjects, strategy)
    message = handler.handle(original)
    assert (message.metadata, message.rewriting) == (original.metadata, original.rewriting)
    assert handler.name == "subject-planning"
