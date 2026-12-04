# Tasks: Stage 9, Questions by topic

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report). In every task:

- No call to OpenAI or any other model, apart from the paid step of task 4.3, which runs only after Yuri's word. Before it, the agent stops and asks, naming the action and its cost.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- The test first: change it, run it and see it fail for the missing data, then change the data until it passes.
- No code changes (design "Overview"): `git diff --stat -- src evals/main.py evals/report.py evals/question_set.py evals/results_file.py evals/run_summary.py evals/token_counting.py evals/eval_pipeline evals/scoring evals/judging` stays empty in every task. When a step seems to need a change there, the agent stops and reports.
- The records stay as they are: `git diff --stat -- evals/experiments data evals/results` stays empty in every task, with the record files, the saved results files and the corpus. The one new file the stage adds outside the spec is the results file of task 4.3.
- The collections of the local Weaviate are never written, wiped or changed, apart from the `Test*` collections of the `weaviate` tests. The agent never runs `migrate`, `--recreate` or `ingest`, and never answers `yes` for a production collection. When a step finds `NovaOpsChunk` with another number than 388 chunks, or `NovaOpsSubject` with another number than 9 subjects, the agent stops and reports.

The build runs on `main` in this repository, without a worktree, as stages 1 to 8 did. Every path below is relative to the repository root.

- [x] 1. Bring the test of the real test set to the 41 questions
  - First run `uv run pytest` and `uv run pytest -m weaviate` and record the numbers that pass.
  - Then extend `test_load_question_set_returns_the_real_test_set_with_its_checked_requests` in `tests/evals/test_question_set.py`, as design D5 says:
    - `len(checked) == 41`;
    - in place of `ids[-3:] == [...]`, the `line_number` of `RECENCY_SEV_2024`, `RECENCY_SEV_FROM_2025` and `RECENCY_PTO_1900` is 28, 29 and 30;
    - `ids[-11:]` is the eleven ids of requirements 1.1, in their order;
    - each of those eleven is `single_fact`, has `expect_refusal` false and `updated` None;
    - the `expected_sources` of `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL` are those of design "The new lines of the test set", in the order of design D4.
  - The test keeps its other checks: `SEV_3YR` first, the recency ranges, the parameters of `SEV_3YR` and the access level of `PROMO_REPORT_MANAGER`. No other test changes, and no test compares the test set with the record files (design D5).
  - Run `uv run pytest tests/evals/test_question_set.py` and see this test fail on the count of 30. Its other tests pass.
  - Verify: `git diff --stat -- tests` lists only `tests/evals/test_question_set.py`.
  - _Requirements: 5.2, 5.4, 5.5_

- [x] 2. Append the new questions to the test set
  - Append the eleven lines after line 30 of `evals/eval_questions.jsonl` with the Edit tool, as design D3 says: the six lines of `evals/experiments/data/eval_questions_narrow.jsonl`, then the five of `evals/experiments/data/eval_questions_topics.jsonl`, each in its file's order and byte for byte. Lines 32 and 35, `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL`, are written as design "The new lines of the test set" shows them, with their widened `expected_source`. The file keeps its final newline. No script writes the file.
  - Verify:
    - `uv run pytest tests/evals/test_question_set.py` passes. Then `uv run pytest` passes with the numbers of task 1, and calls no model.
    - `git diff --numstat -- evals/eval_questions.jsonl` gives `11` added and `0` removed lines.
    - `grep -c -F -x -f evals/experiments/data/eval_questions_topics.jsonl evals/eval_questions.jsonl` gives 5, and `grep -c -F -x -f evals/experiments/data/eval_questions_narrow.jsonl evals/eval_questions.jsonl` gives 4: the nine lines copied unchanged.
    - `grep -n 'NARROW_CORE_HOURS\|NARROW_FINANCE_APPROVAL' evals/eval_questions.jsonl` gives lines 32 and 35, each equal to its line in design "The new lines of the test set".
    - `git diff --stat -- evals/experiments data evals/results` is empty.
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 2.1, 2.2, 2.3, 2.4, 3.1, 5.1, 5.3_

- [x] 3. Bring the documentation up to date
  - `README.md`, "Evals" and the paragraph of the cost of the eval, and the row of `evals/experiments/` in `docs/PROJECT_MAP.md`, with the text of design "Documentation".
  - Verify:
    - `grep -n 'test set of exercise 2, 30 questions\|each of the 30 questions\|question (24)\|USD 0.39\|0.56 to 1.82\|0.61 to 1.88\|2026-12-03T09-29-24Z' README.md` finds nothing.
    - The README gives 41 questions, the two new list items with the sentence on the record files, the costs USD 0.79 to 2.58 and 0.86 to 2.66 with their conditions, 35 answerable and 6 refusal questions, USD 0.56 per 1,000 reasoning tokens, the run `2026-12-04T06-12-23Z.json` with about USD 0.13 and the estimate of about USD 0.18, and a link to "Cost" of the stage 9 design.
    - `grep -n 'eval_questions_topics.jsonl' docs/PROJECT_MAP.md` finds the row of `evals/experiments/`, and `git diff -- docs/PROJECT_MAP.md` changes that row alone. The agent does not touch `docs/HOMEWORK_BRIEF.md`, whose diff is Yuri's change of item 9 from before the build, nor `docs/ENGINEERING_CASE_STUDY.md`.
  - _Requirements: 4.1, 4.2, 4.3, 6.1, 6.2, 6.3_

