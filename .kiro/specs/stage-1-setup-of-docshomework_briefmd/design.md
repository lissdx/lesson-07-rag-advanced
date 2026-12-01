# Design: Stage 1, Setup

## Overview

This design carries out [`requirements.md`](requirements.md). It adds:

- the settings module, built by the `settings-from-toml` skill;
- the package `src/rag_advanced/db/`: the collection definition with the collection state, and `ChunkDatabase`, the one owner of the Weaviate client;
- two commands of the application, `migrate` and `doctor`, each in a folder of its own beside `ingest/` and `query/`;
- `scripts/weaviate-ready.sh` and the `Makefile`;
- the tests, which use a stub in place of `ChunkDatabase` and need no Weaviate;
- the changes to `pyproject.toml`, `docs/PROJECT_MAP.md` and `README.md`.

```text
make setup
  ├─ bootstrap        uv sync
  ├─ weaviate-up      docker compose -f devenv/docker/compose.yaml up -d
  ├─ weaviate-ready   scripts/weaviate-ready.sh ── uv run python -c (settings module) ── curl ──▶ /v1/.well-known/ready
  ├─ migrate          uv run migrate ─┐
  └─ doctor           uv run doctor  ─┤
                                      ▼
              rag_advanced.settings (load_settings, load_secrets)
                                      ▼
              rag_advanced.db.chunk_database.ChunkDatabase ── weaviate-client ──▶ Weaviate (REST, gRPC)
                                      │
                                      ▼
              rag_advanced.db.collection_definition (definition, CollectionState, compare_collection)
```

`migrate` and `doctor` never call each other. Both take the collection state from `ChunkDatabase.check_collection`; `migrate` acts on it and `doctor` reports it.

## Design decisions

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | `ChunkDatabase` checks REST and then gRPC when it is opened, and raises `DatabaseUnavailableError` naming the protocol that failed. The doctor's `weaviate-grpc` check depends on `weaviate-rest` (Requirements 2.5 and 5.2). | `weaviate-client` 4.25.1 has no public gRPC check. `connect()` always reads `/v1/meta` over REST first, then pings gRPC (`_ping_grpc`, private) unless `skip_init_checks` is set (`weaviate/connect/v4.py`, lines 954–1004). A gRPC check without REST would need a second, private or hand-built gRPC path. |
| D2 | The commands live in `src/rag_advanced/migrate/main.py` and `src/rag_advanced/doctor/main.py`, as `ingest` lives in `ingest/main.py`. `pyproject.toml` declares them in `[project.scripts]`. | The project map already gives each command a folder with `main.py`; a reader finds `migrate` where they find `ingest`. |
| D3 | `scripts/weaviate-ready.sh` takes `host` and `http_port` from the settings module, in one line: `uv run python -c 'from rag_advanced.settings import load_settings; w = load_settings().weaviate; print(f"{w.host}:{w.http_port}")'`. It keeps no copy of the address. | The settings module stays the only reader of `settings.toml`, and `settings.toml` the one place of the address (`src/CLAUDE.md`, rule 2). |
| D4 | Only `chunk_database.py` imports `weaviate-client`. The definition holds plain values written with Weaviate's own names (`"text"`, `"text[]"`, `"date"`, `"word"`, `"field"`, `"none"`, `"cosine"`), and `chunk_database.py` turns them into the client's classes and back. | Requirement 2.1 and 2.4. The definition and its comparison stay pure Python, so the comparison is tested without Weaviate. |
| D5 | The comparison of the collection with the definition is one pure function, `compare_collection`, in `collection_definition.py`. It returns the `CollectionState` with its message. | Requirement 2.6 and 2.7: one owner of what counts as a difference and of the message that the setup, the doctor and, from stage 2, the tests show. |
| D6 | One named vector, `default`, with no vectorizer, an HNSW index and cosine distance; the vector dimension is not set and Weaviate takes it from the first vector written. | Requirement 3.4 and 3.5. OpenAI embeddings are normalised, so cosine is their usual distance. |
| D7 | `weaviate-client>=4.25.1`, locked by `uv.lock`. | 4.25.1 is the latest release on PyPI (checked 2026-12-01). It needs Python 3.11 or later and Weaviate 1.32.0 or later (`connect()`, line 991); the project runs Python 3.14 and Weaviate 1.40.5. Its dependency `grpcio` 1.86.0 has a binary wheel for Python 3.14 on macOS arm64 (`uv pip compile --python-version 3.14 --only-binary grpcio`). |
| D8 | `make setup` runs its steps as recipe lines, `$(MAKE) --no-print-directory <step>`, not as prerequisites. | Recipe lines run in order and stop at the first failure, even under `make -j` (Requirement 6.1). |
| D9 | Weaviate's auto-schema stays as it is in this stage. | No object is written in stage 1. Whether a write with an unknown property is refused (`AUTOSCHEMA_ENABLED: "false"` in `compose.yaml`) is a question of stage 2, which writes. |

