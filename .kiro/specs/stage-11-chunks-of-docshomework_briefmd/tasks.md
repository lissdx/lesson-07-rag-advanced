# Tasks: Stage 11, Subjects of a chunk

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report).

In every task:

- No call to OpenAI or any other model by the agent, apart from the paid step of task 5.5, which runs only after Yuri's word. Before it, the agent stops and asks, naming the action and its cost. The refill of task 5.2 is Yuri's own run.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing or old code, then write the code until they pass.
- The collections of the local Weaviate are never written, wiped or changed by the agent, apart from the `Test*` collections of the `weaviate` tests. The agent never runs `migrate`, `--recreate` or `ingest` on a collection that holds data, and never answers `yes` for a production collection. When a step finds `NovaOpsChunk`, `NovaOpsChunkCheck` or `NovaOpsChunkVectorSubjects` with another number than 388 chunks, or `NovaOpsSubject` with another number than 9 subjects, the agent stops and reports.
- Query, the database module and the eval are not touched (design "Unchanged"): `git diff --stat -- src/rag_advanced/query src/rag_advanced/db evals` stays empty in every task.
- `requirements.md`, `design.md` and `docs/HOMEWORK_BRIEF.md` are not changed; only the checkboxes and the notes of this file are.
- A test that fails for another cause than the subjects of a chunk, the default minimum 2 or the texts of this stage stops the task for a decision.

The build runs on `main` in this repository, without a worktree, as stages 1 to 10 did. Every path below is relative to the repository root.

- [ ] 1. The default minimum
  - First run `uv run pytest` and `uv run pytest -m weaviate` and record the numbers that pass.
  - Tests first, in `tests/test_settings.py` (design D7, "Testing"): `test_real_settings_file_has_the_tagging_levers` expects `tagging_sector` 0.04 and `tagging_min_subjects` 2; `test_apply_parameters_sets_the_tagging_minimum_and_leaves_the_sector` sets `{"tagging_min_subjects": 3}` and expects 3. Run them and see the first fail.
  - Then edit `settings.toml`: `tagging_min_subjects = 2`, and the comments of both levers as design "Settings" gives them: `# a chunk takes the subjects within this similarity of its best one; 0 or more (--tagging-sector)` and `# subjects of a chunk at least; 1 or more (--tagging-min-subjects)`.
  - Run the `settings-from-toml` skill, **Update**: it changes `tagging_min_subjects` in `settings_data()` of `tests/test_settings.py` from 3 to 2. Then `test_apply_parameters_sets_the_tagging_sector_and_leaves_the_minimum` expects the minimum 2.
  - Verify: the tests of the settings pass, the tests of the ranges among them; `git diff src/rag_advanced/settings.py` is empty. The tests of `tests/ingest/test_ingest_main.py` that print the `tagging` line or the report now fail on the default 2; task 3 changes them. Record which fail.
  - _Requirements: 3.1, 6.2, 6.8_

