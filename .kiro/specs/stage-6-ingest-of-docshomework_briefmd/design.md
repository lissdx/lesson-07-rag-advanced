# Design: Stage 6, Ingest fills the subject collection

## Overview

This design carries out [`requirements.md`](requirements.md). It adds:

- the required subcommands `chunks` and `subjects` of `ingest`, as `argparse` subparsers like those of `migrate` (D5);
- `subjects_source` in `[ingest.defaults]`, the subject file, with the settings module and its tests (decision `subjects-source-setting`);
- the pipeline of `ingest subjects`: five handlers and their messages, in the folders of their roles in `ingest/ingest_pipeline/`, beside the handlers of the chunk ingest (D2);
- `db/subject_database.py`: `SubjectDatabase`, a subclass of `WeaviateDatabase`, which inserts and counts the subjects of a subject collection and derives each id from its name (D4);
- the rule that `ingest subjects` fills only an empty subject collection: it counts the subjects before the pipeline, refuses a collection that holds any, and its collector inserts and never deletes or replaces (D1, D8);
- the hints of `db/collection_hints.py` that name `ingest` with its subcommand, and the hint of the refill (D11);
- the tests, and the changes to `README.md` and `docs/PROJECT_MAP.md`.

`ingest chunks` keeps its pipeline, handlers, messages, settings and messages to the person; its code moves under the subcommand and nothing else of it changes. `ChunkDatabase` and `WeaviateDatabase` are not changed.

