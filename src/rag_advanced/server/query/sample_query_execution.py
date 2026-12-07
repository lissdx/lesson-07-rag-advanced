"""The sample run of the server: the run of UI stage 4, played from SAMPLE_RUN, its one record.

No model, no Weaviate and no pipeline: it reports the request's start, the note, each stage
after a wait as long as its duration, then the sample answer. In UI stage 6 the query
pipeline takes the sample run's place behind QueryExecution, and the events and the page do
not change.
"""

import re
from asyncio import sleep
from collections.abc import AsyncIterator
from dataclasses import dataclass

from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest
from rag_advanced.server.query.query_execution import QueryExecution
from rag_advanced.server.query.schemas import AnswerEvent, NoteEvent, QueryRunEvent, StageEvent, StartEvent

# Every ASCII punctuation mark, which Markdown may read as markup: the rule of literalMarkdown of UI stage 4.
_ASCII_PUNCTUATION = re.compile(r"[!-/:-@\[-`{-~]")


@dataclass(frozen=True)
class SampleRun:
    note: str
    stages: tuple[StageEvent, ...]
    answer_body: str
    answer_sources: tuple[str, ...]


SAMPLE_RUN = SampleRun(
    note="Demonstration run: the steps and their durations are a sample; no pipeline ran.",
    stages=(
        StageEvent(name="query-embedding", duration_ms=400),
        StageEvent(name="subject-planning", duration_ms=300),
        StageEvent(name="retrieval", duration_ms=500),
        StageEvent(name="reranking", duration_ms=900),
        StageEvent(name="answering", duration_ms=1400),
        StageEvent(name="citation", duration_ms=300),
    ),
    answer_body="\n".join(
        (
            "A real answer states each fact with the document it came from, as this sample does.",
            "",
            "**Severance** follows a formula [handbook/severance.md]:",
            "",
            "- 4 weeks of base pay [handbook/severance.md];",
            "- 2 more weeks for each completed year of service [handbook/severance.md];",
            "- at most 16 weeks in total [handbook/severance.md].",
            "",
            "How a promotion is decided is described in the career guide [handbook/making-a-career.md].",
        )
    ),
    answer_sources=("handbook/severance.md", "handbook/making-a-career.md"),
)


class SampleQueryExecution(QueryExecution):
    """Plays SAMPLE_RUN for a checked request."""

    async def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        yield StartEvent(question=query_request.question, access_level=query_request.access_level)
        yield NoteEvent(text=SAMPLE_RUN.note)
        for stage in SAMPLE_RUN.stages:
            await sleep(stage.duration_ms / 1000)
            yield stage
        yield AnswerEvent(
            text=f"{demonstration_line(query_request)}\n\n{SAMPLE_RUN.answer_body}",
            sources=list(SAMPLE_RUN.answer_sources),
        )


def demonstration_line(query_request: QueryRequest) -> str:
    """The answer's first line: who wrote it, that no pipeline ran, the access level and the question."""
    return (
        "**Demonstration answer:** the server wrote it from sample data; no RAG pipeline ran. "
        f"Access level: `{query_request.access_level}`. Question: {literal_markdown(query_request.question)}"
    )


def literal_markdown(text: str) -> str:
    """The text with its line breaks as spaces and every ASCII punctuation mark escaped, so Markdown shows it as typed."""
    return _ASCII_PUNCTUATION.sub(r"\\\g<0>", " ".join(text.split()))
