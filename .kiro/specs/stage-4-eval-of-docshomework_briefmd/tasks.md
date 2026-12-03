# Tasks: Stage 4, Eval

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report); the code in `evals/` follows them too, through `evals/CLAUDE.md` (task 2). In every task:

- No call to OpenAI or any other model, except in tasks 17 and 18, and there only on Yuri's explicit word, one step at a time, each step with its cost stated before it runs.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing code, then write the code until they pass.
- Each new package folder under `src/` or `evals/` gets an `__init__.py` that holds only a docstring (D17); `tests/` gets none, and every test file name is unique in the project.
- `NovaOpsChunk` is never written, wiped or changed (Requirements 4.1, 14.5). No test touches it.

The build runs on `main` in this repository, without a worktree, as stages 1 to 3 did. Every path below is relative to the repository root. `tests/evals/` mirrors `evals/`.

- [x] 1. Add the new settings
  - Edit `settings.toml` as design "Settings" shows:
    - in `[evals.defaults]`: the new comment above the table, the comments of `questions` and `results`, and `runs = 3`;
    - after it, `[evals.faithfulness]`, `[evals.context_relevance]`, `[evals.completeness]` and `[evals.refusal]`, each with `model = "gpt-6.1-terra"`, `reasoning_effort = "medium"` and the instructions of the design, with the comments of the design (D1);
    - after `[evals.*]`, before the shared tables: the comment and the empty tables `[migrate.defaults]` and `[doctor.defaults]` (D2);
    - at the top of the file: the comment "Not here yet, added when chosen: ..." goes, and the line on owners names `[migrate...]` and `[doctor...]`.
  - Run the `settings-from-toml` skill, **Update**: it adds `runs` to `EvalsDefaults`; the models `EvalsFaithfulness`, `EvalsContextRelevance`, `EvalsCompleteness` and `EvalsRefusal`, fields of `Evals`; and the components `Migrate` and `Doctor` with their empty `MigrateDefaults` and `DoctorDefaults`, fields of `Settings`, with their values in `settings_data()` of `tests/test_settings.py` and the project tests the skill lists for a new component. `reasoning_effort` is `Literal["none", "low", "medium", "high", "xhigh", "max"]`, as in `[query.*]`. `apply_parameters` and the skill's template stay as they are.
  - Then by hand: type `runs` as `PositiveInt` (Requirement 1.3), and add to `tests/test_settings.py`:
    - `runs = 0` is refused by `apply_parameters(..., "evals", ...)`;
    - `apply_parameters(settings, "migrate", {"weaviate_collection": "TestOtherChunk"})` and the same with `"doctor"` and `"evals"` set `settings.weaviate.collection`, and leave the original settings unchanged;
    - another name given to `"migrate"` or `"doctor"` is refused as an unknown key.
  - Verify: `uv run pytest` passes, the test that loads the real `settings.toml` among them; `load_settings().evals.completeness.reasoning_effort` is `medium`; `load_settings().evals.defaults.runs` is 3.
  - _Requirements: 1.3, 4.2, 6.6, 12.1, 12.2, 12.3, 12.6_

- [x] 2. Prepare `evals/` and `pyproject.toml`
  - Done: `httpx2>=2.12.0` was already declared by Yuri's commit `58a697e` ("Declare httpx2 as a direct dependency"); `uv lock --check` passes, so no `uv add` was run.
  - Add `evals/__init__.py` and `evals/CLAUDE.md`, which holds `@../src/CLAUDE.md`, as `tests/CLAUDE.md` does.
  - In `pyproject.toml`: `pythonpath = ["."]` under `[tool.pytest.ini_options]` (D17), and the dependency `httpx2>=2.12.0` (D4) with `uv add 'httpx2>=2.12.0'`. When the agent's sandbox refuses `uv add`, as in stage 1, leave that one command to Yuri, say so, and go on with the tasks that do not need `httpx2` (3 to 8); task 9 waits for it.
  - Verify: `uv run pytest` passes; `uv run python -m evals`, run from the root, fails only because `evals` is a package that cannot be run directly, which shows that Python finds it.
  - _Requirements: 13.1_

