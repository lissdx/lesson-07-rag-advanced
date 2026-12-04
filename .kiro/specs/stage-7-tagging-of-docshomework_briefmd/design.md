# Design: Stage 7, Subjects by vector at ingest

## Overview

This design carries out [`requirements.md`](requirements.md). It changes the chunk ingest in four ways:

- the pipeline of `ingest chunks` runs in its new order: chunking, embedding of every chunk of a document, vector tagging, then the splitter and the collector (D4);
- the vector tagging replaces the LLM tagger: `SubjectTaggingProcessorHandler` computes the document vector, searches the subject collection through `SubjectDatabase` and keeps the sector, at least the minimum (D5, D6); the LLM tagger's strategy, `[ingest.tagging]` and their tests go (D11);
- `tagging_sector` and `tagging_min_subjects` join `[ingest.defaults]`, with `--tagging-sector` and `--tagging-min-subjects` (D1, D12);
- `ingest chunks` fills only an empty chunk collection: it counts the chunks and checks the subject collection before any model call, and its collector inserts and reads the count back; `ChunkDatabase` no longer replaces chunks (D3, D7, D8, D9), and the hints follow (D10).

`ingest subjects`, query, the eval, `migrate` and the doctor keep their behaviour. Two call sites of `empty_collection_hint`, in `query/main.py` and `evals/main.py`, change mechanically (D10).

