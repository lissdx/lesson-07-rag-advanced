# Design: Stage 5, Migrate prepares the subject collection

## Overview

This design carries out [`requirements.md`](requirements.md). It adds:

- `[weaviate.collections]` in `settings.toml`, the names of the production collections keyed by the kind, in place of `collection` of `[weaviate]`, with the settings module and its tests, and every reader of the old key moved to it (D2, D12);
- the kinds of collection, `chunks` and `subjects`, with the subject definition and the index type of a vector, in `db/collection_definition.py`;
- `db/weaviate_database.py`: `WeaviateDatabase`, the one owner of the Weaviate client, with the schema operations of a collection of either kind; `ChunkDatabase` derives from it and keeps its chunk operations (D1);
- the required subcommands `chunks` and `subjects` of `migrate` and `doctor`, and `make migrate` and `make doctor` calling them with `chunks`;
- the guard and the hints of both kinds, in `db/collection_guard.py` and `db/collection_hints.py`;
- the tests, and the changes to `README.md`, `docs/PROJECT_MAP.md` and the `Makefile`.

```text
uv run migrate {chunks|subjects} [--weaviate-collection <name>] [--recreate]
  │  argparse: no subcommand, or another one          ─▶ usage on stderr, exit 2; nothing loaded
  │  --recreate: require_collection_name(given, kind)   ─▶ "--weaviate-collection is required ...", exit 1
  │  load_settings, apply_parameters("migrate", given)   ─▶ "settings: ...", exit 1
  │  --recreate: confirm_collection_write(file [weaviate], name)
  │                                                      ─▶ "not confirmed; nothing was changed", exit 1
  ▼
WeaviateDatabase(settings.weaviate, kind)               ─▶ DatabaseUnavailableError: "Run: make weaviate-up", exit 1
  migrate_collection(database, recreate)
    check_collection() against the definition of kind
      missing   ─▶ create_collection()                   "created collection <name>"
      matching  ─▶ nothing                               "collection <name> matches the definition; nothing to do"
      differing ─▶ nothing, exit 1                       state message + differing_collection_note(kind, name)
      --recreate ─▶ delete_collection() unless missing, create_collection()

uv run doctor {chunks|subjects} [--weaviate-collection <name>]
  │  argparse as migrate
  ▼
run_checks(kind, given): settings, secrets, weaviate-rest, weaviate-grpc, collection (definition of kind)
```

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` as of commit `1994c4a` plus Yuri's uncommitted edits to its database row and production collection row (`[weaviate.collections]`); every reader of `collection` of `[weaviate]` and of the parameter `weaviate_collection` in `src/`, `evals/` (`main.py`, `results_file.py`, `experiments/scripts/`) and `tests/`; `settings.toml`, `src/rag_advanced/settings.py` and the `settings-from-toml` skill (`SKILL.md`); `db/` (all four modules); `migrate/main.py`, `doctor/main.py`, the collection checks of `ingest/main.py`, `query/main.py` and `evals/main.py`; `query_request.py` (the names a request's `parameters` may hold); the tests of `db/`, `migrate` and `doctor`; the `Makefile`; `evals/EXPERIMENTS.md` (sections 6 to 8) and `evals/experiments/scripts/create_subject_collection.py`; the stage 1 requirements and the stage 4 design.
- The local Weaviate, read through its REST API on 2026-12-03 and not changed: the schema of `NovaOpsSubject` (`name` text `field`, `description` text `word`, both filterable and searchable; vector `subject`, `flat`, `cosine`, vectorizer `none`; 9 objects), the vector index type of every collection (`hnsw` for `NovaOpsChunk`, `NovaOpsChunkVectorSubjects` and `NovaOpsChunkSentencePacking`; `flat` for `NovaOpsSubject`), and 388 objects in `NovaOpsChunk`.
- `weaviate-client` 4.25.1 in `.venv`: `_NamedVectorConfig.vector_index_config` read back as `_VectorIndexConfigHNSW` or `_VectorIndexConfigFlat`, each with `vector_index_type()` returning `"hnsw"` or `"flat"`; `Configure.VectorIndex.flat(distance_metric=...)` beside `hnsw(...)`.
- No web page, and no model call.

## Design decisions

D1 and D2 are Yuri's decisions. D3 to D12 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's choice. A base class `WeaviateDatabase(weaviate_settings, kind)` in a new module `db/weaviate_database.py` owns the client: it opens and closes it, turns its connection errors into `DatabaseUnavailableError`, and holds the schema operations of the run's collection of the kind, `check_collection`, `create_collection` and `delete_collection`. `ChunkDatabase(weaviate_settings)` in `db/chunk_database.py` derives from it with the kind `chunks` and keeps its chunk operations and its constructor, so ingest, query and the eval use it as before. `migrate` and `doctor` use `WeaviateDatabase` with the kind of their subcommand. No `SubjectDatabase` yet: the subject ingest adds it, with its operations, as another subclass. The client then never leaves the package `db/`, where the brief says "the module". | `migrate` and `doctor` need the schema operations for both kinds; ingest, query and the eval need the chunk operations. One owner of the client (brief; `src/CLAUDE.md`, rule 2) with the operations of each kind apart (rule 9). The base hides `weaviate-client`'s connection and schema API; the benefit is that a second kind needs no second client. |
| D2 | Yuri's choice. The names of the production collections move into a table of their own, `[weaviate.collections]`, keyed by the kind: `chunks = "NovaOpsChunk"`, `subjects = "NovaOpsSubject"`; `collection` of `[weaviate]` goes, and there is no `subject_collection`. Under the subcommand of a kind, `--weaviate-collection` sets the name of that kind for the run; without it, the run takes that name from the file. The settings module names the shared parameter of a nested key after its full path, so the parameters are `weaviate_collections_chunks` and `weaviate_collections_subjects`, and `argparse` gives `--weaviate-collection` the `dest` of the kind. `ingest` and the eval, which work on chunk collections only, use `weaviate_collections_chunks`. | The key of a kind is its subcommand, so each name of `[weaviate.collections]` is the run's collection of its kind, and a later ingest that writes chunks while it reads subjects takes both from one table. |
| D3 | `CollectionKind`, a `StrEnum` in `db/collection_definition.py` whose values are the subcommands and the keys of `[weaviate.collections]`, `chunks` and `subjects`, is the one owner of what differs between the kinds: its definition (`collection_definition_of`), the name of its collection in a `[weaviate]` table (`collection_name_of`) and the parameter that sets that name (`collection_parameter_name`). The database, the guard, the hints, `migrate`, `doctor`, `ingest`, query and the eval take these from it. | Requirement 3.1: the subcommand alone decides the definition. Without one owner, the parameter name `weaviate_collections_<kind>` and the attribute path `collections.<kind>` would be written in every command. |
| D4 | `VectorDefinition` gains `index_type`, Weaviate's name of the index (`"hnsw"`, `"flat"`), between `vectorizer` and `distance`. The chunk definition names `"hnsw"`; the collection is created with `Configure.VectorIndex.hnsw` or `flat` by it, and read back with `vector_index_config.vector_index_type()`. `compare_collection` compares every field, so the index type becomes a difference line like the others (`vector 'subject': index_type is 'hnsw', the definition has 'flat'`). | Requirement 2.5. Every chunk collection of the local Weaviate has `hnsw` (read on 2026-12-03), the index `create_collection` has always used, so they stay `matching`. |
| D5 | The subcommands are `argparse` subparsers, `add_subparsers(dest="kind", required=True)`, one per `CollectionKind`, each created with `argument_default=argparse.SUPPRESS` and holding the options of its command. A missing or unknown subcommand is `argparse`'s own error: the usage line `usage: migrate [-h] {chunks,subjects} ...` and the error on standard error, exit code 2, before any settings are read. | Requirements 3.2 and 5.2. `SUPPRESS` keeps the given parameters only, as `apply_parameters` needs (stage 4 D2). |
| D6 | The guard takes the production `[weaviate]` table first: `confirm_collection_write(production_weaviate_settings, collection_name)`, and asks for any collection that `[weaviate.collections]` names, for any kind. `require_collection_name(given_parameters, kind)` looks for the kind's parameter. | Requirements 4.3 and 4.5. Settings first (`src/CLAUDE.md`, "Project rules"). The guard owns which collections are production ones; the commands no longer pass a production name. |
| D7 | The hints take the kind first: `missing_collection_hint(kind, collection_name, production_collection_name)` and `differing_collection_note(kind, collection_name)`; a private `_migrate_command(kind, collection_name)` writes `uv run migrate <kind>` with or without `--weaviate-collection`. `empty_collection_hint` and `incomplete_collection_hint` stay as they are: only chunk collections are filled yet. | Requirement 3.6. Ingest, query and the eval pass `CollectionKind.CHUNKS`; a one-argument change in each. |
| D8 | `DatabaseUnavailableError` moves, unchanged, to `db/weaviate_database.py` with the connection that raises it. The modules that import it from `chunk_database` (`ingest/main.py`, `query/main.py`, `evals/main.py`, `migrate/main.py`, `doctor/main.py`, and six test files) import it from there. | One owner: the class lives where it is raised. Re-exporting it from `chunk_database` would keep a second path to it. |
| D9 | `migrate_collection(database, recreate)` and the doctor's `collection` check read the kind from `database.kind`, so a stub database states its kind. | The kind of the definition the state was checked against and the kind the note names cannot differ. |
| D10 | `WeaviateDatabase.collection_name` is `collection_name_of(weaviate_settings, kind)`; `ChunkDatabase`'s chunk operations use it in place of `weaviate_settings.collection`. | One rule for the run's collection, in the base. |
| D11 | The tests of the connection move with it to `tests/db/test_weaviate_database.py`; the `weaviate` tests of the subject definition go into a new `tests/db/test_weaviate_database_weaviate.py`. | `tests/` has no `__init__.py`, so a test file is named after its module and unique (`CLAUDE.md`, "Names"). |
| D12 | Every reader of `weaviate.collection` reads `collection_name_of(<weaviate settings>, CollectionKind.CHUNKS)`: of the run's settings for the run's collection, of the file's settings for the production one. That is `ingest/main.py` (the guard, the collector, the report), `query/main.py`, `evals/main.py` and `evals/results_file.py`; `ChunkDatabase` reads it through D10. The `--weaviate-collection` of `ingest` and of the eval gets `dest=collection_parameter_name(CollectionKind.CHUNKS)`. The entry `collection` of a results file keeps its form (`{"name": ..., "chunk_count": ...}`). | Requirement 1.4. The name moves, not its meaning; the saved results files and `evals.report` need no change. |

## Settings

`collection` leaves `[weaviate]`; the names of the production collections get a table of their own, keyed by the kind (D2). The comment of the empty migrate and doctor tables says which name `--weaviate-collection` sets.

```toml
# --- Migrate and doctor --------------------------------------------------------
# migrate and doctor have no settings of their own. Their one parameter,
# --weaviate-collection, sets the name of [weaviate.collections] that their
# subcommand names (chunks or subjects). These empty tables make them
# components of apply_parameters.
[migrate.defaults]