- [x] 3. Write the guard and the hints of the collections
  - [x] 3.1 Write `tests/db/test_collection_guard.py` and `tests/db/test_collection_hints.py`, with the cases of design "Testing":
    - `require_collection_name` returns the given `weaviate_collection` and raises `CollectionNotNamedError` without it;
    - `confirm_collection_write` asks nothing for another collection; for the production collection, with `StubTerminalInput` (a `io.StringIO` whose `isatty` is true): `yes` and ` yes ` go on, `no` and an empty line do not; with a plain `io.StringIO` (no terminal) it does not go on and asks nothing; the question is written to standard error and names the collection;
    - each hint, for the production collection and for another: `Run: make migrate`, `Run: uv run migrate --weaviate-collection <name>`, the differing note with `"uv run migrate --recreate --weaviate-collection <name>"`, `Run: uv run ingest --weaviate-collection <name>`.

    Run them and see them fail.
    - _Requirements: 4.3, 4.4, 4.7, 15.2_
  - [x] 3.2 Write `src/rag_advanced/db/collection_guard.py` (`PRODUCTION_COLLECTION_QUESTION`, `CollectionNotNamedError`, `require_collection_name`, `confirm_collection_write`) and `src/rag_advanced/db/collection_hints.py` (`missing_collection_hint`, `differing_collection_note`, `empty_collection_hint`), as design "Collections" and D3, D11 say. `differing_collection_note` takes the text of `RECREATE_NOTE`; `RECREATE_NOTE` itself moves in task 4.
    - Verify: `uv run pytest` passes.
    - _Requirements: 4.3, 4.4, 4.7_

- [x] 4. Give `migrate`, `ingest`, `doctor` and `query` the collections
  - Done, with two notes for the report: the doctor test "an invalid value fails the `settings` check" was not written, because `collection` is a free `str` and no value of `--weaviate-collection` is invalid for the settings; and the refusal line `not confirmed; nothing was changed` is `NOT_CONFIRMED` of `collection_guard.py`, its one owner, used by `migrate` and `ingest`.
  - [x] 4.1 Change the tests of the four commands, as design "Testing" says:
    - `tests/migrate/test_migrate_main.py`: `--weaviate-collection` used, and the production collection without it; `--recreate` without it returns 1 before `ChunkDatabase` is opened; `--recreate` on the production collection: `yes` deletes and creates, any other answer and no terminal change nothing and return 1; a differing collection prints the note with its name;
    - `tests/ingest/test_ingest_main.py`: every existing test is given `--weaviate-collection TestOtherChunk`; without it, `ingest` returns 1 before the settings are read; on the production collection, `yes` goes on, any other answer and no terminal return 1 before any model call and before Weaviate; a missing and a differing `TestOtherChunk` give the hints with its name;
    - `tests/doctor/test_doctor_main.py`: `--weaviate-collection` checks that collection, and its hints name it; an invalid value fails the `settings` check;
    - `tests/query/test_query_main.py`: the hints of `collection_hints`, `Run: uv run ingest --weaviate-collection NovaOpsChunk` for an empty collection among them.

    Run them and see them fail.
    - _Requirements: 4.2, 4.3, 4.4, 4.7, 15.2_
  - [x] 4.2 Change the commands, as the table of design "Collections" says:
    - `migrate/main.py`: `--weaviate-collection`, applied with `apply_parameters(settings, "migrate", ...)`; with `--recreate`, `require_collection_name` and then `confirm_collection_write` before `ChunkDatabase` is opened; `not confirmed; nothing was changed` and return 1 on a refusal; `RECREATE_NOTE` gives way to `differing_collection_note`;
    - `ingest/main.py`: `require_collection_name` right after `argparse`; the production collection's name kept from `load_settings()` before `apply_parameters(settings, "ingest", ...)`; `confirm_collection_write` before `load_secrets`, Weaviate and any model call; the hints of `collection_hints`;
    - `doctor/main.py`: `argparse` with `--weaviate-collection`; `run_checks(given_parameters)` with `apply_parameters(settings, "doctor", ...)`; the hints of `collection_hints`;
    - `query/main.py`: `_RUN_MIGRATE`, `_RUN_INGEST` and the import of `RECREATE_NOTE` give way to `collection_hints`, with the production collection as both names.

    Each changed module docstring shows the new usage; `migrate`'s names `--weaviate-collection` for `--recreate`.
    - Verify:
      - `uv run pytest` passes;
      - searching `src/` for `RECREATE_NOTE` and `Run: make migrate` finds only `collection_hints.py`;
      - `uv run ingest` exits with 1 and says that `--weaviate-collection` is required, before any model call and before Weaviate;
      - `uv run migrate --recreate` exits with 1 the same way;
      - `make doctor` still reports `ready`, the collection `NovaOpsChunk` `matching`.
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.6, 4.7_

