# Requirements: Stage 9, Questions by topic

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages", item 9: "The six narrow questions of `evals/experiments/data/eval_questions_narrow.jsonl` join the test set in `evals/eval_questions.jsonl`: four cover the two subjects that no question of the set has, `hiring_and_onboarding` and `company_culture_and_norms`, and two cover topics outside the vocabulary (`evals/EXPERIMENTS.md`, sections 6 and 7). Each new question names every file readable at its access level that states all its key facts: `NARROW_FINANCE_APPROVAL` four files of `manager_playbook/` (`fundamental-resources.md`, `boundaries.md`, `README.md`, `hiring.md`), `NARROW_CORE_HOURS` three of `handbook/` (`our-rituals.md`, `how-we-work.md`, `getting-started.md`). The five questions of `evals/experiments/data/eval_questions_topics.jsonl` join it too: written from the documents for stage 9, they cover the subjects with the fewest questions, onboarding (`TOPIC_PREBOARDING_REVIEW`, `TOPIC_FIRST_30_DAYS`), hiring (`TOPIC_INTERVIEW_RUBRIC`), pay and benefits (`TOPIC_HOME_OFFICE`) and recognition (`TOPIC_SPOT_AWARD`). The test set then holds 41 questions, and the cost of an eval run in the README follows; the two files in `evals/experiments/data/` stay as the record of where the questions came from."

The brief's "Already decided", the row of the test set, adds: "Stage 9 adds eleven `single_fact` questions by topic".

