"""OpenAIQueryEmbeddingStrategy, the vector of a search query computed by the OpenAI embedding model of [embedding]."""

from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.settings import Embedding


class OpenAIQueryEmbeddingStrategy(QueryEmbeddingStrategy):
    """Asks the embedding model of [embedding] for the vector of one text per request.

    The request is the one OpenAIEmbeddingStrategy of ingest sends for a chunk, the model and
    `input=[text]` and no other parameter (design D2), so a question and a chunk get vectors of
    the same model and form. A change to one request has to be made to the other.
    """

    def __init__(self, embedding_settings: Embedding, openai_client: OpenAIClient) -> None:
        self._embedding_settings = embedding_settings
        self._openai_client = openai_client

    def embed(self, text: str) -> tuple[float, ...]:
        response = self._openai_client.embeddings.create(model=self._embedding_settings.model, input=[text])
        return tuple(response.data[0].embedding)
