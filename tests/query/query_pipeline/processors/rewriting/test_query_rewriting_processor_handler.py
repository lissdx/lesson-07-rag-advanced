"""Tests of QueryRewritingProcessorHandler, with a stub in place of the rewriting strategy."""

from pathlib import Path

import pytest

from rag_advanced.query.query_pipeline.processors.rewriting.query_rewriting_processor_handler import (
    QueryRewritingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import QueryDefaults, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
QUESTION = "Can I take a part-time job at another software company, and how long do I have to return my laptop?"


class StubQueryRewritingStrategy(QueryRewritingStrategy):
    """Returns the given answer and records each request as (question, max_queries)."""

    def __init__(self, answer: tuple[str, ...]) -> None:
        self.answer = answer
        self.requests: list[tuple[str, int]] = []

    def rewrite(self, question: str, max_queries: int) -> tuple[str, ...]:
        self.requests.append((question, max_queries))
        return self.answer


def question_message() -> QuestionMessage:
    settings = load_settings(REPOSITORY_ROOT)
    request = {"question": QUESTION, "access_level": "employee"}
    return create_question_message(check_query_request(request, settings.access), settings)


def query_defaults(rewriting_max_queries: int) -> QueryDefaults:
    return QueryDefaults(
        search="vector",
        rewriting=True,
        rewriting_max_queries=rewriting_max_queries,
        planner_max_subjects="all",
        planner_sector=0.04,
        planner_min_subjects=2,
        retrieve_n=10,
        top_k=3,
    )


def rewrite(answer: tuple[str, ...], rewriting_max_queries: int = 5) -> tuple[QuestionMessage, StubQueryRewritingStrategy]:
    strategy = StubQueryRewritingStrategy(answer)
    handler = QueryRewritingProcessorHandler(query_defaults(rewriting_max_queries), strategy)
    return handler.handle(question_message()), strategy


def test_query_rewriting_processor_handler_passes_the_original_question_and_the_limit():
    _, strategy = rewrite(("part-time job at a software company",), rewriting_max_queries=4)
    assert strategy.requests == [(QUESTION, 4)]


@pytest.mark.parametrize(
    "answer",
    [("part-time job at a software company",), ("part-time job at a software company", "laptop return deadline")],
    ids=["one", "two"],
)
def test_query_rewriting_processor_handler_keeps_a_clean_answer_without_a_repair(answer):
    message, _ = rewrite(answer)
    assert message.search_queries == answer
    assert message.rewriting.returned == answer
    assert message.rewriting.kept == answer
    assert message.rewriting.repairs == ()


def test_query_rewriting_processor_handler_strips_the_search_queries():
    message, _ = rewrite(("  laptop return deadline \n",))
    assert message.search_queries == ("laptop return deadline",)
    assert message.rewriting.returned == ("  laptop return deadline \n",)


def test_query_rewriting_processor_handler_drops_empty_search_queries():
    message, _ = rewrite(("side job policy", "", "   ", "laptop return"))
    assert message.search_queries == ("side job policy", "laptop return")
    assert message.rewriting.repairs == ("rewriting: dropped 2 empty search queries",)


def test_query_rewriting_processor_handler_names_one_dropped_search_query():
    message, _ = rewrite(("side job policy", ""))
    assert message.rewriting.repairs == ("rewriting: dropped 1 empty search query",)


def test_query_rewriting_processor_handler_keeps_the_first_of_too_many_search_queries():
    message, _ = rewrite(("a", "b", "c", "d"), rewriting_max_queries=2)
    assert message.search_queries == ("a", "b")
    assert message.rewriting.repairs == ("rewriting: kept the first 2 of 4 search queries",)


def test_query_rewriting_processor_handler_keeps_the_original_question_for_no_search_query():
    message, _ = rewrite(())
    assert message.search_queries == (QUESTION,)
    assert message.rewriting.kept == (QUESTION,)
    assert message.rewriting.repairs == ("rewriting: the model returned no search query; kept the original question",)


def test_query_rewriting_processor_handler_keeps_the_original_question_for_only_empty_search_queries():
    message, _ = rewrite(("", " "))
    assert message.search_queries == (QUESTION,)
    assert message.rewriting.repairs == (
        "rewriting: dropped 2 empty search queries",
        "rewriting: no search query is left; kept the original question",
    )


def test_query_rewriting_processor_handler_keeps_the_metadata():
    original = question_message()
    strategy = StubQueryRewritingStrategy(("laptop return deadline",))
    message = QueryRewritingProcessorHandler(query_defaults(5), strategy).handle(original)
    assert message.metadata == original.metadata
    assert QueryRewritingProcessorHandler(query_defaults(5), strategy).name == "query-rewriting"