## Components

### Settings module

`src/rag_advanced/settings.py` and `tests/test_settings.py` are built by the `settings-from-toml` skill (Create) from `settings.toml` as it is. The skill adds `pydantic` and `python-dotenv` to the dependencies. This stage uses:

- `load_settings()`: finds `settings.toml` upward from the current folder and validates it; raises `FileNotFoundError`, `tomllib.TOMLDecodeError` or `pydantic.ValidationError`.
- `load_secrets(base_dir)`: loads `.env` and checks every name in `.env.example`; raises `FileNotFoundError` when `.env.example` is missing and `RuntimeError` naming the missing secrets, never their values.
- `settings.weaviate`: the model of `[weaviate]`, with `host: str`, `http_port: int`, `grpc_port: int` and `collection: str`.

`migrate` and `doctor` call `load_settings()` without `apply_parameters`: they take no settings from the command line (Requirement 1.3).

### `src/rag_advanced/db/collection_definition.py`

The collection definition and the collection state. No import of `weaviate-client`.

```python
@dataclass(frozen=True)
class PropertyDefinition:
    name: str
    data_type: str              # Weaviate's name: "text", "text[]", "date"
    tokenization: str | None    # "word" or "field"; None for "date"
    filterable: bool
    searchable: bool            # BM25
    range_filterable: bool


@dataclass(frozen=True)
class VectorDefinition:
    name: str                   # "default"
    vectorizer: str             # "none": the project's code passes the vectors
    distance: str               # "cosine"


@dataclass(frozen=True)
class CollectionDefinition:
    properties: tuple[PropertyDefinition, ...]
    vectors: tuple[VectorDefinition, ...]


class CollectionStateKind(StrEnum):
    MISSING = "missing"
    MATCHING = "matching"
    DIFFERING = "differing"


@dataclass(frozen=True)
class CollectionState:
    collection_name: str
    kind: CollectionStateKind
    differences: tuple[str, ...]

    @property
    def message(self) -> str: ...


CHUNK_COLLECTION_DEFINITION: CollectionDefinition


def compare_collection(collection_name: str, found: CollectionDefinition | None) -> CollectionState: ...
```

`CHUNK_COLLECTION_DEFINITION` holds the properties of Requirement 3.2 and one vector:

| Property | `data_type` | `tokenization` | `filterable` | `searchable` | `range_filterable` |
| --- | --- | --- | --- | --- | --- |
| `text` | `text` | `word` | no | yes | no |
| `source` | `text` | `field` | yes | no | no |
| `corpus` | `text` | `field` | yes | no | no |
| `audience` | `text` | `field` | yes | no | no |
| `last_updated` | `date` | none | yes | no | yes |
| `subjects` | `text[]` | `field` | yes | no | no |

| Vector | `vectorizer` | `distance` |
| --- | --- | --- |
| `default` | `none` | `cosine` |

`field` tokenization keeps each value whole, so `audience = "manager"` and `subjects` contains `"managing_people"` are exact matches. Only `text` is searchable, so BM25 scores the chunk text and nothing else.

`compare_collection(collection_name, found)`:

- `found is None` returns `missing` with no differences.
- Otherwise it compares `found` with `CHUNK_COLLECTION_DEFINITION` by property name and by vector name. Each difference is one line:
  - `property 'subjects' is missing`
  - `property 'title' is not in the definition`
  - `property 'source': tokenization is 'word', the definition has 'field'`
  - `vector 'default' is missing`
  - `vector 'default': distance is 'dot', the definition has 'cosine'`

  The lines follow the definition's order, then the extra names in alphabetical order. No difference returns `matching`; any difference returns `differing`.

`CollectionState.message`:

| `kind` | `message` |
| --- | --- |
| `missing` | `collection NovaOpsChunk is missing` |
| `matching` | `collection NovaOpsChunk matches the definition` |
| `differing` | `collection NovaOpsChunk differs from the definition:` followed by one line per difference, each starting with `  - ` |

