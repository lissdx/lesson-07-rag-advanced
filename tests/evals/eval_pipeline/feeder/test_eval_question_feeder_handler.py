"""Tests of EvalQuestionFeederHandler."""

from pathlib import Path

from evals.eval_pipeline.feeder.eval_question_feeder_handler import EvalQuestionFeederHandler
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[4]


def test_eval_question_feeder_handler_yields_the_message_of_its_request_once():
    settings = load_settings(REPOSITORY_ROOT)
    request = {"id": "SEV_3YR", "question": "How much severance do I get?", "access_level": "employee"}
    query_request = check_query_request(request, settings.access)
    feeder = EvalQuestionFeederHandler(query_request, settings)
    assert list(feeder.produce()) == [create_question_message(query_request, settings)]
    assert feeder.name == "eval-question"
