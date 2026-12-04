"""The command query: answers one request, a question for an access level, from the chunk collection.

    uv run query '{"question": "How do promotions work?", "access_level": "employee"}'
    uv run query '{"question": "...", "access_level": "manager", "updated": {"from": "2025-01-01"},
                   "parameters": {"search": "hybrid", "rewriting": true}}'

It reads only the chunks the access level may read, keeps the passages that
answer the question, and prints a report: the answer with its citations, the
sources, and how they were found. It takes the subjects of each search query
by vector from the subject collection, which it checks before any model call.
It calls OpenAI: the rewriting when it is on, the embedding of each search
query, the reranking and the answer.
"""

import argparse
import json
import sys
import textwrap
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass

import anyio
from openai import OpenAI as OpenAIClient
from openai import OpenAIError
from pydantic import ValidationError
from yapypl import CollectorHandler, FeederHandler, Pipeline, PipelineRunError

from rag_advanced.db.chunk_database import ChunkDatabase, RecencyRange
from rag_advanced.db.collection_definition import CollectionKind, CollectionStateKind, FoundChunk, collection_name_of
from rag_advanced.db.collection_hints import differing_collection_note, empty_collection_hint, missing_collection_hint
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.doctor.main import RUN_WEAVIATE_UP
from rag_advanced.query.query_pipeline.collector.cited_answer_collector_handler import CitedAnswerCollectorHandler
from rag_advanced.query.query_pipeline.feeder.question_feeder_handler import QuestionFeederHandler
from rag_advanced.query.query_pipeline.processors.answering.answering_processor_handler import (
    AnsweringProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy_factory import (
    AnsweringStrategyFactory,
)
from rag_advanced.query.query_pipeline.processors.citation.citation_processor_handler import CitationProcessorHandler
from rag_advanced.query.query_pipeline.processors.planning.subject_planning_processor_handler import (
    SubjectPlanningProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.query_embedding_processor_handler import (
    QueryEmbeddingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy_factory import (
    QueryEmbeddingStrategyFactory,
)
from rag_advanced.query.query_pipeline.processors.reranking.reranking_processor_handler import (
    RerankingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy_factory import (
    RerankingStrategyFactory,
)
from rag_advanced.query.query_pipeline.processors.retrieval.retrieval_processor_handler import (
    RetrievalProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy_factory import (
    RetrievalStrategyFactory,
)
from rag_advanced.query.query_pipeline.processors.rewriting.query_rewriting_processor_handler import (
    QueryRewritingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy_factory import (
    QueryRewritingStrategyFactory,
)
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import RetrievedSearchQuery
from rag_advanced.query.query_pipeline.shared.query_request import (
    AccessSettingsError,
    RequestRefusedError,
    check_access_settings,
    check_query_request,
    create_question_message,
)
from rag_advanced.settings import Settings, apply_parameters, load_secrets, load_settings

PIPELINE_NAME = "query"
_FILL_ENV = "Copy .env.example to .env and fill it in."

# The report (design D12): labels end in a colon; long text is wrapped at 80 characters.
_REPORT_WIDTH = 80
_HEADER_LABEL_WIDTH = 15  # "Access level:  "
_VALUE_INDENT = " " * 17  # the value column of "How it was found"
_CHUNK_START_LENGTH = 70


@dataclass(frozen=True)
class QueryStrategies:
    """The five strategies of a run, one per step that calls a model or searches the chunks."""

    query_rewriting: QueryRewritingStrategy
    query_embedding: QueryEmbeddingStrategy
    retrieval: RetrievalStrategy
    reranking: RerankingStrategy
    answering: AnsweringStrategy


@dataclass(frozen=True)
class CheckedSubjectCollection:
    """The subject collection of a run, checked before any model call, and the number of subjects it holds."""

    subject_database: SubjectDatabase
    subject_count: int


class SubjectCollectionError(Exception):
    """The subject collection cannot be planned from; the message is what to print."""


def main() -> int:
    arguments = _parse_arguments()
    try:
        settings = load_settings()
        check_access_settings(settings.access)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError, AccessSettingsError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    try:
        query_request = check_query_request(_parsed_request(arguments.request), settings.access)
    except RequestRefusedError as error:
        print(error, file=sys.stderr)
        return 1
    try:
        settings = apply_parameters(settings, "query", query_request.parameters)
    except ValidationError as error:
        print(f"parameters: {error}", file=sys.stderr)
        return 1
    try:
        load_secrets(settings.base_dir)
    except (FileNotFoundError, RuntimeError) as error:
        print(f"secrets: {error}\n{_FILL_ENV}", file=sys.stderr)
        return 1
    try:
        with (
            ChunkDatabase(settings.weaviate) as chunk_database,
            SubjectDatabase(settings.weaviate) as subject_database,
        ):
            # query reads the production collections only, so each is both the collection and the production one.
            collection_name = collection_name_of(settings.weaviate, CollectionKind.CHUNKS)
            state = chunk_database.check_collection()
            if state.kind is not CollectionStateKind.MATCHING:
                if state.kind is CollectionStateKind.MISSING:
                    hint = missing_collection_hint(CollectionKind.CHUNKS, collection_name, collection_name)
                else:
                    hint = differing_collection_note(CollectionKind.CHUNKS, collection_name)
                print(f"{state.message}\n{hint}", file=sys.stderr)
                return 1
            if chunk_database.count_chunks() == 0:
                hint = empty_collection_hint(CollectionKind.CHUNKS, collection_name)
                print(f"collection {collection_name} holds no chunk\n{hint}", file=sys.stderr)
                return 1
            try:
                checked_subject_collection = check_subject_collection(
                    subject_database, collection_name_of(settings.weaviate, CollectionKind.SUBJECTS)
                )
            except SubjectCollectionError as error:
                print(error, file=sys.stderr)
                return 1
            with OpenAIClient() as openai_client:
                query_strategies = create_query_strategies(settings, openai_client, chunk_database)
                question_message = create_question_message(query_request, settings)
                pipeline = create_query_pipeline(
                    settings,
                    QuestionFeederHandler((question_message,)),
                    CitedAnswerCollectorHandler(),
                    query_strategies,
                    checked_subject_collection,
                )
                cited_answers = anyio.run(pipeline.run)
    except DatabaseUnavailableError as error:
        print(f"{error}\n{RUN_WEAVIATE_UP}", file=sys.stderr)
        return 1
    except PipelineRunError as error:
        print(_failure_text(error), file=sys.stderr)
        return 1
    print(format_report(cited_answers[0]))
    return 0


def create_query_strategies(
    settings: Settings, openai_client: OpenAIClient, chunk_database: ChunkDatabase
) -> QueryStrategies:
    """Return the five strategies of a run, each from its factory; the eval of stage 4 uses the same."""
    return QueryStrategies(
        query_rewriting=QueryRewritingStrategyFactory.create(settings, openai_client),
        query_embedding=QueryEmbeddingStrategyFactory.create(settings, openai_client),
        retrieval=RetrievalStrategyFactory.create(settings, chunk_database),
        reranking=RerankingStrategyFactory.create(settings, openai_client),
        answering=AnsweringStrategyFactory.create(settings, openai_client),
    )


def check_subject_collection(
    subject_database: SubjectDatabase, production_collection_name: str
) -> CheckedSubjectCollection:
    """Return the checked subject collection; raise SubjectCollectionError when it is missing, differs from the
    subject definition or holds no subject. The eval makes the same check, with the same texts."""
    state = subject_database.check_collection()
    name = state.collection_name
    if state.kind is CollectionStateKind.MISSING:
        hint = missing_collection_hint(CollectionKind.SUBJECTS, name, production_collection_name)
        raise SubjectCollectionError(f"{state.message}\n{hint}")
    if state.kind is CollectionStateKind.DIFFERING:
        raise SubjectCollectionError(f"{state.message}\n{differing_collection_note(CollectionKind.SUBJECTS, name)}")
    subject_count = subject_database.count_subjects()
    if subject_count == 0:
        raise SubjectCollectionError(
            f"subject collection {name} holds no subjects; query takes the subjects of each search query from it\n"
            f"{empty_collection_hint(CollectionKind.SUBJECTS, name)}"
        )
    return CheckedSubjectCollection(subject_database=subject_database, subject_count=subject_count)


def create_query_pipeline[ResultT](
    settings: Settings,
    question_feeder: FeederHandler[QuestionMessage],
    cited_answer_collector: CollectorHandler[CitedAnswerMessage, ResultT],
    query_strategies: QueryStrategies,
    checked_subject_collection: CheckedSubjectCollection,
) -> Pipeline[ResultT]:
    """Return the query pipeline with the given feeder and collector; the rewriting only when it is on. The query
    embedding runs before the planner, which picks the subjects of each search query by its vector."""
    query_defaults = settings.query.defaults
    pipeline = Pipeline(PIPELINE_NAME).add_feeder(question_feeder)
    if query_defaults.rewriting:
        pipeline = pipeline.add_processor(
            QueryRewritingProcessorHandler(query_defaults, query_strategies.query_rewriting)
        )
    return (
        pipeline.add_processor(QueryEmbeddingProcessorHandler(query_strategies.query_embedding))
        .add_processor(
            SubjectPlanningProcessorHandler(
                query_defaults,
                checked_subject_collection.subject_database,
                checked_subject_collection.subject_count,
            )
        )
        .add_processor(RetrievalProcessorHandler(query_defaults, query_strategies.retrieval))
        .add_processor(RerankingProcessorHandler(query_defaults, query_strategies.reranking))
        .add_processor(AnsweringProcessorHandler(query_strategies.answering))
        .add_processor(CitationProcessorHandler())
        .add_collector(cited_answer_collector)
    )


def format_report(cited_answer: CitedAnswerMessage) -> str:
    """The report of one request: Question, Access level, Period; Answer; Sources; How it was found."""
    metadata = cited_answer.metadata
    groups = ", ".join(group.value for group in metadata.groups)
    lines = [
        *_wrapped("Question:".ljust(_HEADER_LABEL_WIDTH), metadata.question, " " * _HEADER_LABEL_WIDTH),
        f"{'Access level:':<{_HEADER_LABEL_WIDTH}}{metadata.access_level} (groups: {groups})",
        f"{'Period:':<{_HEADER_LABEL_WIDTH}}{_period_text(metadata.recency_range)}",
        "",
        "Answer:",
        *_answer_lines(cited_answer.answer),
        "",
        "Sources:",
        *_source_lines(cited_answer),
        "",
        "How it was found:",
        *_found_lines(cited_answer),
    ]
    return "\n".join(lines)


def _period_text(recency_range: RecencyRange | None) -> str:
    if recency_range is None:
        return "none"
    bounds = []
    if recency_range.date_from is not None:
        bounds.append(f"from {recency_range.date_from.isoformat()}")
    if recency_range.date_to is not None:
        bounds.append(f"to {recency_range.date_to.isoformat()}")
    return " ".join(bounds) or "none"


def _answer_lines(answer: str) -> list[str]:
    """The answer as the model wrote it, each paragraph wrapped and indented by two spaces."""
    lines: list[str] = []
    for paragraph in answer.strip().splitlines():
        lines.extend(_wrapped("  ", paragraph, "  ") if paragraph.strip() else [""])
    return lines


def _source_lines(cited_answer: CitedAnswerMessage) -> list[str]:
    """Each cited source of a kept chunk, in the order of its first kept chunk, with the start of each of its chunks."""
    kept = cited_answer.reranking.kept
    cited = set(cited_answer.citations.sources)
    sources = list(dict.fromkeys(chunk.source for chunk in kept if chunk.source in cited))
    lines: list[str] = []
    if not sources:
        lines.append("  none")
    width = max((len(source) for source in sources), default=0)
    for number, source in enumerate(sources, start=1):
        chunks = [chunk for chunk in kept if chunk.source == source]
        lines.append(f"  {number}. {source:<{width}}   updated {chunks[0].last_updated.isoformat()}")
        lines.extend(f'     "{_chunk_start(chunk.text)}"' for chunk in chunks)
    unknown = ", ".join(cited_answer.citations.unknown) or "none"
    lines.append(f"  Unknown citations: {unknown}")
    return lines


def _chunk_start(text: str) -> str:
    """The text with whitespace collapsed, cut at 70 characters with "..." when cut."""
    collapsed = " ".join(text.split())
    if len(collapsed) <= _CHUNK_START_LENGTH:
        return collapsed
    return collapsed[:_CHUNK_START_LENGTH].rstrip() + "..."


def _found_lines(cited_answer: CitedAnswerMessage) -> list[str]:
    """Each search query with its subjects and candidates, the chunks the reranker kept, and every repair."""
    lines: list[str] = []
    for number, retrieved in enumerate(cited_answer.search_queries, start=1):
        lines.extend(_wrapped("  ", f"Search query {number}: {retrieved.search_query.text}", "    "))
        lines.extend(_subject_lines(retrieved))
        lines.extend(_candidate_lines(retrieved.candidates))
    reranking = cited_answer.reranking
    lines.append(f"  {'Reranker:':<15}kept {len(reranking.kept)} of {reranking.candidate_count}")
    lines.extend(f"{_VALUE_INDENT}{number} {chunk.source}" for number, chunk in enumerate(reranking.kept, start=1))
    repairs = (*(cited_answer.rewriting.repairs if cited_answer.rewriting else ()), *reranking.repairs)
    if not repairs:
        lines.append(f"  {'Repairs:':<15}none")
    for index, repair in enumerate(repairs):
        prefix = f"  {'Repairs:':<15}" if index == 0 else _VALUE_INDENT
        lines.extend(_wrapped(prefix, repair, _VALUE_INDENT))
    return lines


def _subject_lines(retrieved: RetrievedSearchQuery) -> list[str]:
    """The planned subjects as "<subject> <similarity>", two decimals, or none and why; a line breaks only between
    subjects. With a search again, "-> 0 candidates" ends them and the next line gives what it found."""
    prefix = f"    {'subjects:':<13}"
    search_query = retrieved.search_query
    if not search_query.subjects:
        return _wrapped(prefix, f"none ({search_query.no_subjects_reason})", _VALUE_INDENT)
    items = [f"{subject.name} {subject.similarity:.2f}," for subject in search_query.subjects]
    items[-1] = items[-1].removesuffix(",")
    retry = retrieved.subject_filter_retry
    if retry is None:
        return _packed_lines(prefix, items)
    items[-1] = f"{items[-1]} -> 0 candidates"
    return [
        *_packed_lines(prefix, items),
        f"{_VALUE_INDENT}searched again without the subject filter -> {retry.candidate_count} candidates",
    ]


def _candidate_lines(candidates: Sequence[FoundChunk]) -> list[str]:
    """Every candidate as "<rank> <source>", then their count; a line breaks only between candidates."""
    prefix = f"    {'candidates:':<13}"
    if not candidates:
        return [f"{prefix}none (0)"]
    items = [f"{chunk.rank} {chunk.source}," for chunk in candidates[:-1]]
    items.append(f"{candidates[-1].rank} {candidates[-1].source} ({len(candidates)})")
    return _packed_lines(prefix, items)


def _packed_lines(prefix: str, items: Sequence[str]) -> list[str]:
    """The items after `prefix`, joined by spaces, at most 80 characters a line; a line breaks only between items,
    and its next lines start in the value column."""
    lines: list[str] = []
    current = prefix + items[0]
    for item in items[1:]:
        if len(current) + 1 + len(item) <= _REPORT_WIDTH:
            current = f"{current} {item}"
        else:
            lines.append(current)
            current = _VALUE_INDENT + item
    lines.append(current)
    return lines


def _wrapped(prefix: str, text: str, indent: str) -> list[str]:
    """`text` after `prefix`, wrapped at 80 characters, its next lines after `indent`; words are not broken."""
    return textwrap.wrap(
        text,
        width=_REPORT_WIDTH,
        initial_indent=prefix,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    ) or [prefix.rstrip()]


def _parsed_request(request_text: str) -> object:
    """The request as JSON; None, which the check refuses as not a JSON object, when the text is not JSON."""
    try:
        return json.loads(request_text)
    except json.JSONDecodeError:
        return None


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="query",
        description="Answer one question for an access level from the chunk collection, and print a report.",
    )
    parser.add_argument(
        "request",
        help=(
            'the request, a JSON object: {"question": ..., "access_level": "employee" or "manager"}, '
            'and optionally "id", "updated": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"}, '
            'and "parameters": the run parameters of [query.defaults]'
        ),
    )
    return parser.parse_args()


def _failure_text(error: PipelineRunError) -> str:
    """What to show for a failed run: Weaviate lost, a failed model call, or another error of a step."""
    cause = error.__cause__
    if isinstance(cause, DatabaseUnavailableError):
        return f"{cause}\n{RUN_WEAVIATE_UP}"
    if isinstance(cause, OpenAIError):
        return f"OpenAI: {cause}"
    return f"query: {cause if cause is not None else error}"