[doctor.defaults]
```

```toml
# The local Weaviate of devenv/docker/compose.yaml.
[weaviate]
host = "127.0.0.1"
http_port = 8080
grpc_port = 50051

# The production collection of each kind, under the kind: the subcommand of
# migrate and doctor. --weaviate-collection sets the name of a kind for a run.
[weaviate.collections]
chunks = "NovaOpsChunk"      # one object per chunk, with its vector and metadata
subjects = "NovaOpsSubject"  # one object per subject of data/subjects.json, with its vector
```

The `settings-from-toml` skill (Update) removes `collection` from the model `Weaviate`, adds the nested model `WeaviateCollections` (`chunks: str`, `subjects: str`) as its field `collections`, and changes `settings_data()` of `tests/test_settings.py` and the test that applied `weaviate_collection`. `apply_parameters` is unchanged: it now applies `weaviate_collections_chunks` and `weaviate_collections_subjects`, and refuses `weaviate_collection` as an unknown key. No command line declares these names except as the `--weaviate-collection` of `migrate`, `doctor`, `ingest` and the eval (D2, D12); a query request cannot give them, because `query_request.py` admits only the keys of `[query.defaults]`.

## Components

### `src/rag_advanced/db/collection_definition.py` (D3, D4)

```python
@dataclass(frozen=True)
class VectorDefinition:
    """One named vector of the collection."""

    name: str
    vectorizer: str  # "none": the project's code passes the vectors
    index_type: str  # Weaviate's name: "hnsw" or "flat"
    distance: str


