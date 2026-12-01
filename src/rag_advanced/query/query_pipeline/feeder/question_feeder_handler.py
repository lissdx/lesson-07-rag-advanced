"""QuestionFeederHandler, which gives the question messages of a run."""

from collections.abc import Iterator, Sequence

from yapypl import FeederHandler

from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage


class QuestionFeederHandler(FeederHandler[QuestionMessage]):
    """Gives the given question messages, in their order; the command `query` gives one."""

    def __init__(self, question_messages: Sequence[QuestionMessage]) -> None:
        super().__init__(name="questions", description="gives the question messages of the run")
        self._question_messages = tuple(question_messages)

    def produce(self) -> Iterator[QuestionMessage]:
        yield from self._question_messages