### `src/rag_advanced/db/chunk_database.py`

The one owner of the Weaviate client (Requirement 2).

```python
class DatabaseUnavailableError(Exception):
    """Weaviate did not answer over one protocol."""

    protocol: str   # "REST" or "gRPC"
    host: str
    port: int
    # str(error): "Weaviate does not answer over REST at 127.0.0.1:8080: <the client's message>"


class ChunkDatabase:
    def __init__(self, weaviate_settings: Weaviate) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(self, *exc_info: object) -> None: ...
    def check_collection(self) -> CollectionState: ...
    def create_collection(self) -> None: ...
    def delete_collection(self) -> None: ...
```

- `__init__` keeps the settings and opens nothing.
- `__enter__` calls `weaviate.connect_to_local(host=host, port=http_port, grpc_port=grpc_port)` with init checks on. It turns `WeaviateStartUpError` into `DatabaseUnavailableError("REST", host, http_port, ...)` and `WeaviateGRPCUnavailableError` into `DatabaseUnavailableError("gRPC", host, grpc_port, ...)`. When the connection fails, the client's helper closes the client itself (`weaviate/connect/helpers.py`, `__connect`).
- `__exit__` closes the client, also after an error (Requirement 2.3).
- `check_collection` calls `client.collections.exists(name)`. When the collection exists, it reads `client.collections.export_config(name)` and turns it into a `CollectionDefinition`: per property its `name`, `data_type.value`, `tokenization.value` or `None`, `index_filterable`, `index_searchable` and `index_range_filters`; per entry of `vector_config` its name, `vectorizer.vectorizer` and `vector_index_config.distance_metric`. A collection without `vector_config` gives no vectors. The result goes to `compare_collection`.
- `create_collection` calls `client.collections.create(name, properties=[Property(...)], vector_config=Configure.Vectors.self_provided(name="default", vector_index_config=Configure.VectorIndex.hnsw(distance_metric=VectorDistances.COSINE)))`, with each `Property` built from a `PropertyDefinition` (`DataType(data_type)`, `Tokenization(tokenization)`, `index_filterable`, `index_searchable`, `index_range_filters`).
- `delete_collection` calls `client.collections.delete(name)`.
- A `WeaviateConnectionError` raised by an operation after opening becomes `DatabaseUnavailableError("REST", host, http_port, ...)`.
- The collection name is `weaviate_settings.collection`. No operation returns or exposes an object of `weaviate-client` (Requirement 2.4).

`src/rag_advanced/db/__init__.py` holds only a docstring; callers import from the two modules.

### `src/rag_advanced/migrate/main.py`

```python
def main() -> int: ...
def migrate_collection(database: ChunkDatabase, recreate: bool) -> int: ...
```

`main` parses `--recreate` with `argparse` (`store_true`, help: "delete the collection with all its chunks and create it anew; run by hand only"), calls `load_settings()`, opens `ChunkDatabase(settings.weaviate)` and returns `migrate_collection(database, args.recreate)`. It needs no secret and does not call `load_secrets` (Requirement 4.7).

`migrate_collection` takes `state = database.check_collection()`:

| Case | Action | Output | Exit |
| --- | --- | --- | --- |
| `missing` | `create_collection()` | `created collection NovaOpsChunk` | 0 |
| `matching` | none | `collection NovaOpsChunk matches the definition; nothing to do` | 0 |
| `differing` | none | `state.message`, then the note below | 1 |
| `--recreate`, any state but `missing` | `delete_collection()`, `create_collection()` | `deleted collection NovaOpsChunk`, `created collection NovaOpsChunk` | 0 |
| `--recreate`, `missing` | `create_collection()` | `created collection NovaOpsChunk` | 0 |

The note for `differing`: `The setup does not change a differing collection; what to do is your decision. "uv run migrate --recreate", run by hand, deletes the collection with all its chunks and creates it anew; ingest has to run again after it.`

`main` turns errors into the output of Requirement 4:

| Error | Output | Exit |
| --- | --- | --- |
| `FileNotFoundError`, `TOMLDecodeError`, `ValidationError` from `load_settings` | `settings: <the error's message>` | 1 |
| `DatabaseUnavailableError` | `<the error's message>` and `Run: make weaviate-up` | 1 |