- [x] 5. Add the recency questions and write the check of the test set
  - [x] 5.1 Read the 10 handbook documents dated 2025-01-01 or later (`how-we-work.md`, `our-internal-systems.md`, `titles-for-QA.md`, `titles-for-ops.md`, `titles-for-designers.md`, `getting-started.md`, `benefits-and-perks.md`, `moonlighting.md`, `our-rituals.md`, `titles-for-programmers.md`) and confirm that none says how much severance an employee with 3 years gets. When one does, stop this task and report it to Yuri with the passage: `RECENCY_SEV_FROM_2025` then needs another range, which is his decision.
    - Done: none of the 10 answers the question. `benefits-and-perks.md` was read in full (eligibility, time off, health and retirement, perks; no severance); the other nine were checked by their section headings (title ladders, systems, onboarding, rituals, moonlighting) and by a search for `severance`, `laid off`, `layoff`, `lay off`, `terminat`, `separation`, `leave the company` and `leaving`, whose few hits are about leaving files or records, not pay at separation. `git diff --stat` shows 3 insertions only.
    - Then add the three lines of design "`evals/eval_questions.jsonl`" at the end of `evals/eval_questions.jsonl`, each as one line, as written there. The 27 lines before them stay unchanged: `git diff evals/eval_questions.jsonl` shows three added lines and nothing else.
    - _Requirements: 2.4, 2.5_
  - [x] 5.2 Write `tests/evals/test_question_set.py`:
    - the real test set passes and gives 30 questions with their checked requests;
    - each rule of Requirement 2.2, failing, each with its line number and id: a line that is not an object; a missing field and an unknown one; `updated` on a question of another category and missing on a `recency` question; an empty and a repeated id; an unknown access level; a refusal question with an expected source or a key fact, or of category `single_fact`; an answerable question without an expected source or without a key fact, or of category `access`; an expected source that is not a file under `data/`; a malformed `updated`, refused by `check_query_request`;
    - two broken lines give both problems in one `QuestionSetError`;
    - `create_eval_request` of a `recency` question carries its `updated`, and of another question none.

    Run them and see them fail.
    - _Requirements: 1.7, 2.1, 2.2, 2.3, 3.1, 15.2_
  - [x] 5.3 Write `evals/question_set.py` with `EvalQuestion`, `QuestionSetError`, `QUESTION_CATEGORIES`, `load_question_set` and `create_eval_request`, as design "The test set" says.
    - Verify: `uv run pytest` passes.
    - _Requirements: 1.7, 2.1, 2.2, 3.1_

