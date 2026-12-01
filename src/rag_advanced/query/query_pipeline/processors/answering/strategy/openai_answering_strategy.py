"""OpenAIAnsweringStrategy, the answer written by the OpenAI model of [query.answering]."""

from collections.abc import Sequence

from openai import OpenAI as OpenAIClient

from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.settings import QueryAnswering


class OpenAIAnsweringStrategy(AnsweringStrategy):
    """Gives the answering model the kept chunks, each under a header line naming its source, then the question."""

    def __init__(self, query_answering_settings: QueryAnswering, openai_client: OpenAIClient) -> None:
        self._query_answering_settings = query_answering_settings
        self._openai_client = openai_client

    def answer(self, question: str, kept_chunks: Sequence[FoundChunk]) -> str:
        settings = self._query_answering_settings
        if kept_chunks:
            documents = "\n\n".join(f"Document: {chunk.source}\n{chunk.text}" for chunk in kept_chunks)
        else:
            documents = "Documents: none"
        response = self._openai_client.responses.create(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"{documents}\n\nQuestion: {question}",
        )
        return response.output_text
