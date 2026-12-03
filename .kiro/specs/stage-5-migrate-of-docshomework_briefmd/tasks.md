# Tasks: Stage 5, Migrate prepares the subject collection

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report). In every task:

- No call to OpenAI or any other model. This stage needs none and spends no money.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing or old code, then write the code until they pass.
- `NovaOpsChunk` and `NovaOpsSubject` are never written, wiped or changed. No test touches them, and the agent never runs `--recreate` on either. When a step finds either of them other than `matching`, the agent stops and reports.
- The scripts of `evals/experiments/` stay as they are (requirements, "Out of scope"); `naive_eval.py` stops working with the old parameter, as design "Known behaviour" says.

The build runs on `main` in this repository, without a worktree, as stages 1 to 4 did. Every path below is relative to the repository root.

- [x] 1. Move the names of the production collections into `[weaviate.collections]`
  - [x] 1.1 Change the settings
    - Edit `settings.toml` as design "Settings" shows: `collection` leaves `[weaviate]`; the table `[weaviate.collections]` follows it, with its comment, `chunks = "NovaOpsChunk"` and `subjects = "NovaOpsSubject"` and their comments; the comment above `[migrate.defaults]` and `[doctor.defaults]` names `[weaviate.collections]`.
    - Run the `settings-from-toml` skill, **Update**: it removes `collection` from `Weaviate`, adds the nested model `WeaviateCollections` (`chunks: str`, `subjects: str`) as the field `collections` of `Weaviate`, and changes `settings_data()` of `tests/test_settings.py`. `apply_parameters` and the skill's template stay as they are.
    - Then by hand in `tests/test_settings.py`: the test that applied `weaviate_collection` gives way to tests that, for each component it covered, `weaviate_collections_chunks` sets `collections.chunks` and leaves `collections.subjects`, `weaviate_collections_subjects` the other way round, the original settings stay unchanged, and `weaviate_collection` is refused as an unknown key.
    - Verify: `uv run pytest tests/test_settings.py` passes, the test that loads the real `settings.toml` among them. The rest of `uv run pytest` fails where code reads `weaviate.collection`; tasks 1.2 to 1.4 fix it.
    - _Requirements: 1.1, 1.3, 6.2_
  - [x] 1.2 Add the kinds of collection
    - Tests first, in `tests/db/test_collection_definition.py`: `CollectionKind` holds `chunks` and `subjects`, in this order; its values are exactly the fields of `WeaviateCollections`; `collection_name_of` returns `NovaOpsChunk` and `NovaOpsSubject` from `settings_data()`; `collection_parameter_name` returns `weaviate_collections_chunks` and `weaviate_collections_subjects`; `apply_parameters` with the parameter of a kind changes the name of that kind only. Run them and see them fail.
    - Then add `CollectionKind`, `collection_name_of(weaviate_settings, kind)` and `collection_parameter_name(kind)` to `src/rag_advanced/db/collection_definition.py`, as design D3 and "Components" say.
    - Verify: the tests of `test_collection_definition.py` pass.
    - _Requirements: 1.2, 1.3_
  - [x] 1.3 Count every name of `[weaviate.collections]` in the guard
    - Tests first, in `tests/db/test_collection_guard.py`: `require_collection_name(given, kind)` returns the name given under the kind's parameter and raises `CollectionNotNamedError` without it, for both kinds; `confirm_collection_write(production_weaviate_settings, collection_name)` asks for `NovaOpsChunk` and for `NovaOpsSubject` and not for another name; the `yes`, other-answer and no-terminal cases stay. Run them and see them fail.
    - Then change `src/rag_advanced/db/collection_guard.py` as design D6 says.
    - Verify: the tests of `test_collection_guard.py` pass.
    - _Requirements: 4.2, 4.3, 4.5_
  - [x] 1.4 Move every reader of the old key
    - Tests first: in the tests that build a `Weaviate` model or give `weaviate_collection` (`tests/db/test_chunk_database.py`, `tests/db/test_chunk_database_weaviate.py`, `tests/migrate/test_migrate_main.py`, `tests/doctor/test_doctor_main.py`, `tests/ingest/test_ingest_main.py`, `tests/evals/test_eval_main.py`, `tests/evals/test_results_file.py`), the model gets `collections`, and every assertion on the collection's name reads `collections.chunks`. The command lines keep `--weaviate-collection`. The fixture of `test_chunk_database_weaviate.py` creates `TestNovaOpsChunk` from `Test` + the name of `chunks`, and its guard compares with every name of `[weaviate.collections]`. Run them and see them fail.
    - Then the code, as design D12 and the table "Ingest, query and the eval" say, with `collection_name_of(..., CollectionKind.CHUNKS)` wherever `weaviate.collection` was read: `db/chunk_database.py` (the run's collection, until task 3 moves it into the base), `ingest/main.py` (`dest` of `--weaviate-collection`, `require_collection_name` and `confirm_collection_write` with their new parameters, the collector, the report, the production name of the hints), `query/main.py`, `evals/main.py` (`dest`, the production name), `evals/results_file.py`, and `migrate/main.py` and `doctor/main.py` (`dest`, the guard, the production name; their subcommands come in tasks 5 and 6).
    - Verify: `uv run pytest` passes. `uv run pytest -m weaviate` passes against the local Weaviate. `grep -rn 'weaviate\.collection\b' src evals/main.py evals/results_file.py tests` finds nothing, and `grep -rn 'weaviate_collection\b' src evals/main.py evals/results_file.py` finds nothing (the refusal test of 1.1 keeps the old name in `tests/test_settings.py`).
    - _Requirements: 1.2, 1.4, 6.3_

- [x] 2. Write the subject definition and the index type of a vector
  - [x] 2.1 Tests first, in `tests/db/test_collection_definition.py`, the cases of design "Testing": the subject definition's two properties in order with how each is indexed, and its vector `subject` with `none`, `flat` and `cosine`; the chunk vector's `index_type` is `hnsw`; `collection_definition_of` for both kinds; `compare_collection(collection_name, definition, found)` returns `matching` for each definition against itself and `differing` for each against the other; a changed `index_type` gives the line `vector 'subject': index_type is 'hnsw', the definition has 'flat'`. The existing cases pass the chunk definition. Run them and see them fail.
    - _Requirements: 2.1, 2.2, 2.3, 2.5, 2.6, 6.5_
  - [x] 2.2 Then the code, as design D4 and "Components" say: `VectorDefinition.index_type` between `vectorizer` and `distance`; `index_type="hnsw"` in `CHUNK_COLLECTION_DEFINITION`; `SUBJECT_COLLECTION_DEFINITION` with its comment; `collection_definition_of`; `compare_collection` takes the definition. In `db/chunk_database.py`, until task 3: `check_collection` passes `CHUNK_COLLECTION_DEFINITION`; `_definition_of` reads `index_type` with `vector_index_config.vector_index_type()`; `_vector_config_of` builds `Configure.VectorIndex.hnsw` or `flat` by `index_type` and raises `ValueError` for another.
    - Verify: `uv run pytest` passes. `uv run pytest -m weaviate` passes, which shows that a chunk collection created with `hnsw` reads back `matching` with its index type.
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_

- [x] 3. Move the client into `WeaviateDatabase`
  - [x] 3.1 Tests first: `tests/db/test_weaviate_database.py` takes the REST-refused case from `tests/db/test_chunk_database.py` and adds `collection_name` of each kind; `tests/db/test_chunk_database.py` checks that `ChunkDatabase` has the kind `chunks`; the six test files that import `DatabaseUnavailableError` import it from `rag_advanced.db.weaviate_database`. Run them and see them fail.
    - _Requirements: 2.1, 6.1_
  - [x] 3.2 Then the code, as design D1, D8, D10 and "Components" say: the new module `src/rag_advanced/db/weaviate_database.py` with `DatabaseUnavailableError` and `WeaviateDatabase(weaviate_settings, kind)`, which takes over from `ChunkDatabase` the opening and closing of the client, the error mapping, `check_collection`, `create_collection`, `delete_collection` and their helpers; `ChunkDatabase(weaviate_settings)` derives from it with the kind `chunks` and keeps its chunk operations on `self.collection_name`; the docstrings of both modules; the import of `DatabaseUnavailableError` in `ingest/main.py`, `query/main.py`, `evals/main.py`, `migrate/main.py` and `doctor/main.py`. `migrate` and `doctor` keep using `ChunkDatabase` until tasks 5 and 6.
    - Verify: `uv run pytest` passes; `uv run pytest -m weaviate` passes; `grep -rln 'import weaviate\|from weaviate' src` finds only `db/weaviate_database.py` and `db/chunk_database.py`.
    - _Requirements: 2.1_
  - [x] 3.3 Write `tests/db/test_weaviate_database_weaviate.py`, marker `weaviate`, as design "Testing" says: a subject collection of its own, `TestNovaOpsSubject`, created through `WeaviateDatabase` with the kind `subjects` and deleted at the end; its check returns `matching`; checked with the kind `chunks` under the same name, `differing`; a guard fails the test when the name is one of `[weaviate.collections]` of `settings.toml`.
    - Verify: `uv run pytest -m weaviate` passes, these tests among them, and leaves no `Test*` collection in the local Weaviate.
    - _Requirements: 2.2, 2.3, 2.6, 6.8_

- [x] 4. Name the subcommand of the kind in the hints
  - [x] 4.1 Tests first: `tests/db/test_collection_hints.py` checks every row of the hints table of design D7, both columns, and `empty_collection_hint` and `incomplete_collection_hint` as now; the tests of `migrate`, `doctor`, `ingest`, query and the eval expect the new texts (`Run: uv run migrate chunks --weaviate-collection <name>`, `"uv run migrate chunks --recreate --weaviate-collection <name>"`). Run them and see them fail.
    - _Requirements: 3.6, 6.3, 6.6_
  - [x] 4.2 Then `src/rag_advanced/db/collection_hints.py`, as design D7 says: `missing_collection_hint(kind, collection_name, production_collection_name)`, `differing_collection_note(kind, collection_name)` and the private `_migrate_command(kind, collection_name)`; its docstring names `migrate <kind>`. `ingest/main.py`, `query/main.py`, `evals/main.py`, `migrate/main.py` and `doctor/main.py` pass `CollectionKind.CHUNKS`.
    - Verify: `uv run pytest` passes; `grep -rn 'uv run migrate --\|uv run migrate"' src evals/main.py` finds nothing.
    - _Requirements: 3.6_

- [x] 5. Give `migrate` the subcommands `chunks` and `subjects`
  - [x] 5.1 Tests first, in `tests/migrate/test_migrate_main.py`, the cases of design "Testing" (Requirement 6.4). The stubs gain `kind`; the tests replace `WeaviateDatabase` in `migrate.main` with a function of `(weaviate_settings, kind)` that records both. Every existing case runs as `migrate chunks`. Run them and see them fail.
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.7, 4.1, 4.2, 4.3, 4.4, 6.4_
  - [x] 5.2 Then `src/rag_advanced/migrate/main.py`, as design D5, D9 and "Components" say: subparsers `chunks` and `subjects`, each with `--recreate` and `--weaviate-collection` (`dest=collection_parameter_name(kind)`); `require_collection_name(arguments, kind)` with `--recreate`; `confirm_collection_write(file_settings.weaviate, collection_name_of(settings.weaviate, kind))` with `--recreate`; `WeaviateDatabase(settings.weaviate, kind)`; `migrate_collection` takes the kind from `database.kind`; the docstring with the five command lines of the design. The `Makefile` target `migrate` becomes `uv run migrate chunks`.
    - Verify: `uv run pytest` passes. `uv run migrate` prints the usage line with `{chunks,subjects}` on standard error and exits with 2. `uv run migrate subjects --help` lists `--recreate` and `--weaviate-collection`.
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.7, 3.8, 4.1, 4.2, 4.3, 4.4_

- [x] 6. Give the doctor the subcommands `chunks` and `subjects`
  - [x] 6.1 Tests first, in `tests/doctor/test_doctor_main.py`, the cases of design "Testing" (Requirement 6.7). The tests replace `WeaviateDatabase` in `doctor.main` with a function of `(weaviate_settings, kind)`. Every existing case runs as `doctor chunks`. Run them and see them fail.
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 6.7_
  - [x] 6.2 Then `src/rag_advanced/doctor/main.py`, as design D5, D9 and "Components" say: subparsers `chunks` and `subjects`, each with `--weaviate-collection` (`dest=collection_parameter_name(kind)`); `run_checks(kind, given_parameters)`; `WeaviateDatabase(settings.weaviate, kind)`; the `collection` check with the hints of the kind; the docstring with its four command lines. The `Makefile` target `doctor` becomes `uv run doctor chunks`, and the comment at the top of the `Makefile` becomes the one of design "Makefile".
    - Verify: `uv run pytest` passes. `uv run doctor` prints the usage line with `{chunks,subjects}` and exits with 2, printing no check. `uv run doctor chunks` ends with `ready`.
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 7.3_

- [x] 7. Bring the documentation up to date
  - `README.md`, "Development", and `docs/PROJECT_MAP.md`, as design "Documentation" says.
  - Verify: `grep -n 'uv run migrate --\|uv run doctor --\|collection. of .\[weaviate\]' README.md docs/PROJECT_MAP.md Makefile` finds nothing; `grep -n 'weaviate.collections' README.md docs/PROJECT_MAP.md` finds the paragraph on the production collection and the `settings.toml` row; the tree of `docs/PROJECT_MAP.md` lists `db/weaviate_database.py`.
  - _Requirements: 7.1, 7.2, 7.3, 7.4_

- [x] 8. Accept the stage
  - Done. `make setup` was run by Yuri on his machine, because the agent's sandbox cannot read `~/.docker/config.json` and so cannot run `weaviate-up`: `uv sync` unchanged, Weaviate ready, `migrate chunks` printed `collection NovaOpsChunk matches the definition; nothing to do`, `doctor chunks` ended with `ready`. The agent ran every other step below.
  - Each step below changes nothing while both production collections match their definitions, and calls no model. When a step reports either of them as missing or differing, stop and report; run no `--recreate`.
  - `uv run pytest` and `uv run pytest -m weaviate` pass.
  - `uv run migrate subjects` prints `collection NovaOpsSubject matches the definition; nothing to do` and exits with 0.
  - `uv run doctor subjects` reports the `collection` check `ok` and ends with `ready`.
  - `uv run migrate` and `uv run doctor`, each without a subcommand, print their usage lines and exit with 2.
  - `make setup` ends with the `ready` of `doctor chunks`.
  - The REST API of the local Weaviate counts 9 objects in `NovaOpsSubject` and 388 in `NovaOpsChunk`, and lists no `Test*` collection.
  - Write the required report of `src/CLAUDE.md`: what changed, one line per new module (`db/weaviate_database.py`: the one owner of the Weaviate client and of the schema operations of a collection of either kind; consumers `ChunkDatabase`, `migrate`, `doctor`), the commands run with their observed results, the checks not run, and the problems outside the task (`evals/experiments/scripts/naive_eval.py` and the old parameter).
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_