CHUNK_COLLECTION_DEFINITION = CollectionDefinition(
    properties=(...),  # unchanged
    vectors=(VectorDefinition("default", vectorizer="none", index_type="hnsw", distance="cosine"),),
)

# One object per subject of data/subjects.json, as the NovaOpsSubject of the experiments holds it.
# A flat index compares every subject and keeps no graph; nine objects need no more.
SUBJECT_COLLECTION_DEFINITION = CollectionDefinition(
    properties=(
        PropertyDefinition("name", "text", "field", filterable=True, searchable=True, range_filterable=False),
        PropertyDefinition("description", "text", "word", filterable=True, searchable=True, range_filterable=False),
    ),
    vectors=(VectorDefinition("subject", vectorizer="none", index_type="flat", distance="cosine"),),
)


class CollectionKind(StrEnum):
    """What a collection holds; the value is the subcommand of migrate and doctor and the key of [weaviate.collections]."""

    CHUNKS = "chunks"
    SUBJECTS = "subjects"


def collection_definition_of(kind: CollectionKind) -> CollectionDefinition: ...
def collection_name_of(weaviate_settings: Weaviate, kind: CollectionKind) -> str: ...
def collection_parameter_name(kind: CollectionKind) -> str: ...
def compare_collection(collection_name: str, definition: CollectionDefinition,
                       found: CollectionDefinition | None) -> CollectionState: ...
