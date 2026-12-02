"""ContextRelevanceJudge: the share of the kept chunks that help answer the original question."""

from openai import OpenAIError

from evals.judging.context_relevance.strategy.context_relevance_judging_strategy import (
    ContextRelevanceJudgingStrategy,
)
from evals.judging.judge_results import JudgeResult, create_item_judge_result, create_missing_judge_result
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage

_CHUNK_ID_PREFIX = "c"  # the strategy names the kept chunks c1 to cN


class ContextRelevanceJudge:
    """Scores the kept chunks of an answer; with no kept chunk the score is 0 and no model is called."""

    def __init__(self, context_relevance_judging_strategy: ContextRelevanceJudgingStrategy) -> None:
        self._strategy = context_relevance_judging_strategy

    def judge(self, cited_answer: CitedAnswerMessage) -> JudgeResult:
        kept_chunks = cited_answer.reranking.kept
        if not kept_chunks:
            return JudgeResult(score=0.0, missing_reason=None, item_count=0, failed_items=())
        try:
            verdicts = self._strategy.judge(cited_answer.metadata.question, kept_chunks)
        except OpenAIError as error:
            return create_missing_judge_result(f"OpenAI: {error}")
        if verdicts is None:
            return create_missing_judge_result("the model refused")
        return create_item_judge_result(verdicts, [chunk.source for chunk in kept_chunks], _CHUNK_ID_PREFIX)