- [x] 6. Write the eval's feeder and collector
  - Done; the final messages of the eval tests are created by one fixture, `create_cited_answer` in `tests/evals/conftest.py`, the first conftest of the project (for the report).
  - [x] 6.1 Write `tests/evals/eval_pipeline/feeder/test_eval_question_feeder_handler.py` and `tests/evals/eval_pipeline/collector/test_eval_answer_collector_handler.py`: the feeder yields the message `create_question_message` creates from the request and the settings, once; the collector returns the one message, and `finish` raises `ValueError` with none and with two. Run them and see them fail.
    - _Requirements: 3.2, 13.2_
  - [x] 6.2 Write `evals/eval_pipeline/feeder/eval_question_feeder_handler.py` (`EvalQuestionFeederHandler`, name `eval-question`) and `evals/eval_pipeline/collector/eval_answer_collector_handler.py` (`EvalAnswerCollectorHandler`, name `eval-answer`), as D18 says, with the `__init__.py` files of `evals/eval_pipeline/`, `feeder/` and `collector/`.
    - Verify: `uv run pytest` passes.
    - _Requirements: 3.2, 13.2, 13.5_

- [x] 7. Write Recall@k, MRR, the drop-out points and the access check
  - [x] 7.1 Write `tests/evals/scoring/test_retrieval_scoring.py` and `tests/evals/scoring/test_access_checking.py`, from fixed final messages built in the tests, with the cases of design "Testing":
    - a file found by two search queries at ranks 4 and 2 is a candidate file at rank 2;
    - a file with several chunks counts once, at the place of its first chunk;
    - `single_fact` and `recency` are found by any expected source, `cross_source` only by all;
    - MRR is 1 / the best rank of an expected source, and 0 without one; `k` is `retrieve_n` on the candidate files and `top_k` on the kept files;
    - no candidate: both lists empty, Recall@k 0, MRR 0;
    - each drop-out point: `search`, `reranker`, `answer`, `cited`;
    - no leak for an employee and for a manager; a crafted message with a `manager` candidate and a `manager` kept chunk for an employee gives two leaks, with their places.

    Run them and see them fail.
    - _Requirements: 5.1, 5.2, 5.3, 8.1, 8.2, 15.2_
  - [x] 7.2 Write `evals/scoring/retrieval_scoring.py` (`RankedFile`, `FileListScores`, `RetrievalScores`, `score_retrieval`) and `evals/scoring/access_checking.py` (`Leak`, `find_leaks`), as design says.
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 5.1, 5.2, 5.3, 8.1, 8.2, 13.4_

