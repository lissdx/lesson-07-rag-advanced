"""The command ingest: fills a collection of a kind, chunks from the corpora of `data/` or subjects from a file.

    uv run ingest chunks --weaviate-collection <name>                                # the parameters of settings.toml
    uv run ingest chunks --weaviate-collection <name> --strategy sentence_packing   # the other chunking strategy
    uv run ingest chunks --weaviate-collection <name> --chunk-size 300 --chunk-overlap 60
    uv run ingest subjects --weaviate-collection <name>                              # from data/subjects.json
    uv run ingest subjects --weaviate-collection <name> --source <file>              # from another subject file

The subcommand names the kind, chunks or subjects. --weaviate-collection is
required: ingest writes only a collection that was named. For a production
collection, one that [weaviate.collections] names, it first asks whether you
are sure.

ingest chunks tags each document with its subjects, cuts it into chunks and
embeds each chunk; only then are all chunks of the collection replaced with
the chunks of this run. It calls OpenAI: one tagging call per document and one
embedding call per chunk.

ingest subjects fills only an empty subject collection: it embeds the text of
each subject of the subject file and only then inserts them all. It never
deletes or replaces a subject; a refill is
"uv run migrate subjects --recreate --weaviate-collection <name>" first. It
calls OpenAI: one embedding call per subject.
"""

import argparse
import sys
import tomllib
from pathlib import Path

import anyio
from openai import OpenAI as OpenAIClient
from openai import OpenAIError
from pydantic import ValidationError
from yapypl import Pipeline, PipelineRunError

