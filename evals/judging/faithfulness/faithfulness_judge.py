"""FaithfulnessJudge: the share of the answer's claims that the kept chunks support."""

from openai import OpenAIError

from evals.judging.faithfulness.strategy.faithfulness_judging_strategy import FaithfulnessJudgingStrategy
from evals.judging.judge_results import JudgeResult, create_missing_judge_result
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage


class FaithfulnessJudge:
    """Scores an answer by the claims its strategy finds; an answer with no claim scores 1."""

    def __init__(self, faithfulness_judging_strategy: FaithfulnessJudgingStrategy) -> None:
        self._strategy = faithfulness_judging_strategy

    def judge(self, cited_answer: CitedAnswerMessage) -> JudgeResult:
        try:
            verdicts = self._strategy.judge(cited_answer.answer, cited_answer.reranking.kept)
        except OpenAIError as error:
            return create_missing_judge_result(f"OpenAI: {error}")
        if verdicts is None:
            return create_missing_judge_result("the model refused")
        unsupported = tuple(verdict.claim for verdict in verdicts if not verdict.supported)
        score = (len(verdicts) - len(unsupported)) / len(verdicts) if verdicts else 1.0
        return JudgeResult(score=score, missing_reason=None, item_count=len(verdicts), failed_items=unsupported)
