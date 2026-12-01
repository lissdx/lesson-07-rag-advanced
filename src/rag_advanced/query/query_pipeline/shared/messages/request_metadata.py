"""RequestMetadata, what every query message carries about its request, and RunDescription, the settings of its run."""

from dataclasses import dataclass

from rag_advanced.db.chunk_database import RecencyRange
from rag_advanced.db.collection_definition import Audience
from rag_advanced.settings import QueryDefaults


@dataclass(frozen=True)
class RunDescription:
    """The run parameters of a run and the model of each of its steps."""

    parameters: QueryDefaults
    models: tuple[tuple[str, str], ...]  # (step, model), in the order of the steps


@dataclass(frozen=True)
class RequestMetadata:
    """The request a message answers: its id, the original question, who asks, the recency range and the run."""

    request_id: str
    question: str
    access_level: str
    groups: tuple[Audience, ...]  # the groups of the access level, from [access]
    recency_range: RecencyRange | None  # None: the request has no recency filter
    run: RunDescription
