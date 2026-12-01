"""CitationProcessorHandler, which sorts the names the answer cites into sources and unknown citations."""

import re

from yapypl import ProcessorHandler

from rag_advanced.query.query_pipeline.shared.messages.answer_message import AnswerMessage
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage, Citations

# A citation is the text of a pair of square brackets; one pair may hold several names (design D15).
_CITATION = re.compile(r"\[([^\[\]]+)\]")
_NAME_SEPARATOR = re.compile(r"[,;]")


class CitationProcessorHandler(ProcessorHandler[AnswerMessage, CitedAnswerMessage]):
    """Reads every cited name: a source of a kept chunk is a source, every other name an unknown citation."""

    def __init__(self) -> None:
        super().__init__(name="citation", description="sorts the names the answer cites into sources and unknown")

    def handle(self, message: AnswerMessage) -> CitedAnswerMessage:
        kept_sources = {chunk.source for chunk in message.reranking.kept}
        names = dict.fromkeys(
            name.strip()
            for citation in _CITATION.findall(message.answer)
            for name in _NAME_SEPARATOR.split(citation)
            if name.strip()
        )
        citations = Citations(
            sources=tuple(name for name in names if name in kept_sources),
            unknown=tuple(name for name in names if name not in kept_sources),
        )
        return CitedAnswerMessage(
            metadata=message.metadata,
            rewriting=message.rewriting,
            search_queries=message.search_queries,
            reranking=message.reranking,
            answer=message.answer,
            citations=citations,
        )