```text
uv run ingest {chunks|subjects} --weaviate-collection <name> [options of the kind]
  │  argparse: no subcommand, another one, or an option of the other kind ─▶ usage on stderr, exit 2; nothing loaded
  │  require_collection_name(given, kind)          ─▶ "--weaviate-collection is required: ...", exit 1
  │  load_settings, apply_parameters("ingest", given) ─▶ "settings: ...", exit 1
  │  confirm_collection_write(file [weaviate], name)  ─▶ "not confirmed; nothing was changed", exit 1
  │  load_secrets                                    ─▶ "secrets: ...\nCopy .env.example to .env and fill it in.", exit 1
  ▼
chunks:   _ingest_chunks(settings, production name)   the body of stage 2, unchanged
subjects: _ingest_subjects(settings, production name)
            print format_subject_parameters(settings)
            SubjectDatabase(settings.weaviate)        ─▶ DatabaseUnavailableError: "Run: make weaviate-up", exit 1
              check_collection() against the subject definition
                missing / differing                   ─▶ state + hint or note, exit 1; no model call, no write
              count_subjects() > 0                    ─▶ "collection <name> already holds <n> subjects; ..."
                                                         + the refill hint, exit 1; no model call, no write
              pipeline "ingest-subjects":
                SubjectFileFeederHandler               reads and checks the whole file; one message
                SubjectChunkingProcessorHandler        the subject chunk of every subject
                SubjectChunkExplodingSplitterHandler   one message per subject chunk
                SubjectEmbeddingProcessorHandler       the vector of its subject text (EmbeddingStrategy)
                SubjectInsertionCollectorHandler       finish(): insert_subjects, count_subjects
            print format_subject_report(result, name), exit 0
```

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` ("Already decided", "Open", "Stages"), with Yuri's edits of "Stages", item 6, and of "Open", "Refilling a chunk collection", made during the design review; the stage 5 requirements, design and decisions; `settings.toml` and `src/rag_advanced/settings.py` (`apply_parameters`, `_parameter_names_differ`); every module of `src/rag_advanced/db/` and `src/rag_advanced/ingest/`; `migrate/main.py` (its subparsers); the callers of `empty_collection_hint` and `incomplete_collection_hint` in `query/main.py`, `evals/main.py` and the chunk collector; `tests/ingest/test_ingest_main.py` (its stubs) and `tests/db/test_weaviate_database_weaviate.py`; `README.md`, "Development"; `docs/PROJECT_MAP.md`; `data/subjects.json`; `evals/experiments/scripts/create_subject_collection.py`; `evals/EXPERIMENTS.md`, sections 7 and 8.
- yapypl `v0.1.0` in `.venv`: `FeederHandler.produce`, `ProcessorHandler.handle`, `SplitterHandler.handle` returning a `Sequence`, which the splitter stage sends in order, and `CollectorHandler.finish`, which runs only after every message has passed every step.
- `weaviate-client` 4.25.1 in `.venv`: `weaviate.util.generate_uuid5`, `weaviate.classes.data.DataObject` with `uuid`.
- GitHub issue #3 could not be read: `gh` cannot read its configuration in this sandbox, and the public API answers 404.
- No web page, and no model call.

## Design decisions

D1 and D2 are Yuri's decisions, as are `subjects-source-setting`, `vocabulary-check` and `subject-ids` of the requirements. D3 to D13 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's decision. `ingest subjects` writes only into an empty subject collection and never replaces subjects. Before the pipeline and before any model call it counts the subjects of the collection; when it holds any, it writes nothing and prints that the collection already holds subjects, with the hint to run `uv run migrate subjects --recreate --weaviate-collection <name>` first. The collector inserts the subjects of the run once every subject is embedded, then reads the count back. A failed or incomplete insert leaves a collection that is not empty, so its hint names `migrate subjects --recreate` before `ingest subjects`. There is no replace operation for subjects, and `ChunkDatabase` is not touched. | The brief, "Stages", item 6, and "Open", "Refilling a chunk collection": deleting and writing anew is the pattern under which the HNSW index of `NovaOpsChunk` lost 61 chunks (`evals/EXPERIMENTS.md`, section 1); the next stage gives `ingest chunks` the same rule. |
| D2 | Yuri's decision, the recommended option. The handlers and messages of the subject ingest live in the same `ingest/ingest_pipeline/` tree as those of the chunk ingest, each in the folder of its role: `feeder/subject_file_feeder_handler.py`, `processors/chunking/subject_chunking_processor_handler.py`, `splitters/exploding/subject_chunk_exploding_splitter_handler.py`, `processors/embedding/subject_embedding_processor_handler.py`, `collector/subject_insertion_collector_handler.py`, and five modules in `shared/messages/`. | One application, ingest, with one place per role. The subject embedding handler uses the same `EmbeddingStrategy` as the chunk one and sits beside it and its `strategy/`. |
| D3 | The names of the subject ingest. Messages: `SubjectEntry` (one subject as the file gives it: `name`, `description`), `SubjectVocabularyMessage` (the feeder's message: every `SubjectEntry` of the file), `SubjectChunkMessage` (`name`, `description`, `text`), `ChunkedSubjectVocabularyMessage` (every `SubjectChunkMessage`), `EmbeddedSubjectChunkMessage` (`subject_chunk`, `vector`). Handlers: `SubjectFileFeederHandler`, `SubjectChunkingProcessorHandler`, `SubjectChunkExplodingSplitterHandler`, `SubjectEmbeddingProcessorHandler`, `SubjectInsertionCollectorHandler`. Results and errors: `SubjectIngestResult`, `SubjectFileFormatError`, `SubjectInsertionError`. | "Names" in `CLAUDE.md`: a name states its role in full and ends in what it implements; each mirrors its chunk counterpart, and the collector is named after what it does, as `ChunkReplacementCollectorHandler` is. |
| D4 | `SubjectRecord(name, description, vector)` joins `ChunkRecord` in `db/collection_definition.py`: the properties of the subject definition, in its order, and the vector. `SubjectDatabase(weaviate_settings)` in the new `db/subject_database.py` derives from `WeaviateDatabase` with the kind `subjects` and has `insert_subjects(subjects)` and `count_subjects()`. `insert_subjects` inserts in one `insert_many` and raises `SubjectsRefusedError(refused_count, subject_count, first_reason)` for a partial or a total refusal, as the insert of `replace_chunks` raises `ChunksRefusedError`. Its private `_data_object_of` writes the vector under the definition's vector name, `subject`, and the id `generate_uuid5(subject.name)`; that function of `weaviate-client` stays inside `db/`. | Stage 5 D1: "the subject ingest adds it, with its operations, as another subclass". Requirements 4.5, 4.6 (decision `subject-ids`) and 4.8: the id rule has one owner, the module that writes subjects. D1: no delete, no replace. |
| D5 | `ingest/main.py` parses with `add_subparsers(dest="kind", required=True)`, one subparser per `CollectionKind`, each with `argument_default=argparse.SUPPRESS`, as `migrate` does. `chunks` holds every option of today with its help; `subjects` holds `--weaviate-collection` (`dest=collection_parameter_name(SUBJECTS)`) and `--source` (`dest="subjects_source"`, `type=Path`). `main()` runs the common checks for the kind (name, settings, guard, secrets) and then `_ingest_chunks` or `_ingest_subjects`. | Requirements 1.2 and 1.3: a missing or unknown subcommand, or an option of the other kind, is `argparse`'s own error, exit 2, before any settings are read. Requirement 5.2: the order of the checks is the chunk ingest's, written once. |
| D6 | The chunk functions keep their names: `create_ingest_pipeline`, `format_parameters` and `format_report`, and `PIPELINE_NAME = "ingest"`. The subject ones are `create_subject_ingest_pipeline`, `format_subject_parameters`, `format_subject_report` and `SUBJECT_PIPELINE_NAME = "ingest-subjects"`. `_ingest_chunks` is today's body of `main()` from `print(format_parameters(settings))` on, unchanged but for D7. | Requirement 2.2. A rename of the chunk names would be a refactor no requirement asks for. |
| D7 | The check of a collection's state against the hints, written today in `main()`, becomes one private `_collection_problem(state, kind, production_collection_name) -> str | None` used by both kinds: `None` when matching; else the state's message and `missing_collection_hint` or `differing_collection_note` of the kind. | One rule for both kinds in `main.py`; Requirement 5.2.7. |
| D8 | `_ingest_subjects` calls `count_subjects()` right after the collection check, on the same opened `SubjectDatabase` and before it opens the OpenAI client. A count above 0 prints `collection <name> already holds <n> subjects; ingest subjects fills only an empty collection` and `non_empty_collection_hint(CollectionKind.SUBJECTS, name)` on standard error and returns 1. The first line is written in `main.py`, as the state messages are written by the code that found the state; the hint comes from `collection_hints.py`. | Requirement 5.2.8 and D1: before any model call and before the pipeline. |
| D9 | `SubjectFileFeederHandler(ingest_defaults_settings)` reads `subjects_source`, as UTF-8 JSON, checks every item, and either raises one `SubjectFileFormatError` with every problem or yields one `SubjectVocabularyMessage`. The problem lines are those of the table in "Components"; `<file>` is the path as the settings give it, absolute. | Requirements 3.3 to 3.6; the form of `DocumentFormatError` of the corpus feeder. |
| D10 | The subject text has one owner in the application: the private `_subject_text(name, description)` of `subject_chunking_processor_handler.py`, `f"{name.replace('_', ' ')}: {description}"`. | Requirement 4.4. `create_subject_collection.py` keeps its own line 58 as history (Scope). |
| D11 | `collection_hints.py`: `incomplete_collection_hint(kind, collection_name)` takes the kind first, as `missing_collection_hint` does, and gives each kind its own way back: `ingest chunks` again, or the refill for subjects. A new `non_empty_collection_hint(kind, collection_name)` gives the refill. `empty_collection_hint(collection_name)` keeps its signature and names `ingest chunks`; `differing_collection_note(kind, collection_name)` ends with the ingest command of the kind. Two private functions write the commands: `_ingest_command(kind, collection_name)` and `_refill_commands(kind, collection_name)`, which joins `migrate <kind> --recreate` and `ingest <kind>`. The chunk collector passes `CollectionKind.CHUNKS`. | Requirement 6, one owner of the command texts. `non_empty_collection_hint` takes the kind as every hint function of the module does; in this stage only `ingest subjects` calls it, and the next stage (brief, "Open") calls it for chunks. |
| D12 | `_failure_text` of `ingest/main.py` treats `SubjectInsertionError` as it treats `ChunkReplacementError`: `ingest: <error>`, which carries the hint; a feeder error and an OpenAI error keep their texts and `The collection was not changed.` | Requirements 5.4 and 3.5, in the form of the chunk ingest. |
| D13 | The tests of the subject handlers mirror their modules in `tests/ingest/ingest_pipeline/`; the cases of `ingest subjects` join `tests/ingest/test_ingest_main.py`; the `weaviate` tests of `SubjectDatabase` go into a new `tests/db/test_subject_database_weaviate.py`. | `tests/` mirrors `src/`, one test file per module, each name unique (`CLAUDE.md`, "Names"). |

## Settings

`[ingest.defaults]` gains `subjects_source` beside `source`, and its comment says which parameter sets each key (Requirement 3.1):

```toml
# --- Ingest ------------------------------------------------------------------
# Defaults of ingest command-line parameters. A key is named like its
# parameter (source -> --source), except subjects_source, which --source of
# ingest subjects sets.
[ingest.defaults]
source = "data"                           # folder with the corpora (--source of ingest chunks)
subjects_source = "data/subjects.json"    # the subject file (--source of ingest subjects)
strategy = "fixed_size"                   # chunking strategy, a table below (--strategy)
```

The `settings-from-toml` skill (Update) adds `subjects_source: Path` to the model `IngestDefaults` and the key to `settings_data()` of `tests/test_settings.py`. `apply_parameters` is unchanged: `subjects_source` is a key of `[ingest.defaults]`, so `apply_parameters(file_settings, "ingest", {"subjects_source": ...})` sets it, and its path, given relative, is taken from the current folder; a path from the file is taken from the folder of `settings.toml`. No shared parameter is named `subjects_source` (`[subjects]` gives only `subjects_names`), so `_parameter_names_differ` passes.

## Components

### `src/rag_advanced/db/collection_definition.py` (D4)

```python
@dataclass(frozen=True)
class SubjectRecord:
    """One subject as the collection holds it: the properties of the subject definition, in its order, and the vector."""

    name: str
    description: str
    vector: tuple[float, ...]
