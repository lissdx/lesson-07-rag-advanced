# Requirements: Stage 5, Migrate prepares the subject collection

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Already decided", adds a second kind of collection to the database:

- the database row: the connection is in `[weaviate]` of `settings.toml`; "the name of the production collection of each kind is in `[weaviate.collections]`, under the kind: `chunks = "NovaOpsChunk"`, `subjects = "NovaOpsSubject"`";
- the database setup row: `make migrate` "prepares a collection of either kind, chunks or subjects, for production, a test or an experiment: a required subcommand names the kind (`migrate chunks`, `migrate subjects`), `--weaviate-collection` names the collection, and `--recreate` works the same way. It creates the schema only";
- the subject vocabulary row: a second Weaviate collection holds the subjects of [`data/subjects.json`](../../../data/subjects.json), each with the vector of its name and description, so that ingest and query can later pick subjects by vector ([`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 8); a subject ingest of its own fills it;
- the doctor row: "Like `migrate`, it takes the kind of the collection it checks as a required subcommand, `doctor chunks` or `doctor subjects`; `uv run doctor` without one is refused, and `make doctor` calls `doctor chunks`";
- the production collection row: "`migrate`, `ingest`, `doctor` and the eval take the collection with the parameter `--weaviate-collection`; without it, each uses the production collection of its kind from `[weaviate.collections]`: `migrate subjects` and `doctor subjects` use `subjects`, and `migrate chunks`, `doctor chunks` and the eval use `chunks`"; `--weaviate-collection` is required for `ingest` and `migrate --recreate`; "The subject collection is a production collection too: `migrate --recreate` on it asks the same way".

This stage moves the name of the production chunk collection from `collection` of `[weaviate]` into `[weaviate.collections]` beside the subject collection's, gives the subject collection its definition in `src/rag_advanced/db/`, and gives `migrate` and the doctor the required subcommands `chunks` and `subjects`. A subject collection stays empty: the subject ingest that fills it, and ingest and query that read it, are later stages.

The local Weaviate already holds a collection `NovaOpsSubject`: `evals/experiments/scripts/create_subject_collection.py` created it with the nine subjects and their vectors for the vector planner experiment (`evals/EXPERIMENTS.md`, section 7). Its schema, read from Weaviate's REST API on 2026-12-03: `name` (text, `field` tokenization, filterable, searchable), `description` (text, `word` tokenization, filterable, searchable), and one self-provided vector `subject` with a flat index and cosine distance; it held 9 objects. Requirement 2 copies this schema exactly (decision `subject-definition`), so that `NovaOpsSubject` matches the subject definition and keeps its subjects.

### Scope

In scope:

- `[weaviate.collections]` in `settings.toml` in place of `collection` of `[weaviate]`, with the settings module and its tests through the `settings-from-toml` skill;
- every reader of the old key: `ingest`, query, the eval and its results file read the name of `chunks`, and `ingest` and the eval apply their `--weaviate-collection` to it;
- the subject definition in `src/rag_advanced/db/`, the collection check that compares a collection with the definition of a kind, and the creation and deletion of a subject collection;
- the subcommands `migrate chunks` and `migrate subjects`, plain and with `--recreate`, for a production, test or experiment collection of either kind, and `make migrate` calling `migrate chunks`;
- the guard of both production collections;
- the subcommands `doctor chunks` and `doctor subjects`, and `make doctor` calling `doctor chunks` (decisions `doctor-scope` and `doctor-kind`);
- the hints and notes of a missing or differing collection of either kind, in `db/collection_hints.py`, with every command text that names `migrate` or `doctor`;
- the tests of all of the above, `weaviate` tests among them;
- `README.md`, "Development", and `docs/PROJECT_MAP.md`, brought up to date.

Out of scope:

- filling a subject collection: the subject ingest from `data/subjects.json`, its embedding calls and the ids of the subjects;
- ingest and query picking subjects by vector, and their new levers (`evals/EXPERIMENTS.md`, section 8);
- `[subjects]` of `settings.toml` and `data/subjects.json`, which stay as they are;
- `make setup` and its order of steps: through `make migrate` and `make doctor` it prepares and checks the production chunk collection only;
- ingest, query and the eval, apart from the name of Requirement 1.4, the guard of Requirement 4.5 and the command texts of Requirement 3.6, which they take from `db/collection_hints.py`;
- the scripts of `evals/experiments/`, kept as history; one of them gives the old parameter `weaviate_collection` (design, "Known behaviour");
- any call to OpenAI or another model;
- the requirements, designs and tasks of stages 1 to 4, which stay as the record of what was built.

## Glossary

- **Kind**: what a collection holds, `chunks` or `subjects`; the subcommand of `migrate` and of the doctor names it, and it is the key of `[weaviate.collections]` that names its production collection. The definition of the kind is the one `migrate` creates the collection from and both commands compare it with.
- **Chunk collection**: a collection of chunks, defined by the chunk definition of stage 1: the production `NovaOpsChunk`, named by `chunks` of `[weaviate.collections]`, or a test or experiment collection.
- **Subject collection**: a collection of the subject vocabulary, one object per subject: the production `NovaOpsSubject`, named by `subjects` of `[weaviate.collections]`, or a test or experiment collection.
- **Chunk definition**: the properties and the vector of a chunk collection, `CHUNK_COLLECTION_DEFINITION` in `src/rag_advanced/db/collection_definition.py`.
- **Subject definition**: the properties and the vector of a subject collection, written once in `src/rag_advanced/db/`.
- **Production collections**: the collections that `[weaviate.collections]` names, one per kind.
- **Collection state**, **collection check**, **db module**, **setup**, **doctor**: as in the stage 1 requirements; the collection check compares a collection with the definition of the kind it is given.
- **Guard**: the required `--weaviate-collection` and the question asked before a production collection is changed, `src/rag_advanced/db/collection_guard.py`.
- **Subject ingest**: the later step that fills a subject collection from `data/subjects.json`; not built in this stage.

## Requirement 1: The names of the production collections

**User story:** As a developer, I want the names of the production collections in one table of the settings, keyed by the kind, so that every command finds the collection of its kind the same way.

#### Acceptance criteria

1. `settings.toml` SHALL hold the names of the production collections in the table `[weaviate.collections]`, one key per kind, the key being the kind's subcommand:

   ```toml
   [weaviate.collections]
   chunks = "NovaOpsChunk"
   subjects = "NovaOpsSubject"
   ```

   `[weaviate]` SHALL no longer hold `collection`, and no key `subject_collection` SHALL exist. The settings module and its tests SHALL be updated by the `settings-from-toml` skill.
2. THE application SHALL take the name of the production collection of a kind only from the key of that kind in `[weaviate.collections]`, through the settings module; no other place of `src/rag_advanced/` or `evals/` writes it.
3. Under the subcommand of a kind, `--weaviate-collection` SHALL set the name of that kind for the run; without it, the run SHALL take the name of that kind from `settings.toml`. The name of the other kind stays as the file gives it.
4. `ingest` and the eval, which work on chunk collections only, SHALL apply their `--weaviate-collection` to the name of `chunks`, and query SHALL read that name. Every reader of the old key reads the name of `chunks` instead, the collector and the report of `ingest` and the results file of the eval among them; the entry `collection` of a results file keeps its form, so the results files already saved and `evals.report` stay readable. Otherwise ingest, query and the eval behave as before.

## Requirement 2: The subject definition

**User story:** As a developer, I want the properties of a subject collection defined in one place, as those of a chunk collection are, so that `migrate subjects` creates and the collection check compares the same collection.

#### Acceptance criteria

1. THE subject definition SHALL be written once, in `src/rag_advanced/db/`, beside the chunk definition; `migrate subjects` creates a subject collection from it, the collection check compares a subject collection with it, and no other place of the application lists its properties.
2. A subject collection SHALL hold one object per subject, with these properties, as `NovaOpsSubject` holds them:

   | Property | Holds | Indexed |
   | --- | --- | --- |
   | `name` | the subject's name, as in `data/subjects.json` and `[subjects]` (`pay_and_benefits`) | text, `field` tokenization; filterable and searchable; not range-filterable |
   | `description` | the subject's short description from `data/subjects.json` | text, `word` tokenization; filterable and searchable; not range-filterable |

3. A subject collection SHALL take one vector per object from the project's code, named `subject`, in a flat index with cosine distance; Weaviate computes no vector. A flat index compares every subject and keeps no graph (`evals/EXPERIMENTS.md`, section 7).
4. THE subject definition SHALL NOT depend on the embedding model, as the chunk definition does not.
5. THE collection check SHALL compare the type of each vector index, as it compares the distance: a subject collection whose vector index is not flat is `differing`. The chunk definition SHALL name the index type its collections already have, so that `NovaOpsChunk` and every chunk collection that `migrate` created before this stage stay `matching`.
6. WHEN the collection check compares a subject collection with the chunk definition, or a chunk collection with the subject definition, the state SHALL be `differing`, with each difference.

## Requirement 3: Migrate takes the kind as a subcommand

**User story:** As a developer, I want to name the kind of a collection when I prepare it, so that `migrate` creates a production, test or experiment collection of either kind from the right definition.

#### Acceptance criteria

1. `migrate` SHALL take the kind as a required subcommand, `chunks` or `subjects`, each with the options `--weaviate-collection <name>` and `--recreate`:

   | Command | Collection | Definition |
   | --- | --- | --- |
   | `uv run migrate chunks` | `chunks` of `[weaviate.collections]` (`NovaOpsChunk`) | chunk definition |
   | `uv run migrate chunks --weaviate-collection <name>` | `<name>` | chunk definition |
   | `uv run migrate subjects` | `subjects` of `[weaviate.collections]` (`NovaOpsSubject`) | subject definition |
   | `uv run migrate subjects --weaviate-collection <name>` | `<name>`, such as a test or experiment subject collection | subject definition |

   The subcommand alone decides the definition, whatever the name of the collection.
2. WHEN `uv run migrate` runs without a subcommand, or with another one, it SHALL print a usage message that names `chunks` and `subjects` and exit with a non-zero code, before it loads the settings or connects to Weaviate.
3. `migrate subjects` SHALL act on the collection state by the rules of stage 1, Requirement 4:
   1. `missing`: create the collection from the subject definition and print `created collection <name>`;
   2. `matching`: change nothing, keep the subjects it holds, and print `collection <name> matches the definition; nothing to do`;
   3. `differing`: change nothing, report each difference and the note of 3.6, and exit with a non-zero code.
4. `migrate chunks` SHALL do what `uv run migrate` did before this stage, under the rules of stage 1, Requirement 4, and of the guard; only the command texts it prints change, by 3.6.
5. `migrate` SHALL create the schema only: it writes no chunk and no subject, does not read `data/subjects.json`, needs no secret and calls no model.
6. THE hints for a missing collection and the notes for a differing one SHALL come from `db/collection_hints.py`, the one owner of the command texts, and SHALL name the subcommand of the collection's kind:

   | Collection | Hint when missing | Note when differing names |
   | --- | --- | --- |
   | the production chunk collection | `Run: make migrate` | `uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk`, run by hand, which deletes the collection with all its chunks and creates it anew; ingest has to run again after it |
   | another chunk collection | `Run: uv run migrate chunks --weaviate-collection <name>` | `uv run migrate chunks --recreate --weaviate-collection <name>`, with the same words |
   | the production subject collection | `Run: uv run migrate subjects` | `uv run migrate subjects --recreate --weaviate-collection NovaOpsSubject`, run by hand, which deletes the collection with all its subjects and creates it anew, empty; it names no ingest |
   | another subject collection | `Run: uv run migrate subjects --weaviate-collection <name>` | `uv run migrate subjects --recreate --weaviate-collection <name>`, with the same words |

   No text of the application SHALL name `migrate` or the doctor without a subcommand; ingest, query, the eval and the doctor keep taking these texts from `db/collection_hints.py`.
7. WHEN Weaviate does not answer, or the settings cannot be loaded, `migrate` SHALL report it as stage 1, Requirements 4.5 and 4.6, say, and exit with a non-zero code.
8. `make migrate` SHALL be one call, `uv run migrate chunks`; `make setup` runs it and so prepares only the production chunk collection.

## Requirement 4: Recreate and the guard

**User story:** As Yuri, I want both production collections guarded the same way under both subcommands, so that nobody deletes either of them without naming it and saying `yes`.

#### Acceptance criteria

1. WHEN `--recreate` runs under either subcommand and may go on, `migrate` SHALL delete the named collection unless its state is `missing`, create it anew, empty, from the definition of the subcommand's kind, and print what it deleted and created.
2. `--recreate` without `--weaviate-collection` SHALL be refused under either subcommand, as it is now, before the settings are loaded.
3. THE guard SHALL count every collection of `[weaviate.collections]` as a production collection, under either subcommand. Before it connects to Weaviate, `--recreate` that names a production collection SHALL ask "This is the production collection <name>. Are you sure? (yes/no)" and go on only after `yes`; any other answer, or no terminal to answer, SHALL change nothing, print `not confirmed; nothing was changed` and exit with a non-zero code. So `migrate subjects --recreate --weaviate-collection NovaOpsChunk`, a wrong subcommand on the production chunk collection, is asked about `NovaOpsChunk` before anything is deleted.
4. `--recreate` on a test or experiment collection of either kind SHALL go on without the question, as it does now.
5. A command that names the production subject collection to write, `uv run ingest --weaviate-collection NovaOpsSubject` among them, SHALL be asked the same question; ingest otherwise stays as it is: after `yes` it finds the collection differing from the chunk definition, writes nothing and calls no model.

## Requirement 5: The doctor takes the kind as a subcommand

**User story:** As a developer, I want to name the kind of the collection the doctor checks, as I name it for `migrate`, so that the doctor checks a collection of either kind against its own definition and never reports a correct subject collection as a broken chunk collection.

#### Acceptance criteria

1. THE doctor SHALL take the kind as a required subcommand, `chunks` or `subjects`, each with the option `--weaviate-collection <name>`:

   | Command | Collection | Definition |
   | --- | --- | --- |
   | `uv run doctor chunks` | `chunks` of `[weaviate.collections]` (`NovaOpsChunk`) | chunk definition |
   | `uv run doctor chunks --weaviate-collection <name>` | `<name>` | chunk definition |
   | `uv run doctor subjects` | `subjects` of `[weaviate.collections]` (`NovaOpsSubject`) | subject definition |
   | `uv run doctor subjects --weaviate-collection <name>` | `<name>`, such as a test or experiment subject collection | subject definition |

   The subcommand alone decides the definition, whatever the name of the collection.
2. WHEN `uv run doctor` runs without a subcommand, or with another one, it SHALL print a usage message that names `chunks` and `subjects` and exit with a non-zero code, before it loads the settings; it prints no check.
3. `doctor chunks` SHALL do what `uv run doctor` did before this stage: the same checks, in the same order, with the same outcomes; only the command texts it prints change, by Requirement 3.6.
4. `doctor subjects` SHALL run the same checks in the same order; its `collection` check SHALL be `ok` when the collection matches the subject definition, `FAIL` when it is missing, with the hint of Requirement 3.6, and `FAIL` when it differs, with each difference and the note of Requirement 3.6.
5. `make doctor` SHALL be one call, `uv run doctor chunks`; `make setup` runs it and so checks only the production chunk collection.
6. THE doctor SHALL still change nothing and call no model.

## Requirement 6: Tests

**User story:** As a developer, I want tests that prove both subcommands without a model, and the subject definition on the real Weaviate without touching the production collections.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of the settings SHALL check that the real `settings.toml` loads with `[weaviate.collections]`; that the parameter of each kind sets the name of that kind and leaves the other; and that a run parameter `weaviate_collection`, the old key, is refused.
3. THE tests of `ingest`, query and the eval SHALL keep their cases, with `--weaviate-collection` applied to the name of `chunks`, the collection of the report, of the collector and of the results file taken from it, and the new command texts of Requirement 3.6.
4. THE tests of `uv run pytest` SHALL cover, with a stub in place of the db module's operations:
   1. `migrate` without a subcommand: refused, the settings not loaded and the db module never opened;
   2. every outcome of `migrate subjects`: created, up to date, differs (with its note), on `subjects` of `[weaviate.collections]` without `--weaviate-collection` and on a named collection;
   3. `migrate subjects --recreate`: recreated after `yes` on `NovaOpsSubject`; nothing opened after another answer or without a terminal; a test subject collection recreated without the question; refused without `--weaviate-collection`;
   4. `migrate subjects --recreate --weaviate-collection NovaOpsChunk` asks the question for `NovaOpsChunk`;
   5. every case of the existing tests of `migrate`, run as `migrate chunks`, with the same outcomes and only the command texts of Requirement 3.6 changed.
5. THE tests of the definitions SHALL check the properties of the subject definition in their order, with how each is indexed, and its vector with its name, index type and distance; and the index type of the chunk definition.
6. THE tests of `db/collection_hints.py` SHALL check every row of the table of Requirement 3.6.
7. THE tests of the doctor SHALL cover:
   1. the doctor without a subcommand: refused, the settings not loaded and no check printed;
   2. `doctor subjects`: matching, missing and differing, on `subjects` of `[weaviate.collections]` without `--weaviate-collection` and on a named collection;
   3. every case of the existing tests of the doctor, run as `doctor chunks`, with the same outcomes and only the command texts of Requirement 3.6 changed.
8. THE tests of `uv run pytest -m weaviate` SHALL work on a subject collection of their own, `Test` + the name of `subjects` (`TestNovaOpsSubject`), created from the subject definition through the db module and deleted at the end, and SHALL check that its collection check returns `matching` and that a check against the chunk definition returns `differing`. The existing `weaviate` tests of the chunk collection SHALL still pass, on `Test` + the name of `chunks`. They call no model and never touch `NovaOpsChunk` or `NovaOpsSubject`.
9. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 7: Documentation

**User story:** As whoever reads the project next, I want the README, the map and the `Makefile` to give the commands with their subcommands.

#### Acceptance criteria

1. `README.md`, "Development", SHALL give `migrate` and the doctor with their subcommands: `uv run migrate chunks --weaviate-collection <name>` creates the collection of an experiment before its ingest; `uv run migrate subjects` creates the production subject collection, empty, and `uv run migrate subjects --weaviate-collection <name>` a test or experiment one; `--recreate` asks the production question for either production collection; `uv run doctor chunks --weaviate-collection <name>` and `uv run doctor subjects` check a collection of either kind. Its paragraph on the production collection SHALL name both production collections, `[weaviate.collections]` as the place of their names, and the subcommands that use each by default.
2. `docs/PROJECT_MAP.md` SHALL describe the subject definition in the `src/rag_advanced/db/` row, the subcommands in the `migrate` and `doctor` rows and in the `Makefile` row, `[weaviate.collections]` in the `settings.toml` row, and SHALL list any place this stage adds.
3. THE comments of the `Makefile` and the docstrings of `migrate` and the doctor SHALL give the commands with their subcommands; `make migrate`, `make doctor` and `make setup` keep their names.
4. THE requirements, designs and tasks of stages 1 to 4 SHALL stay as they are.

## Requirement 8: Acceptance

**User story:** As Yuri, I want to see `migrate` and the doctor accept the subject collection of the local Weaviate, without losing its subjects or touching the chunks.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass, WHEN `uv run migrate subjects` runs against the local Weaviate, THEN it SHALL print `collection NovaOpsSubject matches the definition; nothing to do` and exit with code 0, and `NovaOpsSubject` SHALL still hold its 9 subjects with their vectors.
2. `uv run doctor subjects` SHALL report the `collection` check `ok` and end with `ready`.
3. `uv run migrate` and `uv run doctor`, each without a subcommand, SHALL print their usage messages and exit with a non-zero code, changing nothing.
4. `make setup` SHALL still end with the `ready` of `doctor chunks`, and `NovaOpsChunk` SHALL still hold its 388 chunks.
5. THE acceptance SHALL call no model and spend no money.