- [ ] 2. Subjects by each chunk's own vector
  - [ ] 2.1 The vector tagging. Tests first: rewrite `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` as design "Testing" and D9 say. The stub search records its `requests` as `(vector, limit)` and answers per vector, with a default answer for any other; the helper `tag` takes a document of chunks and the minimum 2 by default. The tests:
    - `test_subject_tagging_processor_handler_handle_searches_once_per_chunk_with_its_own_vector`: three chunks give three requests, in their order, each with the chunk's vector as it is and the subject count;
    - `test_subject_tagging_processor_handler_handle_tags_each_chunk_with_the_answer_to_its_own_vector`: two chunks of one document with different answers get different subjects;
    - `test_subject_tagging_processor_handler_handle_changes_only_the_subjects_of_the_chunk_whose_vector_changes`;
    - a sector of four above the minimum, kept whole; a sector of one filled up to 2 by similarity; a collection of one subject at a minimum of 2, which keeps it; Δ = 0 at a minimum of 1, which keeps the best alone; a subject exactly at the edge (best 0.75, Δ 0.25, another at 0.5); equal similarities in the order of their names; each kept, renamed as needed, from the tests of today;
    - `test_subject_tagging_processor_handler_handle_passes_the_metadata_and_each_chunk_text_and_vector_on`;
    - `test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_for_a_document_without_a_chunk`, `^manager_playbook/promotion.md: no chunk to tag$`, with no search;
    - `test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_naming_the_chunk_whose_search_finds_no_subject`: an empty answer for the second of three chunks raises it with `^manager_playbook/promotion.md, chunk 2: the subject collection returned no subject$`, after two requests and none for the third.

    The test of the document vector and the test of the same message twice are not carried over (design D9). Run the tests and see them fail.
  - Then the code, as design D2 to D4 and "Components" give it: the new value `TaggedChunkText` in `src/rag_advanced/ingest/ingest_pipeline/shared/messages/tagged_chunk_text.py`; `TaggedDocumentMessage` with `chunks: tuple[TaggedChunkText, ...]` and without `subjects`; `SubjectTaggingProcessorHandler.handle` and `_tagged`, with the description `tags each chunk with the subjects nearest to it`; `_normalized`, `_document_vector` and the import of `math` removed; `_subjects_of` unchanged; the docstrings of the module, the class and `SubjectTaggingError`, and of both messages.
  - Verify: the tests of the tagging pass; `git diff` of `subject_tagging_processor_handler.py` leaves the body of `_subjects_of` as it was.
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.9, 1.10, 2.1, 6.3, 6.8_
  - [ ] 2.2 The splitter. Tests first, in `tests/ingest/ingest_pipeline/splitters/exploding/test_chunk_exploding_splitter_handler.py`: a `TaggedDocumentMessage` of three `TaggedChunkText`s, two of them with different subjects, gives one `EmbeddedChunkMessage` per chunk, in order, each with its text, its vector, the document's metadata and its own subjects; a document without chunks gives no message. Run them and see them fail. Then `ChunkExplodingSplitterHandler.handle` and its docstring, as design D5 says.
    - Verify: the tests of the splitter pass.
    - _Requirements: 1.7, 2.1, 6.4, 6.8_
  - [ ] 2.3 The collector. Tests first, in `tests/ingest/ingest_pipeline/collector/test_chunk_insertion_collector_handler.py`: the second severance message carries other subjects than the first; each record holds the names of its chunk's own subjects, in their order; `finish` returns `DocumentReport(metadata=SEVERANCE, chunk_subjects=(<names of the first>, <names of the second>))` and `DocumentReport(metadata=PROMOTION, chunk_subjects=(<names>,))`, with `chunk_count` 2 and 1. The tests of the insert, the refusal and the count keep their expectations. Run them and see them fail. Then `DocumentReport` with `chunk_subjects` and the property `chunk_count`, and `handle`, as design D6 and "Components" say.
    - Verify: the tests of the collector pass.
    - _Requirements: 1.7, 2.3, 6.5, 6.8_

