# Requirements: Stage 8, Subjects by vector at query

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages", item 8: "Query picks the subjects of each search query by vector instead of an LLM call, the method of `evals/experiments/scripts/vector_planning.py`: rewriting stays first; query embedding moves before subject planning and gives each search query its vector; the planner searches the subject collection with that vector and keeps the subjects within the sector Δ of the best subject, at most `planner_max_subjects`, with no minimum; retrieval and the steps after it stay as they are. Δ, `planner_sector`, 0.04 by default, is a key of `[query.defaults]`, a parameter of a request as the other levers are. The LLM planner is removed with `[query.planning]`, and `[subjects]` goes with it: `data/subjects.json` is the one vocabulary. Query and the eval check the subject collection before any model call: it matches the subject definition and holds subjects. The eval names the planner of a run by its method and Δ, so that its reports keep the runs of the LLM planner apart. The assignment asks for an LLM planner (exercise 1); the vector planner replaces it because it measured better: recall 1.00 against 0.94, completeness 0.68 against 0.64, no LLM call (`evals/EXPERIMENTS.md`, section 7)."

The brief's "Already decided" adds:

- the subject vocabulary row: "`data/subjects.json` is the one vocabulary: from stage 8 on, `[subjects]` of `settings.toml` is gone";
- the row of the levers: `planner_sector`, "the subject sector Δ of a search query, 0.04 by default", beside `planner_max_subjects`;
- the row of the steps per search query: "the embedding gives that query its vector, the planner picks the subjects of that query by its vector from the subject collection, and its retrieval filters by the groups of the access level and by those subjects".

Its "Structure", "Query handlers and their order": rewriting, when it is on; query embedding; subject planning "by that vector from the subject collection"; retrieval; reranking; answering; citation.