```

A test checks that the fields of `SubjectRecord` other than `vector` are the properties of `SUBJECT_COLLECTION_DEFINITION`, in their order.

### `src/rag_advanced/db/subject_database.py` (new; D1, D4)

```python
# The one vector of the definition, under which a subject's vector is written.
_VECTOR_NAME = SUBJECT_COLLECTION_DEFINITION.vectors[0].name


class SubjectsRefusedError(Exception):
    """Weaviate refused one or more subjects of an insert."""

    def __init__(self, refused_count: int, subject_count: int, first_reason: str) -> None:
        super().__init__(f"Weaviate refused {refused_count} of {subject_count} subjects; the first reason: {first_reason}")
        self.refused_count = refused_count
        self.first_reason = first_reason


class SubjectDatabase(WeaviateDatabase):
    """The subject collection: the schema operations of WeaviateDatabase and the operations on subjects.

    It inserts and counts; it never deletes or replaces a subject. Filling a
    collection again is `migrate subjects --recreate` first.
    """

    def __init__(self, weaviate_settings: Weaviate) -> None:
        super().__init__(weaviate_settings, CollectionKind.SUBJECTS)

    def insert_subjects(self, subjects: Sequence[SubjectRecord]) -> None:
        """Insert `subjects` into the collection; raise SubjectsRefusedError when Weaviate refuses any."""

    def count_subjects(self) -> int:
        """Return the number of subjects the collection holds."""