Reports of what was done go to standard output; `differing` and errors go to standard error.

### `src/rag_advanced/doctor/main.py`

```python
class CheckOutcome(StrEnum):
    OK = "ok"
    FAIL = "FAIL"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class CheckResult:
    name: str
    outcome: CheckOutcome
    detail: str


def run_checks() -> list[CheckResult]: ...
def format_report(results: list[CheckResult]) -> str: ...
def main() -> int: ...
```

`run_checks` runs the checks in order; a check whose dependency did not pass is `skipped`, with the detail `needs <check>`:

| Check | Runs | `ok` detail | `FAIL` detail | Depends on |
| --- | --- | --- | --- | --- |
| `settings` | `load_settings()` | the path of `settings.toml` | the error's message, and `When settings.toml was changed, run the settings-from-toml skill.` | — |
| `secrets` | `load_secrets(settings.base_dir)` | the names checked | the error's message (names only), and `Copy .env.example to .env and fill it in.` | `settings` |
| `weaviate-rest` | `ChunkDatabase(settings.weaviate).__enter__()` | `host:http_port` | the error's message, and `Run: make weaviate-up` | `settings` |
| `weaviate-grpc` | the same opening | `host:grpc_port` | the error's message, and `Run: make weaviate-up` | `weaviate-rest` |
| `collection` | `database.check_collection()` | `state.message` | `state.message`, and for `missing`: `Run: make migrate`; for `differing`: the note of `migrate` | `weaviate-grpc` |

One opening of `ChunkDatabase` serves both Weaviate checks: success makes both `ok`; a REST error fails `weaviate-rest` and skips `weaviate-grpc`; a gRPC error passes `weaviate-rest` and fails `weaviate-grpc`. The `ChunkDatabase` is closed before `run_checks` returns.

`format_report` writes one line per check, the name padded to 14 characters and the outcome to 8, then the detail; a detail of several lines continues indented under the first. The last line is `ready` when every check is `ok`, else `not ready`. `main` prints the report to standard output and returns 0 for `ready`, 1 otherwise.

```text
settings      ok      /Users/…/lesson-07-rag-advanced/settings.toml
secrets       ok      OPENAI_API_KEY
weaviate-rest ok      127.0.0.1:8080
weaviate-grpc ok      127.0.0.1:50051
collection    ok      collection NovaOpsChunk matches the definition
ready
```

The doctor writes no file and changes nothing in Weaviate: `load_secrets` sets variables only in the doctor's own process.

### `pyproject.toml`

- Dependencies: `weaviate-client>=4.25.1` (`uv add weaviate-client`), and `pydantic` and `python-dotenv` added by the skill.
- A new table:

  ```toml
  [project.scripts]
  migrate = "rag_advanced.migrate.main:main"
  doctor = "rag_advanced.doctor.main:main"
  ```

  The generated script exits with the value `main` returns.

### `scripts/weaviate-ready.sh`

```bash
#!/usr/bin/env bash
# Waits until the local Weaviate of devenv/docker/compose.yaml answers ready.
# Its address comes from [weaviate] of settings.toml through the settings module,
# the only reader of settings.toml, so no host or port is written here.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."   # the repository root, where load_settings finds settings.toml

address="$(uv run python -c 'from rag_advanced.settings import load_settings; w = load_settings().weaviate; print(f"{w.host}:{w.http_port}")')"
url="http://$address/v1/.well-known/ready"

deadline=$((SECONDS + 10))
while true; do
    if curl --silent --fail --output /dev/null --max-time 2 "$url"; then
        echo "Weaviate is ready at $url"
        exit 0
    fi
    if (( SECONDS >= deadline )); then
        echo "Weaviate is not ready at $url after 10 seconds." >&2
        echo "See its log: docker compose -f devenv/docker/compose.yaml logs weaviate" >&2
        exit 1
    fi
    sleep 2
done
```

With the current `settings.toml` the URL is `http://127.0.0.1:8080/v1/.well-known/ready`. When the settings do not load, `uv run` prints the settings module's error and `set -e` stops the script with its exit code, before any request. `make setup` runs `bootstrap` first, so the environment `uv run` needs is there. When `compose.yaml` publishes Weaviate on another port than `http_port`, the script fails after 10 seconds and names the URL it tried. `curl --fail` treats the `503` of a node that is not ready as a failure. The file is executable (`chmod +x`, kept by git).

### `Makefile`

