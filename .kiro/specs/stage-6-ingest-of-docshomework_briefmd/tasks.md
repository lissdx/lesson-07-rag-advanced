# Tasks: Stage 6, Ingest fills the subject collection

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report). In every task:

- No call to OpenAI or any other model, apart from the one paid step of task 7.3, which runs only after Yuri's word. Before it, the agent stops and asks, naming the action and its cost.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing or old code, then write the code until they pass.
- `NovaOpsChunk` and `NovaOpsSubject` are never written, wiped or changed. No test touches them; the agent never runs `--recreate` on either and never answers `yes` for them. When a step finds either of them other than `matching`, or `NovaOpsSubject` with another number than 9 subjects, the agent stops and reports.
- `ChunkDatabase`, `WeaviateDatabase` and the chunk pipeline stay as they are (design D1), apart from the one hint call of task 2.2.
- The scripts of `evals/experiments/` stay as they are (requirements, "Out of scope").

The build runs on `main` in this repository, without a worktree, as stages 1 to 5 did. Every path below is relative to the repository root.

- [ ] 1. Add `subjects_source` to the settings
  - Edit `settings.toml` as design "Settings" shows: the comment above `[ingest.defaults]`, the key `subjects_source = "data/subjects.json"` between `source` and `strategy`, and the comments of `source` and `subjects_source`.
  - Run the `settings-from-toml` skill, **Update**: it adds `subjects_source: Path` to `IngestDefaults` and the key to `settings_data()` of `tests/test_settings.py`. `apply_parameters` and the skill's template stay as they are.
  - Then by hand in `tests/test_settings.py`, tests first: `apply_parameters(settings, "ingest", {"subjects_source": ...})` sets `ingest.defaults.subjects_source` and leaves `source`; `{"source": ...}` sets `source` and leaves `subjects_source`; a relative `subjects_source` given is taken from the current folder; the real `settings.toml` loads with `subjects_source` ending in `data/subjects.json`.
  - Verify: `uv run pytest` passes.
  - _Requirements: 3.1, 3.2, 7.2_

- [ ] 2. Name the subcommand of `ingest` in the hints
  - [ ] 2.1 Tests first: `tests/db/test_collection_hints.py` checks every cell of the hints table of design D11, for `NovaOpsChunk`, `NovaOpsSubject` and another collection of each kind: `differing_collection_note` and `incomplete_collection_hint(kind, collection_name)` for both kinds, `empty_collection_hint` for chunks, `non_empty_collection_hint` for subjects; `missing_collection_hint` as now. The tests that expect these texts elsewhere expect the new ones: `tests/query/test_query_main.py` and `tests/evals/test_eval_main.py` (`Run: uv run ingest chunks --weaviate-collection NovaOpsChunk`), `tests/ingest/ingest_pipeline/collector/test_chunk_replacement_collector_handler.py` and `tests/ingest/test_ingest_main.py` (the incomplete hint and the end of the differing note). Run them and see them fail.
    - _Requirements: 6.1, 6.2, 7.5_
  - [ ] 2.2 Then `src/rag_advanced/db/collection_hints.py`, as design D11 and "Components" say: `_RECREATE_CONSEQUENCES` with a place for the ingest command, the incomplete-hint text per kind, `non_empty_collection_hint(kind, collection_name)`, `incomplete_collection_hint(kind, collection_name)`, the private `_ingest_command(kind, collection_name)` and `_refill_commands(kind, collection_name)`, and the module docstring. `ChunkReplacementCollectorHandler` calls `incomplete_collection_hint(CollectionKind.CHUNKS, collection_name)`.
    - Verify: `uv run pytest` passes; `grep -rn 'uv run ingest --' src/rag_advanced/db src/rag_advanced/query evals/main.py` finds nothing.
    - _Requirements: 6.1, 6.2, 6.3_

- [ ] 3. Add `SubjectDatabase`
  - [ ] 3.1 Tests first: in `tests/db/test_collection_definition.py`, the fields of `SubjectRecord` other than `vector` are the names of the properties of `SUBJECT_COLLECTION_DEFINITION`, in their order. The new `tests/db/test_subject_database_weaviate.py`, marker `weaviate`, as design "Testing" says: a fixture `[weaviate]` with `subjects` = `Test` + the name of `subjects` (`TestNovaOpsSubject`) and a guard that fails the test when that name is one of `[weaviate.collections]`; a `SubjectDatabase` on it, created empty from the subject definition and deleted at the end; `count_subjects` is 0; after `insert_subjects` of three `SubjectRecord` values with vectors written by the test, it is 3, and the three read back, through the database's client in the test, with their names, descriptions and ids `generate_uuid5(name)`. Run `uv run pytest` and `uv run pytest -m weaviate` and see them fail.
    - _Requirements: 4.5, 4.6, 7.6_
  - [ ] 3.2 Then the code, as design D4 and "Components" say: `SubjectRecord` in `src/rag_advanced/db/collection_definition.py`; the new `src/rag_advanced/db/subject_database.py` with `SubjectsRefusedError`, `SubjectDatabase(weaviate_settings)` with `insert_subjects` and `count_subjects`, and the private `_data_object_of` with `generate_uuid5(subject.name)`.
    - Verify: `uv run pytest` passes; `uv run pytest -m weaviate` passes and leaves no `Test*` collection in the local Weaviate; `grep -rln 'import weaviate\|from weaviate' src` finds only `db/weaviate_database.py`, `db/chunk_database.py` and `db/subject_database.py`; `git diff --stat -- src/rag_advanced/db/chunk_database.py src/rag_advanced/db/weaviate_database.py` shows no change.
    - _Requirements: 4.5, 4.6, 4.8_