- [ ] 4. Accept the stage
  - [x] 4.1 The steps without a model call.
    - Done by the agent on 2026-12-04: `uv run pytest` 677 passed, 32 deselected (677 and 32 in task 1); `uv run pytest -m weaviate` 23 passed, as in task 1; `git status --short -- data evals/experiments evals/results` printed nothing; the REST API counted 388 objects in `NovaOpsChunk` and 9 in `NovaOpsSubject`. Not checked: whether a `Test*` collection is left, because Yuri refused the call to the schema endpoint that would list the collections.
    - `uv run pytest` and `uv run pytest -m weaviate` pass, with the numbers of task 1; no `Test*` collection is left.
    - `git status --short -- data evals/experiments evals/results` prints nothing: the corpus that design "The key facts and their lines" and "Files left out" read is unchanged since the design (Requirement 7.2).
    - The REST API of the local Weaviate counts 388 objects in `NovaOpsChunk` and 9 in `NovaOpsSubject`.
    - _Requirements: 7.1, 7.2, 7.6_
  - [x] 4.2 Stop and ask Yuri for his word on task 4.3, naming the action and its cost. The action: `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` on `NovaOpsChunk`, one time. The cost: about USD 0.18 if each request and each judge call spends as many tokens as in `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json` (about USD 0.13 for the 30 questions); at most about USD 2.58 when every judge call and every `"medium"` call of query spends 4,000 reasoning tokens. Both at the prices of `settings.toml`: `gpt-6-luna` and `text-embedding-3-large` checked on 2026-12-01, `gpt-6.1-terra` on 2026-12-02.
  - [x] 4.3 After Yuri's word only:
    - Done on Yuri's `approve 4.3` on 2026-12-04. `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` wrote `2026-12-04T08-00-20Z.json` (run 08:00:20 to 08:11:13 UTC) and exited with 0: collection `NovaOpsChunk`, 388 chunks; planning `vector: NovaOpsSubject, sector 0.04`; 41 questions, 35 answerable and 6 refusal; failed 0, leaks 0; Recall@10 of the candidates 0.97, MRR 0.90; Recall@3 kept 0.97, MRR 0.97; faithfulness 0.97, context relevance 0.95, completeness 0.74; refused 5 of 6, 2 of them citing a source; 1 question with a repair; 2 subject filter retries. Tokens: `gpt-6-luna` 81 calls (input 175,174, output 15,063, reasoning 9,476), `gpt-6.1-terra` 111 calls (input 95,534, output 11,597, reasoning 3,244), `text-embedding-3-large` 41 calls (630), about USD 0.18 at the prices of `settings.toml`. The comparison script in the session scratch (`compare_stage9_run.py`, read only) found, for the 30 questions of the stage 8 run, the same planned subjects and the same candidate files for 30 of 30; the kept files of the reranker differ for 5 (`LEAVE_PRIMARY` and `TERM_STEPS` in another order, `L6_HOLIDAY_PAYOUT` and `L6_O4_MEETING` with one more file, `PROMO_REPORT_MANAGER` without `handbook/making-a-career.md`), each still holding its expected file. Of the eleven new questions, ten have an expected file first among the candidates and the kept chunks, `NARROW_FINANCE_APPROVAL` second among the candidates, behind `handbook/titles-for-ops.md`. One miss: `TOPIC_HOME_OFFICE` planned `devices_security_and_systems 0.24` alone, while the chunks of `handbook/benefits-and-perks.md` carry `time_off_and_leave`, `pay_and_benefits` and `company_culture_and_norms`, so the subject filter cut the one file that answers; the answer cited `handbook/managing-work-devices.md`, completeness 0.0. A miss of retrieval, not of the label. `uv run python -m evals.report --results evals/experiments/results-healthy-index` gave the run as C9, a configuration of its own, beside the stage 8 run as C8. The counts stayed 388 and 9.
    - `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` prints the summary of one run of 41 questions and exits with 0. Its results file, in that folder, names the collection `NovaOpsChunk` with 388 chunks and the planning step `vector: NovaOpsSubject, sector 0.04`, and its test set has the fingerprint of the new `evals/eval_questions.jsonl`. The agent quotes the summary and the tokens of each model, with the cost they come to at the prices of `settings.toml`.
    - The comparison of design D6, by a read-only script in the session's scratch:
      - for the 30 questions of today, against `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json`: the agent reports how many questions have the same planned subjects and the same candidate and kept files, and lists each difference with the similarities of the new file;
      - for each of the eleven new questions: its planned subjects with their similarities, its expected files among the candidates and the kept chunks with their ranks, Recall@k and MRR, the judges' scores, the drop-out point, the cited files, the leaks and the failure;
      - the agent lists each miss with the file the answer cited instead, for Yuri to judge whether it is a miss of retrieval or of the label.
    - After the comparison, `uv run python -m evals.report --results evals/experiments/results-healthy-index`, with no model call. The agent quotes the row of the new run, a configuration of its own, and the row of the stage 8 acceptance run beside it.
    - The counts stay 388 in `NovaOpsChunk` and 9 in `NovaOpsSubject`.
    - _Requirements: 3.2, 7.3, 7.4, 7.5, 7.6_
  - [x] 4.4 Write the required report of `src/CLAUDE.md`: what changed (the eleven lines, the one test, the README and the map); no new owner, layer or module, and no code change; the commands run with their observed results, the numbers of tasks 1 and 4.1 and the comparison of 4.3 among them; the checks not run; and the problems outside the task, the ones of design "Known behaviour" among them.
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_