```text
uv run ingest chunks --weaviate-collection <name> [--tagging-sector Δ] [--tagging-min-subjects n] [options]
  │  name, settings, guard, secrets: as today      ─▶ exit 1 at the first that fails
  ▼
_ingest_chunks(settings, file_settings.weaviate)
  print format_parameters(settings)                 source, strategy, embedding, tagging
  ChunkDatabase(settings.weaviate), SubjectDatabase(settings.weaviate)
                                                    ─▶ DatabaseUnavailableError: "Run: make weaviate-up", exit 1
    chunk_database.check_collection()               missing / differing ─▶ state + hint or note, exit 1
    chunk_database.count_chunks() > 0               ─▶ "collection <name> already holds <n> chunks; ..." + refill, exit 1
    subject_database.check_collection()             missing / differing ─▶ state + hint or note, exit 1
    subject_database.count_subjects() == 0          ─▶ "subject collection <name> holds no subjects; ..." + hint, exit 1
                                                    (no model call and no write before this line)
    pipeline "ingest":
      CorpusFeederHandler                           one DocumentMessage per document, after checking all
      ChunkingProcessorHandler                      ChunkedDocumentMessage: the chunk texts
      EmbeddingProcessorHandler                     EmbeddedDocumentMessage: each chunk text with its vector
      SubjectTaggingProcessorHandler                TaggedDocumentMessage: + the subjects, each with its similarity
                                                      document vector ─▶ subject_database.search_by_vector(vector, n)
      ChunkExplodingSplitterHandler                 one EmbeddedChunkMessage per chunk
      ChunkInsertionCollectorHandler                finish(): insert_chunks, count_chunks
  print format_report(result, name), exit 0
```

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` ("Already decided", "Structure", "Stages", item 7); the stage 6 requirements, design and decisions, and the stage 2 design ("Cost of one run", "Known behaviour"); `settings.toml` and `src/rag_advanced/settings.py` (`apply_parameters`, the models of `[ingest]`); every module of `src/rag_advanced/db/` and `src/rag_advanced/ingest/`; the callers of the hint functions in `query/main.py`, `evals/main.py` and both collectors; `tests/ingest/test_ingest_main.py` (its stubs), `tests/db/test_chunk_database_weaviate.py`, `tests/db/test_subject_database_weaviate.py`, `tests/db/test_collection_hints.py`; `evals/EXPERIMENTS.md`, sections 1, 2, 3, 6, 7 and 8; `evals/experiments/scripts/copy_with_vector_subjects.py` and `unreachable_chunks.py`; `README.md`, "Development"; `docs/PROJECT_MAP.md`.
- The local Weaviate's schema, read over REST without a model call: it holds `NovaOpsChunk`, `NovaOpsChunkSentencePacking`, `NovaOpsChunkVectorSubjects`, `NovaOpsSubject` and `NovaOpsSubjectCheck`.
- GitHub issue #3 could not be read: `gh` cannot read its configuration in this sandbox, and the public API answers 404.
- No web page, and no model call.

## Design decisions

D1 and D2 are Yuri's decisions of the requirements (`lever-names`, `report-similarities`), and D3 his decision of the design review. D4 to D13 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's decision `lever-names`. `[ingest.defaults]` gains `tagging_sector = 0.04` and `tagging_min_subjects = 3`; `ingest chunks` takes `--tagging-sector` and `--tagging-min-subjects`. | Named after the step, as `rewriting_max_queries` and `planner_max_subjects`; the planner's Δ of the next stage can be `planner_sector`. In `[ingest.defaults]`, `apply_parameters` sets them unchanged. |
| D2 | Yuri's decision `report-similarities`. Each line of the report gives the subjects of its document as `<subject> <similarity>`, two decimals, joined by `, `. | Shows why the sector took each subject, as the experiment script printed it. |
| D3 | Yuri's decision, option A. One insert and one count in `WeaviateDatabase`, used by both kinds: the insert of a batch with the mapping of Weaviate's refusals, and the count, move into it as protected `_insert_objects(data_objects) -> InsertRefusal | None` and `_count_objects() -> int`; `ChunkDatabase.insert_chunks`/`count_chunks` and `SubjectDatabase.insert_subjects`/`count_subjects` call them and keep their names, contracts and errors (`ChunksRefusedError`, `SubjectsRefusedError`). The two collectors keep their own reports: `IngestResult` with `DocumentReport`, and `SubjectIngestResult`. The option not taken, B, had `ChunkDatabase` repeat the code of `SubjectDatabase`. | How weaviate-client reports a refused batch (`WeaviateInsertManyAllFailedError`, `result.errors`) and how a collection is counted are one piece of knowledge: when weaviate-client changes them, both kinds change (`src/CLAUDE.md`, rule 2). Stage 6 left the copy until chunks were filled only when empty (its "Known behaviour"). A refactors the stage 6 code of `SubjectDatabase`, so it needs Yuri's word (rule 5). There is no replace or delete for either kind. |
| D4 | The messages of the chunk ingest: `DocumentMessage` unchanged; `ChunkedDocumentMessage(metadata, chunk_texts)` loses `subjects`; new `EmbeddedChunkText(text, vector)`, a value, and `EmbeddedDocumentMessage(metadata, chunks)`; `TaggedDocumentMessage(metadata, chunks, subjects)` now holds the embedded chunks and the found subjects, not the document text; `ChunkMessage.subjects` becomes `tuple[FoundSubject, ...]`; `EmbeddedChunkMessage(chunk, vector)` unchanged, now made by the splitter. | Requirement 1.1. Each message keeps its role and its module; the document carries its chunks until the tagging has seen them all. The similarities ride on each chunk message because the collector, which only sees chunks, builds the report (D2). |
| D5 | `SubjectTaggingProcessorHandler(ingest_defaults_settings, subject_database, subject_count)` keeps its name and module, `processors/tagging/subject_tagging_processor_handler.py`, and has no strategy: it calls no model. Its private functions hold the rule: `_normalized(vector)`, `_document_vector(chunk_vectors)` and `_subjects_of(found_subjects, tagging_sector, tagging_min_subjects)`. `SubjectTaggingError` stays, for a document without a chunk and for a search that returns no subject. | The brief: "A handler that calls a model holds a strategy"; the vector tagging calls none, as the splitter calls none. Its role, subject tagging, is unchanged, so its name is. The rule has one owner, this module; the planner of the next stage has another rule (no minimum, at most `planner_max_subjects`) and decides then whether to share. |
| D6 | `FoundSubject(name, similarity)` joins `FoundChunk` in `db/collection_definition.py`. `SubjectDatabase.search_by_vector(vector, limit) -> list[FoundSubject]` searches the vector `subject` with `near_vector`, `return_properties=["name"]` and `MetadataQuery(distance=True)`, inside `_search_errors()`, and gives each subject `similarity = 1 - distance`. | Requirements 2.2 and 2.5. The definition says the distance is cosine, so the module that knows the definition turns a distance into a similarity; `FoundChunk` already flows from `db/` into the messages of query. The name mirrors `ChunkDatabase.search_by_vector`. |
| D7 | `ChunkDatabase.replace_chunks` becomes `insert_chunks(chunks)`: one insert, no delete; `_EVERY_CHUNK` goes. `ChunksRefusedError` stays. | Requirement 6.3. |
| D8 | `ChunkReplacementCollectorHandler` becomes `ChunkInsertionCollectorHandler` in `collector/chunk_insertion_collector_handler.py`, with `ChunkInsertionError`; `IngestResult` and `DocumentReport` stay in it, and `DocumentReport.subjects` becomes `tuple[FoundSubject, ...]`. Its `finish` calls `insert_chunks`, then `count_chunks`. | The name states what it does, as `SubjectInsertionCollectorHandler`. |
| D9 | `_ingest_chunks(settings, production_weaviate_settings)` opens `ChunkDatabase` and `SubjectDatabase` in one `with`, makes the four checks of Requirement 5.2.7 to 5.2.10 on them, and opens the OpenAI client only after them. It passes `subject_count`, the count of check 10, to `create_ingest_pipeline`. The two refusal lines are written in `main.py`, as stage 6 D8 writes its line; their hints come from `collection_hints.py`. `main()` passes `file_settings.weaviate`, because the chunk ingest needs the production names of both kinds; `_ingest_subjects` keeps its signature. | Requirement 5.2: before any model call. The subject collection's name is the one of `[weaviate.collections]`: no parameter of `ingest chunks` sets it, so the run's and the file's are the same. |
| D10 | `collection_hints.py`: `incomplete_collection_hint(kind, name)` gives the refill for both kinds; `_RECREATE_CONSEQUENCES[CHUNKS]` gets the text of Requirement 7.1; `empty_collection_hint(collection_name)` becomes `empty_collection_hint(kind, collection_name)`, as every other function of the module takes the kind first, and its two callers, `query/main.py` and `evals/main.py`, pass `CollectionKind.CHUNKS`. `non_empty_collection_hint` is unchanged and now called for chunks too. | Requirement 7: one owner of the command texts. The two call sites change mechanically; the texts query and the eval print stay. |
| D11 | Removed: `processors/tagging/strategy/` (`subject_tagging_strategy.py`, `subject_tagging_strategy_factory.py`, `openai_subject_tagging_strategy.py`, `__init__.py`), `tests/ingest/ingest_pipeline/processors/tagging/strategy/`, `[ingest.tagging]` with its comment, the model `IngestTagging` and the key `tagging` of the model `Ingest` (by the skill), and the test of `tests/test_settings.py` on `ingest.tagging.reasoning_effort` (by the skill). | Requirement 4. |
| D12 | `_add_chunk_arguments` adds `--tagging-sector` (`type=float`, metavar `DELTA`) and `--tagging-min-subjects` (`type=int`, metavar `COUNT`); their `dest` is the key. A value that is not a number is refused by `argparse` with its usage message and exit code 2, as `--chunk-size abc` is today; a number out of range by the settings module with `settings: <error>` and exit code 1. | The pattern of the existing parameters; Requirement 3.2. |
| D13 | The tests mirror their modules: the collector's test file is renamed with it, the tagging handler's tests are rewritten, the strategy's tests go. The `weaviate` test of a refused write inserts three valid chunks first, then a batch of three with one vector of another length, so that exactly one is refused. | Today's test (a batch of three into an empty collection, one vector of another length) depends on which object Weaviate stores first, which fixes the dimension, so it reports 1 or 2 refused: the flaky test the stage 6 report named. `insert_chunks` itself does not require an empty collection; `ingest chunks` checks that before it. |

## Settings

`[ingest.defaults]` gains the two keys after `strategy` (D1, Requirement 3.1); `[ingest.tagging]` and its comment go (D11); the comment of `[subjects]` changes, and its names stay (Requirement 4.4):

```toml
[ingest.defaults]
source = "data"                           # folder with the corpora (--source of ingest chunks)
subjects_source = "data/subjects.json"    # the subject file (--source of ingest subjects)
strategy = "fixed_size"                   # chunking strategy, a table below (--strategy)
tagging_sector = 0.04                     # subjects within this similarity of the best one; 0 or more (--tagging-sector)
tagging_min_subjects = 3                  # subjects of a document at least; 1 or more (--tagging-min-subjects)
```

```toml
# The subjects the LLM planner of query picks from for a search query. Ingest
# takes the subjects of a document from the subject collection instead, which
# ingest subjects fills from data/subjects.json, with the same names. The
# lab's nine broad subjects are the starting point.
[subjects]
names = [ ... ]   # unchanged
```

The `settings-from-toml` skill (Update) gives `IngestDefaults` two fields, written by hand as the bounds of `QueryDefaults` are, and removes `IngestTagging` and `Ingest.tagging`:

```python
class IngestDefaults(Table):
    source: Path
    subjects_source: Path
    strategy: str
    tagging_sector: NonNegativeFloat  # by hand: 0 or more
    tagging_min_subjects: PositiveInt  # by hand: a count of 1 or more
