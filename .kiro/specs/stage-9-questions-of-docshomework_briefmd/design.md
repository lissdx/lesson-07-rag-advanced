# Design: Stage 9, Questions by topic

## Overview

This design carries out [`requirements.md`](requirements.md). The stage changes data, one test and two documents. It changes no code of `evals/` or `src/`:

- eleven lines are appended to `evals/eval_questions.jsonl`, copied from the two record files. The `expected_source` of `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL` gains the files that also answer them in full (D1, D3, D4);
- the test of the real test set in `tests/evals/test_question_set.py` is brought to the 41 questions (D5);
- `README.md` ("Evals" and the cost of the eval) and one row of `docs/PROJECT_MAP.md` are brought up to date (D7, D8);
- the acceptance is one paid eval run on Yuri's word, read by a read-only comparison script and by `eval-report` (D2, D6).

```text
evals/experiments/data/eval_questions_narrow.jsonl   6 lines, record, unchanged
evals/experiments/data/eval_questions_topics.jsonl   5 lines, record, unchanged
      │  copied line for line; expected_source of lines 32 and 35 widened (D3, D4)
      ▼
evals/eval_questions.jsonl     lines 1–30 unchanged │ lines 31–41 new
      │  load_question_set, unchanged: the rules of stage 4, Requirement 2.2
      ▼
uv run python -m evals.main    results file: configuration.questions.sha256 of the 41 questions
      ▼
uv run python -m evals.report  a configuration of its own; --compare with a run of the 30 questions refused
```

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` ("Already decided", "Stages", item 9, as Yuri updated it on 2026-12-04); the stage 4 requirements (Requirements 2, 9, 11, 14) and design ("Cost", "The comparison plan"); the stage 8 requirements and design ("Cost", D16); `evals/question_set.py`, `evals/report.py` (`format_comparison`, `_configuration_key`), `evals/results_file.py`, `evals/token_counting.py`; `tests/evals/test_question_set.py`, `tests/evals/test_results_file.py`, and every test that names `eval_questions.jsonl`; `evals/eval_questions.jsonl` and the two record files; `evals/EXPERIMENTS.md`, sections 6 and 7; `README.md` ("Evals" and the cost of the eval); `docs/PROJECT_MAP.md`; `data/subjects.json`.
- The corpus: the frontmatter `audience` of every expected source, and the lines of the 32 documents of `data/` that hold the distinctive terms of each new question's key facts, searched with `grep` and read at those lines ("The key facts and their lines", "Files left out").
- The results file `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json`, the stage 8 acceptance run: its configuration, its tokens and the form of a question record.
- No web page, no Weaviate request and no model call.

## Design decisions

D1 and D2 are Yuri's decisions of the requirements (`expected-sources`, `acceptance`). D3 to D8 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's decision `expected-sources`, option A. Each new question names every file readable at its access level that states all its key facts: `NARROW_FINANCE_APPROVAL` four files of `manager_playbook/`, `NARROW_CORE_HOURS` three of `handbook/`. The other nine questions keep the files of their record lines. Option B named only the brief's earlier change, `boundaries.md`. | Requirement 2. The README defines `expected_source` as "every file that answers the question". A file that answers in full but is not named counts as a miss when retrieval ranks it above the named file, the labelling error of section 7. The brief now says the same. |
| D2 | Yuri's decision `acceptance`, option A. On his word, one eval run (`--runs 1`) of the 41 questions on `NovaOpsChunk`, written into `evals/experiments/results-healthy-index/`, then a comparison without a model call: the 30 questions of today against the stage 8 acceptance run, and the 11 new ones listed. | Requirement 7. One run is not a configuration of the comparison plan, so it stays out of `evals/results/`, as the stage 8 run did (stage 8, D16). |
| D3 | Lines 31 to 41 are the record lines, copied byte for byte with the Edit tool after line 30. Only the `expected_source` arrays of lines 32 and 35 change. The file keeps one question per line and its final newline. No script writes the file. | Requirements 1.2 and 1.3. The record lines already have the form of the test set's lines: the same field order, `", "` and `": "` between items, ASCII text. A copy keeps that form, and eleven lines need no script. |
| D4 | In a widened `expected_source`, the file of the record line comes first, and the added files follow in the order the brief names them: `NARROW_CORE_HOURS` `our-rituals.md`, `how-we-work.md`, `getting-started.md`; `NARROW_FINANCE_APPROVAL` `fundamental-resources.md`, `boundaries.md`, `README.md`, `hiring.md`. | Requirement 2.3. For a `single_fact` question the order changes no score: Recall@k counts the question as found when any expected file is in the list, and MRR takes the best-ranked one (stage 4, Requirements 2.3 and 5.2). |
| D5 | The one test of the real test set, `test_load_question_set_returns_the_real_test_set_with_its_checked_requests`, is extended, not split. `len(checked) == 30` becomes `41`. `ids[-3:] == [RECENCY_…]` becomes a check of the line numbers 28, 29 and 30 of the three recency questions. New checks: the last eleven ids, in the order of Requirement 1.1; each of them `single_fact`, not a refusal, without `updated`; and the `expected_sources` of `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL` as D4 orders them. The checks of the recency ranges, of `SEV_3YR` and of `PROMO_REPORT_MANAGER` stay. No test compares the test set with the record files. | Requirement 5.2 names one test. The record files are a record, not a source that the test set must follow, so a test tying them together would guard nothing that can drift. |
| D6 | The comparison of the acceptance (Requirement 7.4) is a read-only script in the session's scratch, not in the repository, as in the acceptances of stages 7 and 8. It reads the two results files with `json` and matches their questions by `id`. For the 30 questions of today, it prints each difference of `search_queries[].subjects`, with `similarities`, and of the files of `retrieval.candidate_files` and `retrieval.kept_files`. For each new question, it prints its planned subjects with their similarities, the expected files among the candidates and the kept chunks with their ranks, Recall@k and MRR, the judges' scores, `retrieval.drop_out_points`, `citations.sources`, `leaks` and `failure`. | Requirement 7.4. A one-off reading of two files is not part of the eval. |
| D7 | `README.md`, "Evals", and the paragraph of the cost of the eval get the text of "Documentation" below. The cost paragraph cites the stage 8 acceptance run `2026-12-04T06-12-23Z.json` in place of `2026-12-03T09-29-24Z.json`, since the estimate of Requirement 4.3 is built on it. The paragraph also gains one sentence: the results file records the fingerprint of the test set, so the report keeps runs of the 30 and of the 41 questions apart and does not compare them. | Requirements 6.1, 6.2 and 3. The new sentence is the agent's call. Without it, a reader of the README finds the runs of the 30 questions in the report with no word on why they stand apart. |
| D8 | `docs/PROJECT_MAP.md`: the row of `evals/experiments/` names the two record files in `data/`. No other row changes: the row of `evals/eval_questions.jsonl` already speaks of "the course lab's questions, our Lesson 06 questions and new ones". | Requirement 6.3. |

## The new lines of the test set

| Line | Id | Copied from | `expected_source` |
| --- | --- | --- | --- |
| 31 | `NARROW_COMPANY_UPDATE` | narrow file, line 1 | as copied |
| 32 | `NARROW_CORE_HOURS` | narrow file, line 2 | widened (D1, D4) |
| 33 | `NARROW_INCIDENT_FIRST_UPDATE` | narrow file, line 3 | as copied |
| 34 | `NARROW_RESPONSE_TIME` | narrow file, line 4 | as copied |
| 35 | `NARROW_FINANCE_APPROVAL` | narrow file, line 5 | widened (D1, D4) |
| 36 | `NARROW_SCORECARD` | narrow file, line 6 | as copied |
| 37 | `TOPIC_PREBOARDING_REVIEW` | topics file, line 1 | as copied |
| 38 | `TOPIC_FIRST_30_DAYS` | topics file, line 2 | as copied |
| 39 | `TOPIC_INTERVIEW_RUBRIC` | topics file, line 3 | as copied |
| 40 | `TOPIC_HOME_OFFICE` | topics file, line 4 | as copied |
| 41 | `TOPIC_SPOT_AWARD` | topics file, line 5 | as copied |

The narrow file is `evals/experiments/data/eval_questions_narrow.jsonl`; the topics file is `evals/experiments/data/eval_questions_topics.jsonl`. Lines 32 and 35 read:

```json
{"id": "NARROW_CORE_HOURS", "access_level": "employee", "question": "What are the core collaboration hours for live meetings across regions?", "expect_refusal": false, "key_facts": ["The core collaboration window is 13:00-16:00 UTC", "It applies Tuesday through Thursday"], "expected_source": ["handbook/our-rituals.md", "handbook/how-we-work.md", "handbook/getting-started.md"], "category": "single_fact"}
{"id": "NARROW_FINANCE_APPROVAL", "access_level": "manager", "question": "When do I need to involve Finance before approving a purchase for my team?", "expect_refusal": false, "key_facts": ["Before approving new paid tools or license expansions", "For equipment above USD 1,500", "For recurring spend above USD 500 per month or USD 2,500 per year", "Tom Baker, the Finance Controller, reviews spend thresholds"], "expected_source": ["manager_playbook/fundamental-resources.md", "manager_playbook/boundaries.md", "manager_playbook/README.md", "manager_playbook/hiring.md"], "category": "single_fact"}
```

Every expected source is readable at its question's access level: the files of `handbook/` hold `audience: all`, read by `employee` and `manager`; the files of `manager_playbook/` hold `audience: manager`, and only manager questions name them.

## The key facts and their lines (Requirement 2.5)

Line numbers are those of the files in `data/`, frontmatter included. Facts are numbered in the order of the question's `key_facts`.

| Id | Expected source | Lines of each key fact |
| --- | --- | --- |
| `NARROW_COMPANY_UPDATE` | `handbook/our-rituals.md` | 1 every Monday in Slack: 23; 2 Emma Wilson posts it: 23 (she owns it: 17); 3 department leads reply by Tuesday: 23 |
| `NARROW_CORE_HOURS` | `handbook/our-rituals.md` | 1 13:00-16:00 UTC: 42; 2 Tuesday through Thursday: 42 |
| | `handbook/how-we-work.md` | 1: 13; 2: 13 |
| | `handbook/getting-started.md` | 1: 35; 2: 35 |
| `NARROW_INCIDENT_FIRST_UPDATE` | `handbook/our-rituals.md` | 1 severity and impact: 148; 2 owner and working channel: 148; 3 next update time and Webex bridge: 148 |
| `NARROW_RESPONSE_TIME` | `handbook/how-we-work.md` | 1 same-business-day response: 45; 2 the escalation path for customer incidents, security issues, payroll blockers and production incidents: 45 |
| `NARROW_FINANCE_APPROVAL` | `manager_playbook/fundamental-resources.md` | 1 paid tools, license expansions: 29 (and 39); 2 equipment above USD 1,500: 29; 3 above USD 500 per month or USD 2,500 per year: 29; 4 Tom Baker, Finance Controller, reviews spend thresholds: 29 |
| | `manager_playbook/boundaries.md` | 1: 114 (and 179); 2: 114 (and 179); 3: 114 (and 179); 4: 132 and 180 |
| | `manager_playbook/README.md` | 1: 228; 2: 228; 3: 228; 4: 200 |
| | `manager_playbook/hiring.md` | 1 "new paid seats, license expansions": 24; 2: 24; 3: 24; 4 "Tom Baker is the Finance Controller for spend-threshold review": 24 |
| `NARROW_SCORECARD` | `manager_playbook/hiring.md` | 1 outcomes for 6 and 12 months: 30, 36–37, 192; 2 day-one and learnable skills: 30, 38–39, 192; 3 behaviors of success: 30, 40, 192; 4 location assumptions and systems access needs: 192 (and 42–43) |
| `TOPIC_PREBOARDING_REVIEW` | `manager_playbook/onboarding.md` | 1 at least 10 business days before the start date: 23; 2 with People Operations and IT: 23 |
| `TOPIC_FIRST_30_DAYS` | `handbook/getting-started.md` | 1 to 4, employment documents, payroll setup, emergency contact details, compliance acknowledgments: 47 |
| `TOPIC_INTERVIEW_RUBRIC` | `manager_playbook/hiring.md` | 1 the four-point scale tied to the scorecard: 89; 2 a rating explained with evidence, not labels: 89 |
| `TOPIC_HOME_OFFICE` | `handbook/benefits-and-perks.md` | 1 up to USD 850 in the first year: 47; 2 USD 300 per year after: 47; 3 the IT request portal and manager approval: 47; 4 reimburses actual approved spend, not cash: 51 ("they are not cash bonuses") |
| `TOPIC_SPOT_AWARD` | `manager_playbook/recognition.md` | 1 up to USD 250: 23 and 59; 2 above USD 250, department leader and Finance: 23 and 59 |
| | `manager_playbook/README.md` | 1: 230; 2: 230 |

## Files left out (Requirements 2.4 and 7.2)

The distinctive terms of each question's key facts were searched in all 32 documents (`Emma Wilson`, `company update`, `13:00`, `core collaboration`, `same-business-day`, `first update`, `next update time`, `Webex bridge`, `1,500`, `USD 500`, `2,500`, `Tom Baker`, `Finance Controller`, `license expansion`, `scorecard`, `four-point`, `partially meets`, `preboarding`, `10 business days`, `30 days`, `emergency contact`, `850`, `USD 300`, `USD 250`, `spot`). Every readable file with a hit outside the expected sources was read at those lines. None answers in full:

| Id | Readable files with a part of the answer | What they lack |
| --- | --- | --- |
| `NARROW_COMPANY_UPDATE` | none: the company update is only in `our-rituals.md`; `Emma Wilson` also stands in `manager_playbook/boundaries.md` and `README.md`, which an employee may not read | — |
| `NARROW_CORE_HOURS` | none beyond the three expected sources; `manager_playbook/manager-standards.md` (55) names the window without its hours and is not readable by an employee | — |
| `NARROW_INCIDENT_FIRST_UPDATE` | `handbook/how-we-work.md` (47), `handbook/titles-for-ops.md` (173), `handbook/our-rituals.md` (73): the severity, owner, working channel and next update time of an urgent issue; `handbook/titles-for-support.md` (17): a next update time | fact 1, the impact; fact 3, the Webex bridge |
| `NARROW_RESPONSE_TIME` | none: `same-business-day` is only in `how-we-work.md`; `manager_playbook/boundaries.md` (71) is not readable by an employee and states no time | — |
| `NARROW_FINANCE_APPROVAL` | `handbook/titles-for-ops.md`: the thresholds as duties of the Ops ladder (45, 74, 153, 249), a license expansion of Webex (66), equipment routed "to Tom Baker or the Finance process" (74) | fact 4: it never says that Tom Baker, the Finance Controller, reviews spend thresholds |
| | `handbook/getting-started.md` (39): the three thresholds | fact 1, license expansions; fact 4 |
| | `handbook/our-internal-systems.md` (17): the recurring threshold | facts 1, 2 and 4 |
| | `handbook/managing-work-devices.md` (45), `handbook/benefits-and-perks.md` (47): equipment above USD 1,500 with Tom Baker | facts 1 and 3 |
| | `manager_playbook/manager-standards.md` (31, 43), `manager_playbook/recognition.md` (44), `handbook/our-rituals.md` (126): Finance and Tom Baker | facts 2 and 3 |
| `NARROW_SCORECARD` | none: `scorecard` is only in `hiring.md` | — |
| `TOPIC_PREBOARDING_REVIEW` | `handbook/getting-started.md` (15): what People Operations and IT need 5 and 3 business days before the start; `handbook/our-rituals.md` (170), `manager_playbook/README.md` (120, 122): preboarding without its timing | fact 1 |
| `TOPIC_FIRST_30_DAYS` | `handbook/titles-for-ops.md` (79, 93): emergency contact details before day one; a day-30 workflow | facts 1, 2 and 4 |
| `TOPIC_INTERVIEW_RUBRIC` | none: the four-point scale is only in `hiring.md` | — |
| `TOPIC_HOME_OFFICE` | `handbook/managing-work-devices.md` (45): accessories under USD 150; `handbook/severance.md` (55): allowances stop at separation | facts 1 to 3; `USD 850` is only in `benefits-and-perks.md` |
| `TOPIC_SPOT_AWARD` | `handbook/our-rituals.md` (186–188): recognition without an amount; `handbook/severance.md` (35): spot recognition is not base pay | both facts; `USD 250` is only in `recognition.md` and `README.md` |

`handbook/titles-for-ops.md` is the nearest miss of `NARROW_FINANCE_APPROVAL`: the eval may retrieve it, and an answer built from it can state facts 1 to 3. The acceptance lists the files each answer cites (D6), so such a case shows there.

## Cost

The figures of Requirement 4, for the models of `settings.toml`: `gpt-6-luna` at USD 0.10 per 1M input and USD 0.50 per 1M output tokens and `text-embedding-3-large` at USD 0.13 per 1M tokens (checked on 2026-12-01); `gpt-6.1-terra` at USD 1.00 and USD 5.00 (checked on 2026-12-02). One run is the 41 questions: 35 answerable (three judge calls each) and 6 refusal questions (one refusal check each).

| Calls of one run | Default run: vector, no rewriting, `retrieve_n` 10, `top_k` 3 | Widest run: rewriting with 5 search queries, hybrid |
| --- | --- | --- |
| Query, 41 requests (stage 8 design, "Cost": USD 0.0016 to 0.0046 and 0.0032 to 0.0066 per request) | USD 0.07 to 0.19 | USD 0.13 to 0.27 |
| Faithfulness, 35 calls: in about 1,450; out about 240 + R | USD 0.27 to 0.79 | the same |
| Context relevance, 35 calls: in about 1,160; out about 40 + R | USD 0.22 to 0.75 | the same |
| Completeness, 35 calls: in about 530; out about 60 + R | USD 0.20 to 0.73 | the same |
| Refusal check, 6 calls: in about 300; out about 50 + R | USD 0.03 to 0.12 | the same |
| **One run of the 41 questions** | **about USD 0.79 to 2.58** | **about USD 0.86 to 2.66** |
| One run of the 30 questions, before this stage | about USD 0.56 to 1.82 | about USD 0.61 to 1.88 |

The rows are rounded; each total is summed before rounding.

Conditions:

- R is the reasoning tokens of one call, paid as output: 1,000 to 4,000 per judge call and per refusal check at `"medium"`, as in stage 4; for query, R(low) 200 to 1,000 and R(medium) 1,000 to 4,000, as in stage 3. The lower end of each range uses the lower R.
- Each 1,000 reasoning tokens more per judge call add about USD 0.56 to a run: 111 calls (105 judge calls and 6 refusal checks) at USD 5.00 per 1M output tokens. For 30 questions it was 78 calls, about USD 0.39.
- Chunks of about 250 words at 1.3 tokens per word; three kept chunks of about 345 tokens each with their header line; an answer of about 300 tokens; a key fact of about 25 tokens, four per question. The widest run assumes five search queries that share no candidate.
- Measured, at the same prices: the stage 8 acceptance run of the 30 questions, `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json`, spent about USD 0.129. That is `gpt-6-luna` 125,170 input and 11,545 output tokens, about USD 0.018; `gpt-6.1-terra` 66,319 input and 8,871 output tokens, about USD 0.111; 465 embedding tokens, under USD 0.0001. The output tokens include the reasoning tokens, as OpenAI counts them and `evals/token_counting.py` records them. If each request spends as many tokens as there, and each judge call too, a run of the 41 questions spends about USD 0.18: `gpt-6-luna` and the embeddings scaled by 41/30, `gpt-6.1-terra` by 111/78. The new questions have no measured tokens of their own on this pipeline.
- The acceptance of D2: about USD 0.18 under the measured condition, at most about USD 2.58 under the assumed one.

## Testing

`uv run pytest` calls no model and needs no Weaviate (Requirement 5.1). The test first, then the data: task by task, the test is changed to the 41 questions and fails on the 30, then the lines are appended and it passes.

| Test file | What changes |
| --- | --- |
| `tests/evals/test_question_set.py` | `test_load_question_set_returns_the_real_test_set_with_its_checked_requests`, extended as D5 says. |
| `tests/evals/test_results_file.py` | Nothing. Its test compares the fingerprint with the SHA-256 of the file as it is read (line 117), so it passes on the 41 questions. |
| every other test | Nothing. `tests/evals/test_run_summary.py`, `tests/evals/test_eval_main.py` and `tests/test_settings.py` name `eval_questions.jsonl` as a path or build their own test sets in `tmp_path`. |

`uv run pytest -m weaviate` is unchanged.

## Documentation

`README.md`, "Evals" (D7):

- its first sentence says "41 questions" in place of "30 questions";
- after the item of the `recency` questions, the list gains:

  ```markdown
  - 6 narrow questions, ids starting with `NARROW_`, from `evals/experiments/data/eval_questions_narrow.jsonl` ([`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), sections 6 and 7): four on the two subjects that no other question has, `hiring_and_onboarding` and `company_culture_and_norms`, and two on topics outside the vocabulary, the first update of an incident and the approval of Finance; `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL` name every file that answers them, where their lines in that file name one;
  - 5 topic questions, ids starting with `TOPIC_`, from `evals/experiments/data/eval_questions_topics.jsonl`, written from the documents for the subjects with the fewest questions: onboarding, hiring, pay and benefits, and recognition.

  The two files in `evals/experiments/data/` stay as the record of where these questions came from.
  ```

`README.md`, the paragraph of the cost of the eval, in place of today's (D7):

```markdown
One run of the eval costs about USD 0.79 to 2.58 at the defaults, and about USD 0.86 to 2.66 with the rewriting into five search queries and hybrid search. It makes the calls of query for each of the 41 questions, then `gpt-6.1-terra` calls at `reasoning_effort = "medium"`: three judge calls per answerable question (35) and one refusal check per refusal question (6), whose reasoning tokens are paid as output. The range assumes the query figures above, 1,000 to 4,000 reasoning tokens per judge call, three kept chunks of about 345 tokens, and the prices of `settings.toml`, checked on 2026-12-02; each 1,000 reasoning tokens more per judge call add about USD 0.56 to a run. The results files record the real tokens of each model: at the same prices, the run of the 30 questions before stage 9 in `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json` spent tokens worth about USD 0.13, far below the range, because its reasoning tokens were; at as many tokens per request and per judge call, a run of the 41 questions comes to about USD 0.18. The results file names the planning step by its method, its subject collection and its sector, such as `vector: NovaOpsSubject, sector 0.04`, so the report keeps its runs apart from those of the LLM planner; it records the fingerprint of the test set too, so the report keeps the runs of the 30 questions apart from those of the 41 and does not compare them. The calculation is in "Cost" of [`.kiro/specs/stage-9-questions-of-docshomework_briefmd/design.md`](.kiro/specs/stage-9-questions-of-docshomework_briefmd/design.md), from "Cost" of [`.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md`](.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md) and [`.kiro/specs/stage-4-eval-of-docshomework_briefmd/design.md`](.kiro/specs/stage-4-eval-of-docshomework_briefmd/design.md).
```

`docs/PROJECT_MAP.md`, the row of `evals/experiments/` (D8):

```markdown
| `evals/experiments/` | The scripts, data, reports and results files of the experiments in `EXPERIMENTS.md`, with the session's working notes; in `data/`, `eval_questions_narrow.jsonl` and `eval_questions_topics.jsonl`, the record of where the narrow and topic questions of the test set came from | Kept for history: to check or rerun an experiment; not part of the application or of the eval |
```

## Known behaviour

- The table of configurations of `eval-report` shows the test set by its path. A configuration of the 30 questions and one of the 41 both read `evals/eval_questions.jsonl`, though the report keeps them apart by the fingerprint and refuses to compare them (Requirement 3). Their results files, listed in the same table, tell them apart by date.
- The two widened questions are easier to count as found: any of their expected files counts, and MRR takes the best-ranked one. This corrects the label; it is not a gain of retrieval.
- The scores of the narrow questions do not compare with those of section 7: two of their labels differ, and section 7 ran them apart from the test set, with the LLM planner and with the vector planner of a script.
- The comparison plan of stage 4 has not run; it runs on the 41 questions, each run at the cost of "Cost" above. The cost of the whole plan in the stage 4 design, counted for 30 questions, stays as the record.
- `evals/EXPERIMENTS.md`, section 6, says that no question of the test set has `hiring_and_onboarding` or `company_culture_and_norms` as its subject; that describes the 30 questions it measured, and it stays.
- The record files keep one expected source for `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL`; an eval run with `--questions` on the narrow file measures them with the old labels.

## Acceptance

1. `uv run pytest` and `uv run pytest -m weaviate` pass.
2. Without a model call: "The key facts and their lines" and "Files left out" above (Requirement 7.2).
3. On Yuri's word (D2): `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` on `NovaOpsChunk`. The eval only reads the collections and asks no question. About USD 0.18 under the measured condition of "Cost", at most about USD 2.58 under the assumed one.
4. Without a model call: the comparison script of D6 on the new results file and `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json`, with each difference and each miss listed for Yuri; then `uv run python -m evals.report --results evals/experiments/results-healthy-index`, which shows the run as a configuration of its own.
5. The REST API of the local Weaviate counts 388 objects in `NovaOpsChunk` and 9 in `NovaOpsSubject`.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1.1 to 1.3, 1.7 | D3, "The new lines of the test set" |
| 1.4, 1.5 | the record lines, all `single_fact` and answerable; D5 checks them |
| 1.6 | `load_question_set` unchanged; D5 runs it on the real file |
| 2.1 to 2.3 | D1, D4, "The new lines of the test set", "The key facts and their lines" |
| 2.4, 2.5 | "The key facts and their lines", "Files left out" |
| 3.1 to 3.3 | no change: `_configuration_key` and `format_comparison` of `evals/report.py`; "Known behaviour" |
| 4.1 to 4.3 | "Cost" |
| 5.1 to 5.5 | D5, "Testing" |
| 6.1 to 6.3 | D7, D8, "Documentation" |
| 7.1 to 7.6 | D2, D6, "Acceptance" |
| Non-functional 1 to 5 | D2, D3, "Testing"; no file of `evals/` or `src/` is in this design; no step reads `.env` |