```

- One private table maps each kind to its definition: `chunks` → `CHUNK_COLLECTION_DEFINITION`, `subjects` → `SUBJECT_COLLECTION_DEFINITION`.
- `collection_name_of` returns the name of the kind in `collections` of the given `[weaviate]` (`getattr(weaviate_settings.collections, kind)`): of the file's settings it is the production collection of the kind, of the run's settings the run's collection.
- `collection_parameter_name` returns `weaviate_collections_` + the kind (`weaviate_collections_chunks`, `weaviate_collections_subjects`), the name of the shared parameter in `apply_parameters`.
- A test checks that every kind is a field of `WeaviateCollections` and every field a kind, so a kind added to one and not the other fails.
- `compare_collection` takes the definition in place of reading `CHUNK_COLLECTION_DEFINITION`; the rest is unchanged. A test checks, through the public `apply_parameters`, that the parameter of each kind sets the collection name of that kind and no other.
- The module imports `Weaviate` from the settings module; it still imports nothing of `weaviate-client`.

### `src/rag_advanced/db/weaviate_database.py` (D1, D8, D10)

```python
class DatabaseUnavailableError(Exception): ...  # moved from chunk_database.py, unchanged


class WeaviateDatabase:
    """The one owner of the Weaviate client of the project, and the schema of one collection of a kind.

    Used as a context manager: entering opens the client, which checks that
    Weaviate answers over REST and then over gRPC; leaving closes it, also
    after an error. The client and every object of weaviate-client stay inside
    the package db/.
    """

    def __init__(self, weaviate_settings: Weaviate, kind: CollectionKind) -> None: ...
    kind: CollectionKind
    @property
    def collection_name(self) -> str: ...        # collection_name_of(weaviate_settings, kind)
    def check_collection(self) -> CollectionState: ...
    def create_collection(self) -> None: ...      # from collection_definition_of(kind)
    def delete_collection(self) -> None: ...
    # for the subclasses in db/: _opened_client(), _rest_errors(), _search_errors()
