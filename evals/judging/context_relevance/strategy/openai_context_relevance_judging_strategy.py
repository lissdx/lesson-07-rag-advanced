"""OpenAIContextRelevanceJudgingStrategy: one OpenAI call with structured output, a verdict per kept chunk (design D7)."""

from collections.abc import Sequence
from typing import Literal

from openai import OpenAI as OpenAIClient
from pydantic import create_model

from evals.judging.context_relevance.strategy.context_relevance_judging_strategy import (
    ContextRelevanceJudgingStrategy,
)
from evals.judging.verdicts import ItemVerdict
from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.settings import EvalsContextRelevance


class OpenAIContextRelevanceJudgingStrategy(ContextRelevanceJudgingStrategy):
    """Gives the model of [evals.context_relevance] the question and the kept chunks under short ids, `c1` to `cN`.

    The schema lists those ids as an enum, built for each call; the ids the model
    names are turned back into positions.
    """

    def __init__(self, evals_context_relevance_settings: EvalsContextRelevance, openai_client: OpenAIClient) -> None:
        self._evals_context_relevance_settings = evals_context_relevance_settings
        self._openai_client = openai_client

    def judge(self, question: str, kept_chunks: Sequence[FoundChunk]) -> tuple[ItemVerdict, ...] | None:
        settings = self._evals_context_relevance_settings
        passage_ids = tuple(f"c{number}" for number in range(1, len(kept_chunks) + 1))
        passage_verdict = create_model("PassageVerdict", passage_id=(Literal[passage_ids], ...), helps=(bool, ...))
        passage_verdicts = create_model("PassageVerdicts", verdicts=(list[passage_verdict], ...))
        passages = "\n\n".join(
            f"[{passage_id}] {chunk.source}\n{chunk.text}"
            for passage_id, chunk in zip(passage_ids, kept_chunks, strict=True)
        )
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Question:\n{question}\n\n{passages}",
            text_format=passage_verdicts,
        )
        if response.output_parsed is None:  # the model refused
            return None
        return tuple(
            ItemVerdict(position=passage_ids.index(item.passage_id), holds=item.helps)
            for item in response.output_parsed.verdicts
        )