- [ ] 4. Build the handlers of the subject ingest
  - [ ] 4.1 The feeder. Tests first, in `tests/ingest/ingest_pipeline/feeder/test_subject_file_feeder_handler.py`: every row of the problem table of design "Components" (D9), each with its exact line; several problems of several items in one `SubjectFileFormatError`; the real `data/subjects.json` gives one `SubjectVocabularyMessage` with nine `SubjectEntry` values in the order of the file; a file of two subjects gives two, their names being none of `names` of `[subjects]`, which the feeder does not read. Run them and see them fail. Then `shared/messages/subject_entry.py`, `shared/messages/subject_vocabulary_message.py` and `feeder/subject_file_feeder_handler.py` under `src/rag_advanced/ingest/ingest_pipeline/`, as design D3 and D9 say.
    - Verify: the tests of the feeder pass.
    - _Requirements: 3.3, 3.4, 3.6, 3.7, 7.4_
  - [ ] 4.2 The chunking. Tests first, in `tests/ingest/ingest_pipeline/processors/chunking/test_subject_chunking_processor_handler.py`: for the nine subjects of `data/subjects.json`, the subject chunks in order, each text written out in the test as a literal, from `pay and benefits: compensation, insurance, retirement, perks, allowances` to `company culture and norms: rituals, how we work, getting started, general guidance`; a name without an underscore keeps its name. Run them and see them fail. Then `shared/messages/subject_chunk_message.py`, `shared/messages/chunked_subject_vocabulary_message.py` and `processors/chunking/subject_chunking_processor_handler.py`, with the private `_subject_text`, as design D10 says.
    - Verify: the tests of the chunking pass.
    - _Requirements: 4.2, 4.4, 7.4_
  - [ ] 4.3 The splitter. Tests first, in `tests/ingest/ingest_pipeline/splitters/exploding/test_subject_chunk_exploding_splitter_handler.py`: one `SubjectChunkMessage` per subject chunk, in order. Run them and see them fail. Then `splitters/exploding/subject_chunk_exploding_splitter_handler.py`.
    - Verify: the tests of the splitter pass.
    - _Requirements: 4.1, 7.4_
  - [ ] 4.4 The embedding. Tests first, in `tests/ingest/ingest_pipeline/processors/embedding/test_subject_embedding_processor_handler.py`, with a `StubEmbeddingStrategy` that records the texts it gets: the subject text is given to the strategy, and the message carries the subject chunk and the vector the strategy returned. Run them and see them fail. Then `shared/messages/embedded_subject_chunk_message.py` and `processors/embedding/subject_embedding_processor_handler.py`; `EmbeddingStrategy`, its factory and `EmbeddingProcessorHandler` stay as they are.
    - Verify: the tests of the embedding pass.
    - _Requirements: 4.3, 7.4_
  - [ ] 4.5 The collector. Tests first, in `tests/ingest/ingest_pipeline/collector/test_subject_insertion_collector_handler.py`, with `StubSubjectDatabase` (a `log` of its calls and the records it got), `RefusingSubjectDatabase` and `MiscountingSubjectDatabase`: nothing in the log after `handle`; after `finish`, the log is `insert_subjects`, `count_subjects` and nothing else, the records hold the name, description and vector of each subject in order, and the result holds the `SubjectEntry` values and the count; a refused insert and another count raise `SubjectInsertionError` with the incomplete hint of the subject kind. Run them and see them fail. Then `collector/subject_insertion_collector_handler.py`, as design "Components" says.
    - Verify: `uv run pytest` passes.
    - _Requirements: 4.5, 4.7, 4.8, 7.4_