def _data_object_of(subject: SubjectRecord) -> DataObject:
    """The object Weaviate stores for a subject; its id is derived from its name, as in the NovaOpsSubject of the
    experiments, so a subject has the same id after every refill."""
```

- `insert_subjects` runs inside `_rest_errors()`: `collection.data.insert_many([...])`; `WeaviateInsertManyAllFailedError` becomes `SubjectsRefusedError(len(subjects), len(subjects), error.message)`, and a result with errors `SubjectsRefusedError(len(result.errors), len(subjects), <the message of the first>)`. An empty sequence inserts nothing.
- `count_subjects` reads `collection.aggregate.over_all(total_count=True).total_count or 0` inside `_rest_errors()`.
- `_data_object_of` gives `properties={"name": ..., "description": ...}`, `uuid=generate_uuid5(subject.name)` and `vector={_VECTOR_NAME: list(subject.vector)}`.

### `src/rag_advanced/db/collection_hints.py` (D11)

```python
def missing_collection_hint(kind: CollectionKind, collection_name: str, production_collection_name: str) -> str: ...  # unchanged
def differing_collection_note(kind: CollectionKind, collection_name: str) -> str: ...
def empty_collection_hint(collection_name: str) -> str: ...
def non_empty_collection_hint(kind: CollectionKind, collection_name: str) -> str: ...
def incomplete_collection_hint(kind: CollectionKind, collection_name: str) -> str: ...
def _ingest_command(kind: CollectionKind, collection_name: str) -> str: ...    # uv run ingest <kind> --weaviate-collection <name>
def _refill_commands(kind: CollectionKind, collection_name: str) -> str: ...
# "uv run migrate <kind> --recreate --weaviate-collection <name>" first, then "uv run ingest <kind> --weaviate-collection <name>"
```

`_RECREATE_CONSEQUENCES` becomes a text per kind with a place for the ingest command, and a second table gives `incomplete_collection_hint` its text per kind:

| Function | Chunk collection `NovaOpsChunk` | Subject collection `NovaOpsSubject` |
| --- | --- | --- |
| `differing_collection_note` | `The setup does not change a differing collection; what to do is your decision. "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk", run by hand, deletes the collection with all its chunks and creates it anew; "uv run ingest chunks --weaviate-collection NovaOpsChunk" has to run again after it.` | `The setup does not change a differing collection; what to do is your decision. "uv run migrate subjects --recreate --weaviate-collection NovaOpsSubject", run by hand, deletes the collection with all its subjects and creates it anew, empty; "uv run ingest subjects --weaviate-collection NovaOpsSubject" fills it again.` |
| `empty_collection_hint` | `Run: uv run ingest chunks --weaviate-collection NovaOpsChunk` | not called |
| `non_empty_collection_hint` | not called in this stage | `Run "uv run migrate subjects --recreate --weaviate-collection NovaOpsSubject" first, then "uv run ingest subjects --weaviate-collection NovaOpsSubject".` |
| `incomplete_collection_hint` | `The collection may be incomplete; run "uv run ingest chunks --weaviate-collection NovaOpsChunk" again.` | `The collection may be incomplete; run "uv run migrate subjects --recreate --weaviate-collection NovaOpsSubject" first, then "uv run ingest subjects --weaviate-collection NovaOpsSubject".` |

Another collection's name takes the place of the production one in every text. The module docstring names `ingest <kind>` in place of `ingest`, and the hint for a collection that already holds objects.

### The messages, `ingest/ingest_pipeline/shared/messages/` (D3)

```python
@dataclass(frozen=True)
class SubjectEntry:                                   # subject_entry.py
    """One subject as the subject file gives it."""
    name: str
    description: str


