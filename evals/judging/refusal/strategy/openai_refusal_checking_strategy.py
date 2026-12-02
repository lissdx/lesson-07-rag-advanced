"""OpenAIRefusalCheckingStrategy: one OpenAI call with structured output, whether an answer declines and why."""

from openai import OpenAI as OpenAIClient
from pydantic import BaseModel

from evals.judging.refusal.strategy.refusal_checking_strategy import RefusalCheckingStrategy
from evals.judging.verdicts import RefusalVerdict
from rag_advanced.settings import EvalsRefusal


class _Refusal(BaseModel):
    declines: bool
    reason: str


class OpenAIRefusalCheckingStrategy(RefusalCheckingStrategy):
    """Gives the model of [evals.refusal] the question and the answer."""

    def __init__(self, evals_refusal_settings: EvalsRefusal, openai_client: OpenAIClient) -> None:
        self._evals_refusal_settings = evals_refusal_settings
        self._openai_client = openai_client

    def check(self, question: str, answer: str) -> RefusalVerdict | None:
        settings = self._evals_refusal_settings
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Question:\n{question}\n\nAnswer:\n{answer}",
            text_format=_Refusal,
        )
        if response.output_parsed is None:  # the model refused
            return None
        return RefusalVerdict(response.output_parsed.declines, response.output_parsed.reason)
