"""Tests of ContextRelevanceJudge with stub strategies: the score per kept chunk, and each missing score."""

import openai
import pytest

from evals.judging.context_relevance.context_relevance_judge import ContextRelevanceJudge
from evals.judging.context_relevance.strategy.context_relevance_judging_strategy import (
    ContextRelevanceJudgingStrategy,
)
from evals.judging.verdicts import ItemVerdict

KEPT = ("handbook/severance.md", "handbook/moonlighting.md", "handbook/benefits-and-perks.md")


class StubContextRelevanceJudgingStrategy(ContextRelevanceJudgingStrategy):
    """Returns the given verdicts and records what it was given in `requests`."""

    def __init__(self, verdicts: tuple[ItemVerdict, ...] | None) -> None:
        self.verdicts = verdicts
        self.requests: list[tuple] = []

    def judge(self, question, kept_chunks):
        self.requests.append((question, tuple(kept_chunks)))
        return self.verdicts


class FailingContextRelevanceJudgingStrategy(ContextRelevanceJudgingStrategy):
    def judge(self, question, kept_chunks):
        raise openai.OpenAIError("the connection to OpenAI was lost")


def test_context_relevance_judge_scores_the_share_of_kept_chunks_that_help(create_cited_answer):
    strategy = StubContextRelevanceJudgingStrategy((ItemVerdict(0, True), ItemVerdict(1, False), ItemVerdict(2, True)))
    message = create_cited_answer(kept=KEPT)
    result = ContextRelevanceJudge(strategy).judge(message)
    assert result.score == pytest.approx(2 / 3)
    assert result.item_count == 3
    assert result.failed_items == ("handbook/moonlighting.md",)
    assert strategy.requests == [(message.metadata.question, message.reranking.kept)]


def test_context_relevance_judge_scores_no_kept_chunk_zero_without_a_call(create_cited_answer):
    strategy = StubContextRelevanceJudgingStrategy(())
    result = ContextRelevanceJudge(strategy).judge(create_cited_answer(kept=(), cited=()))
    assert (result.score, result.missing_reason, result.item_count) == (0.0, None, 0)
    assert strategy.requests == []


def test_context_relevance_judge_keeps_the_first_of_repeated_verdicts_and_drops_unknown_positions(create_cited_answer):
    verdicts = (ItemVerdict(0, True), ItemVerdict(0, False), ItemVerdict(1, True), ItemVerdict(7, False))
    message = create_cited_answer(kept=KEPT[:2])
    result = ContextRelevanceJudge(StubContextRelevanceJudgingStrategy(verdicts)).judge(message)
    assert (result.score, result.failed_items) == (1.0, ())


def test_context_relevance_judge_leaves_the_score_missing_for_a_chunk_without_a_verdict(create_cited_answer):
    strategy = StubContextRelevanceJudgingStrategy((ItemVerdict(0, True), ItemVerdict(2, True)))
    result = ContextRelevanceJudge(strategy).judge(create_cited_answer(kept=KEPT))
    assert (result.score, result.missing_reason) == (None, "no verdict for c2")


def test_context_relevance_judge_leaves_the_score_missing_when_the_model_refused(create_cited_answer):
    result = ContextRelevanceJudge(StubContextRelevanceJudgingStrategy(None)).judge(create_cited_answer())
    assert (result.score, result.missing_reason) == (None, "the model refused")


def test_context_relevance_judge_leaves_the_score_missing_when_the_model_call_fails(create_cited_answer):
    result = ContextRelevanceJudge(FailingContextRelevanceJudgingStrategy()).judge(create_cited_answer())
    assert (result.score, result.missing_reason) == (None, "OpenAI: the connection to OpenAI was lost")