@dataclass(frozen=True)
class SubjectVocabularyMessage(Message):              # subject_vocabulary_message.py
    """Every subject of the subject file, in the order of the file."""
    subjects: tuple[SubjectEntry, ...]


@dataclass(frozen=True)
class SubjectChunkMessage(Message):                   # subject_chunk_message.py
    """A subject with the text whose embedding is its vector."""
    name: str
    description: str
    text: str


@dataclass(frozen=True)
class ChunkedSubjectVocabularyMessage(Message):       # chunked_subject_vocabulary_message.py
    """The subject chunk of every subject, in the order of the file."""
    subject_chunks: tuple[SubjectChunkMessage, ...]


@dataclass(frozen=True)
class EmbeddedSubjectChunkMessage(Message):           # embedded_subject_chunk_message.py
    """A subject chunk with the vector of its text."""
    subject_chunk: SubjectChunkMessage
    vector: tuple[float, ...]
```

### `feeder/subject_file_feeder_handler.py` (D9)

```python
class SubjectFileFormatError(Exception):
    """The subject file cannot be read whole; one line per problem, "<file>: <what is wrong>"."""


class SubjectFileFeederHandler(FeederHandler[SubjectVocabularyMessage]):
    """Gives one message with every subject of the subject file, after the whole file has been checked."""

    def __init__(self, ingest_defaults_settings: IngestDefaults) -> None: ...  # name="subject-file"
    def produce(self) -> Iterator[SubjectVocabularyMessage]: ...
```

The checks of Requirement 3.4 and their lines; the checks of one item are all made, and every item is checked:

| Problem | Line | Then |
| --- | --- | --- |
| The file cannot be read (missing, a folder, not UTF-8) | `<file>: cannot be read: <reason>` | stop |
| Not JSON | `<file>: not JSON: <parser's message>` | stop |
| Not a list | `<file>: the subjects are not a list` | stop |
| An empty list | `<file>: the list of subjects is empty` | stop |
| An item that is not an object | `<file>: item <n> is not an object` | next item |
| No `name` or no `description` | `<file>: item <n> has no 'name'` | |
| Another key | `<file>: item <n>: key 'tags' is not allowed` | |
| Not a text | `<file>: item <n>: 'name' is not a text` | |
| Nothing but spaces | `<file>: item <n>: 'description' is empty` | |
| A repeated name | `<file>: item <n>: name 'pay_and_benefits' is also the name of item <m>` | |

The `<reason>` of a file that cannot be read is the `strerror` of the `OSError`, or the message of the `UnicodeDecodeError`. The message's `SubjectEntry` values keep the texts as the file gives them.

### `processors/chunking/subject_chunking_processor_handler.py` (D10)

```python
class SubjectChunkingProcessorHandler(ProcessorHandler[SubjectVocabularyMessage, ChunkedSubjectVocabularyMessage]):
    """Turns each subject into its subject chunk; calls no model."""  # name="subject-chunking"


def _subject_text(name: str, description: str) -> str:
    """The text whose embedding is a subject's vector, as create_subject_collection.py made it (line 58)."""
    return f"{name.replace('_', ' ')}: {description}"
```

### `splitters/exploding/subject_chunk_exploding_splitter_handler.py`

`SubjectChunkExplodingSplitterHandler(SplitterHandler[ChunkedSubjectVocabularyMessage, SubjectChunkMessage])`, `name="subject-chunk-exploding"`: returns the subject chunks of the message as a list, in their order; yapypl sends them in that order.

### `processors/embedding/subject_embedding_processor_handler.py`

`SubjectEmbeddingProcessorHandler(ProcessorHandler[SubjectChunkMessage, EmbeddedSubjectChunkMessage])`, `name="subject-embedding"`, takes the `EmbeddingStrategy` of the run and returns `EmbeddedSubjectChunkMessage(subject_chunk=message, vector=strategy.embed(message.text))`. `EmbeddingStrategy`, `OpenAIEmbeddingStrategy` and `EmbeddingStrategyFactory` stay as they are; `EmbeddingProcessorHandler` of the chunk ingest stays as it is.