- [ ] 3. The command `ingest chunks`
  - Tests first, in `tests/ingest/test_ingest_main.py` (design D9, "Components", "Testing"):
    - `StubSubjectDatabase` takes `found_subjects_by_length`, a mapping from the first element of a vector to the subjects found for it, `found_subjects` for any other; `OTHER_FOUND_SUBJECTS` is `pay_and_benefits 0.50, careers_titles_and_promotions 0.49, managing_people 0.47, severance_and_termination 0.30`; `tagging_subject_database()` answers it for the length 36;
    - `test_create_ingest_pipeline_run_inserts_every_chunk_with_its_own_subjects_and_counts`, in place of `..._with_its_document_subjects_and_counts`: the five requests `(11, 1)`, `(29, 1)`, `(11, 1)`, `(36, 1)`, `(33, 1)`, each with the limit 4; the promotion records with the subjects of design "Testing"; the `DocumentReport`s with their `chunk_count` 2 and 3;
    - `test_main_prints_the_parameters_and_the_report`: the `tagging` line `tagging    each chunk by vector from NovaOpsSubject: tagging_sector=0.04, tagging_min_subjects=2` and the four lines of the report of design "Components", character for character;
    - `test_main_passes_the_given_levers_to_the_vector_tagging`: `--tagging-sector 0.1 --tagging-min-subjects 1`, the `tagging` line with both, and the severance line naming `careers_titles_and_promotions 2, managing_people 2, severance_and_termination 2`;
    - new, `test_main_leaves_the_collection_unchanged_when_the_search_finds_no_subject_for_a_chunk`: an empty answer for the length 36 prints `ingest: manager_playbook/promotion.md, chunk 2: the subject collection returned no subject\nThe collection was not changed.\n`, exit code 1, the chunk database's log `["count_chunks"]`;
    - `test_main_fails_on_an_empty_subject_collection_before_any_model_call` expects `subject collection NovaOpsSubject holds no subjects; ingest chunks takes from it the subjects nearest to each chunk\nRun: uv run ingest subjects --weaviate-collection NovaOpsSubject\n` (design D11);
    - new, `test_main_help_of_chunks_gives_the_tagging_levers_of_a_chunk`: `ingest chunks --help` holds the help texts of `--tagging-sector` and `--tagging-min-subjects` and the description of design D8, compared with the whitespace of argparse's wrapping collapsed.

    Run them and see them fail.
  - Then `src/rag_advanced/ingest/main.py`, as design D1, D6, D8, D11 and "Components" say: `format_parameters`; `format_report` with `_subject_counts` and `_subjects_per_chunk_line`; the help texts of `--tagging-sector` and `--tagging-min-subjects` and the description of the subcommand `chunks`; the refusal of an empty subject collection; the module docstring and the docstring of `format_report`.
  - Verify: `uv run pytest` passes, and the agent records its number beside that of task 1; `uv run pytest -m weaviate` passes with the number of task 1 and leaves no `Test*` collection; `grep -rn -i -e "document's subjects" -e "document vector" -e "mean of" -e "subjects of each document" src/rag_advanced/ingest` finds nothing; the diff rule of the top of this file holds.
  - _Requirements: 1.8, 1.9, 1.10, 2.2, 2.4, 3.2, 3.3, 4.1, 4.2, 4.3, 4.4, 5.1, 6.1, 6.6, 6.7, 6.8, 7.3_

- [ ] 4. Bring the documentation up to date
  - `README.md` and `docs/PROJECT_MAP.md`, as design "Documentation" says: in the README, the row "Fill an empty chunk collection from `data/`", the paragraph on `uv run ingest chunks` with `(2 by default)` and the sentence on collections filled before stage 11, and the sentence added to the paragraph of query; in the map, the rows of `data/subjects.json` and of `src/rag_advanced/ingest/`.
  - Verify: `grep -n -e 'mean of the document' -e "document's chunk vectors" -e "every chunk carries its document's subjects" README.md docs/PROJECT_MAP.md` finds nothing; the paragraph on `uv run ingest chunks` gives `tagging_min_subjects` `(2 by default)`; `git diff README.md` touches no line with `USD`.
  - _Requirements: 5.2, 7.1, 7.2_