```make
COMPOSE := docker compose -f devenv/docker/compose.yaml

.PHONY: setup bootstrap weaviate-up weaviate-ready migrate doctor weaviate-down

setup:
	$(MAKE) --no-print-directory bootstrap
	$(MAKE) --no-print-directory weaviate-up
	$(MAKE) --no-print-directory weaviate-ready
	$(MAKE) --no-print-directory migrate
	$(MAKE) --no-print-directory doctor

bootstrap:
	uv sync

weaviate-up:
	$(COMPOSE) up -d

weaviate-ready:
	scripts/weaviate-ready.sh

migrate:
	uv run migrate

doctor:
	uv run doctor

weaviate-down:
	$(COMPOSE) down
```

`setup` is the first target, so a bare `make` runs it. No target runs `migrate --recreate` or builds the settings module.

## Testing

`uv run pytest` needs no Docker, Weaviate, network or `.env`, and calls no model (Requirement 8). The folders mirror `src/rag_advanced/`; there is no `__init__.py`.

| File | Covers |
| --- | --- |
| `tests/test_settings.py` | The settings module, by the skill, with the test that loads the real `settings.toml` |
| `tests/db/test_collection_definition.py` | `compare_collection`: `None` returns `missing`; the definition itself returns `matching`; a missing property, an extra property, a changed data type, tokenization or index flag, a missing vector and a changed distance each return `differing` with that one line; the order of the lines; `message` for each kind |
| `tests/migrate/test_migrate_main.py` | `migrate_collection` with `StubChunkDatabase` for each row of its table; `main` with `ChunkDatabase` replaced (`monkeypatch`) by `UnavailableChunkDatabase`, which raises `DatabaseUnavailableError`; `main` in a `tmp_path` with no `settings.toml` and with a broken one |
| `tests/doctor/test_doctor_main.py` | `run_checks` and `main` in a `tmp_path` that holds a copy of the repository's `settings.toml` and a `.env.example`, with the secret set or removed by `monkeypatch`, and `ChunkDatabase` replaced by stubs: every check `ok` gives `ready` and 0; each check failing gives its `FAIL` line, the `skipped` lines that depend on it, `not ready` and 1 |

`StubChunkDatabase` takes the `CollectionState` its `check_collection` returns and records in `log` the operations called (`"create_collection"`, `"delete_collection"`). `UnavailableChunkDatabase` takes the protocol it fails on. Test names follow `test_<unit>_<what it does>[_<condition or outcome>]`.

This stage has no test against Weaviate (Requirement 8.3). What only the real Weaviate shows — `__enter__`, `check_collection`'s reading of `export_config`, `create_collection` — is shown by `make setup`: `migrate` reports `created collection NovaOpsChunk`, and the doctor's `collection` check reports `matching`, which holds only when the collection read back from Weaviate 1.40.5 equals the definition.

## Documentation

- `docs/PROJECT_MAP.md`: the tree gains `db/collection_definition.py`, `db/chunk_database.py`, `migrate/main.py`, `doctor/main.py` and the test folders `tests/db/`, `tests/migrate/`, `tests/doctor/`; the table gains rows for `src/rag_advanced/migrate/` and `src/rag_advanced/doctor/`; `Makefile`, `scripts/`, `settings.py` and `db/` leave "Decided but not yet created".
- `README.md`, "Development": the prerequisites (uv, make, curl, Docker with Compose v2 running), copying `.env.example` to `.env`, `make setup`, `make doctor` and `make weaviate-down` replace the two `docker compose` rows.

## Known behaviour of the client

- With init checks on, every opening of `ChunkDatabase` also asks PyPI for the latest `weaviate-client` version (`_check_package_version`, a best-effort warning; network errors are ignored after the client's init timeout). It sends no project data.
- The client capitalises a collection name's first letter; `NovaOpsChunk` already starts with a capital.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 Settings module | "Settings module" |
| 2 db module | `chunk_database.py`; D1, D4, D7 |
| 3 Collection definition | `collection_definition.py`; D5, D6 |
| 4 Database setup | `migrate/main.py` |
| 5 Doctor | `doctor/main.py`; D1 |
| 6 Makefile | `Makefile`, `scripts/weaviate-ready.sh`; D3, D8 |
| 7 Fresh clone | `make setup`; "Testing", last paragraph |
| 8 Tests | "Testing" |
| 9 Documentation | "Documentation" |
