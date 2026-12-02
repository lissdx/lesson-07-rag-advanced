"""CompletenessJudge: the share of the question's key facts that the answer states."""

from collections.abc import Sequence

from openai import OpenAIError

from evals.judging.completeness.strategy.completeness_judging_strategy import CompletenessJudgingStrategy
from evals.judging.judge_results import JudgeResult, create_item_judge_result, create_missing_judge_result
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage

_FACT_ID_PREFIX = "f"  # the strategy names the key facts f1 to fN


class CompletenessJudge:
    """Scores an answer against the key facts of its question."""

    def __init__(self, completeness_judging_strategy: CompletenessJudgingStrategy) -> None:
        self._strategy = completeness_judging_strategy

    def judge(self, cited_answer: CitedAnswerMessage, key_facts: Sequence[str]) -> JudgeResult:
        try:
            verdicts = self._strategy.judge(cited_answer.metadata.question, cited_answer.answer, key_facts)
        except OpenAIError as error:
            return create_missing_judge_result(f"OpenAI: {error}")
        if verdicts is None:
            return create_missing_judge_result("the model refused")
        return create_item_judge_result(verdicts, key_facts, _FACT_ID_PREFIX)
