"""OpenAIEmbeddingStrategy, the vectors computed by the OpenAI embedding model of [embedding]."""

from openai import OpenAI as OpenAIClient

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.settings import Embedding


class OpenAIEmbeddingStrategy(EmbeddingStrategy):
    """Asks the embedding model of [embedding] for the vector of one text per request."""

    def __init__(self, embedding_settings: Embedding, openai_client: OpenAIClient) -> None:
        self._embedding_settings = embedding_settings
        self._openai_client = openai_client

    def embed(self, text: str) -> tuple[float, ...]:
        response = self._openai_client.embeddings.create(model=self._embedding_settings.model, input=[text])
        return tuple(response.data[0].embedding)
