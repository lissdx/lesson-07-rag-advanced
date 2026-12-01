"""OpenAIQueryRewritingStrategy, the query rewriting done by an OpenAI model with structured output."""

from openai import OpenAI as OpenAIClient
from pydantic import BaseModel

from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)
from rag_advanced.settings import QueryRewriting


class SearchQueries(BaseModel):
    """The answer's schema: the search queries. Their number and form are repaired by the handler."""

    search_queries: list[str]


class OpenAIQueryRewritingStrategy(QueryRewritingStrategy):
    """Asks the rewriting model of [query.rewriting] for at most `max_queries` search queries."""

    def __init__(self, query_rewriting_settings: QueryRewriting, openai_client: OpenAIClient) -> None:
        self._query_rewriting_settings = query_rewriting_settings
        self._openai_client = openai_client

    def rewrite(self, question: str, max_queries: int) -> tuple[str, ...]:
        settings = self._query_rewriting_settings
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Return at most {max_queries} search queries.\n\nQuestion:\n{question}",
            text_format=SearchQueries,
        )
        if response.output_parsed is None:  # the model refused
            return ()
        return tuple(response.output_parsed.search_queries)
