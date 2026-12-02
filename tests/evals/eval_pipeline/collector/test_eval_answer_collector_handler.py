"""Tests of EvalAnswerCollectorHandler."""

import pytest

from evals.eval_pipeline.collector.eval_answer_collector_handler import EvalAnswerCollectorHandler


def test_eval_answer_collector_handler_returns_its_one_final_message(create_cited_answer):
    collector = EvalAnswerCollectorHandler()
    message = create_cited_answer()
    collector.handle(message)
    assert collector.finish() is message
    assert collector.name == "eval-answer"


@pytest.mark.parametrize("count", [0, 2])
def test_eval_answer_collector_handler_refuses_another_number_of_messages(create_cited_answer, count):
    collector = EvalAnswerCollectorHandler()
    for _ in range(count):
        collector.handle(create_cited_answer())
    with pytest.raises(ValueError, match=f"{count} final messages"):
        collector.finish()