### `collector/subject_insertion_collector_handler.py` (D1)

```python
@dataclass(frozen=True)
class SubjectIngestResult:
    """The result of a run: its subjects in the order of the file, and the subjects the collection holds."""

    subjects: tuple[SubjectEntry, ...]
    subject_count: int  # read back from the collection after the insert


class SubjectInsertionError(Exception):
    """The insert of the subjects failed or left another number of subjects than was inserted."""


class SubjectInsertionCollectorHandler(CollectorHandler[EmbeddedSubjectChunkMessage, SubjectIngestResult]):
    """Keeps every subject of the run and, once the input has ended, inserts them into the empty collection.

    yapypl calls `finish` only when every message has passed every step, never after a failure, so a run that
    fails before the end leaves the collection as it was, empty.
    """

    def __init__(self, subject_database: SubjectDatabase, collection_name: str) -> None: ...  # name="subject-insertion"
```

`handle` keeps a `SubjectRecord` and a `SubjectEntry` per message. `finish` calls `insert_subjects` and `count_subjects`; any error becomes `SubjectInsertionError(f"the subjects were not fully inserted: {error}. {hint}")`, and another count `SubjectInsertionError(f"the collection holds {stored} subjects, but {inserted} were inserted. {hint}")`, with `hint = incomplete_collection_hint(CollectionKind.SUBJECTS, collection_name)`. It deletes and replaces nothing.

### `src/rag_advanced/ingest/main.py` (D5, D6, D7, D8, D12)

```python
def main() -> int:
    arguments = _parse_arguments()
    kind = CollectionKind(arguments.pop("kind"))
    # require_collection_name(arguments, kind); load_settings; apply_parameters(file_settings, "ingest", arguments);
    # confirm_collection_write(file_settings.weaviate, collection_name_of(settings.weaviate, kind)); load_secrets
    production_collection_name = collection_name_of(file_settings.weaviate, kind)
    if kind is CollectionKind.CHUNKS:
        return _ingest_chunks(settings, production_collection_name)
    return _ingest_subjects(settings, production_collection_name)


def create_subject_ingest_pipeline(settings: Settings, subject_database: SubjectDatabase,
                                   embedding_strategy: EmbeddingStrategy) -> Pipeline[SubjectIngestResult]:
    """Return the subject ingest pipeline: the file, subject chunks, one message per subject, embedding, insert."""


def format_subject_parameters(settings: Settings) -> str: ...
def format_subject_report(result: SubjectIngestResult, collection_name: str) -> str: ...
```

- `_ingest_subjects` prints `format_subject_parameters(settings)` and opens `SubjectDatabase(settings.weaviate)`. It returns 1 with `_collection_problem(...)` when the collection does not match, and with the text of D8 when `count_subjects()` is above 0. Only then does it open `OpenAIClient()`, create the strategy with `EmbeddingStrategyFactory.create(settings, openai_client)`, run the pipeline with `anyio.run` and print `format_subject_report`. `DatabaseUnavailableError` and `PipelineRunError` are handled as in the chunk ingest.
- The module docstring:

```text
uv run ingest chunks --weaviate-collection <name>                                # the parameters of settings.toml
uv run ingest chunks --weaviate-collection <name> --strategy sentence_packing   # the other chunking strategy
uv run ingest chunks --weaviate-collection <name> --chunk-size 300 --chunk-overlap 60
uv run ingest subjects --weaviate-collection <name>                              # from data/subjects.json
uv run ingest subjects --weaviate-collection <name> --source <file>              # from another subject file
```

It says that `ingest subjects` fills only an empty subject collection and that a refill is `uv run migrate subjects --recreate --weaviate-collection <name>` first.

The parameters and the report of `uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck`, run from the repository on `data/subjects.json` into the empty collection that `migrate subjects` created (the path is the absolute one the settings give):

```text
source     /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/data/subjects.json
embedding  text-embedding-3-large
pay_and_benefits               compensation, insurance, retirement, perks, allowances
time_off_and_leave             vacation, holidays, sabbatical, parental/medical leave
severance_and_termination      severance pay + the offboarding/termination process
hiring_and_onboarding          recruiting, interviewing, new-hire onboarding
careers_titles_and_promotions  levels, titles, career growth, promotions
performance_and_feedback       reviews, performance management, feedback, coaching, recognition
managing_people                1:1s, manager standards, difficult conversations, boundaries
devices_security_and_systems   work devices, internal tools, access, moonlighting/conflicts
company_culture_and_norms      rituals, how we work, getting started, general guidance
wrote 9 subjects to NovaOpsSubjectCheck
```

