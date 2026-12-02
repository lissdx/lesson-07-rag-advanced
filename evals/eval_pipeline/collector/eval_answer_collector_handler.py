"""EvalAnswerCollectorHandler, which keeps the final message of one question."""

from yapypl import CollectorHandler

from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage


class EvalAnswerCollectorHandler(CollectorHandler[CitedAnswerMessage, CitedAnswerMessage]):
    """Keeps the final message of a run over one question and returns it; any other number of messages is an error."""

    def __init__(self) -> None:
        super().__init__(name="eval-answer", description="keeps the final message of one question")
        self._cited_answers: list[CitedAnswerMessage] = []

    def handle(self, message: CitedAnswerMessage) -> None:
        self._cited_answers.append(message)

    def finish(self) -> CitedAnswerMessage:
        if len(self._cited_answers) != 1:
            raise ValueError(f"a run over one question brought {len(self._cited_answers)} final messages, not 1")
        return self._cited_answers[0]