```

- `__enter__`, `__exit__`, `_opened_client`, `_rest_errors` and `_search_errors` move from `ChunkDatabase` unchanged.
- `check_collection` compares with `collection_definition_of(self.kind)`; `create_collection` creates from it. `_property_of`, `_definition_of` and `_value` move here; `_definition_of` reads `index_type` with `vector.vector_index_config.vector_index_type()`.
- `_vector_config_of` builds `Configure.Vectors.self_provided(name=..., vector_index_config=...)` with `Configure.VectorIndex.hnsw(distance_metric=...)` for `"hnsw"` and `Configure.VectorIndex.flat(distance_metric=...)` for `"flat"`; another index type or vectorizer raises `ValueError`, as a vectorizer other than `none` does now.

### `src/rag_advanced/db/chunk_database.py` (D1, D10)

```python
class ChunkDatabase(WeaviateDatabase):
    """The chunk collection: the schema of WeaviateDatabase and the operations on chunks."""

    def __init__(self, weaviate_settings: Weaviate) -> None:
        super().__init__(weaviate_settings, CollectionKind.CHUNKS)
```

`replace_chunks`, `count_chunks`, `search_by_vector` and `search_by_keywords`, `RecencyRange`, `ChunkFilter`, `ChunksRefusedError` and the chunk helpers (`_EVERY_CHUNK`, `_VECTOR_NAME`, `_KEYWORD_PROPERTIES`, `_data_object_of`, `_property_value`, `_where`, `_found_chunks_of`) stay, using `self.collection_name`. The module docstring no longer calls it the owner of the client.

### `src/rag_advanced/db/collection_guard.py` (D6)

```python
def require_collection_name(given_parameters: Mapping[str, Any], kind: CollectionKind) -> str: ...
def confirm_collection_write(production_weaviate_settings: Weaviate, collection_name: str) -> bool: ...
```

- `require_collection_name` looks for `collection_parameter_name(kind)`; `CollectionNotNamedError` and its message stay.
- `confirm_collection_write` asks when `collection_name` is `collection_name_of(production_weaviate_settings, kind)` for any kind; the question, the reading of one line and the no-terminal answer stay as they are. The production settings are `load_settings().weaviate`, before any parameter is applied.

### `src/rag_advanced/db/collection_hints.py` (D7)

```python
def missing_collection_hint(kind: CollectionKind, collection_name: str, production_collection_name: str) -> str: ...
def differing_collection_note(kind: CollectionKind, collection_name: str) -> str: ...
def empty_collection_hint(collection_name: str) -> str: ...        # unchanged
def incomplete_collection_hint(collection_name: str) -> str: ...   # unchanged
```

| Kind and collection | `missing_collection_hint` | `differing_collection_note` |
| --- | --- | --- |
| `chunks`, production | `Run: make migrate` | `The setup does not change a differing collection; what to do is your decision. "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk", run by hand, deletes the collection with all its chunks and creates it anew; ingest has to run again after it.` |
| `chunks`, another | `Run: uv run migrate chunks --weaviate-collection <name>` | the same, with `<name>` |
| `subjects`, production | `Run: uv run migrate subjects` | `The setup does not change a differing collection; what to do is your decision. "uv run migrate subjects --recreate --weaviate-collection NovaOpsSubject", run by hand, deletes the collection with all its subjects and creates it anew, empty.` |
| `subjects`, another | `Run: uv run migrate subjects --weaviate-collection <name>` | the same, with `<name>` |

The module docstring names `migrate <kind>` in place of `migrate`.

### `src/rag_advanced/migrate/main.py` (D5, D9)

- `_parse_arguments()` returns the given parameters and the kind: a parser `migrate` with subparsers `chunks` and `subjects` (D5), each with `--recreate` (`store_true`) and `--weaviate-collection` with `dest=collection_parameter_name(kind)`.
- `main()`: pops `kind` and `recreate`; with `--recreate`, `require_collection_name(arguments, kind)`; loads the settings and applies the parameters with `apply_parameters(file_settings, "migrate", arguments)`; with `--recreate`, `confirm_collection_write(file_settings.weaviate, collection_name_of(settings.weaviate, kind))`; then opens `WeaviateDatabase(settings.weaviate, kind)` and calls `migrate_collection`. Messages and exit codes stay as they are.
- `migrate_collection(database, recreate)` keeps its rules; the differing note is `differing_collection_note(database.kind, name)`.
- The docstring gives the commands with their subcommands:

```text
uv run migrate chunks                                              # run by make setup and make migrate
uv run migrate chunks --weaviate-collection <name>                 # another chunk collection, such as an experiment's
uv run migrate subjects                                            # the production subject collection, created empty
uv run migrate subjects --weaviate-collection <name>               # a test or experiment subject collection
uv run migrate <kind> --recreate --weaviate-collection <name>      # run by hand only: deletes the collection
```

### `src/rag_advanced/doctor/main.py` (D5, D9)

- `main()` parses a parser `doctor` with subparsers `chunks` and `subjects`, each with `--weaviate-collection` (`dest=collection_parameter_name(kind)`), then calls `run_checks(kind, given_parameters)`.
- `run_checks(kind, given_parameters)`: the settings and the secrets as now; `_check_weaviate(settings.weaviate, file_settings.weaviate, kind)` opens `WeaviateDatabase(settings.weaviate, kind)`; `_collection_result(state, database.kind, production_collection_name)` with `production_collection_name = collection_name_of(file_settings.weaviate, kind)` and the hints of D7. The checks, their order, their skipping and the report stay as they are.
- The docstring gives `uv run doctor chunks`, `uv run doctor chunks --weaviate-collection <name>`, `uv run doctor subjects` and `uv run doctor subjects --weaviate-collection <name>`.

### Ingest, query and the eval (D6, D7, D8, D12)

`chunks_name(weaviate)` below stands for `collection_name_of(weaviate, CollectionKind.CHUNKS)`.

| Module | Change |
| --- | --- |
| `ingest/main.py` | `--weaviate-collection` with `dest=collection_parameter_name(CollectionKind.CHUNKS)`; `require_collection_name(arguments, CollectionKind.CHUNKS)`; `confirm_collection_write(file_settings.weaviate, chunks_name(settings.weaviate))`; the production name for the hints is `chunks_name(file_settings.weaviate)`; the collector and the report take `chunks_name(settings.weaviate)`; the hints with `CollectionKind.CHUNKS`; `DatabaseUnavailableError` from `weaviate_database`. |
| `query/main.py` | The collection name is `chunks_name(settings.weaviate)`; the hints with `CollectionKind.CHUNKS`; `DatabaseUnavailableError` from `weaviate_database`. |
| `evals/main.py` | `--weaviate-collection` with `dest=collection_parameter_name(CollectionKind.CHUNKS)`; the production name is `chunks_name(file_settings.weaviate)`; the hints with `CollectionKind.CHUNKS`; `DatabaseUnavailableError` from `weaviate_database`. |
| `evals/results_file.py` | `create_run_configuration` takes the collection name from `chunks_name(settings.weaviate)`; the entry `collection` of the file keeps its form. |

Nothing else of them changes; `ChunkDatabase(settings.weaviate)` keeps its constructor.

### `Makefile`

```make
# The developer's commands. Run them from the repository root.
#
#   make setup           bring the project into working order; ends with the doctor's report
#   make doctor          say whether the project is ready to run; changes nothing
#   make weaviate-down   stop the local Weaviate; its data volume stays
#
# make migrate and make doctor work on the production chunk collection
# (migrate chunks, doctor chunks); the subject collection is prepared and
# checked by hand: uv run migrate subjects, uv run doctor subjects.
# No target runs "migrate <kind> --recreate" or builds the settings module.

