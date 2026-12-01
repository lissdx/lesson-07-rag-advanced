"""Tests of QuestionFeederHandler."""

from pathlib import Path

from rag_advanced.query.query_pipeline.feeder.question_feeder_handler import QuestionFeederHandler
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[4]


def question_message(question: str):
    settings = load_settings(REPOSITORY_ROOT)
    request = {"question": question, "access_level": "employee"}
    return create_question_message(check_query_request(request, settings.access), settings)


def test_question_feeder_handler_yields_the_messages_in_their_order():
    messages = (question_message("How do promotions work?"), question_message("Can I take a part-time job?"))
    feeder = QuestionFeederHandler(messages)
    assert tuple(feeder.produce()) == messages
    assert feeder.name == "questions"


def test_question_feeder_handler_yields_nothing_for_no_message():
    assert list(QuestionFeederHandler(()).produce()) == []
