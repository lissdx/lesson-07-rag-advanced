"""The command ingest: fills a chunk collection with the chunks of the corpora of `data/`.

    uv run ingest --weaviate-collection <name>                                # the parameters of settings.toml
    uv run ingest --weaviate-collection <name> --strategy sentence_packing   # the other chunking strategy
    uv run ingest --weaviate-collection <name> --chunk-size 300 --chunk-overlap 60

--weaviate-collection is required: ingest writes only a collection that was
named. For a production collection, one that [weaviate.collections] names,
it first asks whether you are sure. Each document is tagged with its
subjects, cut into chunks and each chunk is embedded; only then are all chunks
of the collection replaced with the chunks of this run. It calls OpenAI: one
tagging call per document and one embedding call per chunk.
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
from rag_advanced.db.collection_hints import differing_collection_note, missing_collection_hint
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.doctor.main import RUN_WEAVIATE_UP
from rag_advanced.ingest.ingest_pipeline.collector.chunk_replacement_collector_handler import (
    ChunkReplacementCollectorHandler,
    ChunkReplacementError,
    IngestResult,
)
from rag_advanced.ingest.ingest_pipeline.feeder.corpus_feeder_handler import CorpusFeederHandler
from rag_advanced.ingest.ingest_pipeline.processors.chunking.chunking_processor_handler import ChunkingProcessorHandler
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy_factory import (
    ChunkingStrategyFactory,
)
from rag_advanced.ingest.ingest_pipeline.processors.embedding.embedding_processor_handler import (
    EmbeddingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy_factory import (
    EmbeddingStrategyFactory,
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
from rag_advanced.settings import Settings, apply_parameters, load_secrets, load_settings

PIPELINE_NAME = "ingest"
_FILL_ENV = "Copy .env.example to .env and fill it in."
_COLLECTION_UNCHANGED = "The collection was not changed."
_LABEL_WIDTH = 10


def main() -> int:
    arguments = vars(_parse_arguments())
    try:
        require_collection_name(arguments, CollectionKind.CHUNKS)
    except CollectionNotNamedError as error:
        print(error, file=sys.stderr)
        return 1
    try:
        file_settings = load_settings()
        settings = apply_parameters(file_settings, "ingest", arguments)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    production_collection_name = collection_name_of(file_settings.weaviate, CollectionKind.CHUNKS)
    if not confirm_collection_write(file_settings.weaviate, collection_name_of(settings.weaviate, CollectionKind.CHUNKS)):
        print(NOT_CONFIRMED, file=sys.stderr)
        return 1
    try:
        load_secrets(settings.base_dir)
    except (FileNotFoundError, RuntimeError) as error:
        print(f"secrets: {error}\n{_FILL_ENV}", file=sys.stderr)
        return 1
    print(format_parameters(settings))
    try:
        with ChunkDatabase(settings.weaviate) as chunk_database:
            state = chunk_database.check_collection()
            if state.kind is not CollectionStateKind.MATCHING:
                if state.kind is CollectionStateKind.MISSING:
                    hint = missing_collection_hint(
                        CollectionKind.CHUNKS, state.collection_name, production_collection_name
                    )
                else:
                    hint = differing_collection_note(CollectionKind.CHUNKS, state.collection_name)
                print(f"{state.message}\n{hint}", file=sys.stderr)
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
    return "\n".join(f"{label:<{_LABEL_WIDTH}} {value}" for label, value in lines.items())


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
    widths = [max((len(row[column]) for row in rows), default=0) for column in range(len(rows[0]) if rows else 0)]
    lines = ["  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip() for row in rows]
    lines.append(f"wrote {result.chunk_count} chunks of {len(result.documents)} documents to {collection_name}")
    return "\n".join(lines)


def _parse_arguments() -> argparse.Namespace:
    """The given parameters only: argparse leaves out the ones not given, which keep their settings.toml values."""
    parser = argparse.ArgumentParser(
        prog="ingest",
        description="Fill the chunk collection with the tagged, chunked and embedded documents of the corpora.",
        argument_default=argparse.SUPPRESS,
    )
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
    return parser.parse_args()


def _failure_text(error: PipelineRunError) -> str:
    """What to show for a failed run; only the replacement, the last step, can leave the collection changed."""
    cause = error.__cause__
    if isinstance(cause, ChunkReplacementError):
        return f"ingest: {cause}"
    prefix = "OpenAI" if isinstance(cause, OpenAIError) else "ingest"
    return f"{prefix}: {cause if cause is not None else error}\n{_COLLECTION_UNCHANGED}"
