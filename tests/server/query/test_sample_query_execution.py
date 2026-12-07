"""Tests of the sample run of the server: its events, their order, its waits and the answer's first line."""

import asyncio

import pytest

from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest, check_query_request
from rag_advanced.server.query import sample_query_execution
from rag_advanced.server.query.sample_query_execution import SampleQueryExecution
from rag_advanced.server.query.schemas import AnswerEvent, NoteEvent, StageEvent, StartEvent
from rag_advanced.settings import Access

ACCESS = Access(employee=("all",), manager=("all", "manager"))
QUESTION = "How do promotions work?"
NOTE = "Demonstration run: the steps and their durations are a sample; no pipeline ran."
STAGES = (
    ("query-embedding", 400),
    ("subject-planning", 300),
    ("retrieval", 500),
    ("reranking", 900),
    ("answering", 1400),
    ("citation", 300),
)
ANSWER_BODY = "\n".join(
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
)
ANSWER_SOURCES = ["handbook/severance.md", "handbook/making-a-career.md"]


def checked_request(question: str = QUESTION, access_level: str = "employee") -> QueryRequest:
    return check_query_request({"question": question, "access_level": access_level}, ACCESS)


def first_line(access_level: str, written_question: str) -> str:
    return (
        "**Demonstration answer:** the server wrote it from sample data; no RAG pipeline ran. "
        f"Access level: `{access_level}`. Question: {written_question}"
    )


def events_of(query_request: QueryRequest) -> list:
    async def collect() -> list:
        return [event async for event in SampleQueryExecution().run(query_request)]

    return asyncio.run(collect())


@pytest.fixture
def waits(monkeypatch) -> list:
    """The waits of the sample run, recorded in place of asyncio's sleep, so that no test waits."""
    log = []

    async def recording_sleep(seconds: float) -> None:
        log.append(("wait", seconds))

    monkeypatch.setattr(sample_query_execution, "sleep", recording_sleep)
    return log


def test_sample_query_execution_run_yields_the_sample_run_in_order(waits):
    assert events_of(checked_request()) == [
        StartEvent(question=QUESTION, access_level="employee"),
        NoteEvent(text=NOTE),
        *(StageEvent(name=name, duration_ms=duration_ms) for name, duration_ms in STAGES),
        AnswerEvent(
            text=f"{first_line('employee', r'How do promotions work\?')}\n\n{ANSWER_BODY}",
            sources=ANSWER_SOURCES,
        ),
    ]


def test_sample_query_execution_run_waits_each_duration_before_its_stage(waits):
    async def collect() -> None:
        async for event in SampleQueryExecution().run(checked_request(access_level="manager")):
            waits.append((event.type, getattr(event, "name", None)))

    asyncio.run(collect())

    expected = [("start", None), ("note", None)]
    for name, duration_ms in STAGES:
        expected += [("wait", duration_ms / 1000), ("stage", name)]
    expected.append(("answer", None))
    assert waits == expected


def test_sample_query_execution_run_writes_the_question_as_typed_in_the_first_line(waits):
    question = "  What is **bold**\nand <b>this</b>?  "

    answer = events_of(checked_request(question=question, access_level="manager"))[-1]

    assert answer.text.split("\n\n")[0] == first_line("manager", r"What is \*\*bold\*\* and \<b\>this\<\/b\>\?")
    assert events_of(checked_request(question=question, access_level="manager"))[0] == StartEvent(
        question=question, access_level="manager"
    )


def test_sample_query_execution_run_yields_the_same_run_for_the_same_request(waits):
    assert events_of(checked_request()) == events_of(checked_request())