- [x] 8. Write the judges and the refusal check
  - Done; the failing stub strategies raise `openai.OpenAIError`, the class the judges catch, as `tests/query/test_query_main.py` does, instead of `openai.APIConnectionError`, which needs an `httpx2` request to be created.
  - [x] 8.1 Write `evals/judging/verdicts.py` (`ClaimVerdict`, `ItemVerdict`, `RefusalVerdict`) and `evals/judging/judge_results.py` (`JudgeResult`, `RefusalResult`), and the four strategy interfaces: `evals/judging/faithfulness/strategy/faithfulness_judging_strategy.py`, `context_relevance/strategy/context_relevance_judging_strategy.py`, `completeness/strategy/completeness_judging_strategy.py` and `refusal/strategy/refusal_checking_strategy.py`, with the `__init__.py` files of `evals/judging/` and its folders.
    - _Requirements: 6.1, 7.1, 13.3_
  - [x] 8.2 Write the tests of the four judges, `tests/evals/judging/<judge>/test_faithfulness_judge.py`, `test_context_relevance_judge.py`, `test_completeness_judge.py` and `test_refusal_checker.py`, each with its `Stub<Area>Strategy`, which records what it is given:
    - the score from fixed verdicts, and the failed items recorded;
    - context relevance with no kept chunk: 0, and the strategy not called;
    - faithfulness with no claim: 1;
    - a refusal of the model (`None`), and a failing strategy (`FailingFaithfulnessJudgingStrategy` and its kin raise `openai.APIConnectionError`): the score missing with its reason;
    - a repeated verdict keeps its first; a position outside the items is dropped; an item without a verdict: missing, `no verdict for c2` or `no verdict for f2`;
    - the refusal check: refused with the model's sentence, not refused, and missing.

    Run them and see them fail.
    - _Requirements: 6.1, 6.3, 6.4, 6.5, 7.1, 7.2, 7.4, 15.2_
  - [x] 8.3 Write `FaithfulnessJudge`, `ContextRelevanceJudge`, `CompletenessJudge` and `RefusalChecker` in their folders, as design "Judges and the refusal check" and D7 say.
    - Verify: `uv run pytest` passes.
    - _Requirements: 6.1, 6.3, 6.4, 6.5, 7.1, 7.2, 7.4_
  - [x] 8.4 Write the tests of the four OpenAI strategies, `tests/evals/judging/<judge>/strategy/test_openai_<...>_strategy.py`, with `StubOpenAIClient`, which records `requests`:
    - the request carries the model, `reasoning={"effort": "medium"}`, the instructions of its table, and the input of the design;
    - the enum of the schema holds `c1` to `cN` or `f1` to `fN` for the given items, and the ids come back as positions;
    - a refusal (`output_parsed` `None`) returns `None`.

    Add to each file one test marked `integration`: one real call on fixed inputs (two kept chunks, an answer, two key facts, or a refusal answer). Run the ordinary tests and see them fail.
    - _Requirements: 6.1, 6.2, 7.1, 15.3_
  - [x] 8.5 Write `OpenAIFaithfulnessJudgingStrategy`, `OpenAIContextRelevanceJudgingStrategy`, `OpenAICompletenessJudgingStrategy` and `OpenAIRefusalCheckingStrategy`, and the four factories (`<Area>StrategyFactory.create(settings, openai_client)`), each reading its table of `[evals.*]`.
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 6.1, 6.2, 7.1, 12.2, 12.5, 13.3_

- [x] 9. Write the token counter
  - [x] 9.1 Write `tests/evals/test_token_counting.py`: an `OpenAIClient` with `api_key="test"`, `base_url="http://openai.test/v1"` and `http_client=DefaultHttpxClient(transport=httpx2.MockTransport(...), event_hooks={"response": [token_counter.count_response]})`; a `responses.create` whose body has `usage` with `reasoning_tokens`, and an `embeddings.create` whose body has `usage.prompt_tokens`; `take` returns the counts per model and then starts anew; a response with status 500 is counted not. No network is used. Run it and see it fail.
    - _Requirements: 9.2, 15.2_
  - [x] 9.2 Write `evals/token_counting.py` (`ModelTokens`, `TokenCounter`), as design and D4 say.
    - Verify: `uv run pytest` passes; searching for `import httpx2` and `from httpx2` finds only `evals/token_counting.py` and its test.
    - _Requirements: 9.2_

- [x] 10. Write the results file
  - [x] 10.1 Write `tests/evals/test_results_file.py`:
    - `create_run_configuration` on the real settings: the run parameters, every query step with the `model` and `reasoning_effort` of its table and `embedding` with `null`, every judge and the refusal check with theirs, the test set's path and SHA-256, the collection's name and the given number of chunks; its query steps and models equal those of `RunDescription` of `create_question_message` on the same settings (D19);
    - a `RunResult` with an answered, a failed and a refusal question written and read back by `read_results_file`;
    - the file name from the start time, and `-2` for a name that exists;
    - a file of another `format`, and a file that is not JSON, refused with the file's name.

    Run them and see them fail.
    - _Requirements: 4.8, 5.4, 9.1, 9.2, 9.3, 15.2_
  - [x] 10.2 Write `evals/results_file.py` with `QuestionFailure`, `QuestionResult`, `RunConfiguration`, `RunResult`, `RunRecord`, `ResultsFileError`, `create_run_configuration`, `write_results_file` and `read_results_file`, as design "The results file", D10, D18 and D19 say.
    - Verify: `uv run pytest` passes.
    - _Requirements: 4.8, 5.4, 9.1, 9.2, 9.3_

