"""The boundary between the transport of the server and what runs a query."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest
from rag_advanced.server.query.schemas import QueryRunEvent


class QueryExecution(ABC):
    """Runs one checked request and reports its run as events.

    The router passes each accepted request to one query execution and streams what it
    yields. In UI stage 5 the execution is the sample run. In UI stage 6 the query pipeline
    takes the sample run's place behind QueryExecution, and the events and the page do not
    change.
    """

    @abstractmethod
    def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        """Yield the run's events in order: the start, the note, each stage as it ends, the answer.

        Raise when the run fails; the router turns the exception into the error event.
        """
