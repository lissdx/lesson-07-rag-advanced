# Design: Stage 2, Ingest

## Overview

This design carries out [`requirements.md`](requirements.md). It adds:

- the command `ingest`, in `src/rag_advanced/ingest/main.py`, and its yapypl pipeline in `src/rag_advanced/ingest/ingest_pipeline/`;
- three strategies with their factories: subject tagging, chunking and embedding;
- two operations of `ChunkDatabase`, `replace_chunks` and `count_chunks`, with the value `ChunkRecord` they take;
- the new keys of `settings.toml`, `[ingest.tagging]` and the shared `[embedding]`;
- the dependencies `chonkie==1.7.0` and `anyio>=4.16.0`, the pytest marker `weaviate`, and the tests;
- the changes to `docs/PROJECT_MAP.md` and `README.md`.

```text
uv run ingest [--source …] [--strategy …] [--chunk-size …] …
  │  load_settings + apply_parameters("ingest")   load_secrets   ChunkDatabase.check_collection() == matching
  ▼
Pipeline "ingest"
  CorpusFeederHandler              data/<corpus>/*.md ─▶ DocumentMessage            (all documents checked before the first one goes out)
  SubjectTaggingProcessorHandler   ─▶ TaggedDocumentMessage   SubjectTaggingStrategy ── OpenAI Responses API (1 call per document)
  ChunkingProcessorHandler         ─▶ ChunkedDocumentMessage  ChunkingStrategy ── Chonkie (no model, no network)
  ChunkExplodingSplitterHandler    ─▶ ChunkMessage × n        (no strategy)
  EmbeddingProcessorHandler        ─▶ EmbeddedChunkMessage    EmbeddingStrategy ── OpenAI Embeddings API (1 call per chunk)
  ChunkReplacementCollectorHandler   keeps every chunk; finish(): ChunkDatabase.replace_chunks(...), count_chunks()
  │
  ▼
report: the parameters, one line per document, "wrote N chunks of M documents to NovaOpsChunk"
```

The collection is touched only in `finish()` of the collector. yapypl calls `finish()` once, when the input has ended, and never after a failure (`CollectorHandler.finish`, yapypl 0.1.0), so an error in any earlier step leaves the collection as it was (Requirement 8.2).

## Design decisions