- [x] 11. Write the summary
  - Done, with two calls for the report: `run_summary.py` also holds `RunMetrics` and `create_run_metrics`, the one owner of the per-run means and counts, which `eval-report` reads too; and the summary wraps at 100 characters, not 80, because the design's line of means per category takes up to 84 (Requirement 10 sets no width).
  - [x] 11.1 Write `tests/evals/test_run_summary.py`: every line of the form of design "The summary", the labels and the value column; `-` for a category with no question; a line per failed question and per model; the refused per category and the refused citing a source. Run it and see it fail.
    - _Requirements: 10.1, 10.2, 15.2_
  - [x] 11.2 Write `evals/run_summary.py` (`format_run_summary`) with the standard library only.
    - Verify: `uv run pytest` passes.
    - _Requirements: 10.1, 10.2_

- [x] 12. Write the command `eval`
  - Done, with one check not run by hand: the command line `uv run python -m evals.main --top-k 0` was refused by Yuri (it read `$PIPESTATUS`, against his shell rules) and not retried; `test_main_refuses_an_invalid_parameter_before_any_strategy` covers it. `--help` lists the parameters of Requirement 1.2.
  - [x] 12.1 Write `tests/evals/test_eval_main.py`, in the way of `tests/ingest/test_ingest_main.py` (a `tmp_path` with a copy of `settings.toml`, a `.env.example` naming `OPENAI_API_KEY`, a test set of four questions under `evals/`, data files under `data/`, the variable set or removed with `monkeypatch`), with `ChunkDatabase`, `OpenAIClient`, `create_query_strategies` and `create_answer_judges` replaced:
    - each row of the errors table of design "The command `eval`", each before any strategy or judge is called;
    - each parameter reaches the settings: a run parameter, `--runs`, `--questions`, `--results` and `--weaviate-collection`; `--rewriting` and `--no-rewriting`; `--planner-max-subjects all` and `1`;
    - the whole eval with stub strategies and stub judges over the four questions, `--runs 2`, down to its two results files and two summaries;
    - a question whose step fails is recorded with its step and reason, and the next question runs;
    - Weaviate lost in run 2 leaves the file of run 1 only, and returns 1;
    - a leak returns 1 after the files are written, with `leaks found:` on standard error;
    - no output shows the secret's value.

    Run them and see them fail.
    - _Requirements: 1.1 to 1.10, 3.1 to 3.5, 8.3, 15.2_
  - [x] 12.2 Write `evals/main.py` with `AnswerJudges`, `create_answer_judges`, `evaluate_question`, `run_question_set` and `main`, as design "The command `eval`", D5, D6 and D14 say.
    - Verify:
      - `uv run pytest` passes;
      - `uv run python -m evals.main --help` lists the parameters of Requirement 1.2;
      - `uv run python -m evals.main --top-k 0` prints `parameters:` and exits with 1, before Weaviate and any model call.
    - _Requirements: 1.1 to 1.10, 3.1 to 3.5, 8.3, 12.5, 13.1, 13.5_

