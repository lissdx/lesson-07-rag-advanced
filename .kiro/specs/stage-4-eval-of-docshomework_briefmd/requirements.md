# Requirements: Stage 4, Eval

## Introduction

Stage 4 of [`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages": the eval. The command `eval` runs the query pipeline of stage 3 over the labelled test set with one set of run parameters, scores every answer, and saves each run in a results file. The command `eval-report` reads the saved results files and prints the tables and comparisons, without a new run. With the two, exercises 2 to 4 are measured: a baseline, one lever at a time, hybrid against vector search, rewriting on against off. `evals/RESULTS.md` states what paid off.

The brief decides in "Already decided": the test set and its `recency` questions; one query pipeline per question, where a failed model call stops only that question; three runs per configuration, with the mean and the spread; the repairs counted apart, and each comparison made again on the questions without a repair; `NovaOpsChunk` as the production collection, which is read only, and a new collection of its own for every ingest of an experiment, kept after it; the parameter `--weaviate-collection` of `migrate`, `ingest`, `doctor` and the eval; another chunking compared on a new collection of its own against `NovaOpsChunk`, and a results file that names the collection it was measured on; Recall@k and MRR at two points, counted by files, with the point where each expected file drops out. Its "Structure" decides that the eval, in `evals/`, builds the pipeline with `create_query_pipeline` and its own feeder and collector, that one run saves one JSON file in `evals/results/`, that a question with `expect_refusal` gets our own refusal check and every other question the three judges and Recall@k/MRR, and that the tables and comparisons, `evals/RESULTS.md` among them, are read from these files.

This stage builds on what stages 1 to 3 left: the settings module; `ChunkDatabase` and the collection definition; the collection `NovaOpsChunk`, which ingest filled with 388 chunks of 32 documents, chunked `fixed_size`; and query: `check_query_request`, `create_question_message`, `create_query_strategies`, `create_query_pipeline` and the final message, `CitedAnswerMessage`. It changes neither the handlers of query nor its final message, nor the collection definition. It changes `migrate`, `ingest`, `doctor` and query only where the collections of Requirement 4 need it: the parameter `--weaviate-collection` and the messages that say what to run.

It settles three open items of the brief: the judges' models (Requirement 12), the eval command (Requirements 1 and 11) and the refusal check (Requirement 7). The fourth, the stability of the tags, stays open: the brief decides it after Yuri has studied how the tagging attaches the subjects, not in stage 4.

### Scope

In scope:

- the commands `eval` and `eval-report`, in `evals/`: the eval's feeder and collector, the three judges and the refusal check with their strategies, the metrics, the access check, the results file, the summary and the tables;
- the collections of Requirement 4: the parameter `--weaviate-collection` of `migrate`, `ingest`, `doctor` and the eval, its guards, and the messages of `migrate`, `ingest`, `doctor` and query that say what to run;
- the field `updated` and the `recency` questions in the test set;
- the new keys of `[evals.*]` and the empty tables `[migrate.defaults]` and `[doctor.defaults]` in `settings.toml`, which make `migrate` and `doctor` components of `apply_parameters` (Requirement 4.2), with the settings module and its tests updated by the `settings-from-toml` skill;
- the tests of all of the above;
- the comparison plan, run on Yuri's word, and `evals/RESULTS.md`;
- `docs/PROJECT_MAP.md` and the sections "Development" and "Evals" of `README.md`, brought up to date.

Out of scope:

- any other change to query, ingest, `migrate`, `doctor` or the collection definition. A lever the eval shows to be needed, such as a fix of issue #1 of the stage 3 acceptance (`PROMO_REPORT_MANAGER`: `manager_playbook/promotion.md` is not among the candidates), is reported in `evals/RESULTS.md`, not built;
- a parameter `--weaviate-collection` of query: query reads the production collection;
- judges on the answers of `uv run query`: the judges run only in the eval;
- checking the judges against labels written by a person;
- a record of the ingest kept with the collection (stage 2 left it out), and any snapshot of a collection or new read operation of the db module: a results file names the collection it was measured on;
- the stability of the tags between ingests (brief, "Open");
- deleting the collections of experiments: they are kept;
- prices as keys of `settings.toml` and a cost in USD computed by the code: the results record the tokens, and `evals/RESULTS.md` computes the cost from them;
- a cache of answers or scores between runs;
- an HTTP server.

## Glossary

- **Eval**: the command `eval`, run by `uv run python -m evals.main` (Requirement 1).
- **Eval report**: the command `eval-report`, run by `uv run python -m evals.report` (Requirement 11).
- **Production collection**: the collection named by `collection` of `[weaviate]`, `NovaOpsChunk`; read only (Requirement 4.1).
- **Experiment collection**: a collection of its own that the ingest of an experiment writes, kept after the experiment (Requirement 4.5).
- **Measured collection**: the collection a run of the eval reads: the one given with `--weaviate-collection`, or the production collection.
- **Test set**: the file named by `questions` of `[evals.defaults]`, `evals/eval_questions.jsonl` (Requirement 2).
- **Question**: one line of the test set.
- **Answerable question**: a question with `expect_refusal` false; it has expected sources and key facts.
- **Refusal question**: a question with `expect_refusal` true; the right answer says that the documents do not answer it.
- **Expected source**: a file of `expected_source` of a question, written `<corpus>/<file>`.
- **Run**: one pass of the eval over every question of the test set with one set of run parameters; it saves one results file.
- **Configuration**: the run parameters; the model of each query step and its reasoning effort when the step takes one; the model and the reasoning effort of each judge and of the refusal check; the measured collection and the test set of a run. Runs with the same configuration are its repeats.
- **Candidate files**: the files of the candidates of all search queries of a question, each at its best rank (Requirement 5.1).
- **Kept files**: the files of the kept chunks, in the reranker's order (Requirement 5.1).
- **Drop-out point**: the step after which an expected source is no longer there: the search, the reranker or the answer (Requirement 5.3).
- **Judge**: one of the three LLM checks of an answer: faithfulness, context relevance and completeness (Requirement 6).
- **Refusal check**: the LLM check of the answer to a refusal question (Requirement 7).
- **Missing score**: a judge or a refusal check that gave no score for a question, with the reason (Requirement 6.5).
- **Failed question**: a question whose query pipeline stopped (Requirement 3.4).
- **Leak**: a candidate or a kept chunk whose `audience` is not one of the groups of the question's access level (Requirement 8).
- **Repair**: a repair of the rewriting or of the reranking that the final message records (stage 3, Requirements 4.4, 9.3 and 9.5).
- **Subject filter retry**: the search again without the subject filter that the final message records (stage 3, Requirement 8.5).
- **Results file**: the JSON file one run saves (Requirement 9).
- **Access level**, **groups of an access level**, **original question**, **search query**, **planned subjects**, **recency range**, **candidate**, **kept chunk**, **citation**, **source**, **run parameters**, **final message**: as in the stage 3 requirements.
- **Collection**, **collection state**, **collection check**, **db module**, **settings module**: as in the stage 1 requirements.
- **Model call**: a request to the OpenAI API.

## Requirement 1: The command `eval`

**User story:** As a developer, I want one command that runs the whole test set with the run parameters I choose, so that each configuration of exercises 2 to 4 is measured the same way.

#### Acceptance criteria

1. `uv run python -m evals.main` SHALL run the test set `runs` times with one set of run parameters on the measured collection, every question in each run, and save one results file per run. The command is run from the root of the repository and is not in `[project.scripts]` (Requirement 13.1).
2. THE eval SHALL take these parameters, each named like its key in `settings.toml`, as ingest does: the run parameters of `[query.defaults]` (`--search`, `--rewriting`, `--rewriting-max-queries`, `--planner-max-subjects`, `--retrieve-n`, `--top-k`); the keys of `[evals.defaults]` (`--questions`, the test set; `--results`, the folder of the results files; `--runs`, the number of runs, 3 by default); and `--weaviate-collection`, the measured collection (Requirement 4.2). A parameter left out keeps its value from `settings.toml`; the given ones are applied by `apply_parameters` of the settings module. `uv run python -m evals.main --help` lists them.
3. WHEN a parameter's value is not valid, THE eval SHALL report the settings module's error message and exit with a non-zero code, before any model call. THE settings module SHALL refuse a `runs` below 1.
4. WHEN the settings cannot be loaded, THE eval SHALL report the settings module's error message and exit with a non-zero code.
5. THE eval SHALL load the secrets with `load_secrets` of the settings module; WHEN a secret is missing, it SHALL report its name, never a value, and exit with a non-zero code, before any model call.
6. Before any model call, THE eval SHALL take the state of the measured collection from the db module's collection check. WHEN the state is not `matching`, or the collection holds no chunk, it SHALL report it with the collection's name and what to run for that collection (Requirement 4.7), and exit with a non-zero code.
7. WHEN the test set breaks a rule of Requirement 2.2, THE eval SHALL report every problem, each with its line number and the question's id when it has one, and exit with a non-zero code, before any model call.
8. WHEN Weaviate does not answer, THE eval SHALL report the protocol, host and port it tried, say to run `make weaviate-up`, and exit with a non-zero code. WHEN Weaviate stops answering during a run, the run stops and saves no results file; the results files of the runs that finished before it stay.
9. After each run, THE eval SHALL print the run's summary (Requirement 10). WHEN every run has finished, it SHALL exit with code 0, also when some questions failed (Requirement 3.4); WHEN any run found a leak, it SHALL exit with a non-zero code after it saved the results files (Requirement 8.3).
10. Errors SHALL go to standard error, the summaries to standard output; neither shows the value of a secret.

## Requirement 2: The test set

**User story:** As Yuri, I want the test set checked before any money is spent, and questions that measure the recency filter, so that each question measures what its labels say.

#### Acceptance criteria

1. THE test set SHALL hold one JSON object per line, with these fields:

   | Field | Holds |
   | --- | --- |
   | `id` | the question's name, unique in the test set |
   | `access_level` | who asks, a key of `[access]` |
   | `question` | the original question |
   | `expect_refusal` | true when the right answer says that the documents do not answer |
   | `key_facts` | what a complete answer states, for the completeness judge |
   | `expected_source` | every file that answers the question, `<corpus>/<file>` |
   | `category` | `single_fact`, `cross_source`, `access`, `unanswerable` or `recency` |
   | `updated` | only on a `recency` question: the recency range of its request, as a request's `updated` (stage 3, Requirement 6) |

2. THE eval SHALL check these rules, before any model call:
   1. each line is a JSON object with the fields of 2.1 and no others; `updated` is on every `recency` question and on no other;
   2. every `id` is a text that is not empty and is not repeated;
   3. `access_level` is a key of `[access]`;
   4. a refusal question has an empty `expected_source` and empty `key_facts`, and its category is `access`, `unanswerable` or `recency`;
   5. an answerable question has at least one expected source and at least one key fact, and its category is `single_fact`, `cross_source` or `recency`;
   6. every expected source names a file `<corpus>/<file>` that exists in the folder `source` of `[ingest.defaults]`, `data/`;
   7. the request the eval builds from the question (Requirement 3.1) passes `check_query_request` of query.
3. THE eval SHALL count an answerable question as found in a list when any of its expected sources is in the list, for `single_fact` and `recency`, and when all of them are, for `cross_source`.
4. THIS stage SHALL add `recency` questions to the test set, at least one of each kind:
   1. a range that holds the expected source: an answerable question;
   2. a range that leaves out the expected source of a question while no document in the range that the access level may read answers it: a refusal question;
   3. a range that holds no document, such as the year 1900: a refusal question.

   THE dates SHALL be checked against the `last_updated` of the documents in `data/`; for the second kind, the documents in the range SHALL be read to confirm that none answers the question.
5. THE 27 questions of the test set SHALL stay as they are.

## Requirement 3: One run

**User story:** As a developer, I want each question answered by the same pipeline that answers a user, so that the eval measures what query does.

#### Acceptance criteria

1. For each question, in the order of the test set, THE eval SHALL build a request with the question's `id`, `question`, `access_level` and, when the question has it, `updated`, and with the run parameters of the run; it checks the request with `check_query_request` and turns it into the first message with `create_question_message`, as query does (stage 3, Requirement 1.5).
2. For each question, THE eval SHALL build the pipeline with `create_query_pipeline`, with the strategies of `create_query_strategies`, its own feeder, which yields the message of that question, and its own collector, which returns the final message. The processors are those of query; the final message is the one from which query prints its report (stage 3, Requirement 11.6).
3. One run SHALL have one set of run parameters and one measured collection.
4. WHEN a step of a question's pipeline fails, a model call after the retries of the OpenAI client among them, THE eval SHALL record the question as failed, with the step and the error's message, and go on with the next question. A failed question gets no metric, no judge and no refusal check; the summary and the eval report count the failed questions apart. WHEN Weaviate stops answering, Requirement 1.8 applies instead.
5. THE answer to a question SHALL be the one that query gives to the same request with the same run parameters: the eval adds nothing to the pipeline and takes nothing from it.

## Requirement 4: Collections

**User story:** As Yuri, I want the production collection kept read only and every experiment in a collection of its own, so that no experiment changes what a user reads, and a collection of an experiment can be measured again without a new ingest.

#### Acceptance criteria

1. THE production collection SHALL be the collection named by `collection` of `[weaviate]`, `NovaOpsChunk`. It is read only: query, the eval and the doctor read it, and nothing wipes it, adds to it or changes it. The eval may measure it.
2. `migrate`, `ingest`, `doctor` and the eval SHALL take the collection with the parameter `--weaviate-collection <name>`, applied by `apply_parameters` as `weaviate_collection`. Without it, `migrate`, `doctor` and the eval use the production collection.
3. `ingest` and `migrate --recreate` SHALL require `--weaviate-collection`: without it, they report that the parameter is required, change nothing and exit with a non-zero code, before Weaviate is reached and before any model call, so that nothing writes or deletes a collection that nobody named.
4. WHEN `ingest` or `migrate --recreate` names the production collection, it SHALL first ask "This is the production collection NovaOpsChunk. Are you sure? (yes/no)", before it changes anything and before any model call, and go on only after the answer `yes`. WHEN the answer is anything else, or there is no terminal to answer, it SHALL change nothing and exit with a non-zero code.
5. Every ingest of an experiment SHALL write a new collection of its own: `uv run migrate --weaviate-collection <name>` creates it from the collection definition, as `migrate` creates a missing collection (stage 1, Requirement 4), and `uv run ingest --weaviate-collection <name>` fills it. The collection is kept when the experiment ends, so that later runs of the eval read it without a new ingest. An ingest into it again replaces its chunks, as stage 2 built ingest. Its subjects are its own: ingest tags every document anew (stage 2, Requirement 3.2).
6. THE eval SHALL never wipe a collection, add to it or change it.
7. `migrate`, `ingest`, `doctor`, query and the eval SHALL say what to run for the collection they worked on: for a missing collection other than the production collection, `uv run migrate --weaviate-collection <name>` instead of `make migrate`; for a differing one, the note of `migrate` with `--weaviate-collection <name>`; for an empty one, `uv run ingest --weaviate-collection <name>`. `migrate`, `ingest`, `doctor` and the eval name the collection in their output.
8. THE results file of each run SHALL name its measured collection and the number of chunks it held (Requirement 9.2).

## Requirement 5: Recall@k, MRR and the drop-out point

**User story:** As Yuri, I want Recall@k and MRR after the search and after the reranker, and the step where each expected file is lost, so that I can see which step a lever helped or hurt.

#### Acceptance criteria

1. For each answerable question that did not fail, THE eval SHALL compute Recall@k and MRR on two lists of files:
   1. the candidate files: for each search query, the files of its candidates in the order of their first chunk, a file's rank being its place in that order; across the search queries, each file at its best rank. Its k is `retrieve_n`;
   2. the kept files: the files of the kept chunks in the order of their first chunk in the reranker's order. Its k is `top_k`.
2. Recall@k of a question on a list SHALL be 1 when the question is found in the list (Requirement 2.3), and 0 otherwise. MRR SHALL be 1 divided by the rank of the expected source with the best rank in the list, and 0 when no expected source is in it. A file counts once, however many of its chunks the list holds.
3. For each expected source of the question, THE eval SHALL record its drop-out point: `search` when it is not among the candidate files; `reranker` when it is a candidate file but not a kept file; `answer` when it is a kept file that the answer does not cite as a source; and `cited` when the answer cites it.
4. THE results SHALL record for each question that did not fail what query found: the search queries; for each search query its planned subjects, or that it was searched without the subject filter and why, its subject filter retry, and its candidates with their rank, `source`, `audience` and `last_updated`; the kept chunks with their `source` and text; and the repairs.
5. For each run, THE eval SHALL compute the mean of Recall@k and of MRR on each list over the answerable questions that did not fail, overall and per category.

## Requirement 6: The judges

**User story:** As Yuri, I want three LLM judges to score each answer, so that exercise 2 measures the answer as well as the search.

#### Acceptance criteria

1. For each answerable question that did not fail, THE eval SHALL run three judges, each with one model call:
   1. **faithfulness**: given the answer and the kept chunks, each with its source; it returns each claim of the answer and whether the kept chunks support it. Its score is the share of claims that are supported; an answer with no claim scores 1;
   2. **context relevance**: given the original question and the kept chunks; it returns for each kept chunk whether it helps answer the question. Its score is the share of kept chunks that help. WHEN there is no kept chunk, the score is 0 and no model call is made;
   3. **completeness**: given the original question, the answer and the question's key facts; it returns for each key fact whether the answer states it. Its score is the share of key facts that the answer states.
2. Each judge call SHALL ask for structured output. A judge that returns a verdict per kept chunk or per key fact names it by an id that the schema lists as an enum, as the reranker names its candidates (stage 3, Requirement 9.2).
3. THE score SHALL be computed by code from the verdicts, so that every score lies between 0 and 1.
4. THE results SHALL record each judge's verdicts: the claims that are not supported, the kept chunks that do not help, and the key facts that the answer does not state.
5. WHEN a judge's model call fails, or its answer gives no verdict that the schema reads (a refusal), or leaves a kept chunk or a key fact without a verdict, THE judge's score SHALL be missing for that question, with the reason; a repeated verdict for one id keeps the first. The other judges and the metrics of the question stay. Means leave missing scores out, and the summary and the eval report count them apart.
6. THE judges SHALL run only in the eval; the answer of `uv run query` never waits for them.

## Requirement 7: The refusal check

**User story:** As Yuri, I want the eval to decide whether the answer to a refusal question refuses, without a list of words, so that the access, unanswerable and recency questions are scored.

#### Acceptance criteria

1. For each refusal question that did not fail, THE refusal check SHALL make one model call, given the original question and the answer, which returns whether the answer declines to answer, saying that the documents do not answer the question, and one sentence why.
2. THE question SHALL count as refused when the refusal check says so. No list of words decides it.
3. THE results SHALL record, beside the verdict, the sources the answer cites; the summary and the eval report count the refused answers that cite a source.
4. WHEN the model call fails, or its answer gives no verdict that the schema reads, THE refusal check's score SHALL be missing, as Requirement 6.5 says.

## Requirement 8: The access check

**User story:** As Yuri, I want every run to prove that no chunk outside the asker's groups reached the reranker or the answer, so that the rule of exercise 1 is checked on every question.

#### Acceptance criteria

1. For each question that did not fail, THE eval SHALL check in code, without a model call, that every candidate of every search query and every kept chunk has an `audience` that is one of the groups of the question's access level.
2. Each other chunk SHALL be a leak; THE results SHALL record it with the question, the chunk's `source` and `audience`, and whether it was a candidate or a kept chunk.
3. THE summary SHALL show the number of leaks of the run, `0` when there is none. A leak stops no run; the eval exits with a non-zero code at its end (Requirement 1.9).

## Requirement 9: The results file

**User story:** As Yuri, I want everything a run measured in one file, so that every table and every number of `evals/RESULTS.md` can be read from the files, without a new run.

#### Acceptance criteria

1. Each run SHALL save one JSON file in the folder `results` of `[evals.defaults]`, `evals/results/`, named by the UTC time at which the run started; the file is written once, when the run ends.
2. THE results file SHALL hold:
   1. the run's start and end time;
   2. the configuration, taken from the settings of the run and never from a message of the pipeline: the run parameters; the model of each query step, with its reasoning effort when the step takes one; the model and the reasoning effort of each judge and of the refusal check; the path of the test set and a fingerprint of its content; and the name of the measured collection with the number of chunks it held (Requirement 4.8);
   3. for each model, the number of its calls and the input, output and reasoning tokens that OpenAI reported for them in this run;
   4. for each question: its `id`, `category`, `access_level`, `expect_refusal` and recency range; whether it failed, and when it did, the step and the error's message; what query found (Requirement 5.4); the answer and its citations, sorted into sources and unknown citations; Recall@k and MRR on both lists and the drop-out point of each expected source (Requirement 5); the verdicts and scores of the judges (Requirement 6) or of the refusal check (Requirement 7), or the reason of each missing score; and its leaks (Requirement 8).
3. THE eval report SHALL need nothing but the results files to print its tables.

## Requirement 10: The summary of a run

**User story:** As a person or an agent reading the terminal, I want a short plain report after each run, so that I see at once whether the run went well.

#### Acceptance criteria

1. After each run, THE eval SHALL print a summary in plain text, with a label ending in a colon before each value, the values of one block starting in the same column, and no JSON; it needs no library beyond Python's standard library.
2. THE summary SHALL give: the path of the results file; the configuration (the run parameters, the measured collection with its number of chunks, and the test set); the number of questions, answered and failed; overall and per category, the mean Recall@k and MRR on the candidate files and on the kept files, and the mean score of each judge; the refusal questions refused, of how many, and the refused answers that cite a source; the leaks; the questions with a repair; the subject filter retries; the missing scores; and the tokens of each model.

## Requirement 11: The command `eval-report`

**User story:** As Yuri, I want the tables and comparisons read from the saved results files, so that `evals/RESULTS.md` is written without a new run, and each of its numbers can be traced to its files.

#### Acceptance criteria

1. `uv run python -m evals.report` SHALL read the results files of the folder `results` of `[evals.defaults]`, or of the folder given with `--results`; it makes no model call, does not connect to Weaviate and writes no file. It is run from the root of the repository, as the eval is (Requirement 13.1).
2. THE eval report SHALL group the runs into configurations and print, for each configuration: the results files of its runs; and for each metric the mean over its runs and the spread, the lowest and the highest run, overall and per category. The metrics are: Recall@k and MRR on the candidate files and on the kept files; the score of each judge; the refusal questions refused; the leaks; the failed questions; the missing scores; the questions with a repair; the subject filter retries; the drop-out points, counted per step; and the tokens of each model.
3. `uv run python -m evals.report --compare <results file> <results file>` SHALL compare the two configurations to which the two files belong. It prints what differs between them (run parameters, the model or the reasoning effort of a query step, of a judge or of the refusal check, measured collection, test set) and, for each metric, the mean and the spread of each and the difference of the means: on all questions, and again on the questions that had no repair in any run of either configuration. It also lists, per category, the questions whose Recall@k or judge scores differ between the two, so that a change can be traced to a kind of question, such as an exact term (exercise 3). WHEN the two configurations ran on different test sets, it SHALL refuse the comparison and say why. WHEN they were measured on different collections, it SHALL say that each collection has the subjects that its own ingest tagged, so that a difference may come from the subjects as well as from the chunking (brief, "Already decided").
4. For each configuration, THE eval report SHALL list the questions on which Recall@k on the kept files and context relevance disagree: the question is found in the kept files and its context relevance is below 0.5, or it is not found and its context relevance is 0.5 or above (exercise 2).
5. THE eval report SHALL print Markdown tables, so that `evals/RESULTS.md` takes them as they are printed; it needs no library beyond Python's standard library.

## Requirement 12: Models, settings and cost

**User story:** As Yuri, I want to know which models judge the answers and what a run and the whole comparison plan cost, so that the USD 100 OpenAI credit lasts.

#### Acceptance criteria

1. THE design SHALL choose the OpenAI model of each judge and of the refusal check, each checked on OpenAI's deprecations page and on its model page, with its price checked on OpenAI's site on the day of the choice; `settings.toml` SHALL name each model with that price and date in a comment, as `[query.answering]` does.
2. THE model, its reasoning effort when the model takes one, and the instructions of each judge and of the refusal check SHALL be keys of `settings.toml`, in a table of `[evals.*]` per judge and one for the refusal check.
3. `[evals.defaults]` SHALL gain `runs`, 3.
4. THE design SHALL state, with its conditions (the model calls, the tokens sent to each model, the reasoning tokens paid as output given as a range, and the prices used): the cost of one run at the default run parameters and with `rewriting` on and `search` `hybrid`, from the stage 3 design's "Cost of one request" and the calls of the judges; and the cost of the comparison plan of Requirement 14, its one ingest among them.
5. THE eval SHALL call OpenAI only through the strategies of query, of the judges and of the refusal check: per answerable question at most three judge calls, per refusal question one refusal check call, and the calls of query (stage 3, Requirement 12.4).
6. WHEN this stage adds or changes a key of `settings.toml`, THE settings module and its tests SHALL be updated by the `settings-from-toml` skill in the same change, and `uv run pytest` SHALL pass, the test that loads the real `settings.toml` among them.

## Requirement 13: Structure

**User story:** As a developer, I want the eval laid out like ingest and query, so that each part is tested alone and the eval measures the pipeline that answers a user.

#### Acceptance criteria

1. THE code of the eval SHALL live in the folder `evals/` at the root of the repository, as `docs/PROJECT_MAP.md` and the brief say, beside the test set, the results files in `evals/results/` and `evals/RESULTS.md`; it imports the package `rag_advanced`. Its two commands SHALL be run as modules from the root, `uv run python -m evals.main` and `uv run python -m evals.report`, outside `[project.scripts]`. THE tests SHALL reach the eval code through the `pythonpath` of the pytest settings in `pyproject.toml`. `evals/CLAUDE.md` SHALL import `src/CLAUDE.md`, as `tests/CLAUDE.md` does, so that the code rules hold for the eval code.
2. THE feeder and the collector of the eval SHALL be yapypl handlers, each in the folder of its role in a module named after it, as in query.
3. Each judge and the refusal check SHALL hold a strategy: the strategy's interface, its factory and one module per implementation (here the OpenAI one), as the steps of query do; a test replaces it with a stub.
4. Recall@k, MRR, the drop-out points, the access check and the scores from the verdicts SHALL be code that calls no model.
5. THE eval SHALL reach Weaviate only through the db module, and SHALL use only the public names of yapypl (`from yapypl import ...`).

## Requirement 14: The comparison plan and `evals/RESULTS.md`

**User story:** As Yuri, I want the comparisons of exercises 2 to 4 run on the real collection and written up, so that the homework names, with numbers, the lever that paid off.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass and `make doctor` reports `ready`, THE plan SHALL run on Yuri's word, one step at a time, each step with its cost stated before it runs:
   1. the `integration` tests of the judges and of the refusal check;
   2. the baseline: three runs at the default run parameters, on the production collection `NovaOpsChunk`;
   3. one lever at a time against the baseline, on `NovaOpsChunk`, three runs each: `retrieve_n`, `top_k` and `planner_max_subjects`, each at one other value that the design chooses;
   4. exercise 3: `search` `hybrid`; exercise 4: `rewriting` on; three runs each, on `NovaOpsChunk`, everything else as the baseline;
   5. chunking: `uv run migrate --weaviate-collection <name>` and `uv run ingest --weaviate-collection <name> --strategy sentence_packing` into an experiment collection of its own, whose name the design chooses; then three runs at the default run parameters on it, with `--weaviate-collection <name>`, against the baseline on `NovaOpsChunk`. There is no control ingest; the collection is kept.
2. THE `evals/RESULTS.md` SHALL be written from the output of `uv run python -m evals.report` on the saved results files, and SHALL name the results files and the measured collection of each configuration. It SHALL state: the baseline; each lever against the baseline, and the lever that paid off, or that none did; hybrid against vector by kind of question, the exact term of `L6_O4_MEETING` among them; rewriting on against off on context relevance and completeness, above all on the `cross_source` questions; where Recall@k/MRR and context relevance agree and where they disagree; for the chunking, that the experiment collection has the subjects its own ingest tagged, so that its difference from the baseline may come from the subjects as well as from the chunking; the refusals per category; the leaks; the repairs and the subject filter retries; what the eval shows for issue #1 (`PROMO_REPORT_MANAGER`); and the tokens of the plan with the cost they come to at the prices of `settings.toml`.
3. A lever that did not help SHALL be reported as such; it is an honest result (brief, "What the course asks").
4. Each run and the ingest of the plan call OpenAI and cost what the design states, under its conditions.
5. No step of the plan SHALL write into, wipe or change `NovaOpsChunk`.

## Requirement 15: Tests

**User story:** As a developer, I want tests that prove the metrics, the judges' scores and the reports without spending money.

#### Acceptance criteria

1. WHEN `uv run pytest` runs, THE tests SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model; the strategies of query, of the judges and of the refusal check are replaced by stubs, and `ChunkDatabase` by a stub.
2. THE tests of `uv run pytest` SHALL cover: `--weaviate-collection` of `migrate`, `ingest`, `doctor` and the eval, the collection each of them uses without it, `ingest` and `migrate --recreate` refused without it, each before Weaviate is reached, the confirmation of Requirement 4.4 for `ingest` and `migrate --recreate` on the production collection, where `yes` goes on and any other answer, and no terminal to answer, change nothing and exit with a non-zero code, and what each command says to run for a collection other than the production collection, query's message for an empty collection among them; each parameter of `eval` and a value that is not valid; each rule of the test set, passing and failing; the `recency` questions as requests, with their `updated`; each collection state and an empty collection, before any model call; a question whose step fails, recorded with its step, and the next question run; Weaviate lost during a run, which saves no results file for it; Recall@k and MRR on both lists from fixed final messages: a file found by two search queries at different ranks, a file with several chunks counted once, `single_fact` found by any file, `cross_source` only by all, no candidate; each drop-out point; each judge's score from fixed verdicts, no kept chunk, an answer with no claim, and each answer that leaves a score missing; the refusal check, with a refused answer that cites a source; a leak found in a crafted final message and the exit code it brings; the content of a results file; the summary; and the eval report: the grouping of runs into configurations, the mean and the spread, a comparison on all questions and on the questions without a repair, the refusal of a comparison over different test sets, the note on a comparison over different collections, and the list of disagreements; the whole eval with stubs over a small test set, down to its results file.
3. Tests that call OpenAI SHALL carry the marker `integration`: one call of each OpenAI strategy of the judges and of the refusal check. They run only on Yuri's word (`uv run pytest -m integration`).
4. THIS stage SHALL add no test with the marker `weaviate`: the eval reads a collection through the operations of stage 3, which their `weaviate` tests cover, and `--weaviate-collection` changes only the name that `ChunkDatabase` is given. `uv run pytest -m weaviate` still passes, and no test touches `NovaOpsChunk`.
5. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 16: Documentation

**User story:** As whoever reads the project next, I want the map and the README to match what this stage adds.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL list, in the same change, every place this stage adds, and SHALL remove from "Decided but not yet created" every place this stage creates.
2. THE "Development" section of `README.md` SHALL give `uv run python -m evals.main` with its parameters, that it calls OpenAI, and what one run costs with its conditions; `uv run python -m evals.report` with `--compare`; and `--weaviate-collection` of `migrate`, `ingest`, `doctor` and the eval: required for `ingest` and `migrate --recreate`, the production collection read only, and an experiment in a collection of its own, created by `migrate` before its ingest.
3. THE "Evals" section of `README.md` SHALL give the number of questions after this stage, the category `recency` and the field `updated`.
