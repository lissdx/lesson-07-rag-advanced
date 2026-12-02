"""EvalQuestionFeederHandler, which gives the first message of one question of the test set."""

from collections.abc import Iterator

from yapypl import FeederHandler

from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage
from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest, create_question_message
from rag_advanced.settings import Settings


class EvalQuestionFeederHandler(FeederHandler[QuestionMessage]):
    """Gives the one message of a checked request, created by query's own `create_question_message` (design D18)."""

    def __init__(self, query_request: QueryRequest, settings: Settings) -> None:
        super().__init__(name="eval-question", description="gives the first message of one question of the test set")
        self._query_request = query_request
        self._settings = settings

    def produce(self) -> Iterator[QuestionMessage]:
        yield create_question_message(self._query_request, self._settings)
