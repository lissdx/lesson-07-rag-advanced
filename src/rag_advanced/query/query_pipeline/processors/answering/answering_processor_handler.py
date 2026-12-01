"""AnsweringProcessorHandler, which answers the original question from the kept chunks."""

from yapypl import ProcessorHandler

from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.shared.messages.answer_message import AnswerMessage
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankedChunksMessage


class AnsweringProcessorHandler(ProcessorHandler[RerankedChunksMessage, AnswerMessage]):
    """Asks its strategy for the answer to the original question, from the kept chunks in the reranker's order."""

    def __init__(self, answering_strategy: AnsweringStrategy) -> None:
        super().__init__(name="answering", description="answers the original question from the kept chunks")
        self._answering_strategy = answering_strategy

    def handle(self, message: RerankedChunksMessage) -> AnswerMessage:
        answer = self._answering_strategy.answer(message.metadata.question, message.reranking.kept)
        return AnswerMessage(
            metadata=message.metadata,
            rewriting=message.rewriting,
            search_queries=message.search_queries,
            reranking=message.reranking,
            answer=answer,
        )
