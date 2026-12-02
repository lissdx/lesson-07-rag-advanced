"""Tests of CompletenessJudge with stub strategies: the score per key fact, and each missing score."""

import openai

from evals.judging.completeness.completeness_judge import CompletenessJudge
from evals.judging.completeness.strategy.completeness_judging_strategy import CompletenessJudgingStrategy
from evals.judging.verdicts import ItemVerdict

KEY_FACTS = ("The base is 4 weeks of pay", "2 weeks are added per completed year", "The cap is 16 weeks")


class StubCompletenessJudgingStrategy(CompletenessJudgingStrategy):
    """Returns the given verdicts and records what it was given in `requests`."""

    def __init__(self, verdicts: tuple[ItemVerdict, ...] | None) -> None:
        self.verdicts = verdicts
        self.requests: list[tuple] = []

    def judge(self, question, answer, key_facts):
        self.requests.append((question, answer, tuple(key_facts)))
        return self.verdicts


class FailingCompletenessJudgingStrategy(CompletenessJudgingStrategy):
    def judge(self, question, answer, key_facts):
        raise openai.OpenAIError("the connection to OpenAI was lost")


def test_completeness_judge_scores_the_share_of_stated_key_facts(create_cited_answer):
    strategy = StubCompletenessJudgingStrategy((ItemVerdict(2, False), ItemVerdict(0, True), ItemVerdict(1, True)))
    message = create_cited_answer()
    result = CompletenessJudge(strategy).judge(message, KEY_FACTS)
    assert result.score == 2 / 3
    assert result.item_count == 3
    assert result.failed_items == ("The cap is 16 weeks",)
    assert strategy.requests == [(message.metadata.question, message.answer, KEY_FACTS)]


def test_completeness_judge_keeps_the_first_of_repeated_verdicts(create_cited_answer):
    verdicts = (ItemVerdict(0, False), ItemVerdict(0, True), ItemVerdict(1, True), ItemVerdict(2, True))
    result = CompletenessJudge(StubCompletenessJudgingStrategy(verdicts)).judge(create_cited_answer(), KEY_FACTS)
    assert result.failed_items == ("The base is 4 weeks of pay",)


def test_completeness_judge_leaves_the_score_missing_for_a_fact_without_a_verdict(create_cited_answer):
    strategy = StubCompletenessJudgingStrategy((ItemVerdict(0, True), ItemVerdict(2, True)))
    result = CompletenessJudge(strategy).judge(create_cited_answer(), KEY_FACTS)
    assert (result.score, result.missing_reason) == (None, "no verdict for f2")


def test_completeness_judge_leaves_the_score_missing_when_the_model_refused(create_cited_answer):
    result = CompletenessJudge(StubCompletenessJudgingStrategy(None)).judge(create_cited_answer(), KEY_FACTS)
    assert (result.score, result.missing_reason) == (None, "the model refused")


def test_completeness_judge_leaves_the_score_missing_when_the_model_call_fails(create_cited_answer):
    result = CompletenessJudge(FailingCompletenessJudgingStrategy()).judge(create_cited_answer(), KEY_FACTS)
    assert (result.score, result.missing_reason) == (None, "OpenAI: the connection to OpenAI was lost")