```

`apply_parameters` is unchanged: both are keys of `[ingest.defaults]`. No shared parameter is named `tagging_sector` or `tagging_min_subjects`, so `_parameter_names_differ` passes. The skill updates `settings_data()` of `tests/test_settings.py` and removes `[ingest.tagging]` from it.

## Components

### `src/rag_advanced/db/collection_definition.py` (D6)

```python
@dataclass(frozen=True)
class FoundSubject:
    """A subject as a search of the subject collection found it: its name and its cosine similarity to the vector
    searched with."""

    name: str
    similarity: float  # 1 - the cosine distance Weaviate returns
```

### `src/rag_advanced/db/weaviate_database.py` (D3)

```python
@dataclass(frozen=True)
class InsertRefusal:
    """What Weaviate refused of an insert: how many objects, and the reason it gave for the first."""

    refused_count: int
    first_reason: str


class WeaviateDatabase:
    ...
    # For the subclasses in db/: the opened client, the error mapping of an operation, the insert and the count.

    def _insert_objects(self, data_objects: Sequence[DataObject]) -> InsertRefusal | None:
        """Insert `data_objects` in one insert_many; return what Weaviate refused, or None when it took them all."""

    def _count_objects(self) -> int:
        """Return the number of objects the collection holds."""
```

- `_insert_objects` runs inside `_rest_errors()`; `WeaviateInsertManyAllFailedError` gives `InsertRefusal(len(data_objects), error.message)`, a result with errors `InsertRefusal(len(result.errors), <the message of the first by index>)`.
- `_count_objects` reads `collection.aggregate.over_all(total_count=True).total_count or 0` inside `_rest_errors()`.
- `SubjectDatabase.insert_subjects` and `count_subjects` call them; their behaviour and `SubjectsRefusedError` are unchanged.
- The module docstring says that `WeaviateDatabase` also holds the insert and the count that both kinds use, and that `SubjectDatabase` derives from it too.

### `src/rag_advanced/db/chunk_database.py` (D7)

```python
class ChunkDatabase(WeaviateDatabase):
    def insert_chunks(self, chunks: Sequence[ChunkRecord]) -> None:
        """Insert `chunks` into the collection; raise ChunksRefusedError when Weaviate refuses any. It never deletes
        or replaces a chunk."""

    def count_chunks(self) -> int: ...                       # unchanged contract
    def search_by_vector(self, vector, chunk_filter, limit) -> list[FoundChunk]: ...   # unchanged
    def search_by_keywords(self, text, chunk_filter, limit) -> list[FoundChunk]: ...   # unchanged
