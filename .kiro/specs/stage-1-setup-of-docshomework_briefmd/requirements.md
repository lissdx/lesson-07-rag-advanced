# Requirements: Stage 1, Setup

## Introduction

Stage 1 of [`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages": the database client module, the database setup, the doctor and the `Makefile`. The stage is done when `make setup` on a fresh clone ends with the doctor reporting ready.

The later stages build on what this one leaves: the settings module, the db module with the collection definition, and an empty collection in the local Weaviate. Ingest (stage 2) adds to the db module the operation that writes chunks; query (stage 3) the operations that search.

This stage carries out the brief's decided rows on the vector store, the one collection with its `audience` filter, the db module, the database setup, the doctor and the `Makefile`. It settles, for this stage, three of the brief's open items: the Weaviate schema (Requirement 3), the database setup (Requirement 4), and the db module operations that the setup and the doctor need (Requirement 2).

### Scope

In scope:

- the settings module and its tests, built from `settings.toml` by the `settings-from-toml` skill, because the setup and the doctor load the settings through it;
- the db module in `src/rag_advanced/db/`: the Weaviate client, the collection definition and the operations of the setup and the doctor;
- two commands of the application: `migrate`, the database setup, and `doctor`;
- the `Makefile`;
- the folder `scripts/` for operational scripts that `src/` does not import, with its first script, `scripts/weaviate-ready.sh`;
- the tests of all of the above;
- `docs/PROJECT_MAP.md` and the "Development" section of `README.md`, brought up to date.

Out of scope:

- writing chunks and searching, and the ingest, query and eval applications (stages 2 to 4);
- the choice of the OpenAI models, the chunking, the subject vocabulary and the retrieval numbers;
- any call to OpenAI or another model;
- checks of the tools the project runs on (uv, make, curl, Docker): when one is missing, the step that needs it fails with that tool's own error.

## Glossary

- **Local Weaviate**: the Weaviate 1.40.5 node of `devenv/docker/compose.yaml`, reached at `host`, `http_port` and `grpc_port` of `[weaviate]` in `settings.toml`.
- **Collection**: the Weaviate collection named by `collection` in `[weaviate]` (`NovaOpsChunk`); one object per chunk.
- **Collection definition**: the properties of the collection with their data types and index settings, and its vector settings; written once, in `src/rag_advanced/db/`.
- **Collection state**: what the collection check of the db module returns: `missing`, `matching` the definition, or `differing` from it, with each difference.
- **Settings module**: `src/rag_advanced/settings.py`, built by the `settings-from-toml` skill.
- **db module**: the public module in `src/rag_advanced/db/` that opens and closes the Weaviate client and holds the operations on the database.
- **Setup**: the command `migrate`, run by `make migrate`.
- **Doctor**: the command `doctor`, run by `make doctor`.
- **Check**: one line of the doctor's report.
- **Prerequisites**: uv, make, curl, and Docker with Compose v2 and its daemon running; ports 8080 and 50051 of `127.0.0.1` free.
- **Fresh clone**: a new clone of the repository with no `.venv`, in which `.env` has been copied from `.env.example` and `OPENAI_API_KEY` filled in.

## Requirement 1: Settings module

**User story:** As a developer, I want the setup and the doctor to read `settings.toml` through the settings module, so that they use the same validated values that ingest and query will use.

#### Acceptance criteria

1. THE project SHALL have the settings module and `tests/test_settings.py`, built by the `settings-from-toml` skill from `settings.toml` as it is at the start of this stage, with a model for every table and key of it.
2. THE setup and the doctor SHALL take the host, the HTTP port, the gRPC port and the collection name only from `[weaviate]`, through the settings module.
3. THE setup and the doctor SHALL take no settings from the command line.
4. WHEN `uv run pytest` runs, THE settings tests SHALL pass, the test that loads the real `settings.toml` among them.

## Requirement 2: db module

**User story:** As a developer, I want one module to own the Weaviate client and its connection, so that the setup, the doctor, ingest and query reach the database the same way and none of them opens a client of its own.

#### Acceptance criteria

1. THE db module SHALL be the only code of the project that imports `weaviate-client` and opens a client; the setup and the doctor reach Weaviate only through its operations.
2. THE db module SHALL connect to the host, HTTP port and gRPC port of `[weaviate]` without authentication, as the local Weaviate allows anonymous access.
3. THE db module SHALL close the client when the caller's work with it ends, also when that work ends with an error.
4. THE db module SHALL NOT return or expose the client or any other object of `weaviate-client`; its operations take and return values of the project.
5. In this stage THE db module SHALL hold these operations, and no others:
   1. open the connection, which checks that Weaviate answers over REST and then over gRPC;
   2. check the collection: return the collection state, `missing`, `matching` or `differing` with each difference;
   3. create the collection from the definition;
   4. delete the collection.
6. THE setup and the doctor SHALL take the collection state only from the collection check: the doctor reports it and the setup acts on it. Neither command calls the other, and neither compares the collection with the definition itself.
7. THE collection state SHALL carry a message that names the collection and its state and, for `differing`, each difference. The setup and the doctor show this message as it is, each adding only what to run.
8. WHEN Weaviate does not answer, THE db module SHALL raise an error of the db module that names the protocol, the host and the port it tried.
9. THE version of `weaviate-client` SHALL support Weaviate 1.40.5 and Python 3.14, and SHALL be pinned through `pyproject.toml` and `uv.lock`.

## Requirement 3: Collection definition

**User story:** As a developer, I want the properties of the collection defined in one place, so that the setup creates, the doctor checks and ingest writes the same collection.

#### Acceptance criteria

1. THE collection definition SHALL be written once, in `src/rag_advanced/db/`; the setup creates the collection from it, the collection check compares the collection with it, and no other place of the project lists the properties.
2. THE collection SHALL hold one object per chunk, with these properties:

   | Property | Holds | Used for |
   | --- | --- | --- |
   | `text` | the text of the chunk | the answer's context; BM25 search (exercise 3) |
   | `source` | the file of the chunk as `<corpus>/<file>`, the form of `expected_source` in the eval set (`manager_playbook/promotion.md`) | the citations, Recall@k and MRR; finding a document's chunks on re-ingest |
   | `corpus` | `handbook` or `manager_playbook`, from the document's frontmatter | the chunk's metadata |
   | `audience` | `all` or `manager`, from the document's frontmatter | the access filter |
   | `last_updated` | the document's date, from its frontmatter (`2024-08-05`) | the recency filter |
   | `subjects` | one to three names from `[subjects]` of `settings.toml` | the subject filter |

3. THE `source`, `corpus`, `audience` and `subjects` properties SHALL be filterable by exact value, `subjects` by any one of its names; `last_updated` SHALL be filterable by a date range; `text` SHALL be searchable by BM25. Stage 3 then needs no change to the collection.
4. THE collection SHALL take one vector per object from the project's code; Weaviate computes no vector.
5. THE definition SHALL NOT depend on the embedding model, so that the model is chosen in stage 2 without a change to the definition.
6. THE definition SHALL hold no property for re-ingest beyond `source`; how re-ingest replaces a document's chunks is designed in stage 2.

## Requirement 4: Database setup

**User story:** As a developer, I want one command that prepares the collection before the first ingest and can be run again safely, so that `make setup` works on a fresh clone and on a project that already holds chunks.

#### Acceptance criteria

1. WHEN `uv run migrate` runs and the collection state is `missing`, THE setup SHALL create the collection from the definition and report that it created it.
2. WHEN the collection state is `matching`, THE setup SHALL change nothing, keep the chunks, and report that the collection is up to date.
3. WHEN the collection state is `differing`, THE setup SHALL never change the collection: it SHALL report each difference of the state and exit with a non-zero code. What to do is the developer's decision; the report names `uv run migrate --recreate`, run by hand, as the command that deletes the collection with all its chunks and creates it anew, after which ingest has to run again.
4. WHEN the developer runs `uv run migrate --recreate` by hand, THE setup SHALL delete the collection unless its state is `missing`, create it from the definition, and report what it deleted and created.
5. WHEN Weaviate does not answer, THE setup SHALL report the protocol, host and port it tried, say to run `make weaviate-up`, and exit with a non-zero code.
6. WHEN the settings cannot be loaded, THE setup SHALL report the settings module's error message and exit with a non-zero code.
7. THE setup SHALL need no secret and SHALL call no model.
8. WHEN the setup succeeds, it SHALL exit with code 0.

## Requirement 5: Doctor

**User story:** As a developer, I want one command that tells me whether the project is ready to run and, when it is not, what is wrong and what to run, so that I do not find out in the middle of an ingest.

#### Acceptance criteria

1. WHEN `uv run doctor` runs, THE doctor SHALL run these checks in this order and print one line per check, with its name, its result (`ok`, `FAIL` or `skipped`) and a short detail:

   | Check | Passes when | On `FAIL` the line says |
   | --- | --- | --- |
   | `settings` | `settings.toml` is found and loads through the settings module | the settings module's error message, and that a changed `settings.toml` needs the `settings-from-toml` skill |
   | `secrets` | `load_secrets` of the settings module finds every name listed in `.env.example` set, in `.env` or in the environment; it checks only that each name is set, and an empty value counts as missing | the missing names, never a value, and to copy `.env.example` to `.env` and fill it in |
   | `weaviate-rest` | Weaviate answers over REST at `host`:`http_port` | the host and port tried, and to run `make weaviate-up` |
   | `weaviate-grpc` | Weaviate answers over gRPC at `host`:`grpc_port` | the host and port tried, and to run `make weaviate-up` |
   | `collection` | the collection state is `matching` | for `missing`, the collection name and to run `make migrate`; for `differing`, each difference, and that `uv run migrate --recreate`, run by hand, deletes the collection with its chunks and creates it anew |

2. WHEN a check fails, THE doctor SHALL report every check that depends on it as `skipped`, naming the failed check: `secrets` and `weaviate-rest` depend on `settings`; `weaviate-grpc` depends on `weaviate-rest`; `collection` depends on `weaviate-grpc`.
3. WHEN every check passes, THE doctor SHALL end with the line `ready` and exit with code 0; otherwise it SHALL end with the line `not ready` and exit with a non-zero code.
4. THE doctor SHALL change nothing: it creates, changes and deletes nothing in Weaviate and writes no file.
5. THE doctor SHALL call no model and SHALL print the name of a secret, never its value.
6. THE doctor SHALL reach Weaviate only through the db module, with the connection that ingest and query use.

## Requirement 6: Makefile

**User story:** As a developer, I want `make` targets for the setup steps, so that one command brings a fresh clone into working order and each step can also be run alone.

#### Acceptance criteria

1. `make setup` SHALL run the targets `bootstrap`, `weaviate-up`, `weaviate-ready`, `migrate` and `doctor`, in this order, and SHALL stop at the first one that fails, with a non-zero exit code.
2. `make bootstrap` SHALL run `uv sync`.
3. `make weaviate-up` SHALL run `docker compose -f devenv/docker/compose.yaml up -d`.
4. `make weaviate-ready` SHALL only call `scripts/weaviate-ready.sh`. The script SHALL request Weaviate's `/v1/.well-known/ready` with `curl` every 2 seconds and succeed at the first ready answer; WHEN Weaviate is not ready within 10 seconds, it SHALL fail with an error that names the URL and the command that shows Weaviate's log.
5. `make migrate` SHALL be one call, `uv run migrate`; `make doctor` SHALL be one call, `uv run doctor`. No target SHALL run `migrate --recreate`. The setup and the doctor SHALL stay commands of the application in `src/rag_advanced/`, run with `uv run`, not scripts of `scripts/`.
6. `make weaviate-down` SHALL run `docker compose -f devenv/docker/compose.yaml down`, which keeps the data volume.
7. THE `Makefile` SHALL NOT build or update the settings module; the doctor reports when it no longer matches `settings.toml`.
8. Every target SHALL run from the repository root, and each one SHALL also run alone.
9. WHEN `make setup` runs again on a project that is ready, THE collection and its chunks SHALL stay, and the doctor SHALL report `ready`.
10. THE folder `scripts/` at the repository root SHALL hold the operational scripts that `src/` does not import; `scripts/weaviate-ready.sh` is its first script.

## Requirement 7: Acceptance on a fresh clone

**User story:** As Yuri, I want `make setup` to bring a fresh clone into working order, so that stage 2 starts from a known state.

#### Acceptance criteria

1. GIVEN the prerequisites and a fresh clone, WHEN `make setup` runs from the repository root, THEN it SHALL end with the doctor's `ready` line and exit with code 0.
2. `make setup` SHALL call no model and spend no money.

## Requirement 8: Tests

**User story:** As a developer, I want tests that prove the setup and the doctor without a model or Weaviate, and `make setup` to prove them on the real Weaviate, so that a broken setup is caught before an ingest.

#### Acceptance criteria

1. WHEN `uv run pytest` runs, THE tests SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of `uv run pytest` SHALL cover, with a stub in place of the db module's operations, every outcome of the setup (created, up to date, differs, recreated, Weaviate not answering, settings not loading) and of the doctor (each check passing and failing, the `skipped` checks, the last line and the exit code).
3. This stage SHALL have no test against Weaviate. `make setup` checks the real Weaviate (Requirement 7): the setup creates the collection, and the doctor reports its state as `matching`.
4. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

**For stages 2 to 4.** From stage 2 on, a test that needs the local Weaviate runs only when the collection check returns `matching`; otherwise it fails with the collection check's message. This stage adds no such test; the rule is recorded here for the specs of the later stages.

## Requirement 9: Documentation

**User story:** As whoever reads the project next, I want the map and the README to match what this stage adds, so that I find each place and command without reading the code.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL list, in the same change, every place this stage adds, and SHALL remove from "Decided but not yet created" every place this stage creates.
2. The "Development" section of `README.md` SHALL give the prerequisites, the `.env` step, `make setup`, `make doctor` and `make weaviate-down`.
