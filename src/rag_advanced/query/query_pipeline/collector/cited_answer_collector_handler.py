"""CitedAnswerCollectorHandler, which keeps the final messages of a run."""

from yapypl import CollectorHandler

from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage


class CitedAnswerCollectorHandler(CollectorHandler[CitedAnswerMessage, tuple[CitedAnswerMessage, ...]]):
    """Keeps every final message and returns them in their order."""

    def __init__(self) -> None:
        super().__init__(name="cited-answers", description="keeps the final messages of the run")
        self._cited_answers: list[CitedAnswerMessage] = []

    def handle(self, message: CitedAnswerMessage) -> None:
        self._cited_answers.append(message)

    def finish(self) -> tuple[CitedAnswerMessage, ...]:
        return tuple(self._cited_answers)