- [ ] 5. Give `ingest` the subcommands `chunks` and `subjects`
  - [ ] 5.1 Tests first, in `tests/ingest/test_ingest_main.py`, the cases of design "Testing" (Requirement 7.3). `run_main` and `run_main_with_arguments` put `chunks` before the arguments of every existing case. The refusal cases run in a folder without `settings.toml`, so a loaded settings file would show as a `settings:` error, and replace `ChunkDatabase` and `SubjectDatabase` with functions that fail the test when called. A `StubbedSubjectRun` replaces `SubjectDatabase`, `OpenAIClient` and `EmbeddingStrategyFactory` in `ingest.main` and records the collection names, and replaces `SubjectTaggingStrategyFactory` with one that fails the test when called, so that a run of `ingest subjects` shows it makes no LLM call; the `project` fixture gains a copy of `data/subjects.json`. `create_subject_ingest_pipeline` run with stubs inserts the nine subjects and counts them; `format_subject_report` of a two-subject result prints one line per subject, the name padded to the longer name and two spaces before the description, then `wrote 2 subjects to <collection>`. Run them and see them fail.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 3.2, 3.5, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 7.1, 7.3, 7.7_
  - [ ] 5.2 Then `src/rag_advanced/ingest/main.py`, as design D5 to D8, D12 and "Components" say: the subparsers `chunks` and `subjects` with their options and `dest`s; `main()` with the common checks for the kind; `_ingest_chunks`, the body of today, with `_collection_problem`; `_ingest_subjects` with the collection check, the count of D8 and the pipeline; `create_subject_ingest_pipeline`, `format_subject_parameters`, `format_subject_report` and `SUBJECT_PIPELINE_NAME`; `_failure_text` with `SubjectInsertionError`; the docstring with the five command lines and the refill.
    - Verify: `uv run pytest` passes. `uv run ingest` prints the usage line with `{chunks,subjects}` on standard error and exits with 2. `uv run ingest subjects --help` lists `--weaviate-collection` and `--source` only; `uv run ingest chunks --help` lists the options of today. `grep -rn 'uv run ingest --\|uv run ingest"' src evals/main.py` finds nothing. `git diff --stat -- src/rag_advanced/ingest/ingest_pipeline` lists, among files that existed before this stage, only `collector/chunk_replacement_collector_handler.py`.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 3.2, 3.5, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 8.3_

- [ ] 6. Bring the documentation up to date
  - `README.md`, "Development", and `docs/PROJECT_MAP.md`, as design "Documentation" says.
  - Verify: in `grep -n 'uv run ingest' README.md docs/PROJECT_MAP.md`, every `uv run ingest` is followed by `chunks` or `subjects`, apart from the one sentence that says it is refused without a subcommand; `grep -n 'subjects_source' README.md docs/PROJECT_MAP.md` finds the paragraph of `ingest subjects` and the `settings.toml` row; the tree of `docs/PROJECT_MAP.md` lists `db/subject_database.py` and the five new handler modules; the README gives the cost of `ingest subjects` with its conditions.
  - _Requirements: 8.1, 8.2_

- [ ] 7. Accept the stage
  - [ ] 7.1 The steps without a model call. When the agent's sandbox cannot reach Docker, Yuri runs `make setup`, as in stage 5; the agent runs the rest.
    - `uv run pytest` and `uv run pytest -m weaviate` pass.
    - `uv run ingest` prints its usage line and exits with 2.
    - `uv run ingest subjects --weaviate-collection NovaOpsSubject < /dev/null` prints `not confirmed; nothing was changed` and exits with 1.
    - `make setup` ends with the `ready` of `doctor chunks`.
    - The REST API of the local Weaviate counts 9 objects in `NovaOpsSubject` and 388 in `NovaOpsChunk`, and lists no `Test*` collection and no `NovaOpsSubjectCheck`.
    - _Requirements: 9.1, 9.2, 9.3, 9.7_
  - [ ] 7.2 Stop and ask Yuri for his word on task 7.3, naming the action, `uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck`, which calls OpenAI, and its cost: under USD 0.0001, nine `text-embedding-3-large` requests of at most 20 tokens each, at USD 0.13 per 1M tokens, the price of `settings.toml` checked on 2026-12-01, one time.
  - [ ] 7.3 After Yuri's word only:
    - `uv run migrate subjects --weaviate-collection NovaOpsSubjectCheck` prints `created collection NovaOpsSubjectCheck`.
    - `uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck` prints the parameters and the nine lines of the design's example and `wrote 9 subjects to NovaOpsSubjectCheck`, and exits with 0.
    - `uv run doctor subjects --weaviate-collection NovaOpsSubjectCheck` ends with `ready`.
    - The check of design "Acceptance": the agent saves `GET /v1/objects?class=NovaOpsSubject&include=vector&limit=100` and the same for `NovaOpsSubjectCheck` in the session's scratchpad and compares them with a script there; for each of the nine names, the ids are equal and the cosine similarity of the `subject` vectors is at least 0.999. It reports each similarity.
    - The same `uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck`, run again, prints the refusal of the design's example and exits with 1, without a model call; the collection still counts 9.
    - _Requirements: 9.4, 9.5, 9.6_
  - [ ] 7.4 Write the required report of `src/CLAUDE.md`: what changed; one line per new module (`db/subject_database.py`: the operations on subjects, insert and count, and the id rule; consumers `SubjectInsertionCollectorHandler` and `ingest/main.py`; and each handler module with its consumer, `create_subject_ingest_pipeline`); the commands run with their observed results, the similarities of 7.3 among them; the checks not run; the problems outside the task, among them that `insert_subjects` maps a refused insert as `replace_chunks` does, in a second place (design, "Known behaviour").
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7_