from rag_advanced.db.chunk_database import ChunkDatabase
from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    collection_name_of,
    collection_parameter_name,
)
from rag_advanced.db.collection_guard import (
    NOT_CONFIRMED,
    CollectionNotNamedError,
    confirm_collection_write,
    require_collection_name,
)
from rag_advanced.db.collection_hints import (
    differing_collection_note,
    missing_collection_hint,
    non_empty_collection_hint,
)
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.doctor.main import RUN_WEAVIATE_UP
from rag_advanced.ingest.ingest_pipeline.collector.chunk_replacement_collector_handler import (
    ChunkReplacementCollectorHandler,
    ChunkReplacementError,
    IngestResult,
)
from rag_advanced.ingest.ingest_pipeline.collector.subject_insertion_collector_handler import (
    SubjectIngestResult,
    SubjectInsertionCollectorHandler,
    SubjectInsertionError,
)
from rag_advanced.ingest.ingest_pipeline.feeder.corpus_feeder_handler import CorpusFeederHandler
from rag_advanced.ingest.ingest_pipeline.feeder.subject_file_feeder_handler import SubjectFileFeederHandler
from rag_advanced.ingest.ingest_pipeline.processors.chunking.chunking_processor_handler import ChunkingProcessorHandler
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy_factory import (
    ChunkingStrategyFactory,
)
from rag_advanced.ingest.ingest_pipeline.processors.chunking.subject_chunking_processor_handler import (
    SubjectChunkingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.processors.embedding.embedding_processor_handler import (
    EmbeddingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy_factory import (
    EmbeddingStrategyFactory,
)
from rag_advanced.ingest.ingest_pipeline.processors.embedding.subject_embedding_processor_handler import (
    SubjectEmbeddingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy_factory import (
    SubjectTaggingStrategyFactory,
)
from rag_advanced.ingest.ingest_pipeline.processors.tagging.subject_tagging_processor_handler import (
    SubjectTaggingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.splitters.exploding.chunk_exploding_splitter_handler import (
    ChunkExplodingSplitterHandler,
)
from rag_advanced.ingest.ingest_pipeline.splitters.exploding.subject_chunk_exploding_splitter_handler import (
    SubjectChunkExplodingSplitterHandler,
)
from rag_advanced.settings import Settings, apply_parameters, load_secrets, load_settings

PIPELINE_NAME = "ingest"
SUBJECT_PIPELINE_NAME = "ingest-subjects"
_FILL_ENV = "Copy .env.example to .env and fill it in."
_COLLECTION_UNCHANGED = "The collection was not changed."
_LABEL_WIDTH = 10
# The settings key that --source of ingest subjects sets, in [ingest.defaults].
_SUBJECT_SOURCE_PARAMETER = "subjects_source"


def main() -> int:
    arguments = _parse_arguments()
    kind = CollectionKind(arguments.pop("kind"))
    try:
        require_collection_name(arguments, kind)
    except CollectionNotNamedError as error:
        print(error, file=sys.stderr)
        return 1
    try:
        file_settings = load_settings()
        settings = apply_parameters(file_settings, "ingest", arguments)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    production_collection_name = collection_name_of(file_settings.weaviate, kind)
    if not confirm_collection_write(file_settings.weaviate, collection_name_of(settings.weaviate, kind)):
        print(NOT_CONFIRMED, file=sys.stderr)
        return 1
    try:
        load_secrets(settings.base_dir)
    except (FileNotFoundError, RuntimeError) as error:
        print(f"secrets: {error}\n{_FILL_ENV}", file=sys.stderr)
        return 1
    if kind is CollectionKind.CHUNKS:
        return _ingest_chunks(settings, production_collection_name)
    return _ingest_subjects(settings, production_collection_name)


def create_ingest_pipeline(
    settings: Settings,
    chunk_database: ChunkDatabase,
    subject_tagging_strategy: SubjectTaggingStrategy,
    chunking_strategy: ChunkingStrategy,
    embedding_strategy: EmbeddingStrategy,
) -> Pipeline[IngestResult]:
    """Return the ingest pipeline: documents, tagging, chunking, one message per chunk, embedding, replacement."""
    return (
        Pipeline(PIPELINE_NAME)
        .add_feeder(CorpusFeederHandler(settings.ingest.defaults))
        .add_processor(SubjectTaggingProcessorHandler(settings.subjects, subject_tagging_strategy))
        .add_processor(ChunkingProcessorHandler(chunking_strategy))
        .add_splitter(ChunkExplodingSplitterHandler())
        .add_processor(EmbeddingProcessorHandler(embedding_strategy))
        .add_collector(
            ChunkReplacementCollectorHandler(chunk_database, collection_name_of(settings.weaviate, CollectionKind.CHUNKS))
        )
    )


def create_subject_ingest_pipeline(
    settings: Settings,
    subject_database: SubjectDatabase,
    embedding_strategy: EmbeddingStrategy,
) -> Pipeline[SubjectIngestResult]:
    """Return the subject ingest pipeline: the file, subject chunks, one message per subject, embedding, insert."""
    return (
        Pipeline(SUBJECT_PIPELINE_NAME)
        .add_feeder(SubjectFileFeederHandler(settings.ingest.defaults))
        .add_processor(SubjectChunkingProcessorHandler())
        .add_splitter(SubjectChunkExplodingSplitterHandler())
        .add_processor(SubjectEmbeddingProcessorHandler(embedding_strategy))
        .add_collector(
            SubjectInsertionCollectorHandler(
                subject_database, collection_name_of(settings.weaviate, CollectionKind.SUBJECTS)
            )
        )
    )


def format_parameters(settings: Settings) -> str:
    """The parameters of the run: the source folder, the chunking strategy with its values, the two models."""
    strategy_name = settings.ingest.defaults.strategy
    strategy_values = getattr(settings.ingest.chunking, strategy_name).model_dump()
    tagging = settings.ingest.tagging
    lines = {
        "source": str(settings.ingest.defaults.source),
        "strategy": f"{strategy_name}: " + ", ".join(f"{key}={value!r}" for key, value in strategy_values.items()),
        "embedding": settings.embedding.model,
        "tagging": f"{tagging.model}, reasoning_effort={tagging.reasoning_effort!r}",
    }
    return _format_lines(lines)


def format_subject_parameters(settings: Settings) -> str:
    """The parameters of a subject run: the subject file and the embedding model."""
    lines = {
        "source": str(settings.ingest.defaults.subjects_source),
        "embedding": settings.embedding.model,
    }
    return _format_lines(lines)


def format_report(result: IngestResult, collection_name: str) -> str:
    """One line per document, its columns padded to their longest value, and the line of what was written."""
    rows = [
        (
            report.metadata.source,
            report.metadata.audience.value,
            report.metadata.last_updated.isoformat(),
            ", ".join(report.subjects),
            f"{report.chunk_count} chunk{'' if report.chunk_count == 1 else 's'}",
        )
        for report in result.documents
    ]
    lines = _padded_rows(rows)
    lines.append(f"wrote {result.chunk_count} chunks of {len(result.documents)} documents to {collection_name}")
    return "\n".join(lines)


def format_subject_report(result: SubjectIngestResult, collection_name: str) -> str:
    """One line per subject, its name padded to the longest name, and the line of what was written."""
    lines = _padded_rows([(entry.name, entry.description) for entry in result.subjects])
    lines.append(f"wrote {result.subject_count} subjects to {collection_name}")
    return "\n".join(lines)


def _ingest_chunks(settings: Settings, production_collection_name: str) -> int:
    """Fill the run's chunk collection: the ingest of stage 2."""
    print(format_parameters(settings))
    try:
        with ChunkDatabase(settings.weaviate) as chunk_database:
            problem = _collection_problem(
                chunk_database.check_collection(), CollectionKind.CHUNKS, production_collection_name
            )
            if problem is not None:
                print(problem, file=sys.stderr)
                return 1
            with OpenAIClient() as openai_client:
                pipeline = create_ingest_pipeline(
                    settings,
                    chunk_database,
                    SubjectTaggingStrategyFactory.create(settings, openai_client),
                    ChunkingStrategyFactory.create(settings),
                    EmbeddingStrategyFactory.create(settings, openai_client),
                )
                result = anyio.run(pipeline.run)
    except DatabaseUnavailableError as error:
        print(f"{error}\n{RUN_WEAVIATE_UP}", file=sys.stderr)
        return 1
    except PipelineRunError as error:
        print(_failure_text(error), file=sys.stderr)
        return 1
    print(format_report(result, collection_name_of(settings.weaviate, CollectionKind.CHUNKS)))
    return 0


def _ingest_subjects(settings: Settings, production_collection_name: str) -> int:
    """Fill the run's subject collection, which must be empty, from the subject file."""
    print(format_subject_parameters(settings))
    collection_name = collection_name_of(settings.weaviate, CollectionKind.SUBJECTS)
    try:
        with SubjectDatabase(settings.weaviate) as subject_database:
            problem = _collection_problem(
                subject_database.check_collection(), CollectionKind.SUBJECTS, production_collection_name
            )
            if problem is not None:
                print(problem, file=sys.stderr)
                return 1
            held_count = subject_database.count_subjects()
            if held_count > 0:
                print(
                    f"collection {collection_name} already holds {held_count} subjects; "
                    "ingest subjects fills only an empty collection\n"
                    f"{non_empty_collection_hint(CollectionKind.SUBJECTS, collection_name)}",
                    file=sys.stderr,
                )
                return 1
            with OpenAIClient() as openai_client:
                pipeline = create_subject_ingest_pipeline(
                    settings, subject_database, EmbeddingStrategyFactory.create(settings, openai_client)
                )
                result = anyio.run(pipeline.run)
    except DatabaseUnavailableError as error:
        print(f"{error}\n{RUN_WEAVIATE_UP}", file=sys.stderr)
        return 1
    except PipelineRunError as error:
        print(_failure_text(error), file=sys.stderr)
        return 1
    print(format_subject_report(result, collection_name))
    return 0


def _collection_problem(state: CollectionState, kind: CollectionKind, production_collection_name: str) -> str | None:
    """None when the collection matches the definition of `kind`; else its state and what to run."""
    match state.kind:
        case CollectionStateKind.MATCHING:
            return None
        case CollectionStateKind.MISSING:
            hint = missing_collection_hint(kind, state.collection_name, production_collection_name)
        case CollectionStateKind.DIFFERING:
            hint = differing_collection_note(kind, state.collection_name)
    return f"{state.message}\n{hint}"


def _format_lines(lines: dict[str, str]) -> str:
    return "\n".join(f"{label:<{_LABEL_WIDTH}} {value}" for label, value in lines.items())


def _padded_rows(rows: list[tuple[str, ...]]) -> list[str]:
    """The rows as lines, each column padded to its longest value and two spaces between columns."""
    widths = [max((len(row[column]) for row in rows), default=0) for column in range(len(rows[0]) if rows else 0)]
    return ["  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip() for row in rows]


def _parse_arguments() -> dict[str, object]:
    """The subcommand as `kind`, and the given parameters only: argparse leaves out the ones not given, which keep
    their settings.toml values."""
    parser = argparse.ArgumentParser(
        prog="ingest",
        description="Fill a collection of a kind: chunks from the corpora, or subjects from the subject file.",
        argument_default=argparse.SUPPRESS,
    )
    subparsers = parser.add_subparsers(dest="kind", required=True)
    _add_chunk_arguments(
        subparsers.add_parser(
            CollectionKind.CHUNKS.value,
            help="a chunk collection",
            description="Fill the chunk collection with the tagged, chunked and embedded documents of the corpora.",
            argument_default=argparse.SUPPRESS,
        )
    )
    _add_subject_arguments(
        subparsers.add_parser(
            CollectionKind.SUBJECTS.value,
            help="a subject collection",
            description="Fill an empty subject collection with the embedded subjects of the subject file.",
            argument_default=argparse.SUPPRESS,
        )
    )
    return vars(parser.parse_args())


def _add_chunk_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--weaviate-collection",
        dest=collection_parameter_name(CollectionKind.CHUNKS),
        metavar="NAME",
        help="the chunk collection to fill ([weaviate.collections] chunks); required",
    )
    parser.add_argument("--source", type=Path, help="folder with the corpora ([ingest.defaults])")
    parser.add_argument("--strategy", help="chunking strategy: fixed_size or sentence_packing ([ingest.defaults])")
    parser.add_argument("--tokenizer", help="size unit of the chunking strategy ([ingest.chunking.*])")
    parser.add_argument("--chunk-size", type=int, help="chunk size, in units ([ingest.chunking.*])")
    parser.add_argument("--chunk-overlap", type=int, help="units repeated in the next chunk ([ingest.chunking.*])")
    parser.add_argument(
        "--min-sentences-per-chunk",
        type=int,
        help="sentences per chunk at least ([ingest.chunking.sentence_packing])",
    )
    parser.add_argument(
        "--min-characters-per-sentence",
        type=int,
        help="shorter sentences are joined ([ingest.chunking.sentence_packing])",
    )
    parser.add_argument(
        "--approximate",
        action=argparse.BooleanOptionalAction,
        help="approximate size counting ([ingest.chunking.sentence_packing])",
    )
    parser.add_argument("--delim", nargs="+", help="sentence delimiters ([ingest.chunking.sentence_packing])")
    parser.add_argument(
        "--include-delim",
        help="where a delimiter goes: prev or next ([ingest.chunking.sentence_packing])",
    )


def _add_subject_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--weaviate-collection",
        dest=collection_parameter_name(CollectionKind.SUBJECTS),
        metavar="NAME",
        help="the empty subject collection to fill ([weaviate.collections] subjects); required",
    )
    parser.add_argument(
        "--source",
        dest=_SUBJECT_SOURCE_PARAMETER,
        type=Path,
        metavar="FILE",
        help="the subject file ([ingest.defaults] subjects_source)",
    )


def _failure_text(error: PipelineRunError) -> str:
    """What to show for a failed run; only the write, the last step, can leave the collection changed."""
    cause = error.__cause__
    if isinstance(cause, (ChunkReplacementError, SubjectInsertionError)):
        return f"ingest: {cause}"
    prefix = "OpenAI" if isinstance(cause, OpenAIError) else "ingest"
    return f"{prefix}: {cause if cause is not None else error}\n{_COLLECTION_UNCHANGED}"
