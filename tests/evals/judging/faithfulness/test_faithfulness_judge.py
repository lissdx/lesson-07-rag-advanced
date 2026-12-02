"""Tests of FaithfulnessJudge with stub strategies: the score from the verdicts, and each missing score."""

import openai

from evals.judging.faithfulness.faithfulness_judge import FaithfulnessJudge
from evals.judging.faithfulness.strategy.faithfulness_judging_strategy import FaithfulnessJudgingStrategy
from evals.judging.verdicts import ClaimVerdict


class StubFaithfulnessJudgingStrategy(FaithfulnessJudgingStrategy):
    """Returns the given verdicts and records what it was given in `requests`."""

    def __init__(self, verdicts: tuple[ClaimVerdict, ...] | None) -> None:
        self.verdicts = verdicts
        self.requests: list[tuple] = []

    def judge(self, answer, kept_chunks):
        self.requests.append((answer, tuple(kept_chunks)))
        return self.verdicts


class FailingFaithfulnessJudgingStrategy(FaithfulnessJudgingStrategy):
    def judge(self, answer, kept_chunks):
        raise openai.OpenAIError("the connection to OpenAI was lost")


def test_faithfulness_judge_scores_the_share_of_supported_claims(create_cited_answer):
    verdicts = (
        ClaimVerdict("Severance starts at 4 weeks.", True),
        ClaimVerdict("Severance is paid in cash.", False),
        ClaimVerdict("2 weeks are added per year.", True),
        ClaimVerdict("The cap is 16 weeks.", True),
    )
    strategy = StubFaithfulnessJudgingStrategy(verdicts)
    message = create_cited_answer()
    result = FaithfulnessJudge(strategy).judge(message)
    assert result.score == 0.75
    assert result.missing_reason is None
    assert result.item_count == 4
    assert result.failed_items == ("Severance is paid in cash.",)
    assert strategy.requests == [(message.answer, message.reranking.kept)]


def test_faithfulness_judge_scores_an_answer_with_no_claim_one(create_cited_answer):
    result = FaithfulnessJudge(StubFaithfulnessJudgingStrategy(())).judge(create_cited_answer())
    assert (result.score, result.item_count, result.failed_items) == (1.0, 0, ())


def test_faithfulness_judge_leaves_the_score_missing_when_the_model_refused(create_cited_answer):
    result = FaithfulnessJudge(StubFaithfulnessJudgingStrategy(None)).judge(create_cited_answer())
    assert (result.score, result.missing_reason) == (None, "the model refused")


def test_faithfulness_judge_leaves_the_score_missing_when_the_model_call_fails(create_cited_answer):
    result = FaithfulnessJudge(FailingFaithfulnessJudgingStrategy()).judge(create_cited_answer())
    assert (result.score, result.missing_reason) == (None, "OpenAI: the connection to OpenAI was lost")
