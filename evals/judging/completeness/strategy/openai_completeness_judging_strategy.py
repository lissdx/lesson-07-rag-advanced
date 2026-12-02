"""OpenAICompletenessJudgingStrategy: one OpenAI call with structured output, a verdict per key fact (design D7)."""

from collections.abc import Sequence
from typing import Literal

from openai import OpenAI as OpenAIClient
from pydantic import create_model

from evals.judging.completeness.strategy.completeness_judging_strategy import CompletenessJudgingStrategy
from evals.judging.verdicts import ItemVerdict
from rag_advanced.settings import EvalsCompleteness


class OpenAICompletenessJudgingStrategy(CompletenessJudgingStrategy):
    """Gives the model of [evals.completeness] the question, the answer and the key facts under ids `f1` to `fN`.

    The schema lists those ids as an enum, built for each call; the ids the model
    names are turned back into positions.
    """

    def __init__(self, evals_completeness_settings: EvalsCompleteness, openai_client: OpenAIClient) -> None:
        self._evals_completeness_settings = evals_completeness_settings
        self._openai_client = openai_client

    def judge(self, question: str, answer: str, key_facts: Sequence[str]) -> tuple[ItemVerdict, ...] | None:
        settings = self._evals_completeness_settings
        fact_ids = tuple(f"f{number}" for number in range(1, len(key_facts) + 1))
        fact_verdict = create_model("FactVerdict", fact_id=(Literal[fact_ids], ...), stated=(bool, ...))
        fact_verdicts = create_model("FactVerdicts", verdicts=(list[fact_verdict], ...))
        facts = "\n".join(f"[{fact_id}] {fact}" for fact_id, fact in zip(fact_ids, key_facts, strict=True))
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Question:\n{question}\n\nAnswer:\n{answer}\n\nKey facts:\n{facts}",
            text_format=fact_verdicts,
        )
        if response.output_parsed is None:  # the model refused
            return None
        return tuple(
            ItemVerdict(position=fact_ids.index(item.fact_id), holds=item.stated)
            for item in response.output_parsed.verdicts
        )
