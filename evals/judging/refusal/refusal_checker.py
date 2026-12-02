"""RefusalChecker: whether the answer to a refusal question declines to answer, decided by a model, not a word list."""

from openai import OpenAIError

from evals.judging.judge_results import RefusalResult
from evals.judging.refusal.strategy.refusal_checking_strategy import RefusalCheckingStrategy
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage


class RefusalChecker:
    """Checks one answer; a failed call or a refusal of the model leaves the verdict missing, with the reason."""

    def __init__(self, refusal_checking_strategy: RefusalCheckingStrategy) -> None:
        self._strategy = refusal_checking_strategy

    def check(self, cited_answer: CitedAnswerMessage) -> RefusalResult:
        try:
            verdict = self._strategy.check(cited_answer.metadata.question, cited_answer.answer)
        except OpenAIError as error:
            return RefusalResult(refused=None, reason=None, missing_reason=f"OpenAI: {error}")
        if verdict is None:
            return RefusalResult(refused=None, reason=None, missing_reason="the model refused")
        return RefusalResult(refused=verdict.declines, reason=verdict.reason, missing_reason=None)