- [x] 13. Write the command `eval-report`
  - Done; with `--compare`, the comparison tables also hold the counts per run (failed questions, missing scores, refusals, leaks, repairs, retries, drop-out points) on the category `all`, and `format_configuration_list` prints the table of the configurations on its own.
  - [x] 13.1 Write `tests/evals/test_eval_report.py`, over results files written in `tmp_path` by `write_results_file`:
    - the grouping into configurations, and a run with another reasoning effort of one judge or of one query step, or another number of chunks, in a configuration of its own, numbered by the start of its first run;
    - the mean and the spread per metric and per category;
    - `--compare`: what differs, the table on all questions and on the questions without a repair, and the questions whose scores differ;
    - the refusal of a comparison over different test sets, and the note over different collections;
    - the disagreements counted per run;
    - a broken file, an empty folder and a `--compare` file outside the folder each return 1.

    Run them and see them fail.
    - _Requirements: 11.1 to 11.5, 15.2_
  - [x] 13.2 Write `evals/report.py` with `group_configurations`, `format_configuration_tables`, `format_comparison` and `main`, as design "The command `eval-report`", D8, D9 and D16 say, with the standard library only.
    - Verify: `uv run pytest` passes; `uv run python -m evals.report --help` shows `--results` and `--compare`.
    - _Requirements: 11.1 to 11.5_

- [x] 14. Update the documentation
  - Done; "Decided but not yet created" now names `evals/results/` and `evals/RESULTS.md`, which the plan creates, and `tests/evals/conftest.py` is in the map.
  - `docs/PROJECT_MAP.md`, as design "Documentation" says: the tree under `evals/` (the code of design "Other files", `results/`, `RESULTS.md`, `CLAUDE.md`), the two new modules under `db/`, and `tests/evals/`; "Decided but not yet created" removed; the rows of `evals/`, `db/`, `migrate/`, `doctor/` and `ingest/` name `--weaviate-collection` and the production collection.
  - `README.md`, "Development": `uv run python -m evals.main` with its parameters, that it calls OpenAI, and that one run costs about USD 0.57 to 1.83 at the defaults and about USD 0.63 to 1.95 with rewriting into five search queries and hybrid search, under the conditions of design "Cost"; `uv run python -m evals.report` and `--compare`; `--weaviate-collection` of `migrate`, `ingest`, `doctor` and the eval, required for `ingest` and `migrate --recreate`, the question asked for the production collection, and an experiment as `migrate` then `ingest` into a collection of its own. The rows of `uv run ingest` gain `--weaviate-collection`.
  - `README.md`, "Evals": 30 questions, the category `recency` and the field `updated`.
  - _Requirements: 16.1, 16.2, 16.3_

- [x] 15. Check the stage without a model call
  - Done with one gap: the run of `uv run pytest` with Weaviate stopped was not done, because `docker` is refused in the agent's sandbox (`~/.docker/config.json`: operation not permitted), as in stages 2 and 3; it is left to Yuri. `uv run pytest -m weaviate`: 17 passed; `uv run doctor`: `ready`, `NovaOpsChunk` `matching`; the three eval refusals exit 1 with `test set:`, the missing collection with `Run: uv run migrate --weaviate-collection TestMissingChunk`, and `results: no results file in ...`; the imports are as planned.
  - Run `uv run pytest` with Weaviate stopped (`make weaviate-down`): it passes. Bring Weaviate back (`make weaviate-up`, `make weaviate-ready`). When `docker` is refused in the agent's sandbox, as in stages 2 and 3, leave this step to Yuri and report it.
  - Run `uv run pytest -m weaviate`: it passes, and `make doctor` then reports `ready`, the collection `NovaOpsChunk` `matching`.
  - Run, each before any model call:
    - `uv run python -m evals.main --questions evals/missing.jsonl` → `test set:` and exit 1;
    - `uv run python -m evals.main --weaviate-collection TestMissingChunk` → the collection missing, `Run: uv run migrate --weaviate-collection TestMissingChunk`, and exit 1;
    - `uv run python -m evals.report` with no results file → exit 1.
  - Check the imports:
    - `openai` is imported only by the OpenAI strategies, their factories (for the type of the client), `query/main.py`, `ingest/main.py`, `evals/main.py` and the judges (for `OpenAIError`);
    - `httpx2` only by `evals/token_counting.py`;
    - `weaviate` only by `chunk_database.py`.
  - _Requirements: 1.4 to 1.8, 4.7, 11.1, 13.5, 15.1, 15.4_