```

An empty sequence inserts nothing. A refusal raises `ChunksRefusedError(refusal.refused_count, len(chunks), refusal.first_reason)`. `_EVERY_CHUNK` and the delete loop go; the module docstring says that the module inserts, counts and searches chunks and never deletes one.

### `src/rag_advanced/db/subject_database.py` (D3, D6)

```python
class SubjectDatabase(WeaviateDatabase):
    def insert_subjects(self, subjects: Sequence[SubjectRecord]) -> None: ...   # unchanged contract
    def count_subjects(self) -> int: ...                                         # unchanged contract

    def search_by_vector(self, vector: Sequence[float], limit: int) -> list[FoundSubject]:
        """Return up to `limit` subjects, the nearest to `vector` first, each with its cosine similarity to it."""
```

`search_by_vector` calls `collection.query.near_vector(near_vector=list(vector), target_vector=_VECTOR_NAME, limit=limit, return_properties=["name"], return_metadata=MetadataQuery(distance=True))` inside `_search_errors()`, and returns `FoundSubject(item.properties["name"], 1.0 - item.metadata.distance)` for each object, in Weaviate's order. The module docstring adds that it searches subjects by vector.

### `src/rag_advanced/db/collection_hints.py` (D10)

```python
def empty_collection_hint(kind: CollectionKind, collection_name: str) -> str:
    """Return what to run for a collection of `kind` that holds nothing: ingest of the kind into it."""
    return f"Run: {_ingest_command(kind, collection_name)}"


def incomplete_collection_hint(kind: CollectionKind, collection_name: str) -> str:
    """Return what to run after a failed write of ingest, which only inserts into an empty collection: the refill."""
    return f"The collection may be incomplete; run {_refill_commands(kind, collection_name)}."
```

| Function | Chunk collection `NovaOpsChunk` | Subject collection `NovaOpsSubject` |
| --- | --- | --- |
| `differing_collection_note` | `The setup does not change a differing collection; what to do is your decision. "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk", run by hand, deletes the collection with all its chunks and creates it anew, empty; "uv run ingest chunks --weaviate-collection NovaOpsChunk" fills it again.` | unchanged |
| `empty_collection_hint` | `Run: uv run ingest chunks --weaviate-collection NovaOpsChunk` (query, the eval) | `Run: uv run ingest subjects --weaviate-collection NovaOpsSubject` (`ingest chunks`) |
| `non_empty_collection_hint` | `Run "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk" first, then "uv run ingest chunks --weaviate-collection NovaOpsChunk".` | unchanged |
| `incomplete_collection_hint` | `The collection may be incomplete; run "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk" first, then "uv run ingest chunks --weaviate-collection NovaOpsChunk".` | unchanged |

Another collection's name takes the place of the production one in every text. The module docstring says that both ingests fill only an empty collection, so the way back for both is the refill.

### The messages, `ingest/ingest_pipeline/shared/messages/` (D4)

```python
@dataclass(frozen=True)
class ChunkedDocumentMessage(Message):              # chunked_document_message.py: subjects removed
    """A document with its metadata and the texts of its chunks, in their order."""
    metadata: DocumentMetadata
    chunk_texts: tuple[str, ...]


@dataclass(frozen=True)
class EmbeddedChunkText:                            # embedded_chunk_text.py, new; a value, not a message
    """The text of one chunk and the vector of that text."""
    text: str
    vector: tuple[float, ...]


@dataclass(frozen=True)
class EmbeddedDocumentMessage(Message):             # embedded_document_message.py, new
    """A document with its metadata and each of its chunks with its vector, in their order."""
    metadata: DocumentMetadata
    chunks: tuple[EmbeddedChunkText, ...]


@dataclass(frozen=True)
class TaggedDocumentMessage(Message):               # tagged_document_message.py: new fields
    """A document with its embedded chunks and its subjects, the most similar first."""
    metadata: DocumentMetadata
    chunks: tuple[EmbeddedChunkText, ...]
    subjects: tuple[FoundSubject, ...]