The labels are padded to 10 characters, as in `format_parameters`; the names to the longest name, 29 characters, with two spaces after it, as the columns of `format_report`.

The same command run again prints the parameters, then, on standard error, and exits with 1:

```text
collection NovaOpsSubjectCheck already holds 9 subjects; ingest subjects fills only an empty collection
Run "uv run migrate subjects --recreate --weaviate-collection NovaOpsSubjectCheck" first, then "uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck".
```

### The chunk ingest

`ChunkReplacementCollectorHandler` calls `incomplete_collection_hint(CollectionKind.CHUNKS, collection_name)`. Nothing else of the chunk ingest, and nothing of `ChunkDatabase` or `WeaviateDatabase`, changes.

## Testing

`uv run pytest` runs without Docker, Weaviate, network access or `.env`, and calls no model. The test doubles follow "Names" in `CLAUDE.md`: `StubSubjectDatabase` (its state, the count it starts with, and a `log` of its calls), `RefusingSubjectDatabase` (its `insert_subjects` raises `SubjectsRefusedError`), `MiscountingSubjectDatabase` (its count after the insert differs), and the existing `StubEmbeddingStrategy`.

| File | Tests |
| --- | --- |
| `tests/test_settings.py` | Requirement 7.2: `settings_data()` holds `subjects_source`; the real `settings.toml` loads; `subjects_source` given sets it and leaves `source`, and `source` the other way round. |
| `tests/db/test_collection_definition.py` | The fields of `SubjectRecord` but `vector` are the properties of the subject definition, in order. |
| `tests/db/test_collection_hints.py` | Every cell of the table of Requirement 6.1, for a production and another collection of each kind that calls the function. |
| `tests/ingest/test_ingest_main.py` | Requirement 7.3: `ingest` with no subcommand, with `foo`, and `ingest subjects --strategy fixed_size` (exit 2, usage names `chunks` and `subjects`, settings and database untouched); every existing case with `chunks` before its arguments; `ingest subjects`: no `--weaviate-collection`, a settings error, no secret, Weaviate down, a missing collection (production and named hints), a differing one (the note), a collection that holds subjects (the line and the refill hint), each without a model call or an insert; the question for `NovaOpsSubject` and for `NovaOpsChunk` after `yes`, after `no`, without a terminal; a test collection filled without the question; `--source` of another file reaching the feeder; the report; a failed embedding (`OpenAI: ...`), a refused insert and another count (`ingest: ...` with the refill hint). |
| `tests/ingest/ingest_pipeline/feeder/test_subject_file_feeder_handler.py` | Every row of the problem table; several problems in one error; the real `data/subjects.json` as nine `SubjectEntry` values in its order; a file of two subjects as two. |
| `tests/ingest/ingest_pipeline/processors/chunking/test_subject_chunking_processor_handler.py` | The nine subject texts of `data/subjects.json`, written out in the test as `create_subject_collection.py` made them; a name with no underscore. |
| `tests/ingest/ingest_pipeline/splitters/exploding/test_subject_chunk_exploding_splitter_handler.py` | One message per subject chunk, in order. |
| `tests/ingest/ingest_pipeline/processors/embedding/test_subject_embedding_processor_handler.py` | The text given to the strategy and its vector in the message. |
| `tests/ingest/ingest_pipeline/collector/test_subject_insertion_collector_handler.py` | Nothing inserted before `finish`; then one `insert_subjects` with the records in order, one `count_subjects`, no other call, and the result; a refused insert and another count raise `SubjectInsertionError` with the refill hint. |
| `tests/db/test_subject_database_weaviate.py` (marker `weaviate`) | On `Test` + the name of `subjects` (`TestNovaOpsSubject`), created empty from the subject definition through `SubjectDatabase` and deleted at the end, with a guard against every name of `[weaviate.collections]`: `count_subjects` is 0; after `insert_subjects` of three subjects with vectors written by the test it is 3, and the three read back with their names, descriptions and ids `generate_uuid5(name)`. |
| `tests/query/test_query_main.py`, `tests/evals/test_eval_main.py`, `tests/ingest/ingest_pipeline/collector/test_chunk_replacement_collector_handler.py` | The expected texts name `ingest chunks`. |

## Documentation