- [x] 16. Write the required report
  - Done: given in the chat at the end of the build, 2026-12-02.
  - The report of `src/CLAUDE.md`:
    - what changed;
    - one line per new module with its responsibility and consumers: `collection_guard.py`, `collection_hints.py`, the modules of `evals/`, the four strategy families with their factories;
    - the commands run in tasks 1 to 15, with what each showed;
    - the checks not run: tasks 17 and 18, which need Yuri's word.
  - Problems outside the task, and open decisions.
  - _Requirements: all_

- [x] 17. Run the integration tests of the judges (on Yuri's word)
  - Skipped, Yuri's decision on 2026-12-03: the same judges ran against the real OpenAI API in more than 50 eval runs without a failure, so these tests would show nothing new.
  - `uv run pytest -m integration tests/evals`: the four judge strategy tests pass. Cost: four calls of `gpt-6.1-terra` at `"medium"` on short inputs, under USD 0.10, under the conditions of design "Cost".
  - _Requirements: 14.1.1, 15.3_

- [x] 18. Run the comparison plan (on Yuri's word, one step at a time)
  - Before each step, state its cost from design "Cost" and wait for Yuri's word. Each step is three runs (`runs` 3) unless it says otherwise. Every run step reads `NovaOpsChunk` or the experiment collection; nothing writes `NovaOpsChunk` (Requirement 14.5).
  - [x] 18.1 The baseline: `uv run python -m evals.main`. Cost: about USD 1.71 to 5.49 (three runs at USD 0.57 to 1.83 each, R 1,000 to 4,000 reasoning tokens per judge call). Then read the tokens of the three results files, compute the real cost of a run at the prices of `settings.toml`, and report it to Yuri with the cost of the steps left, before 18.2.
    - _Requirements: 14.1.2, 14.4_
  - [x] 18.2 One lever at a time: `uv run python -m evals.main --retrieve-n 20`; `uv run python -m evals.main --top-k 5`; `uv run python -m evals.main --planner-max-subjects 1`. Each its own step, with its cost from 18.1.
    - _Requirements: 14.1.3, 14.4_
  - [x] 18.3 Exercises 3 and 4: `uv run python -m evals.main --search hybrid`; `uv run python -m evals.main --rewriting`. Each its own step, with its cost from 18.1; the rewriting counted at the widest of design "Cost".
    - _Requirements: 14.1.4, 14.4_
  - [x] 18.4 The chunking:
    - `uv run migrate --weaviate-collection NovaOpsChunkSentencePacking` (no model call);
    - `uv run ingest --weaviate-collection NovaOpsChunkSentencePacking --strategy sentence_packing`, cost about USD 0.11 to 0.35 (stage 2 "Cost of one run"); its report lists 32 documents;
    - `uv run python -m evals.main --weaviate-collection NovaOpsChunkSentencePacking`, with its cost from 18.1.

    The collection is kept.
    - _Requirements: 4.5, 14.1.5, 14.4_

- [x] 19. Write `evals/RESULTS.md`
  - Run `uv run python -m evals.report`, and `uv run python -m evals.report --compare <baseline file> <file>` for each configuration of 18.2 to 18.4. No model call.
  - Write `evals/RESULTS.md` from that output, naming the results files and the measured collection of each configuration, with every point of Requirement 14.2: the baseline; each lever against it and the one that paid off, or that none did; hybrid against vector by kind of question, `L6_O4_MEETING` among them; rewriting on against off on context relevance and completeness, above all on `cross_source`; where Recall@k/MRR and context relevance agree and disagree; for the chunking, that the experiment collection has its own subjects; the refusals per category; the leaks; the repairs and the subject filter retries; what the eval shows for `PROMO_REPORT_MANAGER`; the tokens of the plan and their cost at the prices of `settings.toml`.
  - A lever that did not help is reported as such (Requirement 14.3).
  - _Requirements: 14.2, 14.3_