@dataclass(frozen=True)
class ChunkMessage(Message):                        # chunk_message.py: subjects with their similarities
    """A chunk's text with its document's metadata and subjects."""
    metadata: DocumentMetadata
    subjects: tuple[FoundSubject, ...]
    text: str
```

`DocumentMessage`, `DocumentMetadata` and `EmbeddedChunkMessage(chunk, vector)` are unchanged.

### `processors/chunking/chunking_processor_handler.py`

`ChunkingProcessorHandler(ProcessorHandler[DocumentMessage, ChunkedDocumentMessage])`: the same cut, the same dropping of blank texts; it takes the feeder's message and passes no subjects.

### `processors/embedding/embedding_processor_handler.py`

`EmbeddingProcessorHandler(ProcessorHandler[ChunkedDocumentMessage, EmbeddedDocumentMessage])`, description "gives every chunk of a document the vector of its text": one `embedding_strategy.embed(text)` per chunk text, in order, each kept as `EmbeddedChunkText(text, vector)`. `EmbeddingStrategy`, its factory and `OpenAIEmbeddingStrategy` stay as they are.

### `processors/tagging/subject_tagging_processor_handler.py` (D5)

```python
class SubjectTaggingError(Exception):
    """A document cannot be tagged: it has no chunk, or the search of the subject collection returned no subject."""