- `README.md`, "Development": the two ingest rows give `uv run ingest chunks --weaviate-collection <name>` and its variants; a new row: "Fill an empty subject collection from `data/subjects.json`: embed every subject, then insert them; calls OpenAI (cost below)", `uv run ingest subjects --weaviate-collection <name>`, `... --source <file>`. The paragraph on the production collections names `ingest chunks` and `ingest subjects`, says that `uv run ingest` without a subcommand is refused, and gives `uv run ingest chunks --weaviate-collection <name> ...` for the experiment. The paragraph on the parameters of the chunk ingest and its cost name `uv run ingest chunks`. A new paragraph: `uv run ingest subjects` takes `--weaviate-collection` and `--source`, a file left out being `subjects_source` of `[ingest.defaults]`; it runs only when the collection matches the subject definition and holds no subject; it inserts only after every subject has been embedded, and never deletes or replaces a subject; a refill is `uv run migrate subjects --recreate --weaviate-collection <name>` first; the ids come from the names. Its cost: under USD 0.0001 per run, nine `text-embedding-3-large` requests of at most 20 tokens each, at USD 0.13 per 1M tokens, the price of `settings.toml` checked on 2026-12-01; no LLM call.
- `docs/PROJECT_MAP.md`: the tree gains `db/subject_database.py` and the five handler modules of D2 in their folders; the `src/rag_advanced/db/` row names `SubjectDatabase`, which inserts and counts subjects; the `settings.toml` row names `subjects_source` of `[ingest.defaults]`; the `data/subjects.json` row says that `ingest subjects` fills an empty subject collection from it; the `src/rag_advanced/ingest/` row gives the subcommands; the `ingest_pipeline/` row says it holds the handlers of both pipelines.
- The docstrings of `ingest/main.py` and `collection_hints.py`, as above.
- The brief and the specs of stages 1 to 5 stay as they are.

## Known behaviour

- `uv run ingest --weaviate-collection <name>`, the old form, is refused with exit code 2: a script or a note that still calls it fails at once and loudly.
- `ingest subjects --weaviate-collection NovaOpsSubject` is refused while `NovaOpsSubject` holds its 9 subjects, before any model call. A refill, `migrate subjects --recreate` and then `ingest subjects`, each after `yes`, replaces the vectors the experiments measured with new embeddings of the same texts; two requests of the same text differ slightly, so the vectors are close but not equal. The acceptance fills `NovaOpsSubjectCheck` and leaves `NovaOpsSubject` as it is.
- A failed insert can leave some subjects in the collection; the next run is then refused until the refill.
- The count before the pipeline and the insert at its end are two steps; a write into the same collection by another process between them is not guarded against.
- `ingest chunks` still replaces the chunks of its collection; the next stage gives it the rule of `ingest subjects` (brief, "Open"). Until then, `SubjectDatabase.insert_subjects` maps a refused insert as the insert of `ChunkDatabase.replace_chunks` does, in a second place.
- The refusal of a write by Weaviate is tested through `RefusingSubjectDatabase` only; the `weaviate` tests insert valid subjects.
- `doctor subjects` does not say whether a subject collection holds subjects; query does not read it yet.
- The file is not compared with `names` of `[subjects]` (decision `vocabulary-check`); a subject collection filled from another file holds another vocabulary than the LLM tagger and planner use.
- `create_subject_collection.py` keeps its own copy of the subject text, as history; the test of the chunking pins the nine texts it made.
- The settings of `ingest chunks` carry `subjects_source`, unused by it.

## Acceptance

The steps of Requirement 9. Steps 9.2, 9.3, 9.6 and 9.7 call no model. Step 9.4 calls OpenAI and runs only on Yuri's word; it costs under USD 0.0001: nine `text-embedding-3-large` requests of at most 20 tokens each, at USD 0.13 per 1M tokens, the price of `settings.toml` checked on 2026-12-01. For 9.5 the agent reads both collections through Weaviate's REST API, `GET /v1/objects?class=<name>&include=vector&limit=100`, saves the answers in the session's scratchpad, and compares them with a script there: for each name, the same id and a cosine similarity of at least 0.999 between the two `subject` vectors. The script is not part of the application and calls no model.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 Ingest takes the kind as a subcommand | `ingest/main.py` (D5) |
| 2 Ingest chunks is the ingest of stage 2 | `ingest/main.py` (D5, D6); `ChunkDatabase` unchanged (D1) |
| 3 The subject file | "Settings"; `subject_file_feeder_handler.py` (D9) |
| 4 The subject ingest pipeline | the handlers and messages (D2, D3, D10); `subject_insertion_collector_handler.py` and `subject_database.py` (D1, D4) |
| 5 Ingest subjects on the command line | `ingest/main.py` (D5, D7, D8, D12); the report and refusal examples |
| 6 The hints name the subcommand of ingest | `collection_hints.py` (D11) |
| 7 Tests | "Testing" |
| 8 Documentation | "Documentation" |
| 9 Acceptance | "Acceptance" |