- [ ] 5. Accept the stage
  - [ ] 5.1 The steps without a model call, by the agent.
    - `uv run pytest` and `uv run pytest -m weaviate` pass.
    - `uv run ingest chunks --weaviate-collection NovaOpsChunk < /dev/null` prints `not confirmed; nothing was changed` and exits with 1.
    - `uv run ingest chunks --weaviate-collection NovaOpsChunkCheck` prints its parameters with the `tagging` line of design "Components", then `collection NovaOpsChunkCheck already holds 388 chunks; ingest chunks fills only an empty collection` and the hint of the refill, and exits with 1.
    - `uv run ingest chunks --help` shows the help texts of design D8.
    - The GraphQL `Aggregate` of the local Weaviate counts 388 in `NovaOpsChunk`, `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects`, and 9 in `NovaOpsSubject`, and lists no `Test*` collection. When the agent's sandbox cannot reach Weaviate, Yuri runs these steps, as in stages 5 to 10.
    - _Requirements: 8.1, 8.2, 8.3, 8.4_
  - [ ] 5.2 Stop and hand Yuri the refill, his own run: `uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk`, then `uv run ingest chunks --weaviate-collection NovaOpsChunk`, each after his `yes`, then `uv run doctor chunks`. The refill deletes the 388 chunks of `NovaOpsChunk` with their subjects of stage 7, and cannot be undone; `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects` keep chunks with the subjects of their documents. The ingest calls OpenAI: about USD 0.017, one time, under the conditions of design "Cost" (about 128,000 tokens of `text-embedding-3-large`, one request per chunk, at USD 0.13 per 1M tokens, the price of `settings.toml`, checked on 2026-12-01). The agent waits for Yuri's report with the output of the ingest: its parameters, 32 document lines, the line of subjects per chunk and `wrote 388 chunks of 32 documents to NovaOpsChunk`; and the `ready` of the doctor.
    - _Requirements: 8.5_
  - [ ] 5.3 After the refill, without a model call (design D10, "Acceptance" 4):
    - a read-only script in the session's scratch, run by its literal path with `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run python <script path>`: it reads every chunk of `NovaOpsChunk` with its `source`, `text`, `subjects` and vector, and every subject of `NovaOpsSubject` with its vector; recomputes each chunk's subjects by the rule of the glossary at Δ = 0.04 and a minimum of 2; prints how many chunks agree with their stored `subjects`, in order, and each that does not with the similarities of its subjects; prints the mean, the fewest and the most subjects per chunk beside the 2.4 of section 9; and prints each chunk of `handbook/benefits-and-perks.md` with its first words and its subjects with their similarities;
    - `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run python evals/experiments/scripts/unreachable_chunks.py NovaOpsChunk` prints `== NovaOpsChunk: 388 stored, 388 reached by 5 searches, 0 never`;
    - the counts of task 5.1 again.
    - The agent reports each result, and lists for Yuri every chunk that does not agree and whether the chunk on the home office allowance carries `pay_and_benefits` and `devices_security_and_systems`.
    - _Requirements: 8.6_
  - [ ] 5.4 Stop and ask Yuri for his word on task 5.5, naming the action and its cost: `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` on the refilled `NovaOpsChunk` at the defaults; one time, about USD 0.18 if it spends as many tokens as the stage 9 run `evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json` (81 `gpt-6-luna` calls, 111 `gpt-6.1-terra` calls, 41 embedding requests), at most about USD 2.58 when every judge call and every `"medium"` call of query spends 4,000 reasoning tokens; at the prices of `settings.toml`, `gpt-6-luna` and `text-embedding-3-large` checked on 2026-12-01 and `gpt-6.1-terra` on 2026-12-02, reasoning tokens paid as output.
    - _Requirements: 8.7_
  - [ ] 5.5 After Yuri's word only (design "Acceptance" 5):
    - `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` prints the summary of one run and exits with 0; its results file names the collection `NovaOpsChunk` with 388 chunks and the planning step `vector: NovaOpsSubject, sector 0.04`, and holds `planner_min_subjects` 2 in its `parameters`.
    - A read-only script in the session's scratch, run by its path, compares the new results file with `evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json`: whether `handbook/benefits-and-perks.md` is among the candidates of `TOPIC_HOME_OFFICE`, and when it is not, its planned subjects with their similarities and the subjects of the chunks of `handbook/benefits-and-perks.md` in `NovaOpsChunk`; for each answerable question, Recall@k and MRR on the candidates and on the kept chunks and the three judge scores of both runs, with each question that lost an expected file or a score; the leaks and the failed questions (expected: none).
    - `uv run python -m evals.report --compare evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json <new file>`, with no model call; the agent quotes its differences, `- planner_min_subjects: None → 2` among them, and the metrics of both, and says that the comparison measures stages 10 and 11 together.
    - The count of `NovaOpsChunk` is still 388.
    - _Requirements: 8.7, 8.8_
  - [ ] 5.6 Write the required report of `src/CLAUDE.md`: what changed; one line per new or changed owner (`TaggedChunkText`, consumers the tagging handler and the splitter; `DocumentReport.chunk_subjects`, consumer `format_report`; `_subject_counts` and `_subjects_per_chunk_line`, consumer `format_report`); the tests removed (the document vector, the same message twice) and changed, with the cause of each; the commands run with their observed results, the numbers of task 1 and of the end among them; the checks not run; the problems outside the task, among them those of design "Known behaviour".
    - _Requirements: 8.1 to 8.8_