class SubjectTaggingProcessorHandler(ProcessorHandler[EmbeddedDocumentMessage, TaggedDocumentMessage]):
    """Tags a document with the subjects nearest to its document vector: the sector of tagging_sector around the
    best subject, at least tagging_min_subjects. Calls no model."""

    def __init__(
        self, ingest_defaults_settings: IngestDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None: ...  # name="subject-tagging"

    def handle(self, message: EmbeddedDocumentMessage) -> TaggedDocumentMessage: ...


def _normalized(vector: Sequence[float]) -> tuple[float, ...]:
    """`vector` divided by its length."""


def _document_vector(chunk_vectors: Sequence[Sequence[float]]) -> tuple[float, ...]:
    """The mean of the chunk vectors, each normalized, normalized itself."""


def _subjects_of(
    found_subjects: Sequence[FoundSubject], tagging_sector: float, tagging_min_subjects: int
) -> tuple[FoundSubject, ...]:
    """The sector around the best subject, filled up to tagging_min_subjects; the most similar first, equal
    similarities in the order of their names."""
```

- `handle` raises `SubjectTaggingError(f"{message.metadata.source}: no chunk to tag")` for a document without a chunk (Requirement 2.9); otherwise it computes `_document_vector` of the chunk vectors, calls `subject_database.search_by_vector(document_vector, subject_count)`, raises `SubjectTaggingError(f"{source}: the subject collection returned no subject")` for an empty answer, and returns `TaggedDocumentMessage(metadata, chunks, _subjects_of(...))`.
- `_document_vector` sums the normalized vectors with `zip(..., strict=True)`, divides by their number and normalizes the mean. The script normalizes the sum without dividing it; both point the same way, and the difference is in the last bits of a float. A chunk vector of another length raises `ValueError`, which stops the run as an `ingest:` error.
- `_subjects_of` sorts by `(-similarity, name)`; the sector is every subject whose similarity is at least `best - tagging_sector`, a run from the start of the sorted list; when it holds fewer than `tagging_min_subjects`, the first `tagging_min_subjects` of the sorted list are kept, which is every subject when there are fewer.
- The handler is called from a yapypl worker thread, as the collector and query's retrieval call their databases.

### `splitters/exploding/chunk_exploding_splitter_handler.py`

`ChunkExplodingSplitterHandler(SplitterHandler[TaggedDocumentMessage, EmbeddedChunkMessage])`: one `EmbeddedChunkMessage(chunk=ChunkMessage(metadata, subjects, text), vector)` per chunk, in their order.

### `collector/chunk_insertion_collector_handler.py` (D8; replaces `chunk_replacement_collector_handler.py`)

```python
@dataclass(frozen=True)
class DocumentReport:
    """What the run wrote for one document."""
    metadata: DocumentMetadata
    subjects: tuple[FoundSubject, ...]
    chunk_count: int


@dataclass(frozen=True)
class IngestResult:
    """The result of a run: its documents in the order of their sources, and the chunks the collection holds."""
    documents: tuple[DocumentReport, ...]
    chunk_count: int  # read back from the collection after the insert


class ChunkInsertionError(Exception):
    """The insert of the chunks failed or left another number of chunks than was inserted."""


class ChunkInsertionCollectorHandler(CollectorHandler[EmbeddedChunkMessage, IngestResult]):
    """Keeps every chunk of the run and, once the input has ended, inserts them into the empty collection.

    yapypl calls `finish` only when every message has passed every step, never after a failure, so a run that
    fails before the end leaves the collection as it was, empty.
    """

    def __init__(self, chunk_database: ChunkDatabase, collection_name: str) -> None: ...  # name="chunk-insertion"
```

`handle` keeps a `ChunkRecord` per message, with the names of the subjects (`tuple(subject.name for subject in chunk.subjects)`), and the `DocumentReport` of its source. `finish` calls `insert_chunks`, then `count_chunks`; any error becomes `ChunkInsertionError(f"the chunks were not fully inserted: {error}. {hint}")`, another count `ChunkInsertionError(f"the collection holds {stored} chunks, but {inserted} were inserted. {hint}")`, with `hint = incomplete_collection_hint(CollectionKind.CHUNKS, collection_name)`.

### `src/rag_advanced/ingest/main.py` (D9, D12)

```python
def create_ingest_pipeline(
    settings: Settings,
    chunk_database: ChunkDatabase,
    subject_database: SubjectDatabase,
    subject_count: int,
    chunking_strategy: ChunkingStrategy,
    embedding_strategy: EmbeddingStrategy,
) -> Pipeline[IngestResult]:
    """Return the ingest pipeline: documents, chunking, embedding, tagging by vector, one message per chunk,
    insert."""
```

- `main()` passes `file_settings.weaviate` to `_ingest_chunks` and, as today, the production name of the kind to `_ingest_subjects`.
- `_ingest_chunks` prints `format_parameters(settings)`, then, in one `with ChunkDatabase(settings.weaviate) as chunk_database, SubjectDatabase(settings.weaviate) as subject_database:`, returns 1 at the first check that fails:
  1. `_collection_problem(chunk_database.check_collection(), CHUNKS, <production chunk name>)`;
  2. `count_chunks() > 0`: `collection <name> already holds <n> chunks; ingest chunks fills only an empty collection` and `non_empty_collection_hint(CHUNKS, name)`;
  3. `_collection_problem(subject_database.check_collection(), SUBJECTS, <production subject name>)`;
  4. `count_subjects() == 0`: `subject collection <name> holds no subjects; ingest chunks takes the subjects of each document from it` and `empty_collection_hint(SUBJECTS, name)`.

  Only then does it open `OpenAIClient()`, create the chunking and embedding strategies, run the pipeline with `anyio.run` and print `format_report`. `DatabaseUnavailableError` and `PipelineRunError` are handled as today.
- `format_parameters` replaces the line of the LLM tagger: `tagging` with `by vector from <subject collection>: tagging_sector=<value!r>, tagging_min_subjects=<value!r>`.
- `format_report` writes the subjects column as `", ".join(f"{subject.name} {subject.similarity:.2f}" for subject in report.subjects)`; the other columns and the last line are unchanged.
- `_failure_text` treats `ChunkInsertionError` as it treated `ChunkReplacementError`: `ingest: <error>`, which carries the hint. `SubjectTaggingError`, a failed search and a feeder error give `ingest: <error>` and `The collection was not changed.`; an `OpenAIError` gives `OpenAI: <error>` and the same line.
- The module docstring gives `uv run ingest chunks --weaviate-collection <name> --tagging-sector 0.06 --tagging-min-subjects 2` as an example, says that `ingest chunks` chunks and embeds each document and takes its subjects by vector from the subject collection, fills only an empty chunk collection, a refill being `uv run migrate chunks --recreate --weaviate-collection <name>` first, and calls OpenAI only for one embedding per chunk.

The parameters of the acceptance run, `uv run ingest chunks --weaviate-collection NovaOpsChunkCheck` from the repository with the settings of `settings.toml`:

```text
source     /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/data
strategy   fixed_size: tokenizer='word', chunk_size=250, chunk_overlap=50
embedding  text-embedding-3-large
tagging    by vector from NovaOpsSubject: tagging_sector=0.04, tagging_min_subjects=3
```

The form of the report, as the test of `main` prints it (Requirement 8.3): its two stub documents, `last_updated` 2024-08-05 in the test's frontmatter, its stub chunking, and a stub subject search that gives every document the same similarities, 0.52, 0.47, 0.44 and 0.30. With Δ = 0.04 the sector holds only the best subject (0.52 − 0.04 = 0.48), so each document takes the three best:

```text
handbook/severance.md          all      2024-08-05  careers_titles_and_promotions 0.52, severance_and_termination 0.47, managing_people 0.44  2 chunks
manager_playbook/promotion.md  manager  2024-08-05  careers_titles_and_promotions 0.52, severance_and_termination 0.47, managing_people 0.44  3 chunks
wrote 5 chunks of 2 documents to TestOtherChunk
```

The refusals of checks 2 and 4, on standard error, for the collections of the acceptance:

```text
collection NovaOpsChunkVectorSubjects already holds 388 chunks; ingest chunks fills only an empty collection
Run "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunkVectorSubjects" first, then "uv run ingest chunks --weaviate-collection NovaOpsChunkVectorSubjects".
```

```text
subject collection NovaOpsSubject holds no subjects; ingest chunks takes the subjects of each document from it
Run: uv run ingest subjects --weaviate-collection NovaOpsSubject
```

### Callers outside ingest (D10)

`query/main.py` calls `empty_collection_hint(CollectionKind.CHUNKS, collection_name)` and `evals/main.py` `empty_collection_hint(CollectionKind.CHUNKS, name)`; both already import `CollectionKind`, and the texts they print do not change.

## Cost

One run of `ingest chunks` makes no LLM call (Requirement 5.6):

| Call | Tokens per full ingest | Price | Cost |
| --- | --- | --- | --- |
| Embedding, `fixed_size`, the default (50 of 250 words repeated) | about 128,000 | USD 0.13 / 1M | about USD 0.017 |
| Embedding, `sentence_packing` | about 102,000 | USD 0.13 / 1M | about USD 0.013 |
| Search of the subject collection, one per document | none | the local Weaviate | none |

Conditions: the corpus is 32 documents and 78,324 words (`wc -w`, frontmatter included); 1.3 tokens per English word, an assumption; one request per chunk; the price of `[embedding]` in `settings.toml`, standard tier, checked on 2026-12-01. The token counts are those of "Cost of one run" of the stage 2 design. Before this stage a run cost about USD 0.11 to 0.35, almost all of it the tagging at `reasoning_effort = "xhigh"`.

## Testing

`uv run pytest` runs without Docker, Weaviate, network access or `.env`, and calls no model. The test doubles follow "Names" in `CLAUDE.md`. In `tests/ingest/test_ingest_main.py`: `StubChunkDatabase` gains a held count and `insert_chunks`; `RefusingChunkDatabase` and a new `MiscountingChunkDatabase`; `StubSubjectDatabase` gains `search_by_vector`, which records its `requests` and answers with fixed `FoundSubject` values; a new `FailingSubjectSearchDatabase`; `StubbedRun` replaces both databases and no longer the tagging factory.

| File | Tests |
| --- | --- |
| `tests/test_settings.py` | By the skill: `settings_data()` with the two keys and without `[ingest.tagging]`. Requirement 8.2: the real `settings.toml` loads with 0.04 and 3; both parameters set their keys; a negative `tagging_sector`, a `tagging_min_subjects` of 0 and of 2.5 are refused. |
| `tests/db/test_collection_hints.py` | Every cell of the table of Requirement 7.1, for a production and another collection of each kind; `empty_collection_hint` of both kinds. |
| `tests/ingest/test_ingest_main.py` | Requirement 8.3. `create_ingest_pipeline` run: the records in order with the subject names, the vectors, the search given the number of subjects; each check of Requirement 5.2 that fails, among them a collection that holds chunks, a missing and a differing subject collection and an empty one, each without a model call, a search or an insert; the parameters lines; `--tagging-sector 0.1 --tagging-min-subjects 1` taking two subjects where the defaults take three; the report; a failed embedding, a failed search, a document without a chunk, a refused insert and another count; `ingest subjects --tagging-sector 0.1` refused with exit code 2; every existing case kept with its outcome, the log `["count_chunks", "insert_chunks", "count_chunks"]` in place of `["replace_chunks", "count_chunks"]`. |
| `tests/ingest/ingest_pipeline/processors/chunking/test_chunking_processor_handler.py` | The chunk texts from a `DocumentMessage`, blank ones dropped, no subjects. |
| `tests/ingest/ingest_pipeline/processors/embedding/test_embedding_processor_handler.py` | One strategy call per chunk text, in order; each `EmbeddedChunkText` with its text and vector. |
| `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` | Rewritten, Requirement 8.4.3. The document vector of `(2, 0)` and `(0, 1)` is `(√½, √½)`, where a mean without the normalization would give `(0.894…, 0.447…)`; the search given that vector and the subject count; a sector of four above a minimum of three; a sector of one filled to three; a collection of two subjects with a minimum of three; Δ = 0; a subject exactly at the edge, with values exact in binary (best 0.75, Δ 0.25, another at 0.5); equal similarities in the order of their names; the same message twice giving equal subjects; a document without a chunk and an empty search answer raising `SubjectTaggingError`. |
| `tests/ingest/ingest_pipeline/splitters/exploding/test_chunk_exploding_splitter_handler.py` | One `EmbeddedChunkMessage` per chunk, in order, each with its text, vector, metadata and subjects. |
| `tests/ingest/ingest_pipeline/collector/test_chunk_insertion_collector_handler.py` | Renamed from `test_chunk_replacement_collector_handler.py`. Nothing inserted before `finish`; then one `insert_chunks` with the records in order and the names of the subjects, one `count_chunks`, no other call, and the result with the similarities; a refused insert and another count raise `ChunkInsertionError` with the refill hint. |
| `tests/db/test_chunk_database_weaviate.py` (marker `weaviate`) | On `TestNovaOpsChunk`: `insert_chunks` writes the properties and vectors; `count_chunks` is 0, then 3; the collection matches after a write; a refused write, made deterministic (D13); the search fixture fills with `insert_chunks`. The test of the last replacement goes with `replace_chunks`. |
| `tests/db/test_subject_database_weaviate.py` (marker `weaviate`) | Added: three subjects with direction vectors at 0°, 30° and 60° in the plane of the first two elements; a search at 10° with a limit of 3 returns them in that order, each with a similarity within 0.000001 of `cos(10°)`, `cos(20°)` and `cos(50°)`. |
| Removed | `tests/ingest/ingest_pipeline/processors/tagging/strategy/test_openai_subject_tagging_strategy.py`, with its `integration` test. |

## Documentation

- `README.md`, "Development": the row "Fill a chunk collection from `data/`" says "chunk and embed every document, take its subjects by vector from the subject collection, then insert all chunks into the empty collection; calls OpenAI (cost below)"; the row of the other chunking strategy adds `... --tagging-sector 0.06`; the paragraph on `uv run ingest chunks` names `--tagging-sector` and `--tagging-min-subjects` among its parameters, says that it runs only when the chunk collection matches and holds no chunk and the subject collection matches and holds subjects, that a refill is `uv run migrate chunks --recreate --weaviate-collection <name>` first, and that the subject collection is prepared first with `uv run migrate subjects` and `uv run ingest subjects --weaviate-collection NovaOpsSubject`; the paragraph on its cost gives the figures and conditions of "Cost". The paragraph on the production collections says that every ingest fills only an empty collection.
- `docs/PROJECT_MAP.md`: the tree drops `processors/tagging/strategy/` and gives `collector/chunk_insertion_collector_handler.py`; the `settings.toml` row names `tagging_sector` and `tagging_min_subjects` of `[ingest.defaults]` and no longer the tagger; the `data/subjects.json` row says only the LLM planner reads `[subjects]`; the `src/rag_advanced/db/` row says `ChunkDatabase` inserts, counts and searches chunks and never deletes one, and `SubjectDatabase` also searches subjects by vector; the `src/rag_advanced/ingest/` row says `ingest chunks` fills only an empty chunk collection.
- The docstrings of `ingest/main.py`, `chunk_database.py`, `subject_database.py` and `collection_hints.py`, as above.
- The brief and the specs of stages 1 to 6 stay as they are.

## Known behaviour

- A run of `ingest chunks` opens two Weaviate clients, one per database, both through `WeaviateDatabase`.
- Every chunk vector of the corpus stays in memory until the insert, as the records did before this stage; 388 vectors of 3,072 numbers.
- A failed insert can leave some chunks in the collection; the next run is refused until the refill.
- The counts before the pipeline and the insert at its end are separate steps; a write into either collection by another process between them is not guarded against.
- The subject definition records no vector dimension. A subject collection filled with another embedding model than the chunks matches it; its search then fails inside the pipeline with Weaviate's message as `ingest: <error>`, before any write.
- The names of the subject collection are not compared with `[subjects]` (requirements, "Introduction").
- The subjects of `NovaOpsChunk` stay those of its LLM tags until Yuri refills it; after a refill, query's LLM planner runs over subjects by vector, a combination the experiments did not measure.
- Similarities of subjects within float rounding of the edge of the sector depend on the last bits of the vectors; two ingests can differ there (non-functional requirement 2).

## Acceptance

The steps of Requirement 10. Steps 10.2, 10.3, 10.5, 10.6 and 10.7 call no model. Step 10.4 calls OpenAI and runs only on Yuri's word; it costs about USD 0.017 under the conditions of "Cost".

- For 10.5 the agent reads the chunks of `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects` with their vectors, and the subjects of `NovaOpsSubject` with theirs, through Weaviate's REST API (`GET /v1/objects?class=<name>&include=vector&limit=<all>`), saves the answers in the session's scratchpad and compares them with a script there: per source, the subjects of both collections, and for a difference the similarities of every subject computed from each collection's chunk vectors by the rule of the glossary. The script is not part of the application and calls no model.
- For 10.6 the agent runs `uv run python evals/experiments/scripts/unreachable_chunks.py NovaOpsChunkCheck`, which only reads; it must report `388 stored, 388 reached by 5 searches, 0 never`.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 The chunk ingest in its new order | the messages (D4); the chunking, embedding and splitter handlers; `create_ingest_pipeline` |
| 2 Subject tagging by vector | `subject_tagging_processor_handler.py` (D5); `SubjectDatabase.search_by_vector` and `FoundSubject` (D6) |
| 3 The levers of the vector tagging | "Settings" (D1); `_add_chunk_arguments` (D12) |
| 4 The LLM tagger goes | D11; "Settings" |
| 5 Ingest chunks on the command line | `ingest/main.py` (D2, D9); "Cost" |
| 6 The chunk collection is filled only when it is empty | `ChunkDatabase.insert_chunks` (D3, D7); `ChunkInsertionCollectorHandler` (D8) |
| 7 The hints follow the refill | `collection_hints.py` (D10) |
| 8 Tests | "Testing" (D13) |
| 9 Documentation | "Documentation" |
| 10 Acceptance | "Acceptance" |