migrate:
	uv run migrate chunks

doctor:
	uv run doctor chunks
```

The other targets stay as they are.

## Testing

`uv run pytest` runs without Docker, Weaviate, network access or `.env`, and calls no model. The test doubles keep their names; a stub database gains `kind`.

| File | Tests |
| --- | --- |
| `tests/test_settings.py` | Requirement 6.2: `settings_data()` holds `[weaviate.collections]` and no `collection`; the real `settings.toml` loads; for every component, `weaviate_collections_chunks` sets `chunks` and leaves `subjects`, and `weaviate_collections_subjects` the other way round; `weaviate_collection` is refused. |
| `tests/db/test_collection_definition.py` | The subject definition: its two properties in order, how each is indexed, its one vector (`subject`, `none`, `flat`, `cosine`); the chunk vector's `index_type` is `hnsw`; `compare_collection` with each definition, and a changed `index_type` as a difference line; `collection_definition_of`, `collection_name_of` and `collection_parameter_name` for both kinds; `apply_parameters` with the parameter of each kind sets the collection name of that kind and leaves the other. The existing cases pass the chunk definition. |
| `tests/db/test_weaviate_database.py` | The REST-refused case, moved from `test_chunk_database.py`; `collection_name` of each kind. |
| `tests/db/test_chunk_database.py` | The two no-group search cases, as now; `ChunkDatabase` has the kind `chunks`. |
| `tests/db/test_collection_guard.py` | `require_collection_name` for both kinds; `confirm_collection_write` asks for `NovaOpsChunk` and for `NovaOpsSubject`, and not for another name; the yes, other-answer and no-terminal cases as now. |
| `tests/db/test_collection_hints.py` | Every row of the hints table, both columns. |
| `tests/migrate/test_migrate_main.py` | Requirement 6.4: no subcommand (exit 2, usage names `chunks` and `subjects`, settings and database untouched); every outcome of `migrate subjects` on `subjects` of `[weaviate.collections]` and on a named collection; `migrate subjects --recreate` after `yes`, after another answer, without a terminal, on a test subject collection without the question, without `--weaviate-collection`; `migrate subjects --recreate --weaviate-collection NovaOpsChunk` asks about `NovaOpsChunk`; every existing case run as `migrate chunks`, with the new command texts. |
| `tests/doctor/test_doctor_main.py` | Requirement 6.7: no subcommand (exit 2, no check printed); `doctor subjects` matching, missing and differing, on `subjects` of `[weaviate.collections]` and on a named collection, with the database opened with the kind `subjects`; every existing case run as `doctor chunks`. |
| `tests/ingest/test_ingest_main.py`, `tests/query/test_query_main.py`, `tests/evals/test_eval_main.py`, `tests/evals/test_results_file.py` | Requirement 6.3: the cases stay; `--weaviate-collection` lands in `chunks` of `[weaviate.collections]`; the collection of the ingest report, of the collector and of a results file is that name; the import of `DatabaseUnavailableError` and the expected hint texts (`uv run migrate chunks ...`) change. |
| `tests/db/test_weaviate_database_weaviate.py` (marker `weaviate`) | A subject collection of its own, `Test` + the name of `subjects` (`TestNovaOpsSubject`), created through `WeaviateDatabase` from the subject definition and deleted at the end: its check returns `matching`; checked with the kind `chunks` under the same name, it returns `differing`. A guard fails the test when the name is one of `[weaviate.collections]` of `settings.toml`. |
| `tests/db/test_chunk_database_weaviate.py` (marker `weaviate`) | Its fixture builds the test `[weaviate]` with `chunks` = `Test` + the name of `chunks` (`TestNovaOpsChunk`), and its guard compares with every name of `[weaviate.collections]`; the cases stay and show that a chunk collection created with `hnsw` reads back `matching`. |

## Documentation

- `README.md`, "Development": the table rows `uv run migrate chunks --weaviate-collection <name>` (the collection of an experiment), `uv run migrate subjects` (the production subject collection, created empty), `uv run migrate subjects --weaviate-collection <name>` (a test or experiment subject collection), `uv run doctor chunks --weaviate-collection <name>` and `uv run doctor subjects`; `make doctor` and `make setup` keep their rows. The paragraph on the production collection names `NovaOpsChunk` and `NovaOpsSubject` as the names of `chunks` and `subjects` in `[weaviate.collections]`, the subcommands that use each without `--weaviate-collection`, and that `--recreate` asks for either. The other mentions of `uv run migrate --weaviate-collection <name>` gain `chunks`, and "the collection named by `collection` of `[weaviate]`" becomes the name of `chunks` in `[weaviate.collections]`.
- `docs/PROJECT_MAP.md`: `db/` in the tree gains `weaviate_database.py`; the `src/rag_advanced/db/` row names `WeaviateDatabase`, the two definitions and the kinds; the `settings.toml` row names `[weaviate.collections]`; the `migrate/` and `doctor/` rows give the subcommands; the `Makefile` row says that `migrate` and `doctor` run with `chunks`.
- The `Makefile` comments and the docstrings of `migrate` and `doctor`, as above.
- The specs of stages 1 to 4 stay as they are. D1 differs from the brief's "the module" for the client: it never leaves the package `db/`.

## Known behaviour

- `uv run migrate` and `uv run doctor` in their old forms, with or without `--weaviate-collection`, are refused with exit code 2: a script or a note that still calls them fails at once and loudly.
- The run parameter `weaviate_collection` no longer exists: `apply_parameters` refuses it as an unknown key. `evals/experiments/scripts/naive_eval.py` passes it (line 64) and so fails with a settings error until its parameter is renamed `weaviate_collections_chunks`. The experiment scripts are kept as history and are outside this stage.
- A `settings.toml` of an older checkout, with `collection` in `[weaviate]`, fails to load with the settings module's error; the doctor's `settings` check reports it.
- `migrate subjects --recreate --weaviate-collection NovaOpsChunk` asks about `NovaOpsChunk`; after `yes` it deletes the 388 chunks and creates an empty subject collection under that name. The question is the only stop, as Requirement 4.3 accepts. `migrate chunks --weaviate-collection NovaOpsSubject` without `--recreate` only reports `differing`.
- `uv run ingest --weaviate-collection NovaOpsSubject` asks the production question; after `yes` it finds the collection differing from the chunk definition and writes nothing. The eval and `doctor chunks` with that name report `differing`.
- `doctor subjects` checks the secrets as `doctor chunks` does, though the subject collection needs none yet.
- `make setup` neither creates nor checks the subject collection; `uv run migrate subjects` and `uv run doctor subjects` do, by hand.
- `NovaOpsSubject` was created by an experiment script, outside `migrate`; it matches the subject definition by construction (decision `subject-definition`). A subject collection created by `migrate subjects` is empty until the subject ingest.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 The names of the production collections | "Settings" (D2); `collection_name_of`, `collection_parameter_name` (D3); ingest, query and the eval (D12) |
| 2 The subject definition | `collection_definition.py` (D3, D4); `weaviate_database.py` |
| 3 Migrate takes the kind as a subcommand | `migrate/main.py` (D5, D9); `collection_hints.py` (D7); `Makefile` |
| 4 Recreate and the guard | `collection_guard.py` (D6); `migrate/main.py`; ingest (table) |
| 5 The doctor takes the kind as a subcommand | `doctor/main.py` (D5, D9); `Makefile` |
| 6 Tests | "Testing" |
| 7 Documentation | "Documentation" |
| 8 Acceptance | `migrate subjects` and `doctor subjects` on the local Weaviate; `make setup`; no model call, no money |