Today the test set holds 30 questions: 24 answerable and 6 refusal questions. [`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 6, found that no question of it has `hiring_and_onboarding` or `company_culture_and_norms` as its subject, so the eval cannot see how the subject filter behaves for them. Section 7 ran the six narrow questions apart from the test set, five runs per configuration: with the vector planner the expected files were in the top 10 for 0.83 of them in every run, and the missing 0.17 was `NARROW_FINANCE_APPROVAL`, whose answer was right and cited `manager_playbook/boundaries.md`, a file its line does not name. The five topic questions have not run yet.

The README defines `expected_source` as "every file that answers the question"; for a `single_fact` question any one of them is enough. Reading the corpus for each new question found two record lines that name fewer files than answer them:

- the spend rules of `NARROW_FINANCE_APPROVAL`, all four key facts, stand in `manager_playbook/fundamental-resources.md`, the one file of its record line, and also in `manager_playbook/boundaries.md` (lines 114 and 180), `manager_playbook/README.md` (lines 200 and 228) and `manager_playbook/hiring.md` (line 24);
- the core collaboration window of `NARROW_CORE_HOURS`, both key facts, stands in `handbook/our-rituals.md`, the one file of its record line, and also in `handbook/how-we-work.md` (line 13) and `handbook/getting-started.md` (line 35).

A file that answers in full but is not named counts as a miss in Recall@k when retrieval ranks it above the named one. Yuri decided that each new question names every readable file that states all its key facts (decision `expected-sources`, A), and the brief says so.

### Scope

In scope:

- the eleven questions appended to `evals/eval_questions.jsonl`, with their expected sources (decision `expected-sources`, A);
- the test of the real test set, brought to the 41 questions;
- the cost of one eval run of the 41 questions;
- `README.md` ("Evals" and the cost of the eval) and `docs/PROJECT_MAP.md`, brought up to date;
- the acceptance, with one paid eval run on Yuri's word (decision `acceptance`, A).

Out of scope:

- the code of `evals/` and `src/`: the check of the test set, the eval and `eval-report` take the 41 questions as they are;
- the 30 questions of the test set today, which stay as they are, line for line;
- the two files in `evals/experiments/data/`, which stay as they are, the narrow file with one expected source for `NARROW_FINANCE_APPROVAL`;
- the table of configurations of `eval-report`, which names a test set by its path only: a configuration of the 30 questions and one of the 41 both show `evals/eval_questions.jsonl` in the column "Test set", though the report keeps them apart by the fingerprint of the file and refuses to compare them (Requirement 3). Showing the number of questions there is a change of code that the brief does not ask for;
- the subject vocabulary, `data/subjects.json`, and its problems (`evals/EXPERIMENTS.md`, section 6);
- `evals/EXPERIMENTS.md` and `docs/ENGINEERING_CASE_STUDY.md`, which record experiments on the 30 questions;
- `evals/RESULTS.md` and the comparison plan of stage 4, which have not run; they will run on the 41 questions, and the cost of the plan in the stage 4 design stays as the record;
- `docs/HOMEWORK_BRIEF.md`, and the requirements, designs and tasks of stages 1 to 8, which stay as the record of what was built;
- any model call, apart from the paid acceptance step of Requirement 7.3, which runs only on Yuri's word.

## Glossary

- **Test set**: the file named by `questions` of `[evals.defaults]`, `evals/eval_questions.jsonl`, one question per line (stage 4, Requirement 2.1).
- **Narrow questions**: the six questions of `evals/experiments/data/eval_questions_narrow.jsonl`, ids starting with `NARROW_`.
- **Topic questions**: the five questions of `evals/experiments/data/eval_questions_topics.jsonl`, ids starting with `TOPIC_`.
- **New questions**: the narrow questions and the topic questions, eleven in all.
- **Record files**: the two files above, kept as the record of where the new questions came from.
- **Readable file** of a question: a document under `data/` whose `audience` is one of the groups of the question's access level in `[access]`: `handbook/` for `employee`; `handbook/` and `manager_playbook/` for `manager`.
- **Answers in full**: a file states every key fact of the question.
- **Fingerprint** of the test set: the SHA-256 of its content, which a results file records in its configuration (stage 4, Requirement 9.1.2).

## Requirement 1: The new questions join the test set

**User story:** As Yuri, I want the narrow and topic questions in the test set, so that every run of the eval measures the subjects that the set covers least, and the two subjects and two topics that it does not cover.

#### Acceptance criteria

1. THE new questions SHALL be appended after line 30 of `evals/eval_questions.jsonl`, the last question today (`RECENCY_PTO_1900`), in this order: the six narrow questions in the order of their file (lines 31 to 36), then the five topic questions in the order of theirs (lines 37 to 41):

   | Line | Id | Access level |
   | --- | --- | --- |
   | 31 | `NARROW_COMPANY_UPDATE` | employee |
   | 32 | `NARROW_CORE_HOURS` | employee |
   | 33 | `NARROW_INCIDENT_FIRST_UPDATE` | employee |
   | 34 | `NARROW_RESPONSE_TIME` | employee |
   | 35 | `NARROW_FINANCE_APPROVAL` | manager |
   | 36 | `NARROW_SCORECARD` | manager |
   | 37 | `TOPIC_PREBOARDING_REVIEW` | manager |
   | 38 | `TOPIC_FIRST_30_DAYS` | employee |
   | 39 | `TOPIC_INTERVIEW_RUBRIC` | manager |
   | 40 | `TOPIC_HOME_OFFICE` | employee |
   | 41 | `TOPIC_SPOT_AWARD` | manager |

2. Lines 1 to 30 SHALL stay as they are, byte for byte.
3. Each new line SHALL hold the fields of its line in its record file, in the same order, with the same `id`, `access_level`, `question`, `expect_refusal`, `key_facts` and `category`, and the same `expected_source` apart from the changes of Requirement 2.
4. Each new question SHALL be answerable: `category` `single_fact`, `expect_refusal` false, at least one key fact and one expected source, and no `updated`.
5. THE test set SHALL then hold 41 questions, 35 answerable and 6 refusal questions:

   | Category | Before | After |
   | --- | --- | --- |
   | `single_fact` | 19 | 30 |
   | `cross_source` | 4 | 4 |
   | `recency` | 3 (1 answerable, 2 refusal) | 3 |
   | `access` | 2 | 2 |
   | `unanswerable` | 2 | 2 |

6. THE test set SHALL pass every rule of the check of stage 4, Requirement 2.2, with the check as it is, `load_question_set` of `evals/question_set.py`, which the test of Requirement 5.2 runs on the real file without a model call.
7. THE record files SHALL stay as they are.

## Requirement 2: The expected sources of the new questions

**User story:** As Yuri, I want each new question to name every file that answers it, so that Recall@k and MRR count a found answer as found, and the labelling error that section 7 found does not come back.

#### Acceptance criteria

1. Each expected source of a new question SHALL be a readable file of the question that answers in full (decision `expected-sources`, A).
2. Every readable file of a new question that answers in full SHALL be an expected source of it (decision `expected-sources`, A).
3. THE new questions SHALL therefore name these files; the source files of a record line come first, in its order, and the files added after them:

   | Id | Expected sources | Change from the record file |
   | --- | --- | --- |
   | `NARROW_COMPANY_UPDATE` | `handbook/our-rituals.md` | none |
   | `NARROW_CORE_HOURS` | `handbook/our-rituals.md`, `handbook/how-we-work.md`, `handbook/getting-started.md` | two files added |
   | `NARROW_INCIDENT_FIRST_UPDATE` | `handbook/our-rituals.md` | none |
   | `NARROW_RESPONSE_TIME` | `handbook/how-we-work.md` | none |
   | `NARROW_FINANCE_APPROVAL` | `manager_playbook/fundamental-resources.md`, `manager_playbook/boundaries.md`, `manager_playbook/README.md`, `manager_playbook/hiring.md` | three files added, as the brief names them |
   | `NARROW_SCORECARD` | `manager_playbook/hiring.md` | none |
   | `TOPIC_PREBOARDING_REVIEW` | `manager_playbook/onboarding.md` | none |
   | `TOPIC_FIRST_30_DAYS` | `handbook/getting-started.md` | none |
   | `TOPIC_INTERVIEW_RUBRIC` | `manager_playbook/hiring.md` | none |
   | `TOPIC_HOME_OFFICE` | `handbook/benefits-and-perks.md` | none |
   | `TOPIC_SPOT_AWARD` | `manager_playbook/recognition.md`, `manager_playbook/README.md` | none |

4. A file that states only some key facts SHALL NOT be an expected source. `NARROW_INCIDENT_FIRST_UPDATE` keeps `handbook/our-rituals.md` alone: `handbook/how-we-work.md` (line 47), `handbook/titles-for-ops.md` (line 173) and `handbook/our-rituals.md` itself at line 73 name the severity, the owner, the working channel and the next update time of an urgent issue, but not the impact and the Webex bridge of its first update.
5. THE design SHALL give, for each new question and each of its expected sources, the lines of the file that state each key fact, read from `data/` and not from the record files.

## Requirement 3: The results of earlier runs

**User story:** As Yuri, I want the runs of the 30 questions kept apart from the runs of the 41, so that no mean mixes the two test sets and no comparison sets one against the other.

#### Acceptance criteria

1. THE results files saved before this stage, in `evals/results/` and in `evals/experiments/`, SHALL stay as they are and SHALL still be read by `eval-report`.
2. `eval-report` SHALL put a run of the 41 questions in a configuration of its own, apart from runs of the 30 questions with the same run parameters, models and collection, through its grouping of today: their fingerprints differ (stage 4, Requirement 9.1.2).
3. `uv run python -m evals.report --compare <file> <file>` on a run of each test set SHALL refuse the comparison with `cannot compare: <configuration> and <configuration> ran on different test sets`, as its code does today (stage 4, Requirement 11.3).

## Requirement 4: Cost

**User story:** As Yuri, I want to know what one eval run costs with 41 questions, so that the USD 100 OpenAI credit lasts through the comparison plan.

#### Acceptance criteria

1. One eval run of the 41 questions SHALL cost about USD 0.79 to 2.58 at the default run parameters (vector search, no rewriting, `retrieve_n` 10, `top_k` 3), and about USD 0.86 to 2.66 with the rewriting into five search queries and hybrid search, against USD 0.56 to 1.82 and 0.61 to 1.88 for the 30 questions. The figures are those of "Cost" of the stage 8 design, counted for 41 requests of query, 105 judge calls (three for each of the 35 answerable questions) and 6 refusal checks:
   - query: USD 0.0016 to 0.0046 per request at the defaults and 0.0032 to 0.0066 at the widest, `gpt-6-luna` at USD 0.10 per 1M input and USD 0.50 per 1M output tokens, `text-embedding-3-large` at USD 0.13 per 1M tokens, checked on 2026-12-01;
   - the judges and the refusal check: `gpt-6.1-terra` at `reasoning_effort = "medium"`, USD 1.00 per 1M input and USD 5.00 per 1M output tokens, checked on 2026-12-02, about USD 0.020 to 0.065 per answerable question and 0.006 to 0.021 per refusal question;
   - reasoning tokens paid as output: 200 to 1,000 per `"low"` call, 1,000 to 4,000 per `"medium"` call and per judge call; the lower end of each range uses the lower figure;
   - chunks of about 250 words at 1.3 tokens per word, three kept chunks of about 345 tokens each.
2. Each 1,000 reasoning tokens more per judge call SHALL be stated as adding about USD 0.56 to a run: 111 calls at USD 5.00 per 1M output tokens, where 78 calls added about USD 0.39.
3. THE runs measured so far spent far fewer reasoning tokens than these ranges assume. The stage 8 acceptance run of the 30 questions, `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json`, spent tokens worth about USD 0.13 at the same prices (59 `gpt-6-luna` calls, 78 `gpt-6.1-terra` calls, 30 embedding requests). If each request and each judge call spends as many tokens as there, a run of the 41 questions costs about USD 0.18; the new questions have no measured tokens of their own on this pipeline.

## Requirement 5: Tests

**User story:** As a developer, I want the tests to prove that the real test set holds the new questions and passes its check, without a model.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE test of the real test set in `tests/evals/test_question_set.py` SHALL check: 41 checked questions; `SEV_3YR` first; `RECENCY_SEV_2024`, `RECENCY_SEV_FROM_2025` and `RECENCY_PTO_1900` at lines 28 to 30; the ids of the new questions as the last eleven, in the order of Requirement 1.1, each `single_fact`; and the expected sources of `NARROW_FINANCE_APPROVAL` and `NARROW_CORE_HOURS` of Requirement 2.3. What it checks today of the recency questions and of `PROMO_REPORT_MANAGER` SHALL stay.
3. THE test of `tests/evals/test_results_file.py` that compares the fingerprint of a configuration with the SHA-256 of the real test set SHALL pass unchanged: it reads the file.
4. No other test SHALL change.
5. Test names SHALL follow "Names" in `CLAUDE.md`.

## Requirement 6: Documentation

**User story:** As whoever reads the project next, I want the README and the map to describe the test set as it now is, with what an eval run costs.

#### Acceptance criteria

1. `README.md`, "Evals", SHALL say that the test set holds 41 questions, and its list SHALL add, after the `recency` questions:
   - the 6 narrow questions, ids starting with `NARROW_`, from `evals/experiments/data/eval_questions_narrow.jsonl` (`evals/EXPERIMENTS.md`, sections 6 and 7): four on the two subjects that no other question has, `hiring_and_onboarding` and `company_culture_and_norms`, and two on topics outside the vocabulary, incidents and finance approval; `NARROW_FINANCE_APPROVAL` and `NARROW_CORE_HOURS` name every file that answers them, where their record lines name one;
   - the 5 topic questions, ids starting with `TOPIC_`, from `evals/experiments/data/eval_questions_topics.jsonl`, written from the documents for stage 9: onboarding, hiring, pay and benefits, and recognition, the subjects with the fewest questions;
   - that the two files stay as the record of where these questions came from.
2. `README.md`, the paragraph of the cost of the eval, SHALL give the figures of Requirement 4 with their conditions: the calls of query for each of the 41 questions, three judge calls per answerable question (35), one refusal check per refusal question (6), the two ranges, about USD 0.56 more per run for each 1,000 reasoning tokens more per judge call, and the measured run of the 30 questions with the estimate of Requirement 4.3. It SHALL point to "Cost" of the stage 9 design for the calculation.
3. `docs/PROJECT_MAP.md`, the row of `evals/experiments/`, SHALL say that its `data/` holds the record files of the narrow and topic questions of the test set.

## Requirement 7: Acceptance

**User story:** As Yuri, I want to see the new questions run through the real pipeline once, so that a labelling error shows before the three runs of each configuration of the comparison plan.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass.
2. THE design SHALL show, without a model call, that each expected source of Requirement 2.3 answers in full, with its lines, and that the readable files left out of it do not (Requirement 2.5).
3. On Yuri's word, since it calls OpenAI (decision `acceptance`, A): `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` runs the 41 questions once on `NovaOpsChunk` and writes its results file into `evals/experiments/results-healthy-index/`, beside the stage 8 acceptance run of the 30 questions; it keeps the one run out of `evals/results/`, which holds the configurations of the comparison plan with their three runs each. About USD 0.18 under the condition of Requirement 4.3, at most about USD 2.58 under the assumptions of Requirement 4.1.
4. THE results file of 7.3 SHALL then be compared, without a model call:
   1. on the 30 questions of today, with `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json`, the same pipeline on the same collections: the planned subjects of each search query and the expected files among the candidates and among the kept chunks. The expected result is no difference; since two embedding requests of the same text differ slightly, each difference SHALL be listed for Yuri to judge;
   2. on the new questions: for each, its planned subjects with their similarities, whether its expected files are among the candidates and among the kept chunks with their ranks, its judge scores, and where an expected file drops out when it does. The expected result is every expected file among the candidates, no leak and no failed question; each miss SHALL be listed with the file the answer cited instead, for Yuri to judge whether it is a miss of retrieval or of the label.
5. `uv run python -m evals.report --results evals/experiments/results-healthy-index` SHALL show the run as a configuration of its own, apart from the stage 8 acceptance run (Requirement 3.2).
6. `NovaOpsChunk` SHALL still hold its 388 chunks and `NovaOpsSubject` its 9 subjects; the eval writes no collection.

## Non-functional requirements

1. **Cost.** The ordinary and `weaviate` tests call no model. The one paid step of this stage is the run of Requirement 7.3, on Yuri's word.
2. **Records.** Lines 1 to 30 of the test set, the record files and every saved results file stay as they are.
3. **No code change.** The check of the test set, the eval and `eval-report` are not changed; the new questions pass the rules they check today.
4. **Access.** Every expected source of a question is a readable file of its access level; the eval's access check runs on the new questions as on the others.
5. **Secrets.** Nothing in this stage reads, prints or copies `.env`.