D1 to D4 are Yuri's answers. D5 to D15 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's choice. Models: `text-embedding-3-large` for the embeddings, 3072 dimensions, USD 0.13 per 1M tokens; `gpt-6-luna` for the subject tagging, with `reasoning_effort = "xhigh"`, USD 0.10 per 1M input and USD 0.50 per 1M output tokens, reasoning tokens paid as output. Prices from developers.openai.com, checked on 2026-12-01 ([GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [text-embedding-3-large](https://developers.openai.com/api/docs/models/text-embedding-3-large)). | `gpt-5.4-nano` is not an option: OpenAI deprecated it on 2026-10-01, shuts it down on 2027-04-01 and names `gpt-6-luna` as its replacement (developers.openai.com/api/docs/deprecations, as Yuri gave it). The per-token price of `gpt-6-luna` does not depend on the effort; a higher effort costs more only through the reasoning tokens it produces. |
| D2 | Yuri's choice. The default chunking strategy is `fixed_size` (words, 250 per chunk, overlap 50), as `settings.toml` already has it. Both strategies are implemented and chosen with `--strategy` (Requirements 4.1 and 4.2): `sentence_packing` is the lever of exercise 2, and the two are compared. | The two tied in the Lesson 06 study (11 of 12 expected files ranked first, 14 of 14 right answers), so `fixed_size` is one of its winners; and it is the configuration of the course lab, so the baseline compares directly with the lab. |
| D3 | Yuri's choice. The embedding processor makes one embedding request per chunk; the structure of Requirement 10.1 stays, and Requirements 5.3 and 6.3 say one request per chunk. Batching the embeddings is left for a later version. | Embedding comes after the splitter, which returns one message per chunk (Requirement 10.1), and a yapypl processor takes one message and returns one, synchronously; it cannot hold chunks back until a batch is full. The cost does not change: OpenAI prices embeddings per token. The time does: about one request per chunk (260 to 400 chunks, by strategy), which runs while the tagging of the next documents is still under way. |
| D4 | Yuri's choice. The pipeline structure and its names, in this order: `feeder/corpus_feeder_handler.py`, `CorpusFeederHandler` → `DocumentMessage`; `processors/tagging/subject_tagging_processor_handler.py`, `SubjectTaggingProcessorHandler` → `TaggedDocumentMessage`; `processors/chunking/chunking_processor_handler.py`, `ChunkingProcessorHandler` → `ChunkedDocumentMessage`; `splitters/exploding/chunk_exploding_splitter_handler.py`, `ChunkExplodingSplitterHandler` → `ChunkMessage`, one per chunk; `processors/embedding/embedding_processor_handler.py`, `EmbeddingProcessorHandler` → `EmbeddedChunkMessage`; `collector/chunk_replacement_collector_handler.py`, `ChunkReplacementCollectorHandler`. The strategies, in `strategy/` beside their handler: `SubjectTaggingStrategy`, `OpenAISubjectTaggingStrategy`, `SubjectTaggingStrategyFactory`; `ChunkingStrategy`, `FixedSizeChunkingStrategy`, `SentencePackingChunkingStrategy`, `ChunkingStrategyFactory`; `EmbeddingStrategy`, `OpenAIEmbeddingStrategy`, `EmbeddingStrategyFactory`. The messages, in `shared/messages/`: `DocumentMessage`, `TaggedDocumentMessage`, `ChunkedDocumentMessage`, `ChunkMessage`, `EmbeddedChunkMessage`, and the value `DocumentMetadata`. | Chunking and splitting are two steps: the chunking processor calls the strategy, and the splitter, which holds no strategy, only turns the chunks of a document into chunk messages. A new step is named the same way: the handler `<what it does><Feeder\|Processor\|Splitter\|Collector>Handler`, in a module of the same name in snake_case, in the folder of its role and area; its strategy is the interface `<Area>Strategy`, one `<Kind><Area>Strategy` per implementation and `<Area>StrategyFactory`; its message is `<What>Message`. |
| D5 | The collector keeps every `ChunkRecord` in memory and writes them all in `finish()`. | Requirement 8.2: nothing is written until every document has been tagged, chunked and embedded. The corpus gives 260 to 400 chunks of 3072 floats each: about 5 MB sent as 4-byte floats in one `insert_many`, under the gRPC message limit of `weaviate-client`, 104,858,000 bytes (`MAX_GRPC_MESSAGE_LENGTH`). |
| D6 | `replace_chunks` deletes all objects of the collection with `delete_many(where=Filter.by_property("source").like("*"))`, repeated until a call matches nothing, then writes the new chunks with one `insert_many`. Objects get the client's random UUIDs. It never deletes or creates the collection (Requirement 8.5). | Every chunk has a `source`, so the filter matches every object. Weaviate deletes at most `QUERY_MAXIMUM_RESULTS` objects per call (10,000 by default), so the loop also covers a larger collection. Deterministic UUIDs would serve only a per-document replacement, which `reingest-mode` did not choose. |
| D7 | `ChunkRecord`, the value `replace_chunks` takes, and `Audience`, the values of `audience`, live in `db/collection_definition.py`, beside the definition. A test checks that the fields of `ChunkRecord`, without `vector`, are the property names of the definition. | One owner of what the collection holds (brief, "Already decided"; `src/CLAUDE.md`, rule 2). Query (stage 3) builds its access filter from the same `Audience`. |
| D8 | Weaviate's auto-schema stays on (closes D9 of stage 1). | A write passes only the fields of `ChunkRecord`, which the test of D7 ties to the definition, so no write can add a property (Requirement 7.3); the `weaviate` tests check that the collection check still returns `matching` after a write. Turning auto-schema off would change `devenv/docker/compose.yaml` and restart Weaviate for no case that can occur. |
| D9 | The feeder reads and checks every document in `produce()` before it returns its first message, and raises one `DocumentFormatError` that lists every problem of every document. | Requirement 2.5: no model call happens before every document is checked, and one run shows all the broken files at once. |
| D10 | The frontmatter is parsed by hand: `key: value` lines between the first two `---` lines. No YAML library is added. | The format has three flat keys; a YAML parser would add a dependency and accept forms (lists, quoting, other date forms) that the check then has to refuse. |
| D11 | The check of the tagging answer (one to three different names of the vocabulary) is in `SubjectTaggingProcessorHandler`, not in the strategy. The OpenAI strategy asks for structured output whose schema lists the vocabulary as an enum. | The rule of Requirement 3.4 holds for any strategy, so it has one owner; the enum makes a wrong name unlikely, and the check still catches a count outside one to three or a repeated name. |
| D12 | `SubjectTaggingStrategyFactory` and `EmbeddingStrategyFactory` always create their one OpenAI strategy; `ChunkingStrategyFactory` creates the strategy that `strategy` of `[ingest.defaults]` names. | The brief asks for a factory beside each strategy; with one implementation there is nothing to select. The chunking options are already checked against the settings tables by the settings module (`option_groups`). |
| D13 | A chunk whose text is empty or only whitespace is dropped by the chunking processor. | The Embeddings API refuses an empty input. |
| D14 | Tests against the local Weaviate carry the marker `weaviate`, which `addopts` leaves out; they run on the collection `"Test" + settings.weaviate.collection` (`TestNovaOpsChunk`). | Answer to `weaviate-tests-collection` (Requirement 11.4). |
| D15 | The OpenAI client keeps its defaults: 2 retries and a timeout of 10 minutes per request. Tracing is not wired: without an OpenTelemetry SDK, the spans of yapypl go to the no-op global tracer provider. | No requirement asks for either; both can be added later without changing the handlers. |

## Settings

`settings.toml` gains two tables; `[ingest.defaults]` stays as it is, with `strategy = "fixed_size"` (D2). The `settings-from-toml` skill (Update) then adds the models `IngestTagging` (field `tagging` of `Ingest`) and `Embedding` (field `embedding` of `Settings`) and their test data (Requirement 6.4).

```toml
# The subject tagger: one call per document, which picks one to three names of [subjects].
[ingest.tagging]
model = "gpt-6-luna"         # USD 0.10 / 1M input, 0.50 / 1M output tokens (developers.openai.com, checked 2026-12-01)
reasoning_effort = "xhigh"   # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You tag a company document with the subjects it is about. \
Pick one to three subjects from the list you are given: \
the subjects under which a reader would look for this document. \
Pick fewer when fewer fit. \
Use only names from the list, each name once."""

# --- Shared --------------------------------------------------------------------
# The embedding model of the chunks (ingest) and of the question (query): one
# model for the whole homework. Another model needs a new ingest.
[embedding]
model = "text-embedding-3-large"   # USD 0.13 / 1M tokens, 3072 dimensions (developers.openai.com, checked 2026-12-01)
```

The settings module types `reasoning_effort` as `Literal["none", "low", "medium", "high", "xhigh", "max"]`, the closed set its comment lists (rule "Models" of the skill). The OpenAI SDK 3.61.0 also accepts `"minimal"`, which the model page of `gpt-6-luna` does not list.

The comment at the top of the file, "Not here yet, added when chosen: the OpenAI models of the embeddings and of every LLM role", keeps only the LLM roles of query and the eval.

`[embedding]` is a shared table, so `model` is the run parameter `embedding_model` of every component; `ingest` does not declare it on its command line, so a run of ingest cannot change it. `[ingest.tagging]` is a plain table of the component, not a run parameter.

## Components

### `src/rag_advanced/db/collection_definition.py` (additions)

```python
class Audience(StrEnum):
    ALL = "all"
    MANAGER = "manager"


@dataclass(frozen=True)
class ChunkRecord:
    """One chunk as the collection holds it: the properties of the definition and the vector."""

    text: str
    source: str               # "<corpus>/<file>"
    corpus: str
    audience: Audience
    last_updated: date
    subjects: tuple[str, ...]
    vector: tuple[float, ...]
```

The definition and `compare_collection` do not change.

### `src/rag_advanced/db/chunk_database.py` (additions)

```python
class ChunksRefusedError(Exception):
    """Weaviate refused one or more chunks of a write."""

    refused_count: int
    first_reason: str
    # str(error): "Weaviate refused 3 of 260 chunks; the first reason: <Weaviate's message>"


class ChunkDatabase:
    ...
    def replace_chunks(self, chunks: Sequence[ChunkRecord]) -> None: ...
    def count_chunks(self) -> int: ...
```

- `replace_chunks` takes `collection = client.collections.use(name)`, deletes as D6 says, then calls `collection.data.insert_many([...])` with one `DataObject(properties=..., vector={"default": list(chunk.vector)})` per chunk. The properties are the fields of `ChunkRecord` without `vector`; `audience` goes as its value, `subjects` as a list, and `last_updated` as `datetime(y, m, d, tzinfo=UTC)`, the form of a Weaviate `date`. The vector name comes from `CHUNK_COLLECTION_DEFINITION.vectors[0].name`.
- When `insert_many` returns errors, or raises `WeaviateInsertManyAllFailedError`, `replace_chunks` raises `ChunksRefusedError` with the number of refused chunks and the first message (Requirement 7.4).
- `count_chunks` returns `collection.aggregate.over_all(total_count=True).total_count`.
- Both run inside `_rest_errors()`, so a lost connection becomes `DatabaseUnavailableError` (Requirement 7.5). No object of `weaviate-client` leaves the module.

### Messages: `src/rag_advanced/ingest/ingest_pipeline/shared/messages/`

Each message is a frozen dataclass that subclasses yapypl's `Message`, in a module of its own.

| Module | Class | Fields |
| --- | --- | --- |
| `document_metadata.py` | `DocumentMetadata` (a value, not a message) | `source: str`, `corpus: str`, `audience: Audience`, `last_updated: date` |
| `document_message.py` | `DocumentMessage` | `metadata: DocumentMetadata`, `text: str` (the document text, frontmatter stripped) |
| `tagged_document_message.py` | `TaggedDocumentMessage` | `metadata`, `text`, `subjects: tuple[str, ...]` |
| `chunked_document_message.py` | `ChunkedDocumentMessage` | `metadata`, `subjects`, `chunk_texts: tuple[str, ...]` (in their order) |
| `chunk_message.py` | `ChunkMessage` | `metadata`, `subjects`, `text` (the chunk's text) |
| `embedded_chunk_message.py` | `EmbeddedChunkMessage` | `chunk: ChunkMessage`, `vector: tuple[float, ...]` |

### Feeder: `feeder/corpus_feeder_handler.py`

```python
class DocumentFormatError(Exception): ...   # one line per problem: "<source>: <what is wrong>"


class CorpusFeederHandler(FeederHandler[DocumentMessage]):
    def __init__(self, ingest_defaults_settings: IngestDefaults) -> None: ...
    def produce(self) -> Iterator[DocumentMessage]: ...
```

`produce()` lists the folders directly under `source`, in name order, and in each the `*.md` files directly in it, in name order. Files directly under `source` are not read. With no document it raises `DocumentFormatError("<source>: no document found")` (Requirement 2.6). It reads every document, collects every problem, raises one `DocumentFormatError` when there is any, and only then yields the messages in the order of their sources.

The checks of a document (Requirements 2.2 to 2.5), each a line of the error:

| Problem | Line |
| --- | --- |
| no `---` line first, or no closing `---` | `<source>: no frontmatter` |
| a line without `: ` | `<source>: frontmatter line 2 is not "key: value"` |
| a key missing | `<source>: frontmatter has no 'audience'` |
| a key other than the three | `<source>: frontmatter key 'title' is not allowed` |
| `last_updated` not `YYYY-MM-DD` or not a date | `<source>: last_updated '2024-13-05' is not a date YYYY-MM-DD` |
| `corpus` not the folder name | `<source>: corpus 'handbook' is not the folder 'manager_playbook'` |
| `audience` not a value of `Audience` | `<source>: audience 'everyone' is not one of all, manager` |
| empty document text | `<source>: no text after the frontmatter` |

The document text is everything after the closing `---` line, with leading blank lines removed. `source` is `<folder>/<file>`, the file name kept as it is.

### Subject tagging: `processors/tagging/`

```python
# strategy/subject_tagging_strategy.py
class SubjectTaggingStrategy(ABC):
    @abstractmethod
    def tag(self, document_text: str) -> tuple[str, ...]:
        """Return the subject names the model picked, as it gave them."""


# strategy/openai_subject_tagging_strategy.py
class OpenAISubjectTaggingStrategy(SubjectTaggingStrategy):
    def __init__(self, ingest_tagging_settings: IngestTagging, subject_names: tuple[str, ...], openai_client: OpenAIClient) -> None: ...


# strategy/subject_tagging_strategy_factory.py
class SubjectTaggingStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> SubjectTaggingStrategy: ...


# subject_tagging_processor_handler.py
class SubjectTaggingError(Exception): ...


class SubjectTaggingProcessorHandler(ProcessorHandler[DocumentMessage, TaggedDocumentMessage]):
    def __init__(self, subjects_settings: Subjects, subject_tagging_strategy: SubjectTaggingStrategy) -> None: ...
```

- `OpenAISubjectTaggingStrategy.tag` calls `openai_client.responses.parse(model=model, reasoning={"effort": reasoning_effort}, instructions=instructions, input=..., text_format=DocumentSubjects)`, with the three values from `[ingest.tagging]`. The input is `Subjects:` with one name per line, a blank line, `Document:` and the document text. `DocumentSubjects` is a pydantic model built once in `__init__` with one field, `subjects: list[Literal[<the nine names>]]`, so the schema carries the vocabulary as an enum. It returns `tuple(response.output_parsed.subjects)`, or `()` when `output_parsed` is `None` (a refusal).
- `OpenAIClient` is `openai.OpenAI`, imported as `from openai import OpenAI as OpenAIClient` ("Library names", `CLAUDE.md`).
- `SubjectTaggingProcessorHandler.handle` calls the strategy and raises `SubjectTaggingError("<source>: the tagging model returned ('a', 'b', 'c', 'd'); expected one to three different names of [subjects]")` unless the answer holds one to three different names, each in `subjects_settings.names` (Requirement 3.4). It returns the names in the order the model gave them.

### Chunking: `processors/chunking/`

```python
# strategy/chunking_strategy.py
class ChunkingStrategy(ABC):
    @abstractmethod
    def chunk(self, document_text: str) -> list[str]:
        """Return the texts of the chunks, in their order."""


# strategy/fixed_size_chunking_strategy.py
class FixedSizeChunkingStrategy(ChunkingStrategy):
    def __init__(self, fixed_size_settings: IngestChunkingFixedSize) -> None: ...   # chonkie.TokenChunker(**settings)


# strategy/sentence_packing_chunking_strategy.py
class SentencePackingChunkingStrategy(ChunkingStrategy):
    def __init__(self, sentence_packing_settings: IngestChunkingSentencePacking) -> None: ...   # chonkie.SentenceChunker(**settings)


# strategy/chunking_strategy_factory.py
class ChunkingStrategyFactory:
    @staticmethod
    def create(settings: Settings) -> ChunkingStrategy: ...


# chunking_processor_handler.py
class ChunkingProcessorHandler(ProcessorHandler[TaggedDocumentMessage, ChunkedDocumentMessage]):
    def __init__(self, chunking_strategy: ChunkingStrategy) -> None: ...
```

- Each strategy creates its Chonkie chunker once, from `settings.model_dump()`, with `delim` passed as a list; `chunk` returns `[chunk.text for chunk in chunker.chunk(document_text)]`.
- The factory matches `settings.ingest.defaults.strategy` (`"fixed_size"`, `"sentence_packing"`) and passes the table of that option. A test checks that it creates a strategy for every field of `IngestChunking`, so a new option table without a strategy fails a test.
- `ChunkingProcessorHandler.handle` calls the strategy on the document text and returns a `ChunkedDocumentMessage` with the document's `metadata` and `subjects` and the chunk texts that are not empty or only whitespace (D13), in their order.
- `chonkie==1.7.0` is added with `uv add 'chonkie==1.7.0'`, pinned in `pyproject.toml` because the keys of `[ingest.chunking.*]` follow Chonkie 1.7.0 (Requirement 4.5). It resolves for Python 3.14 with `chonkie-core`, `tokie`, `numpy`, `tqdm`, `tenacity` and `httpx` (`uv pip compile --python-version 3.14`, 2026-12-01). The tests of both strategies run Chonkie on a real document without network (Requirement 4.4); if Chonkie needs the network for the `word` or `character` tokenizer, the task stops and reports it.

### Splitting: `splitters/exploding/chunk_exploding_splitter_handler.py`

```python
class ChunkExplodingSplitterHandler(SplitterHandler[ChunkedDocumentMessage, ChunkMessage]):
    def __init__(self) -> None: ...
```

`handle` returns one `ChunkMessage` per chunk text of the document, in their order, each with the document's `metadata` and `subjects`; a document with no chunk text gives an empty list. The splitter holds no strategy and calls nothing.

### Embedding: `processors/embedding/`

```python
# strategy/embedding_strategy.py
class EmbeddingStrategy(ABC):
    @abstractmethod
    def embed(self, text: str) -> tuple[float, ...]: ...


# strategy/openai_embedding_strategy.py
class OpenAIEmbeddingStrategy(EmbeddingStrategy):
    def __init__(self, embedding_settings: Embedding, openai_client: OpenAIClient) -> None: ...


# strategy/embedding_strategy_factory.py
class EmbeddingStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> EmbeddingStrategy: ...


# embedding_processor_handler.py
class EmbeddingProcessorHandler(ProcessorHandler[ChunkMessage, EmbeddedChunkMessage]):
    def __init__(self, embedding_strategy: EmbeddingStrategy) -> None: ...
```

`OpenAIEmbeddingStrategy.embed` calls `openai_client.embeddings.create(model=model, input=[text])` and returns `tuple(response.data[0].embedding)`, of the model's own dimension (Requirement 5.4). The text is the chunk text exactly as `ChunkRecord.text` holds it (Requirement 5.1). Whether query reuses this strategy is for stage 3 to decide.

### Collector: `collector/chunk_replacement_collector_handler.py`

```python
@dataclass(frozen=True)
class DocumentReport:
    metadata: DocumentMetadata
    subjects: tuple[str, ...]
    chunk_count: int


@dataclass(frozen=True)
class IngestResult:
    documents: tuple[DocumentReport, ...]   # in the order of their sources
    chunk_count: int                        # the count read back from the collection


class ChunkReplacementError(Exception): ...


class ChunkReplacementCollectorHandler(CollectorHandler[EmbeddedChunkMessage, IngestResult]):
    def __init__(self, chunk_database: ChunkDatabase) -> None: ...
```

- `handle` turns the message into a `ChunkRecord`, keeps it, and counts the chunks of its document.
- `finish` calls `replace_chunks(records)`, then `count_chunks()`. Any error of either becomes `ChunkReplacementError` (chained), whose message is `the chunks were not fully replaced: <reason>. The collection NovaOpsChunk may be incomplete; run "uv run ingest" again.` (Requirement 8.3). A count other than the number written raises `ChunkReplacementError` with both numbers (Requirement 8.4). Otherwise it returns the `IngestResult`.

### `src/rag_advanced/ingest/main.py`

```python
def main() -> int: ...
def create_ingest_pipeline(
    settings: Settings,
    chunk_database: ChunkDatabase,
    subject_tagging_strategy: SubjectTaggingStrategy,
    chunking_strategy: ChunkingStrategy,
    embedding_strategy: EmbeddingStrategy,
) -> Pipeline[IngestResult]: ...
def format_parameters(settings: Settings) -> str: ...
def format_report(result: IngestResult, collection_name: str) -> str: ...
```

`main` (Requirement 1):

1. Parses the parameters with `argparse`, `argument_default=argparse.SUPPRESS`: `--source` (`Path`), `--strategy`, and the keys of both strategy tables: `--tokenizer`, `--chunk-size` (`int`), `--chunk-overlap` (`int`), `--min-sentences-per-chunk` (`int`), `--min-characters-per-sentence` (`int`), `--approximate` (`BooleanOptionalAction`), `--delim` (`nargs="+"`), `--include-delim`. The help of each names its table.
2. `settings = apply_parameters(load_settings(), "ingest", vars(arguments))`. A key of the strategy not chosen reaches the chosen strategy's table, where pydantic refuses it as an extra input (Requirement 1.3).
3. `load_secrets(settings.base_dir)`.
4. Prints `format_parameters(settings)`.
5. Opens `ChunkDatabase(settings.weaviate)` and takes `check_collection()`; anything but `matching` stops the run before any model call (Requirement 1.6).
6. Opens `OpenAIClient()` in a `with` block (it reads `OPENAI_API_KEY`, which `load_secrets` set), creates the three strategies with their factories, builds the pipeline with `create_ingest_pipeline` and runs it with `anyio.run(pipeline.run)`.
7. Prints `format_report(result, settings.weaviate.collection)` and returns 0.

`create_ingest_pipeline` adds, in this order: `CorpusFeederHandler(settings.ingest.defaults)`, `SubjectTaggingProcessorHandler(settings.subjects, ...)`, `ChunkingProcessorHandler(...)`, `ChunkExplodingSplitterHandler()`, `EmbeddingProcessorHandler(...)`, `ChunkReplacementCollectorHandler(chunk_database)`, each with its name (`documents`, `subject-tagging`, `chunking`, `chunk-exploding`, `embedding`, `chunk-replacement`) and a one-line description (Requirement 10.1).

Errors (Requirements 1.3 to 1.7, 2.5, 2.6, 3.4, 8.3, 8.4); each goes to standard error and returns 1:

| Error | Output |
| --- | --- |
| `FileNotFoundError`, `TOMLDecodeError`, `ValidationError` of the settings | `settings: <the error's message>` |
| `FileNotFoundError`, `RuntimeError` of `load_secrets` | `secrets: <the error's message>` and `Copy .env.example to .env and fill it in.` |
| collection state `missing` | `state.message` and `Run: make migrate` |
| collection state `differing` | `state.message` and `RECREATE_NOTE` of `migrate` |
| `DatabaseUnavailableError` | the error's message and `RUN_WEAVIATE_UP` of `doctor` |
| `PipelineRunError` caused by `DocumentFormatError` or `SubjectTaggingError` | `ingest: <the cause's message>` and `The collection was not changed.` |
| `PipelineRunError` caused by `openai.OpenAIError` | `OpenAI: <the cause's message>` and `The collection was not changed.` |
| `PipelineRunError` caused by `ChunkReplacementError` | `ingest: <the cause's message>` |

`format_parameters`, printed first (Requirement 9.1):

```text
source     /Users/…/lesson-07-rag-advanced/data
strategy   fixed_size: tokenizer='word', chunk_size=250, chunk_overlap=50
embedding  text-embedding-3-large
tagging    gpt-6-luna, reasoning_effort='xhigh'
```

`format_report` (Requirements 9.2, 9.3): one line per document, its columns padded to the longest value of each, then the last line:

```text
handbook/benefits-and-perks.md     all      2023-11-14  pay_and_benefits, time_off_and_leave   7 chunks
…
manager_playbook/promotion.md      manager  2024-08-05  careers_titles_and_promotions          5 chunks
wrote 261 chunks of 32 documents to NovaOpsChunk
```

(The dates, subjects and counts above show the form only.)

### `pyproject.toml`

- `chonkie==1.7.0` in `dependencies` (Requirement 4.5).
- `anyio>=4.16.0` in `dependencies`, the bound yapypl 0.1.0 already requires (`Requires-Dist: anyio>=4.16.0`): `ingest/main.py` imports `anyio` itself for `anyio.run(pipeline.run)`, so it is a direct dependency, not only one through yapypl.
- `ingest = "rag_advanced.ingest.main:main"` in `[project.scripts]`.
- `[tool.pytest.ini_options]`: the marker `"weaviate: needs the local Weaviate of make setup; runs with uv run pytest -m weaviate"` and `addopts = '-m "not integration and not weaviate"'`.

## Cost of one run

These are the figures for Requirement 6.2, under the conditions listed below them. The reasoning tokens of `gpt-6-luna` at `xhigh` are not known before a real run, so the output is shown for two assumed amounts, R reasoning tokens per document.

| Call | Tokens per full ingest | Price (D1) | Cost |
| --- | --- | --- | --- |
| Tagging, input | about 110,000 | USD 0.10 / 1M | about USD 0.011 |
| Tagging, output, R = 5,000 | about 161,000 | USD 0.50 / 1M | about USD 0.08 |
| Tagging, output, R = 20,000 | about 641,000 | USD 0.50 / 1M | about USD 0.32 |
| Embedding, `fixed_size`, the default (50 of 250 words repeated) | about 128,000 | USD 0.13 / 1M | about USD 0.017 |
| Embedding, `sentence_packing` | about 102,000 | USD 0.13 / 1M | about USD 0.013 |
| **One full ingest with `fixed_size`** | | | **about USD 0.11 at R = 5,000; about USD 0.35 at R = 20,000** |

Conditions:

- The corpus is 32 documents and 78,324 words (`wc -w`, frontmatter included).
- Tokens are estimated at 1.3 per English word. This ratio is an assumption, not a measurement.
- The tagging input adds about 250 tokens per call for the instructions, the subject list and the schema. The largest document is about 8,500 tokens, far below the 272K input tokens above which `gpt-6-luna` is billed at long-context rates.
- The tagging output is the answer, about 30 tokens, plus R reasoning tokens per document, paid as output. R = 5,000 and R = 20,000 are assumptions; the real amount shows in OpenAI's usage after the first run.
- The cost grows linearly with R: each further 1,000 reasoning tokens per document adds about USD 0.016 per run (32 × 1,000 × USD 0.50 / 1M).
- The prices are those of D1, standard tier, checked on 2026-12-01.
- One run of the `integration` tests (one tagging call on `promotion.md`, one embedding call) costs under USD 0.02 at R = 20,000.

## Testing

`uv run pytest` needs no Docker, Weaviate, network or `.env`, and calls no model (Requirement 11.1). The folders mirror `src/rag_advanced/`; there is no `__init__.py`.

| File | Covers |
| --- | --- |
| `tests/test_settings.py` | Updated by the skill: `[ingest.tagging]`, `[embedding]` |
| `tests/db/test_collection_definition.py` | Added: the fields of `ChunkRecord` without `vector` are the property names of the definition; the values of `Audience` |
| `tests/ingest/ingest_pipeline/feeder/test_corpus_feeder_handler.py` | In `tmp_path`: each row of the feeder's table fails with its line; several problems in one error; nothing is yielded when any document fails; the order of sources; the text without frontmatter; files directly under `source` are not read; the real `data/` gives 32 messages, 15 `all` and 17 `manager` |
| `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` | With `StubSubjectTaggingStrategy`: one, two and three names pass; none, four, a repeated name and a name outside the vocabulary each raise `SubjectTaggingError` with the source and the answer |
| `tests/ingest/ingest_pipeline/processors/tagging/strategy/test_openai_subject_tagging_strategy.py` | With `StubOpenAIClient`, which records `requests`: the model, the reasoning effort, the instructions, the input and the enum of the schema; a refusal returns `()`. Marked `integration`: one real call on `data/manager_playbook/promotion.md` returns one to three names of the vocabulary |
| `tests/ingest/ingest_pipeline/processors/chunking/test_chunking_processor_handler.py` | With `StubChunkingStrategy`: the document's metadata, subjects and chunk texts in their order; empty and whitespace-only chunks dropped |
| `tests/ingest/ingest_pipeline/processors/chunking/strategy/test_chunking_strategy_factory.py` | Each strategy name creates its class; every field of `IngestChunking` has a strategy |
| `tests/ingest/ingest_pipeline/processors/chunking/strategy/test_fixed_size_chunking_strategy.py`, `test_sentence_packing_chunking_strategy.py` | Real Chonkie with the values of `settings.toml` on `data/manager_playbook/promotion.md`: at least one chunk, no chunk longer than the limit (in words or characters), and for `sentence_packing` every chunk ends at a sentence delimiter or the end of the text |
| `tests/ingest/ingest_pipeline/splitters/exploding/test_chunk_exploding_splitter_handler.py` | One `ChunkMessage` per chunk text, in order, each with the document's metadata and subjects; no chunk text gives an empty list |
| `tests/ingest/ingest_pipeline/processors/embedding/test_embedding_processor_handler.py` | With `StubEmbeddingStrategy`: the vector is attached to the chunk |
| `tests/ingest/ingest_pipeline/processors/embedding/strategy/test_openai_embedding_strategy.py` | With `StubOpenAIClient`: the model and the input. Marked `integration`: one real call returns 3072 floats |
| `tests/ingest/ingest_pipeline/collector/test_chunk_replacement_collector_handler.py` | With `StubChunkDatabase`: `finish` passes every record once; the result's documents and counts; a refused write and a count mismatch raise `ChunkReplacementError` with the "may be incomplete" message |
| `tests/ingest/test_ingest_main.py` | `create_ingest_pipeline` with stub strategies and `StubChunkDatabase` over a `tmp_path` corpus, run to the end; `main` with `ChunkDatabase`, `OpenAIClient` and the factories replaced (`monkeypatch`): the report; a given `--chunk-size` reaches the strategy; `--strategy fixed_size --min-sentences-per-chunk 2` refused; settings not loading; a secret missing; each collection state; Weaviate not answering; a `FailingSubjectTaggingStrategy` and a broken document each leave `StubChunkDatabase.log` empty; a `RefusingChunkDatabase` gives the "may be incomplete" message; every error returns 1 |
| `tests/db/test_chunk_database_weaviate.py` | Marked `weaviate` (Requirements 11.4, 11.5): on `TestNovaOpsChunk`, deleted first when a run before left it, created from the definition, its check `matching` or the test fails with the check's message; `replace_chunks` writes three chunks that read back with their properties and vectors; a second `replace_chunks` of two chunks leaves two; `count_chunks`; the check is still `matching`; the collection is deleted at the end. A guard fails the test before any write when the name is the collection of `settings.toml` |

Stubs: `StubChunkDatabase` records in `log` the operations called and in `records` the chunks it was given, and returns their number from `count_chunks`; `RefusingChunkDatabase` raises `ChunksRefusedError` from `replace_chunks`; `StubOpenAIClient` answers `responses.parse` and `embeddings.create` with fixed values and records `requests`; `FailingSubjectTaggingStrategy` raises on `tag`.

Requirement 12, the acceptance, is the real run on Yuri's word: `uv run ingest`, then `make doctor`, then `uv run ingest` again.

## Documentation

- `docs/PROJECT_MAP.md`: the tree shows under `ingest/ingest_pipeline/` the folders this stage creates (`feeder/`, `processors/tagging/`, `processors/chunking/`, `processors/embedding/`, `splitters/exploding/`, `collector/`, `shared/messages/`, the `strategy/` folders) and `tests/ingest/`; "Decided but not yet created" keeps only `query/` and the eval.
- `README.md`, "Development": rows for `uv run ingest` (fills the collection from `data/`; calls OpenAI; one run costs about USD 0.11 to 0.35, by the reasoning tokens of the tagging, under the conditions of "Cost of one run"), its parameters, and `uv run pytest -m weaviate`.

## Known behaviour

- The ingest opens `ChunkDatabase` in the main thread, and the collector calls it from a yapypl worker thread in `finish()`. The `weaviate` tests call it from one thread only; the acceptance run of Requirement 12 is the first to call it from the pipeline.
- Two ingest runs at the same time on the same collection would mix their chunks; the project has one developer and no lock.
- Pre-existing, outside this stage: the hint `Run: make weaviate-up` is a constant of `doctor` and a literal in `migrate`, and `Run: make migrate` is a literal in `doctor`. The ingest imports `RECREATE_NOTE` from `migrate` and `RUN_WEAVIATE_UP` from `doctor` and writes `Run: make migrate` itself; the hints of a collection state have no single owner.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 The command `ingest` | `ingest/main.py`; `pyproject.toml` |
| 2 Documents and their metadata | `CorpusFeederHandler`; D9, D10 |
| 3 Subject tagging | `processors/tagging/`; `[ingest.tagging]`; D1, D11, D12 |
| 4 Chunking | `processors/chunking/`, `splitters/exploding/`; D2, D13 |
| 5 Embedding | `processors/embedding/`; `[embedding]`; D1, D3 |
| 6 Models, settings and cost | "Settings", "Cost of one run"; D1 |
| 7 db module operations | `chunk_database.py`, `collection_definition.py`; D6, D7, D8 |
| 8 Replacing the chunks | `ChunkReplacementCollectorHandler`; D5, D6 |
| 9 Report | `format_parameters`, `format_report` |
| 10 Pipeline structure | "Components"; D4 |
| 11 Tests | "Testing"; D14 |
| 12 Acceptance | "Testing", last paragraph |
| 13 Documentation | "Documentation" |