The method is the one the experiments measured. [`evals/experiments/scripts/vector_planning.py`](../../../evals/experiments/scripts/vector_planning.py) searched `NovaOpsSubject` with the vector of a search query and kept the subjects within Δ = 0.04 of the best one, at most `planner_max_subjects`, best first. Its five runs on `NovaOpsChunkVectorSubjects`, the copy of the chunks with subjects by vector, found every expected file in every run ([`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 7). The script embedded each search query itself, a second embedding call beside the one of query embedding; section 8 proposes the order of this stage, in which the planner takes the vector of query embedding and makes no call of its own.

Today the planner makes one `gpt-6-luna` call at `reasoning_effort = "low"` per search query, before query embedding, and picks names of `[subjects]`; its filter fails open when the model's answer breaks the rules. Since stage 7, `ingest chunks` takes the subjects of a document by vector from the subject collection, the one that `subjects` of `[weaviate.collections]` names.

After this stage, the planner and the vector tagging of ingest take subjects from the same subject collection, by the same rule of the sector. Both sides are by vector on a chunk collection that `ingest chunks` filled since stage 7, and on `NovaOpsChunkVectorSubjects`. On 2026-12-04, after the stage 7 acceptance, Yuri refilled both production collections, `migrate --recreate` and then `ingest`, first `NovaOpsSubject`, then `NovaOpsChunk`. `NovaOpsSubject` holds its 9 subjects; `NovaOpsChunk` holds 388 chunks, all reachable by vector search, whose subjects match those of `NovaOpsChunkCheck` in all 32 documents. So `NovaOpsChunk` no longer holds the subjects of the LLM tagger, and query on it does not mix the two methods. A chunk collection filled before stage 7, such as `NovaOpsChunkSentencePacking`, still holds them: the eval on it mixes the two methods, which offline cut 3 of the 24 answerable questions (`evals/EXPERIMENTS.md`, section 6).

### Scope

In scope:

- the new order of the query pipeline, with the messages its handlers pass;
- subject planning by vector, with its lever `planner_sector` in `[query.defaults]`, a run parameter of a request and of the eval, and the settings module and its tests through the `settings-from-toml` skill;
- `planner_max_subjects = "all"`, which now means every subject of the subject collection;
- the removal of the LLM planner: its strategy, `[query.planning]`, `[subjects]` and their tests;
- the checks of query and the eval on the subject collection, before any model call;
- the subjects with their similarities in the final message, the report of query and the results file of the eval (decision `similarities`);
- the name of the planner in the final message and in the configuration of a results file (decision `planner-name`);
- the tests of all of the above;
- `README.md` and `docs/PROJECT_MAP.md`, brought up to date, and the docstrings of query and the eval.

Out of scope:

- `ingest chunks`, the vector tagging and its levers; `ingest subjects`, `data/subjects.json` and the problems of the vocabulary (`evals/EXPERIMENTS.md`, section 6);
- a parameter of query or the eval that names another subject collection: both read the one of `[weaviate.collections]`;
- a parameter of query that names another chunk collection: query reads the production chunk collection, as today;
- retrieval, its search again without the subject filter, the reranking, the answering and the citation, which work as today;
- the grouping and the tables of `eval-report`, which need no change (Requirement 7.3);
- a refill of any collection: Yuri refilled `NovaOpsSubject` and `NovaOpsChunk` on 2026-12-04, and the acceptance reads them as they are (decision `acceptance`);
- `migrate`, the doctor and `make setup`: `doctor chunks` does not check the subject collection, and `make setup` neither creates nor fills it;
- the test set, `evals/RESULTS.md` and `evals/EXPERIMENTS.md`;
- the scripts of `evals/experiments/`, kept as history: `naive_eval.py`, `vector_planning.py` and `try_vector_planning.py` import the strategy of the planner, and stop working when it goes;
- `docs/HOMEWORK_BRIEF.md`, and the requirements, designs and tasks of stages 1 to 7, which stay as the record of what was built;
- any model call, apart from the paid acceptance steps of Requirement 11.4, which run only on Yuri's word.

## Glossary

- **Kind**, **subject collection**, **subject definition**, **chunk collection**, **production collections**, **guard**, **collection check**: as in the requirements of stages 5 to 7.
- **Search query**: as in stage 3: the original question, or one of the search queries that the rewriting kept.
- **Query vector**: the vector that query embedding gives a search query, made by the embedding model of `[embedding]`; the one vector that the planner and the retrieval of that search query use.
- **Similarity** of a subject: the cosine similarity of the query vector and the subject's vector, 1 minus the cosine distance that the search of the subject collection returns, as in stage 7.
- **Best subject**: the subject with the highest similarity.
- **Sector**: every subject whose similarity is at least the best similarity minus Δ, the best subject included, as in stage 7.
- **Δ**: the setting `planner_sector`, 0.04 by default.
- **`planner_max_subjects`**: the most planned subjects of a search query: `"all"`, every subject the subject collection holds; or a whole number of 1 or more.
- **Planned subjects** of a search query: the subjects of the sector, in the order of their similarity, the highest first, subjects of equal similarity in the order of their names, cut to the first `planner_max_subjects`. There is no minimum.
- **Vector planner**: the step of query that picks the planned subjects of each search query by its query vector.
- **LLM planner**: the planner before this stage: one `gpt-6-luna` call per search query, which picks names of `[subjects]`.

## Requirement 1: Query in its new order

**User story:** As a developer, I want query embedding before subject planning, so that the planner picks subjects by the vector of the search query, with no model call of its own.

#### Acceptance criteria

1. THE query SHALL be a yapypl pipeline of these handlers, in this order:

   | Step | Takes | Passes on |
   | --- | --- | --- |
   | feeder | the request | one message per request, as today |
   | rewriting, a processor, only when `rewriting` is on | the request with the original question | the request with the search queries it kept, as today |
   | query embedding, a processor | the request with its search queries | the request with the query vector of each search query |
   | subject planning, a processor | the request with the query vectors | the request with the planned subjects of each search query, each with its similarity |
   | retrieval, a processor | the planned request | the candidates of each search query, as today |
   | reranking, answering and citation, processors | as today | as today |
   | collector | the final message | the result, as today |

   The message of a request SHALL never split. Each handler SHALL be in the folder of its role, in a module of its own named after it; the messages SHALL be in `shared/messages/`.
2. THE query embedding SHALL give each search query its query vector with the embedding model of `[embedding]`: one request per search query, as today, through the query embedding strategy, which the ordinary tests replace with a stub. The vectors SHALL keep the order of the search queries.
3. THE planner SHALL take the query vector of each search query from the query embedding and SHALL NOT embed a search query again: query makes one embedding request per search query, as today.
4. THE retrieval SHALL search each search query with its query vector, the access filter of the groups of the access level, the subject filter of its planned subjects and the recency filter of the request, and SHALL search again without the subject filter when that filter leaves no candidate, as today.
5. `create_query_strategies` and `create_query_pipeline` of `src/rag_advanced/query/main.py` SHALL stay the one way in which the command `query` and the eval build the pipeline; the eval runs the same processors as `query`.
6. WHEN an embedding request fails, query SHALL stop with `OpenAI: <error>`, as today; in the eval, the question SHALL be recorded as failed and the run SHALL go on, as today.

## Requirement 2: Subject planning by vector

**User story:** As Yuri, I want the subjects of a search query picked by the method the experiments measured, so that the planner needs no LLM call and gives the same subjects for the same query vector.

#### Acceptance criteria

1. For each search query, THE vector planner SHALL search the subject collection with its query vector over every subject the collection holds, the number counted by the check of Requirement 5.1.2, and take the similarity of each subject.
2. THE planned subjects SHALL follow the glossary: the sector, in the order of similarity, subjects of equal similarity in the order of their names, cut to the first `planner_max_subjects`. A subject whose similarity equals the best similarity minus Δ SHALL be in the sector. With Δ = 0, the sector SHALL hold the best subject and the subjects of the same similarity.
3. WITH `planner_max_subjects = "all"`, THE planned subjects SHALL be the whole sector; with a number, the first that many subjects of the sector.
4. THE rule of the sector SHALL be the rule of the vector tagging of stage 7 (its Requirements 2.3 and 2.4): the subjects within Δ of the best one, the edge included, ordered by similarity and then by name. The planner adds the cut to `planner_max_subjects` and has no minimum.
5. THE vector planner SHALL call no model. It SHALL search through the database module in `src/rag_advanced/db/`, as the vector tagging does; the Weaviate client SHALL NOT leave that package.
6. GIVEN the same query vector, the same subjects in the subject collection, and the same Δ and `planner_max_subjects`, THE vector planner SHALL give the same planned subjects, in the same order.
7. THE subject filter SHALL fail open: WHEN the search of the subject collection returns no subject, the search query SHALL be searched without the subject filter, and the final message and the report SHALL say why: `the subject collection returned no subject`. The check of Requirement 5 refuses a subject collection without subjects before the run, so this guards a collection emptied while query runs.
8. WHEN the search of the subject collection fails, query SHALL stop as it stops today when a search of the chunk collection fails: a lost Weaviate prints the error and `Run: make weaviate-up`; in the eval, a lost Weaviate stops the eval and another failure is recorded as a failed question, as today.
9. THE vector planner SHALL change neither the access filter, nor the recency range, nor the run parameters.

## Requirement 3: The lever of the planner

**User story:** As Yuri, I want Δ of the planner as a lever of a run, as the other levers of query are, so that an experiment with another Δ needs no change to the code.

#### Acceptance criteria

1. `[query.defaults]` of `settings.toml` SHALL gain `planner_sector` after `planner_max_subjects`, whose comment SHALL say what the vector planner does with it:

   ```toml
   planner_max_subjects = "all"   # subjects the planner keeps at most: "all", or a number to narrow
   planner_sector = 0.04          # subjects within this similarity of the best one; 0 or more
   ```

   The settings module and its tests SHALL be updated by the `settings-from-toml` skill.
2. `planner_sector` SHALL be a number of 0 or more. The settings module SHALL refuse a number out of range: from `settings.toml`, query and the eval SHALL print `settings: <error>`; from the `parameters` of a request, query SHALL print `parameters: <error>`; from `--planner-sector` of the eval, the eval SHALL print `parameters: <error>`; each exits with a non-zero code before any connection to Weaviate and any model call. A value of `--planner-sector` that is not a number SHALL be refused by the eval's command line with its usage message, as `--top-k` refuses one.
3. `planner_sector` SHALL be a run parameter: the `parameters` of a request MAY set it (`{"parameters": {"planner_sector": 0.06}}`), and the eval SHALL take `--planner-sector <number>`; a parameter left out keeps its value from `settings.toml`. `uv run python -m evals.main --help` SHALL list it.
4. `planner_max_subjects` SHALL keep its values, `"all"` or a whole number of 1 or more; `"all"` SHALL mean every subject the subject collection holds, where it meant every name of `[subjects]`.

## Requirement 4: The LLM planner goes

**User story:** As a developer, I want the LLM planner removed with everything that only it used, so that nothing in the project names a step that no longer runs and the subject vocabulary has one owner.

#### Acceptance criteria

1. `[query.planning]` and its comment SHALL be removed from `settings.toml`, and its model from the settings module, by the `settings-from-toml` skill.
2. `[subjects]` and its comment SHALL be removed from `settings.toml`, and its model from the settings module, by the `settings-from-toml` skill. The comment at the top of `settings.toml` SHALL no longer name `[subjects]` among the shared tables. `data/subjects.json`, through the subject collection, is the one vocabulary.
3. THE strategy of the LLM planner, its interface, its factory and its OpenAI implementation, SHALL be removed with their tests, the `integration` test among them. The vector planner calls no model, so it holds no strategy, as the vector tagging of stage 7 holds none.
4. THE query SHALL call OpenAI only through the strategies of its steps: per request at most one rewriting call; per search query one embedding call; per request at most one reranking call and one answering call. It SHALL make no call to plan.
5. No text of the application, docstrings, help texts, the report and the final message's description of the run among them, SHALL name the LLM planner, its model, `[query.planning]` or `[subjects]`.

## Requirement 5: Query and the eval check the subject collection

**User story:** As Yuri, I want query and the eval to check the subject collection before they spend anything, so that a question is never answered without the subjects it is planned from.

#### Acceptance criteria

1. `uv run query` SHALL make two more checks, after the checks it makes today and in their order (the settings, the request, the parameters, the secrets, Weaviate, the chunk collection against the chunk definition, and that it holds chunks), and before any model call; it SHALL stop at the first check that fails, with a non-zero exit code:
   1. the subject collection, the one `subjects` of `[weaviate.collections]` names, against the subject definition: WHEN it is missing, print its state and the hint of stage 5, Requirement 3.6, for the production subject collection, `Run: uv run migrate subjects`; WHEN it differs, print its state with each difference and the note for a differing subject collection;
   2. the subjects it holds: WHEN it holds none, print `subject collection <name> holds no subjects; query takes the subjects of each search query from it` and `Run: uv run ingest subjects --weaviate-collection <name>`.
2. THE eval SHALL make the same two checks, with the same texts, after its check of the measured chunk collection and before any model call.
3. THE hints and notes SHALL come from `db/collection_hints.py`, the one owner of the command texts; this stage adds no text to it.
4. Query and the eval SHALL only read the subject collection: reading it asks no question, even for the production subject collection, and writes nothing.

## Requirement 6: The final message and the report

**User story:** As Yuri, I want to see each planned subject with its similarity, so that I can tell from one request why the planner took a subject and how near it was to the edge of the sector.

#### Acceptance criteria

1. THE final message SHALL hold, for each search query, its planned subjects, each with its similarity, in the order of Requirement 2.2; or no subject and why (Requirement 2.7); and the search again without the subject filter, as today.
2. THE final message's description of the run SHALL name the planning step by its method, the subject collection and Δ: `vector: <subject collection>, sector <Δ>`, such as `vector: NovaOpsSubject, sector 0.04`, with no reasoning effort (decision `planner-name`). It SHALL be the same name as the configuration of a results file gives the planning step (Requirement 7.1).
3. IN the report, `subjects:` SHALL give each planned subject followed by its similarity with two decimals, `<subject> <similarity>`, joined by `, `, wrapped at 80 characters, a line breaking only between subjects, as `candidates:` breaks only between candidates (decision `similarities`). WHEN the retrieval searched again without the subject filter, `subjects:` SHALL give the planned subjects with their similarities followed by `-> 0 candidates`, and the next line SHALL stay as today. WHEN the search query has no planned subject, `subjects:` SHALL give `none (<why>)`, as today.
4. THE line of the report SHALL have this form:

   ```text
     Search query 1: How do promotions work?
       subjects:    careers_titles_and_promotions 0.47
   ```

   `careers_titles_and_promotions` alone is what the vector planner planned for `L6_PROMO` in the five runs of section 7 (for example `evals/experiments/results-healthy-index/2026-12-03T09-29-24Z.json`). The similarity 0.47 shows the form only: no saved file records a similarity of the planner; the acceptance prints a real one (Requirement 11.4).
5. THE other sections of the report SHALL stay as they are.

## Requirement 7: The eval names the planner

**User story:** As Yuri, I want the results files to say which planner a run used and with which Δ, so that the reports keep the runs of the vector planner apart from those of the LLM planner and from each other.

#### Acceptance criteria

1. THE configuration of a results file SHALL give the planning step in `query_steps` as `{"model": "vector: <subject collection>, sector <Δ>", "reasoning_effort": null}`, the form of the results files of section 7, built from the run's settings, never from a message (stage 4, decision D18); its `parameters` SHALL hold `planner_sector`, as they hold every key of `[query.defaults]` (decision `planner-name`).
2. THE results file SHALL record, for each search query, its planned subjects by name as before and the similarity of each (decision `similarities`). The format number SHALL stay 1, and every results file saved before this stage SHALL still be read by `eval-report`.
3. `eval-report` SHALL keep the runs of the vector planner apart from the runs of the LLM planner, and runs with different Δ apart, through its grouping of today: their `query_steps` and `parameters` differ. Its comparison of a configuration of the LLM planner with one of the vector planner SHALL list among the differences `- planner_sector: None → 0.04` and `- planning: gpt-6-luna (low) → vector: NovaOpsSubject, sector 0.04`, as its code prints them today.

## Requirement 8: Cost

**User story:** As Yuri, I want to know what a request and an eval run cost without the planning calls, so that the USD 100 OpenAI credit lasts through the eval runs.

#### Acceptance criteria

1. One request SHALL make no LLM call to plan. It costs about USD 0.0016 to 0.0046 at the defaults (vector search, no rewriting, `retrieve_n` 10, `top_k` 3) and about USD 0.0032 to 0.0066 with the rewriting into five search queries and hybrid search, against about USD 0.0018 to 0.0052 and 0.0039 to 0.0093 before this stage. The figures are the per-call figures of "Cost of one request" of the stage 3 design without the planning calls: `gpt-6-luna` at USD 0.10 per 1M input and USD 0.50 per 1M output tokens, `text-embedding-3-large` at USD 0.13 per 1M tokens, the prices of `settings.toml`, checked on 2026-12-01; 200 to 1,000 reasoning tokens per `"low"` call (the rewriting) and 1,000 to 4,000 per `"medium"` call (the reranking and the answer), paid as output; chunks of about 250 words at 1.3 tokens per word. The searches of the subject collection are queries to the local Weaviate and cost nothing.
2. One eval run of the 30 questions costs about USD 0.56 to 1.82 at the defaults and about USD 0.61 to 1.88 with the rewriting into five search queries and hybrid search, computed as "Cost" of the stage 4 design with the query figures of Requirement 8.1: the judges and the refusal check are unchanged, `gpt-6.1-terra` at `"medium"`, USD 1.00 per 1M input and USD 5.00 per 1M output tokens, checked on 2026-12-02, with 1,000 to 4,000 reasoning tokens per call. The planning calls were about USD 0.004 to 0.016 of a run at the defaults.
3. The runs measured so far spent far fewer reasoning tokens than these ranges assume. At the same prices, the tokens of the vector planner's run `evals/experiments/results-healthy-index/2026-12-03T09-29-24Z.json` are worth about USD 0.13 (59 `gpt-6-luna` calls with 6,696 reasoning tokens in all, 78 `gpt-6.1-terra` calls with 2,926), and those of the LLM planner's run `evals/results/2026-12-02T11-27-21Z.json` at the same run parameters, on `NovaOpsChunkSentencePacking`, about USD 0.14. That vector planner made 60 embedding requests; the one of this stage makes 30.

## Requirement 9: Tests

**User story:** As a developer, I want tests that prove the new order, the vector planner and the new checks without a model, so that the ordinary tests stay free.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of the settings SHALL check that the real `settings.toml` loads with `planner_sector` 0.04 in `[query.defaults]` and without `[query.planning]` and `[subjects]`; that `planner_sector` given as a request parameter sets it for a run; and that a negative `planner_sector` is refused.
3. THE tests of the vector planner, with a stub in place of the search of the subject collection, SHALL cover: the search given the query vector of each search query and the number of subjects the collection holds, and no embedding call; a sector cut by `planner_max_subjects`; `"all"`, which keeps the whole sector; a sector of one subject; Δ = 0; a similarity exactly at the edge of the sector; equal similarities in the order of their names; several search queries, each planned by its own vector; the same input twice giving the same planned subjects; a search that returns no subject, which leaves the search query without the subject filter, with its reason.
4. THE tests of the vector tagging of stage 7 SHALL pass unchanged.
5. THE tests of the query embedding SHALL check one strategy call per search query, in their order, before planning; the tests of the retrieval SHALL check that it searches with the query vector and the planned subjects, and searches again without the subject filter, as today.
6. THE tests of `create_query_pipeline` SHALL check the order of Requirement 1.1 with `rewriting` on and off, and the whole pipeline with stubs for an employee, down to the chunks the answering strategy is given.
7. THE tests of `query` SHALL cover: each of the two checks of Requirement 5.1 that fails, each without a model call; a negative `planner_sector` in the request, refused before any model call; the description of the run with the name of the planner; the `subjects:` line with similarities, with the search again without the subject filter, and with no planned subject.
8. THE tests of the eval SHALL cover: each of the two checks of Requirement 5.2 that fails, each without a model call; `--planner-sector` setting the run parameter, and a value that is not a number; the planning step and `planner_sector` in the configuration; the similarities in the results file; a results file saved before this stage read as before; and two configurations, one of each planner, kept apart by `eval-report`, with the two difference lines of Requirement 7.3.
9. THE tests of the LLM planner SHALL be removed with it, and no test SHALL import a removed module. `uv run pytest -m weaviate` SHALL still pass; the search of the subject collection keeps its `weaviate` test of stage 7.
10. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 10: Documentation

**User story:** As whoever reads the project next, I want the README and the map to describe query as it now works.

#### Acceptance criteria

1. `README.md` SHALL say, in "The four exercises", that the planner of exercise 1 picks subjects by vector instead of the LLM planner the assignment asks for, because it measured better (`evals/EXPERIMENTS.md`, section 7); and in "Development": that query and the eval take the subjects of each search query from the subject collection, which `migrate subjects` and `ingest subjects` prepare first; that a chunk collection whose subjects came from the LLM tagger mixes the two methods until its refill; `planner_sector` among the run parameters of a request and `--planner-sector` among those of the eval; and the costs of Requirement 8.1 and 8.2 with their conditions, in place of the costs with the planning calls.
2. `docs/PROJECT_MAP.md` SHALL drop `strategy/` from `processors/planning/`, give the new order of the query handlers, name `planner_sector` and no longer `[query.planning]` and `[subjects]` in the `settings.toml` row, say in the `data/subjects.json` row that ingest and query both take subjects from the subject collection, and say in the `db/` row that the subject database searches subjects by vector for the vector tagging and the vector planner.
3. THE docstrings of the `query` entry point and of the eval SHALL describe the calls they make as they now are.

## Requirement 11: Acceptance

**User story:** As Yuri, I want to see the vector planner pick the subjects the experiments measured, through the real query pipeline, without touching the production collections.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass.
2. `uv run query '{"question": "How do promotions work?", "access_level": "employee", "parameters": {"planner_sector": -1}}'` SHALL print `parameters: ` with the error and exit with a non-zero code; it calls no model.
3. `uv run python -m evals.main --help` SHALL list `--planner-sector`, and `uv run python -m evals.main --planner-sector -1` SHALL print `parameters: ` with the error and exit with a non-zero code; neither calls a model.
4. On Yuri's word, since they call OpenAI (decision `acceptance`); together about USD 0.13 at the tokens measured in section 7, at most about USD 1.83 under the assumptions of Requirement 8; no refill is needed, since `NovaOpsChunk` and `NovaOpsSubject` hold subjects by vector since Yuri's refill of 2026-12-04:
   1. `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` runs the 30 questions once on `NovaOpsChunk` and writes its results file into `evals/experiments/results-healthy-index/`, beside the runs of section 7 it is compared with (design D16); its results file names the planning step `vector: NovaOpsSubject, sector 0.04` and holds `planner_sector` 0.04. The folder keeps the one run out of `evals/results/`, which holds the configurations of the comparison plan with their three runs each. About USD 0.13 at the tokens measured in section 7, at most about USD 1.82 under the assumptions of Requirement 8.2.
   2. THE planned subjects of each search query in that file SHALL be compared, without a model call, with those of the five runs of section 7, the files of `evals/experiments/results-healthy-index/` whose planning step is `vector: NovaOpsSubject, sector 0.04`. The expected result is the same subjects for all 30 questions, the expected files of all 24 answerable questions among the candidates, no leak and no failed question. The refill embedded the subjects and the chunks anew, and two embedding requests of the same text differ slightly, so a subject at the edge of a sector, or a rank among the candidates, may differ; each difference of the planned subjects SHALL be listed with the similarities of the new file, for Yuri to judge.
   3. `uv run query '{"question": "How do promotions work?", "access_level": "employee"}'` and `uv run query '{"question": "How do I get one of my reports promoted?", "access_level": "manager"}'`, the first acceptance point of the brief, `L6_PROMO` and `PROMO_REPORT_MANAGER`, each print a report whose `subjects:` lines give each planned subject with its similarity, and in which the employee's report names no file of `manager_playbook/`. About USD 0.003 to 0.009 for both under the assumptions of Requirement 8.1.
5. `make setup` SHALL still end with the `ready` of `doctor chunks`. `NovaOpsChunk` SHALL still hold its 388 chunks, `NovaOpsSubject` its 9 subjects, and `NovaOpsChunkVectorSubjects` and `NovaOpsChunkCheck` their 388 chunks each; query and the eval write no collection.

## Non-functional requirements

1. **Cost.** The ordinary and `weaviate` tests call no model. Query makes no LLM call to plan; it makes one embedding request per search query, as before this stage (Requirement 8).
2. **Determinism.** The planned subjects of a search query depend only on its query vector, the subjects of the subject collection, Δ and `planner_max_subjects` (Requirement 2.6). The embedding model may return slightly different vectors for the same text (`evals/EXPERIMENTS.md`, section 2: the lowest cosine between ten requests was 0.999909), so only a subject at the edge of a sector can change between two requests of the same search query.
3. **Access.** The access filter is on every search, as today; the vector planner never changes it, and the final message and the report hold no text of a chunk outside the groups of the request's access level.
4. **Safety of the collections.** Query and the eval only read the chunk collection and the subject collection; they write, delete and replace nothing.
5. **Secrets.** Query and the eval read `OPENAI_API_KEY` as they do today and never print its value.
6. **Code rules.** The code follows `CLAUDE.md` and `src/CLAUDE.md`: names by role, one owner per concept, settings first.
