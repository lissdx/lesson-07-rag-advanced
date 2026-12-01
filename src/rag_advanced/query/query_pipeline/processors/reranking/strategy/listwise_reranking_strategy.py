"""ListwiseRerankingStrategy, a reranking of all candidates in one OpenAI call with structured output (design D10)."""

from collections.abc import Sequence
from typing import Literal

from openai import OpenAI as OpenAIClient
from pydantic import create_model

from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.settings import QueryReranking


class ListwiseRerankingStrategy(RerankingStrategy):
    """Gives the reranking model of [query.reranking] every candidate under a short id, `p1` to `pN`.

    The schema of the answer lists those ids as an enum, built for each call, so the
    model can name no other passage; the ids it names are turned back into chunk ids.
    """

    def __init__(self, query_reranking_settings: QueryReranking, openai_client: OpenAIClient) -> None:
        self._query_reranking_settings = query_reranking_settings
        self._openai_client = openai_client

    def rerank(self, question: str, candidates: Sequence[FoundChunk], top_k: int) -> tuple[str, ...]:
        settings = self._query_reranking_settings
        chunk_ids_by_passage_id = {f"p{number}": chunk.chunk_id for number, chunk in enumerate(candidates, start=1)}
        ranked_passages = create_model(
            "RankedPassages",
            passage_ids=(list[Literal[tuple(chunk_ids_by_passage_id)]], ...),
        )
        passages = "\n\n".join(
            f"[{passage_id}] {chunk.source}\n{chunk.text}"
            for passage_id, chunk in zip(chunk_ids_by_passage_id, candidates, strict=True)
        )
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Question:\n{question}\n\n{passages}\n\nReturn the ids of at most {top_k} passages.",
            text_format=ranked_passages,
        )
        if response.output_parsed is None:  # the model refused
            return ()
        return tuple(chunk_ids_by_passage_id[passage_id] for passage_id in response.output_parsed.passage_ids)
