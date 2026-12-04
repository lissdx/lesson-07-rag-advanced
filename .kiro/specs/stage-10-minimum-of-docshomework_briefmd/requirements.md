# Requirements: Stage 10, Planner minimum

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages", item 10: "The vector planner follows the rule of the vector tagging with levers of its own: the subjects within the sector Δ of the best subject, filled up to at least `planner_min_subjects` in the order of similarity, at most `planner_max_subjects`. `planner_min_subjects`, 3 by default as `tagging_min_subjects`, is a key of `[query.defaults]`, a parameter of a request and of the eval; a minimum above a numeric `planner_max_subjects` is refused. Stage 8 built the planner without a minimum, so a search query could keep one subject: `TOPIC_HOME_OFFICE` kept `devices_security_and_systems` alone, and the subject filter dropped `handbook/benefits-and-perks.md` (issue #2)."

The brief's "Already decided", the row of the levers, adds `planner_min_subjects`, "the minimum number of subjects of a search query, 3 by default", beside `planner_max_subjects` and `planner_sector`.

Today the vector planner of stage 8 keeps the sector around the best subject, at most `planner_max_subjects`, with no minimum (stage 8, Requirement 2.4). The stage 9 acceptance run, [`evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json`](../../../evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json), ran the 41 questions once on `NovaOpsChunk` with the defaults, one search query per question. Its planner kept one subject for 28 questions, two for 7, and three to five for 6. For `TOPIC_HOME_OFFICE` ("I work remotely. How much can I get for my home office setup?") it kept `devices_security_and_systems` alone, at similarity 0.24. The ten candidates came from `handbook/managing-work-devices.md`, `handbook/getting-started.md`, `handbook/how-we-work.md` and `handbook/moonlighting.md`; `handbook/benefits-and-perks.md`, the expected source, dropped out at the search. Recall was 0 and completeness 0 (none of the 4 key facts).

The minimum is the rule that the experiments measured on the document side: "sector, at least 3" cut no expected file offline ([`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 6), and `ingest chunks` tags each document so since stage 7. On the query side it has not been measured: the planner of section 7 and of stage 8 has no minimum. The value 3, like Δ = 0.04, was tuned on the test set itself (section 8). The acceptance of this stage measures it (Requirement 8).

The vector tagging of ingest and the vector planner of query keep their own rules, each in its own module, because the rule of query may change apart from the rule of ingest (stage 8 design, decision D1). This stage gives the planner's rule a minimum of its own; the rule of the tagging stays as it is.

### Scope

In scope:

- the minimum in the rule of the vector planner;
- `planner_min_subjects` in `[query.defaults]`, a run parameter of a request and of the eval, with the settings module and its tests through the `settings-from-toml` skill;
- the refusal of a minimum above a numeric `planner_max_subjects`;
- `planner_min_subjects` in the description of the run of the final message and in the configuration of a results file;
- the tests of all of the above;
- `README.md` and `docs/PROJECT_MAP.md`, brought up to date, and the docstrings that describe the rule of the planner;
- the acceptance, with one paid eval run on Yuri's word (decision `acceptance`).

Out of scope:

- `ingest chunks`, the vector tagging, its rule, its levers and its tests;
- the name of the planning step, which stays `vector: <subject collection>, sector <Δ>` (decision `planner-name`);
- the form of the report of query and of the results file: the `subjects:` line and the planned subjects with their similarities stay as stage 8 built them, with more subjects in them;
- the query embedding, the retrieval with its search again without the subject filter, the reranking, the answering and the citation, which work as today;
- the cost of a request and of an eval run, which this stage does not change (Requirement 5);
- the comparison plan of stage 4: its run of the narrowest planner, `uv run python -m evals.main --planner-max-subjects 1` (stage 4 design, D13), is refused after this stage at the default minimum (Requirement 3.3). The stage 4 design stays as the record; the README says how the narrowest planner runs now (Requirement 7.1);
- the test set, `evals/RESULTS.md`, `evals/EXPERIMENTS.md` and `docs/ENGINEERING_CASE_STUDY.md`;
- a refill of any collection: the planner reads `NovaOpsSubject` and `NovaOpsChunk` as they are;
- `docs/HOMEWORK_BRIEF.md`, and the requirements, designs and tasks of stages 1 to 9, which stay as the record of what was built;
- any model call, apart from the paid acceptance step of Requirement 8.4, which runs only on Yuri's word.

## Glossary

- **Subject collection**, **subject definition**, **chunk collection**, **production collections**, **collection check**: as in the requirements of stages 5 to 8.
- **Search query**, **query vector**, **similarity**, **best subject**, **sector**, **Δ** (`planner_sector`, 0.04 by default), **vector planner**: as in stage 8.
- **Minimum**: the setting `planner_min_subjects`, 3 by default.
- **`planner_max_subjects`**: as in stage 8: `"all"`, every subject the subject collection holds; or a whole number of 1 or more.
- **Ranked subjects** of a search query: every subject that the search of the subject collection returned for its query vector, in the order of similarity, the highest first, subjects of equal similarity in the order of their names.
- **Planned subjects** of a search query: the sector, when it holds at least the minimum; otherwise the first minimum ranked subjects; every ranked subject, when the search returned fewer than the minimum; then cut to the first `planner_max_subjects`. A numeric `planner_max_subjects` is never below the minimum (Requirement 3), so the cut never leaves fewer than the minimum.
- **Planner of stage 8**: the vector planner without a minimum, which kept the sector cut to `planner_max_subjects`.

## Requirement 1: The minimum of the planner

**User story:** As Yuri, I want each search query to keep at least `planner_min_subjects` subjects, so that a search query whose sector holds one narrow subject does not lose the file that answers it, as `TOPIC_HOME_OFFICE` lost `handbook/benefits-and-perks.md`.

#### Acceptance criteria

1. THE planned subjects of each search query SHALL follow the glossary: the sector; filled up to the minimum with the ranked subjects of the highest similarity when the sector holds fewer; every ranked subject when the search returned fewer than the minimum; then cut to the first `planner_max_subjects`.
2. THE planned subjects SHALL keep the order of the ranked subjects. WHEN subjects of equal similarity stand at the place where the filling stops, the filling SHALL take them in the order of their names. A subject whose similarity equals the best similarity minus Δ SHALL be in the sector, as in stage 8.
3. THE rule SHALL be the rule of the vector tagging of stage 7 (its Requirement 2.3: the sector, filled up to the minimum, every subject when the collection holds fewer), with the planner's own levers, and the cut to `planner_max_subjects` that the tagging does not have. WITH `planner_min_subjects = 1`, THE planned subjects SHALL be those of the planner of stage 8, since the sector always holds the best subject.
4. THE subject filter SHALL still fail open: WHEN the search of the subject collection returns no subject, the search query SHALL be searched without the subject filter, with the reason `the subject collection returned no subject`, as in stage 8; the minimum fills nothing then.
5. GIVEN the same query vector, the same subjects in the subject collection, and the same Δ, minimum and `planner_max_subjects`, THE vector planner SHALL give the same planned subjects, in the same order.
6. THE vector planner SHALL still call no model and SHALL search the subject collection once per search query, over every subject it holds, as in stage 8. Its rule SHALL stay in its own module; the vector tagging of stage 7 and its module SHALL NOT change.
7. THE vector planner SHALL change neither the access filter, nor the recency range, nor the run parameters.

## Requirement 2: The lever `planner_min_subjects`

**User story:** As Yuri, I want the minimum as a lever of a run, as the other levers of the planner are, so that an experiment with another minimum needs no change to the code.

#### Acceptance criteria

1. `[query.defaults]` of `settings.toml` SHALL gain `planner_min_subjects` after `planner_sector`:

   ```toml
   planner_max_subjects = "all"   # subjects the planner keeps at most: "all", or a number to narrow
   planner_sector = 0.04          # subjects within this similarity of the best one; 0 or more
   planner_min_subjects = 3       # subjects the planner keeps at least; 1 or more, not above a numeric planner_max_subjects
   ```

   The settings module and its tests SHALL be updated by the `settings-from-toml` skill.
2. `planner_min_subjects` SHALL be a whole number of 1 or more. The settings module SHALL refuse a value out of range: from `settings.toml`, query and the eval SHALL print `settings: <error>`; from the `parameters` of a request, query SHALL print `parameters: <error>`; from `--planner-min-subjects` of the eval, the eval SHALL print `parameters: <error>`; each exits with a non-zero code before any connection to Weaviate and any model call. A value of `--planner-min-subjects` that is not a whole number SHALL be refused by the eval's command line with its usage message, as `--top-k` refuses one.
3. `planner_min_subjects` SHALL be a run parameter: the `parameters` of a request MAY set it (`{"parameters": {"planner_min_subjects": 1}}`), and the eval SHALL take `--planner-min-subjects <number>`; a parameter left out keeps its value from `settings.toml`. `uv run python -m evals.main --help` SHALL list it.

## Requirement 3: A minimum above `planner_max_subjects` is refused

**User story:** As Yuri, I want a run whose minimum is above its maximum refused before it starts, so that no run plans by a rule that contradicts itself.

#### Acceptance criteria

1. WHEN `planner_max_subjects` is a number and `planner_min_subjects` is greater, THE settings module SHALL refuse the settings, whichever source set either value: `settings.toml`, the `parameters` of a request or the command line of the eval. Query and the eval SHALL print the texts of Requirement 2.2 for that source, `settings: <error>` or `parameters: <error>`, and exit with a non-zero code before any connection to Weaviate and any model call. The error SHALL name both keys and both values.
2. A minimum equal to a numeric `planner_max_subjects` SHALL be accepted. WITH `planner_max_subjects = "all"`, every minimum of 1 or more SHALL be accepted; a minimum above the number of subjects the collection holds keeps every subject (Requirement 1.1).
3. A request or an eval run that sets only `planner_max_subjects` to a number below the minimum of `settings.toml`, such as `{"parameters": {"planner_max_subjects": 1}}` or `--planner-max-subjects 1` at the default minimum 3, SHALL be refused by 3.1. The narrowest planner SHALL be run with both levers: `planner_max_subjects` 1 and `planner_min_subjects` 1.

## Requirement 4: The minimum in the final message and the results file

**User story:** As Yuri, I want every record of a run to carry its minimum, so that the reports keep the runs of the planner of stage 8 apart from the runs with a minimum, and runs with different minimums apart.

#### Acceptance criteria

1. THE description of the run in the final message SHALL hold `planner_min_subjects` among its run parameters, as it holds every key of `[query.defaults]`.
2. THE configuration of a results file SHALL hold `planner_min_subjects` in its `parameters`, built from the run's settings (stage 4, decision D18). The planning step in `query_steps` SHALL stay `{"model": "vector: <subject collection>, sector <Δ>", "reasoning_effort": null}` (decision `planner-name`).
3. THE report of query SHALL keep the form of stage 8: `subjects:` gives each planned subject followed by its similarity; it now gives at least the minimum, when the collection holds that many.
4. THE format number of a results file SHALL stay 1, and every results file saved before this stage SHALL still be read by `eval-report`; their `parameters` hold no `planner_min_subjects`.
5. `eval-report` SHALL keep a run of the planner of stage 8 apart from a run with a minimum, and runs with different minimums apart, through its grouping of today: their `parameters` differ. Its comparison of the two SHALL list among the differences `- planner_min_subjects: None → 3`, as its code prints a key that one configuration lacks today.

## Requirement 5: Cost

**User story:** As Yuri, I want to know that the minimum changes no cost, so that the figures of the README still hold.

#### Acceptance criteria

1. THE minimum SHALL add no model call and no embedding request: the planner searches the local Weaviate, which costs nothing, once per search query as before; the retrieval keeps `retrieve_n` candidates per search query, and the reranking and the answering get as many candidates and chunks as before.
2. THE costs of the README SHALL therefore stay: one request about USD 0.0016 to 0.0046 at the defaults and about USD 0.0032 to 0.0066 with the rewriting into five search queries and hybrid search; one eval run of the 41 questions about USD 0.79 to 2.58 at the defaults and about USD 0.86 to 2.66 with the rewriting into five search queries and hybrid search. These figures assume the prices of `settings.toml` (`gpt-6-luna` USD 0.10 per 1M input and USD 0.50 per 1M output tokens and `text-embedding-3-large` USD 0.13 per 1M tokens, checked on 2026-12-01; `gpt-6.1-terra` USD 1.00 per 1M input and USD 5.00 per 1M output tokens, checked on 2026-12-02), reasoning tokens paid as output, 200 to 1,000 per `"low"` call and 1,000 to 4,000 per `"medium"` call and per judge call, and chunks of about 250 words at 1.3 tokens per word (stage 9 design, "Cost").

## Requirement 6: Tests

**User story:** As a developer, I want tests that prove the minimum and its refusal without a model, so that the ordinary tests stay free.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of the settings SHALL check: the real `settings.toml` loads with `planner_min_subjects` 3 in `[query.defaults]`; `planner_min_subjects` given as a request parameter sets it for a run; a `planner_min_subjects` of 0 and one that is not a whole number are refused; a minimum above a numeric `planner_max_subjects` is refused from the settings and from the parameters, with either key given as the parameter; a minimum equal to a numeric `planner_max_subjects` is accepted; a minimum above the number of subjects with `planner_max_subjects = "all"` is accepted.
3. THE tests of the vector planner, with a stub in place of the search of the subject collection, SHALL cover: a sector that holds fewer subjects than the minimum, filled up by similarity; a sector that holds more, kept whole; a sector that holds exactly the minimum; a search that returns fewer subjects than the minimum, which keeps every one; equal similarities where the filling stops, taken in the order of their names; a minimum equal to a numeric `planner_max_subjects`; `planner_min_subjects = 1`, which gives the planned subjects of the planner of stage 8; a search that returns no subject, which leaves the search query without the subject filter, with its reason; the same input twice giving the same planned subjects. The tests of stage 8 that expect fewer planned subjects than the minimum SHALL run with `planner_min_subjects = 1` and keep their expectations.
4. THE tests of the vector tagging of stage 7 SHALL pass unchanged.
5. THE tests of `query` SHALL cover: a request with a minimum above its numeric `planner_max_subjects`, and a request with `planner_max_subjects` 1 at the default minimum, each refused with `parameters: ` before any model call; a `planner_min_subjects` of 0 in the request, refused the same way; `planner_min_subjects` in the description of the run.
6. THE tests of the eval SHALL cover: `--planner-min-subjects` setting the run parameter; a value that is not a whole number, refused with the usage message; `--planner-max-subjects 1` at the default minimum, refused with `parameters: ` before any model call; `planner_min_subjects` in the `parameters` of the configuration; a results file saved before this stage read as before; two configurations, one without `planner_min_subjects` and one with 3, kept apart by `eval-report`, with the difference line of Requirement 4.5.
7. `uv run pytest -m weaviate` SHALL still pass.
8. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 7: Documentation

**User story:** As whoever reads the project next, I want the README and the map to describe the planner as it now works.

#### Acceptance criteria

1. `README.md`, "Development", SHALL:
   - name `planner_min_subjects` (a whole number, 1 or more, not above a numeric `planner_max_subjects`) among the run parameters of a request, and `--planner-min-subjects` among those of the eval;
   - say that query keeps the subjects within `planner_sector` of the best one, filled up to at least `planner_min_subjects` (3 by default) in the order of similarity, at most `planner_max_subjects`, in place of "with no minimum";
   - say that a minimum above a numeric `planner_max_subjects` is refused, so that the narrowest planner runs with both levers, `--planner-max-subjects 1 --planner-min-subjects 1`;
   - keep its costs, which this stage does not change (Requirement 5).
2. `docs/PROJECT_MAP.md`, the row of `settings.toml`, SHALL name `planner_min_subjects` beside `planner_sector` as the levers of the vector planner.
3. THE docstrings of the module and the class of the vector planner SHALL describe the minimum; no docstring of the application or the eval SHALL say that the planner has no minimum.

## Requirement 8: Acceptance

**User story:** As Yuri, I want to see the minimum measured on the whole test set, against the run of the planner of stage 8, so that I know what it changes beside `TOPIC_HOME_OFFICE`.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass.
2. `uv run query '{"question": "How do promotions work?", "access_level": "employee", "parameters": {"planner_max_subjects": 1}}'` and `uv run query '{"question": "How do promotions work?", "access_level": "employee", "parameters": {"planner_min_subjects": 0}}'` SHALL each print `parameters: ` with the error and exit with a non-zero code; neither calls a model.
3. `uv run python -m evals.main --help` SHALL list `--planner-min-subjects`, and `uv run python -m evals.main --planner-max-subjects 1` and `uv run python -m evals.main --planner-min-subjects 0` SHALL each print `parameters: ` with the error and exit with a non-zero code; none calls a model.
4. On Yuri's word, since it calls OpenAI (decision `acceptance`):
   1. `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` runs the 41 questions once on `NovaOpsChunk` with the defaults and writes its results file into `evals/experiments/results-healthy-index/`, beside the stage 9 acceptance run `2026-12-04T08-00-20Z.json`, the same pipeline without a minimum. Its configuration holds `planner_min_subjects` 3 and names the planning step `vector: NovaOpsSubject, sector 0.04`. About USD 0.18 if it spends as many tokens as the stage 9 run (81 `gpt-6-luna` calls, 111 `gpt-6.1-terra` calls and 41 embedding requests, at the prices of Requirement 5.2); at most about USD 2.58 under the assumptions of Requirement 5.2.
   2. THE results file of 8.4.1 SHALL then be compared with the stage 9 run, without a model call:
      1. every search query has at least 3 planned subjects;
      2. the planned subjects of each search query in the stage 9 run are the first planned subjects of the new run, in the same order, since the sector is the start of the ranked subjects. Two embedding requests of the same text differ slightly, so a subject at the edge of a sector may differ; each difference SHALL be listed with the similarities of both files;
      3. `handbook/benefits-and-perks.md` is among the candidates of `TOPIC_HOME_OFFICE`. When it is not, its planned subjects and the subjects of `handbook/benefits-and-perks.md` in `NovaOpsChunk` SHALL be listed, for Yuri to judge;
      4. for each answerable question, Recall@k and MRR on the candidates and on the kept chunks, and the three judge scores, beside those of the stage 9 run; each question whose expected file the new run loses, or whose score falls, SHALL be listed, for Yuri to judge;
      5. no leak and no failed question.
   3. `uv run python -m evals.report --compare evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json <new file>` SHALL show the two configurations, with `- planner_min_subjects: None → 3` among the differences, and the metrics of both; it calls no model.
5. `NovaOpsChunk` SHALL still hold its 388 chunks and `NovaOpsSubject` its 9 subjects; query and the eval write no collection.

## Non-functional requirements

1. **Cost.** The ordinary and `weaviate` tests call no model. The minimum adds no model call and no embedding request (Requirement 5). The one paid step of this stage is the run of Requirement 8.4, on Yuri's word.
2. **Determinism.** The planned subjects of a search query depend only on its query vector, the subjects of the subject collection, Δ, the minimum and `planner_max_subjects` (Requirement 1.5). Only a subject at the edge of a sector, or at the place where the filling stops, can change between two requests of the same search query, because the embedding model may return slightly different vectors for the same text (`evals/EXPERIMENTS.md`, section 2).
3. **Access.** The access filter is on every search, as today; the minimum widens only the subject filter, never the access filter, and the final message and the report hold no text of a chunk outside the groups of the request's access level.
4. **Safety of the collections.** Query and the eval only read the chunk collection and the subject collection; they write, delete and replace nothing.
5. **Secrets.** Query and the eval read `OPENAI_API_KEY` as they do today and never print its value.
6. **Code rules.** The code follows `CLAUDE.md` and `src/CLAUDE.md`: names by role, one owner per concept, settings first.
