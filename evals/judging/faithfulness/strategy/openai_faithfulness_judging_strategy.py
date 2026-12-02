"""OpenAIFaithfulnessJudgingStrategy: one OpenAI call with structured output, the claims of an answer and their support."""

from collections.abc import Sequence

from openai import OpenAI as OpenAIClient
from pydantic import BaseModel

from evals.judging.faithfulness.strategy.faithfulness_judging_strategy import FaithfulnessJudgingStrategy
from evals.judging.verdicts import ClaimVerdict
from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.settings import EvalsFaithfulness


class _Claim(BaseModel):
    claim: str
    supported: bool


class _Claims(BaseModel):
    claims: list[_Claim]


class OpenAIFaithfulnessJudgingStrategy(FaithfulnessJudgingStrategy):
    """Gives the model of [evals.faithfulness] the kept chunks under their sources, then the answer."""

    def __init__(self, evals_faithfulness_settings: EvalsFaithfulness, openai_client: OpenAIClient) -> None:
        self._evals_faithfulness_settings = evals_faithfulness_settings
        self._openai_client = openai_client

    def judge(self, answer: str, kept_chunks: Sequence[FoundChunk]) -> tuple[ClaimVerdict, ...] | None:
        settings = self._evals_faithfulness_settings
        documents = "\n\n".join(f"Document: {chunk.source}\n{chunk.text}" for chunk in kept_chunks) or "Documents: none"
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"{documents}\n\nAnswer:\n{answer}",
            text_format=_Claims,
        )
        if response.output_parsed is None:  # the model refused
            return None
        return tuple(ClaimVerdict(item.claim, item.supported) for item in response.output_parsed.claims)
