# Requirements: Stage 3, Query

## Introduction

Stage 3 of [`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages": query, with all its levers: rewriting, the planner, hybrid search and the reranker. The command `query` takes one request, a question and an access level, searches only the chunks that the access level may read, keeps the passages that answer the question, and writes an answer that cites the source file of each claim. The eval of stage 4 builds the same pipeline with `create_query_pipeline` and runs it over the test set.

The brief decides the shape of query in "Already decided": the request; the access filter as a membership of groups in `[access]`; one message per request, which never splits, with a list of search queries; rewriting as the one step that is switched on or off; subject planning, query embedding and retrieval per search query; reranking and answering against the original question; citation as code; the levers as settings of a run. The order of the handlers is in its "Structure".

This stage builds on what stages 1 and 2 left: the settings module, `ChunkDatabase` with the collection definition, the shared `[embedding]` and `[subjects]`, and the collection `NovaOpsChunk` that ingest filled with 388 chunks of 32 documents, each with `text`, `source`, `corpus`, `audience`, `last_updated`, `subjects` and its vector. It changes neither the collection definition nor ingest, `migrate` or `doctor`.

It settles, for this stage, these open items of the brief: the recency filter (Requirement 6), the retrieval numbers and the hybrid fusion (Requirements 8 and 9), the models of the LLM steps of query (Requirement 12), the db module operations that query needs (Requirement 13) and the entry point of query (Requirement 1).

### Scope

In scope:

- the command `query` and `create_query_pipeline`, in `src/rag_advanced/query/main.py`, and the yapypl handlers of query in `src/rag_advanced/query/query_pipeline/`;
- the strategies of the steps that call a model (rewriting, subject planning, query embedding, reranking and answering), with their factories;
- the search operations of the db module;
- `[access]` and the new keys of `[query.*]` in `settings.toml`, with the settings module and its tests updated by the `settings-from-toml` skill;
- the tests of all of the above;
- `docs/PROJECT_MAP.md` and the "Development" section of `README.md`, brought up to date.

Out of scope:

- the eval: running the test set, the three judges, Recall@k and MRR, the refusal check of the `expect_refusal` questions, the results files and the comparisons of the levers (stage 4); this stage gives the eval `create_query_pipeline` and the final message it reads (Requirements 11 and 14);
- an HTTP server;
- any change to the collection definition, ingest, `migrate` or `doctor`; the collection stays as stage 2 built it;
- a conversation with history: the conversational question of exercise 4 is one question written in a conversational way;
- a check that each claim of the answer carries a citation; the faithfulness judge of stage 4 measures it;
- a cache of vectors, plans or answers between requests;
- streaming the answer.

## Glossary

- **Query**: the command `query`, run by `uv run query`.
- **Request**: the JSON object that the query answers (Requirement 1).
- **Access level**: who asks, `employee` or `manager`: a key of `[access]` in `settings.toml`; `access_level` of a request and of a question of the eval set.
- **Group**: a value of a chunk's `audience`, `all` or `manager`, the values of `Audience` in `src/rag_advanced/db/collection_definition.py`; it names who may read the chunk's document.
- **Groups of an access level**: the groups that `[access]` lists for it.
- **Original question**: the question of the request, as it is written.
- **Search query**: a text that retrieval searches for: the original question, or one of the one to `rewriting_max_queries` texts that the rewriting returns.
- **Planned subjects**: the names of the subject vocabulary that the planner picks for one search query.
- **Recency range**: the field `updated` of a request, with `from`, `to` or both (Requirement 6).
- **Access filter**, **subject filter**, **recency filter**: the conditions on `audience`, `subjects` and `last_updated` with which retrieval searches.
- **Candidate**: a chunk that retrieval returns for a search query, with its rank.
- **Kept chunk**: a candidate that the reranker keeps for the answer.
- **Citation**: a name in square brackets in the answer.
- **Source**: a chunk's document as `<corpus>/<file>`, as in the stage 2 requirements.
- **Run parameters**: the keys of `[query.defaults]`: `search`, `rewriting`, `rewriting_max_queries`, `planner_max_subjects`, `retrieve_n` and `top_k`.
- **Final message**: the message that the last processor hands to the collector.
- **Response**: what the query prints for a request (Requirement 11).
- **Subject vocabulary**: `names` of `[subjects]` in `settings.toml`, as in the stage 2 requirements.
- **Collection**, **collection state**, **collection check**, **db module**, **settings module**: as in the stage 1 requirements.
- **Model call**: a request to the OpenAI API.

## Requirement 1: The command `query` and the request

**User story:** As a developer, I want one command that answers one question for one access level, with the levers I choose, so that I can see the whole pipeline work on one request.

#### Acceptance criteria

1. `uv run query '<request>'` SHALL answer one request, given as the command's one argument, a JSON text; `pyproject.toml` declares the command in `[project.scripts]`, and its entry point is in `src/rag_advanced/query/main.py`. The query takes no other parameter.
2. A request SHALL be a JSON object with these fields, and no others:

   | Field | Required | Holds |
   | --- | --- | --- |
   | `question` | yes | the original question, a string that is not empty |
   | `access_level` | yes | an access level, a key of `[access]` |
   | `id` | no | a string that names the request; when it is left out, the query creates one |
   | `updated` | no | the recency range: an object with two optional keys, `from` and `to`, each a date written `YYYY-MM-DD` (Requirement 6) |
   | `parameters` | no | an object of run parameters (Requirement 3) |

3. WHEN the request is not a JSON object, lacks `question` or `access_level`, or names an access level that `[access]` does not list, THE query SHALL refuse it with `access denied: <what is wrong>` on standard error and exit with a non-zero code, before it connects to Weaviate and before any model call.
4. WHEN the request has a field other than the five, a field of the wrong type, an empty `question` or `id`, a key of `updated` other than `from` and `to`, or a value of `from` or `to` that is not a date written `YYYY-MM-DD`, THE query SHALL refuse it with `invalid request: <what is wrong>` on standard error and exit with a non-zero code, before it connects to Weaviate and before any model call.
5. THE check of a request and its turning into the first message of the pipeline SHALL be written once, in query; the feeder of the command uses it, and the eval of stage 4 uses it for each question of the test set.
6. WHEN the settings cannot be loaded, THE query SHALL report the settings module's error message and exit with a non-zero code.
7. THE query SHALL load the secrets with `load_secrets` of the settings module; WHEN a secret is missing, it SHALL report its name, never a value, and exit with a non-zero code, before any model call.
8. Before any model call, THE query SHALL take the collection state from the db module's collection check. WHEN the state is not `matching`, it SHALL report the state's message with what to run, as ingest does (`make migrate` for `missing`; the note of `migrate` for `differing`), and exit with a non-zero code. WHEN the collection matches but holds no chunk, it SHALL report that the collection is empty, say to run `uv run ingest`, and exit with a non-zero code.
9. WHEN Weaviate does not answer, THE query SHALL report the protocol, host and port it tried, say to run `make weaviate-up`, and exit with a non-zero code.
10. WHEN a model call fails, THE query SHALL report `OpenAI: <the error's message>` and exit with a non-zero code; it prints no response.
11. WHEN the query succeeds, it SHALL print the response on standard output and exit with code 0. Errors go to standard error; neither output shows the value of a secret.

## Requirement 2: The access filter

**User story:** As Yuri, I want every search to read only the chunks that the asker's access level may read, so that manager-only text never reaches an employee's context.

#### Acceptance criteria

1. `[access]` of `settings.toml` SHALL list each access level with its groups: `employee` with `all`; `manager` with `all` and `manager`. It is the only place of the project that says which access level may read which group; a new access level is one line of it.
2. Every group that `[access]` names SHALL be a value of `Audience`. WHEN `[access]` names another, THE query SHALL report the access level and the group and exit with a non-zero code, before any model call.
3. Every search of the query SHALL carry the access filter: a chunk is a candidate only when its `audience` is one of the groups of the request's access level. This holds for the vector search and the BM25 search, for every search query, and for the search again without the subject filter (Requirement 8.5). No path of the query searches without it.
4. THE access filter SHALL fail closed: no answer of a model, no run parameter and no empty result widens it. WHEN it leaves no candidate, the reranker keeps none and the answer is written from no chunk (Requirements 9.4 and 10.3).
5. THE run parameters of a request SHALL NOT change `[access]` (Requirement 3.2).
6. THE collection and ingest SHALL stay as stage 2 built them; the access filter reads `audience` as it is.

## Requirement 3: Run parameters

**User story:** As a developer, I want to set the levers of a run in the request, so that each lever of exercises 2 to 4 is changed alone and measured.

#### Acceptance criteria

1. THE run parameters SHALL be the keys of `[query.defaults]`: `search` (`vector` or `hybrid`), `rewriting` (on or off), `rewriting_max_queries` (a number, Requirement 4.3), `planner_max_subjects` (`"all"` or a number), `retrieve_n` and `top_k`. A parameter left out keeps its value from `settings.toml`; the given ones are applied by `apply_parameters` of the settings module for the component `query`.
2. `parameters` of a request SHALL hold only run parameters. WHEN it holds another name, THE query SHALL refuse the request with `invalid request: <name> is not a run parameter`, before any model call. This also refuses a key of a shared table (`[access]`, `[embedding]`, `[subjects]` or `[weaviate]`, such as `access_employee`), which `apply_parameters` would otherwise apply.
3. WHEN a run parameter's value is not valid, THE query SHALL report the settings module's error message and exit with a non-zero code, before any model call.
4. THE settings module SHALL refuse a `retrieve_n` or a `top_k` below 1.
5. One run SHALL have one set of run parameters: each handler takes its own when the pipeline is built, and every message of the run is answered with them.

## Requirement 4: Rewriting

**User story:** As a developer, I want to switch query rewriting on and off with everything else equal, so that exercise 4 measures it.

#### Acceptance criteria

1. WHEN `rewriting` is on, THE pipeline SHALL hold the rewriting step, before subject planning; WHEN it is off, the pipeline does not hold it, and the original question is the one search query. Rewriting is the only step that is switched on or off.
2. THE rewriting SHALL make one model call per request, given the original question and `rewriting_max_queries`, which returns one to `rewriting_max_queries` search queries: one focused search query for a conversational question, one per part for a question that asks more than one thing. The search queries it keeps (4.4) replace the search queries of the message.
3. `rewriting_max_queries` SHALL be a run parameter, a key of `[query.defaults]`, 5 by default; the settings module SHALL refuse a value below 1.
4. A model answer that breaks the form SHALL NOT stop the query. THE rewriting SHALL drop every empty search query, one that holds nothing but whitespace among them; WHEN more than `rewriting_max_queries` remain, it SHALL keep the first `rewriting_max_queries`; WHEN none remains, the original question SHALL stay the one search query.
5. THE response SHALL say which search queries the rewriting kept and, when it dropped empty ones, cut the list to `rewriting_max_queries` or kept the original question, why.
6. WHEN the model call of the rewriting fails, an API error after the retries of the OpenAI client, THE query SHALL stop as Requirement 1.10 says.
7. THE rewriting model and the instructions it is given SHALL be settings of `settings.toml`.
8. THE reranking and the answering SHALL work on the original question, never on the search queries (Requirements 9.1 and 10.1).

## Requirement 5: Subject planning

**User story:** As a developer, I want an LLM planner to narrow each search to the subjects of its search query, so that the search reads the passages of the right subject, without losing the answer to a wrong plan.

#### Acceptance criteria

1. For each search query, THE planner SHALL make one model call, given the search query and the subject vocabulary, which returns the planned subjects: none, or up to `planner_max_subjects` different names of the vocabulary; `"all"` allows up to every name of the vocabulary.
2. THE subject filter of a search query SHALL keep the chunks whose `subjects` hold at least one of its planned subjects.
3. THE subject filter SHALL fail open: WHEN the planner returns no name, a name outside the vocabulary, a name twice, or more names than `planner_max_subjects` allows, THE search query SHALL be searched without the subject filter, and the response SHALL say why.
4. THE planner model and the instructions it is given SHALL be settings of `settings.toml`; the planner reads the subject vocabulary of `[subjects]`, the list that the tagger of stage 2 reads.
5. THE planner SHALL change neither the access filter, nor the recency range, nor the run parameters; it returns no date.

## Requirement 6: Recency filter

**User story:** As an employee or a manager, I want to pick the period in which the documents were updated, so that the answer comes only from the documents of that period.

#### Acceptance criteria

1. THE recency range SHALL come only from the request, as in the course lab (`02-filtering/search.py`: "a cutoff the USER picks"): its optional field `updated`, an object with two optional keys, `from` and `to`, each a date written `YYYY-MM-DD`. Neither the question nor the planner sets it; the planner returns no date (Requirement 5.5).
2. `updated` SHALL be request data, not a run parameter: it goes into the metadata of the message, with the id, the original question and the access level, and `parameters` cannot hold it (Requirement 3.2).
3. THE retrieval SHALL filter every search of every search query by `last_updated`: with `from` alone, on or after `from`; with `to` alone, on or before `to`; with both, between them, both ends included. WHEN the request has no `updated`, or `updated` holds neither key, there is no recency filter.
4. THE query SHALL NOT refuse a recency range for its dates: a `from` later than `to`, a date after the date of the run, and a range that holds no document are applied as written. WHEN the recency filter leaves no candidate, THE retrieval SHALL NOT search without it; the reranker keeps no chunk, and the answer says that the documents do not answer (Requirements 9.4, 10.2 and 10.3).
5. A malformed `updated` (not an object, a key other than `from` and `to`, or a value that is not a date written `YYYY-MM-DD`) SHALL be refused as Requirement 1.4 says.

## Requirement 7: Query embedding

**User story:** As a developer, I want each search query embedded by the model that embedded the chunks, so that the vector search compares like with like.

#### Acceptance criteria

1. THE query SHALL give each search query one vector, computed with one request from the search query's text by the embedding model of `[embedding]`, the model with which ingest embedded the chunks.
2. THE query SHALL name no embedding model of its own; `[embedding]` stays the only place that names it, and a request cannot change it (Requirement 3.2).

## Requirement 8: Retrieval

**User story:** As a developer, I want vector or hybrid search, chosen per run, with the same filters on every search, so that exercise 3 compares the two on equal terms.

#### Acceptance criteria

1. For each search query, THE retrieval SHALL return up to `retrieve_n` candidates, ranked from 1, each with its text, `source`, `audience`, `last_updated` and `subjects`.
2. WHEN `search` is `vector`, THE retrieval SHALL make one vector search with the search query's vector.
3. WHEN `search` is `hybrid`, THE retrieval SHALL make a vector search with the search query's vector and a BM25 search of the search query's text over the chunk texts, each for up to `retrieve_n` chunks, fuse the two ranked lists by reciprocal-rank fusion, and keep the first `retrieve_n` of the fused list, so that the reranker gets as many candidates with either search.
4. Every search SHALL carry the access filter, the recency filter of the request when it has one, and the subject filter of its search query when it has one; WHEN `search` is `hybrid`, both of its searches carry the same filters.
5. WHEN the search of a search query with its subject filter returns no candidate, THE retrieval SHALL search again without the subject filter, with the access filter and the recency filter of the request, and the response SHALL say so. No search runs without the access filter, or without the recency filter of a request that has one. WHEN the search runs again, THE final message SHALL record for that search query, as a quality signal, the planned subjects with which the search found no candidate, and the number of candidates the search without the subject filter found, so that the eval of stage 4 can count how often the planned subjects found nothing.
6. THE retrieval SHALL call no model and SHALL reach Weaviate only through the db module.
7. THE design SHALL choose where the fusion runs, in Weaviate's own hybrid query or in the project's code over two result lists, and its constant, so that 8.3 holds.

## Requirement 9: Reranking

**User story:** As a developer, I want a listwise LLM reranker to keep the few candidates that answer the original question, so that the answer is written from the best passages.

#### Acceptance criteria

1. THE reranking SHALL take the candidates of all search queries together, in retrieval order (the candidates of the first search query by rank, then those of each next search query that are not listed yet), each chunk once even when more than one search query found it; and it SHALL make one model call, given the original question and the candidates, each with its text and an id that names its chunk, which returns the ids of the candidates it keeps, most relevant first.
2. THE call SHALL ask for structured output whose schema lists the ids of the candidates as an enum, so that the model can name no other chunk.
3. THE reranking SHALL drop a repeated id, keeping its first place, and SHALL keep at most `top_k` chunks, the first ones in the model's order; the kept chunks go to the answering in that order.
4. WHEN there is no candidate, THE reranking SHALL make no model call and keep no chunk.
5. A model answer that breaks the form SHALL NOT stop the query: WHEN nothing valid is left of it, the model naming no candidate or giving no answer that the schema reads (a refusal), THE reranking SHALL keep the first `top_k` candidates in retrieval order, and the response SHALL say so.
6. WHEN the model call of the reranking fails, an API error after the retries of the OpenAI client, THE query SHALL stop as Requirement 1.10 says.
7. THE reranking model and the instructions it is given SHALL be settings of `settings.toml`.

## Requirement 10: Answering and citation

**User story:** As an employee or a manager, I want an answer written only from the documents I may read, with the source file of each claim, or a plain statement that they do not answer my question.

#### Acceptance criteria

1. THE answering SHALL make one model call, given the instructions of `[query.answering]`, the original question and the kept chunks in the reranker's order, each under a header line that names its source; it returns the text of the answer.
2. THE instructions SHALL tell the model to answer only from the given chunks, to cite the source of each fact in square brackets exactly as its header line writes it, and to say that the documents do not answer the question when they do not; the instructions of `[query.answering]` in `settings.toml` already say so.
3. WHEN there is no kept chunk, THE answering SHALL make its call with the original question and no chunk.
4. THE citation SHALL be code and call no model: it reads every citation of the answer and sorts the cited names into sources, the sources of the kept chunks, and unknown citations, every other name; each name is listed once, in the order in which the answer first cites it.
5. THE answering model SHALL be a setting of `[query.answering]`.

## Requirement 11: The final message and the report

**User story:** As a person or an agent reading the terminal, I want a plain report of the answer, where it comes from and how it was found; and as the eval of stage 4, I want to read the final message, without a change to query.

#### Acceptance criteria

1. THE final message SHALL carry, for its request:
   1. the id, the original question, the access level and its groups, and the recency range of the request, or that it has none;
   2. the run parameters and the model of each step;
   3. WHEN `rewriting` is on, the search queries the model returned, the ones the rewriting kept, and its repairs (Requirement 4.4);
   4. for each search query: its text; its planned subjects, or that it was searched without the subject filter and why; whether the retrieval searched again without the subject filter and, when it did, the planned subjects with which the search found no candidate and the number of candidates the search again found (Requirement 8.5); and its candidates in their retrieval order, each with its rank, `source`, `audience`, `last_updated` and `subjects`;
   5. the number of candidates the reranking was given; the kept chunks in the reranker's order, each with its `source`, `audience`, `last_updated` and text; and the repairs of the reranking: repeated ids dropped, ids past `top_k` left out, or the fallback of Requirement 9.5;
   6. the answer;
   7. the citations, sorted into sources and unknown citations.
2. THE query SHALL print as its response a plain-text report built from the final message, for a person and for an agent reading the terminal. It SHALL print no JSON and SHALL need no library beyond Python's standard library.
3. THE report SHALL hold these sections, in this order, with a blank line between sections. A field's label ends in a colon, and the values of the labels of one block start in the same column. A long value is wrapped at 80 characters and indented under its label.
   1. `Question:` the original question.
   2. `Access level:` the access level with its groups, as `employee (groups: all)`.
   3. `Period:` the recency range of the request, one for the whole request: `from <date>`, `to <date>`, `from <date> to <date>`, or `none`.
   4. `Answer:` the answer as the model wrote it, with its citations, on the lines below the label.
   5. `Sources:` each cited source that is the source of a kept chunk, numbered, in the order of its first kept chunk in the reranker's order, with `updated <last_updated>`; under it, for each kept chunk of that source, the start of the chunk's text in quotes, cut to one line. Then `Unknown citations:` with the unknown citations, or `none`. WHEN the answer cites no source of a kept chunk, `Sources:` SHALL give `none`.
   6. `How it was found:` for each search query, numbered, its text; under it `subjects:`, its planned subjects, or `none` and why; `candidates:`, every candidate with its rank and source, then their count in parentheses. WHEN the retrieval searched again without the subject filter, `subjects:` SHALL give the planned subjects followed by `-> 0 candidates`, and the next line SHALL give `searched again without the subject filter -> <N> candidates`, with `N` the number of candidates the search again found:

      ```text
        subjects:    devices_security_and_systems -> 0 candidates
                     searched again without the subject filter -> 10 candidates
      ```

      Then `Reranker:` as `kept <K> of <N>`, with `N` the number of candidates the reranking was given; under it, each kept chunk on its own line, in the reranker's order, with its number in that order and its source, aligned with the value column, the reranked top-k that exercise 1 asks to show. With no kept chunk, no line follows. Then `Repairs:` every repair of the rewriting (Requirement 4.4) and of the reranking (Requirements 9.3 and 9.5), one per line, or `none`.
4. WHEN the documents do not answer the question, THE `Answer` section SHALL show the model's statement that they do not (Requirement 10.2), and the other sections SHALL still show.
5. THE form of the report SHALL be this; the texts, dates and ranks show the form only, and `...` stands for what the example leaves out:

   ```text
   Question:      How do I get promoted?
   Access level:  employee (groups: all)
   Period:        none

   Answer:
     Promotions are decided in the review cycle, against the expectations of your
     next level [handbook/making-a-career.md]. For QA, the move from O3 to O4 asks
     for ... [handbook/titles-for-QA.md]

   Sources:
     1. handbook/making-a-career.md   updated 2024-02-21
        "Promotions at NovaOps happen when ..."
     2. handbook/titles-for-QA.md     updated 2025-04-13
        "A QA engineer moves from O3 to O4 when ..."
     Unknown citations: none

   How it was found:
     Search query 1: How do I get promoted?
       subjects:    careers_titles_and_promotions, performance_and_feedback
       candidates:  1 handbook/making-a-career.md, 2 handbook/titles-for-QA.md,
                    3 handbook/titles-for-programmers.md, ... (10)
     Reranker:      kept 3 of 10
                    1 handbook/making-a-career.md
                    2 handbook/titles-for-QA.md
                    3 handbook/titles-for-programmers.md
     Repairs:       none
   ```

6. THE final message SHALL be the same whether the command or the eval runs the pipeline; the eval reads it through its own collector (Requirement 14.3), not through the report.
7. THE final message and the report SHALL hold no text of a chunk whose `audience` is not one of the groups of the request's access level.

## Requirement 12: Models, settings and cost

**User story:** As Yuri, I want to know which models query calls and what one request costs, so that the USD 100 OpenAI credit lasts through the eval runs of stage 4.

#### Acceptance criteria

1. THE design SHALL choose the OpenAI model of each LLM step of query (rewriting, subject planning, reranking and answering), each checked on OpenAI's deprecations page and on its model page, with its price checked on OpenAI's site on the day of the choice; `settings.toml` SHALL name each model with that price and date in a comment, as `[ingest.tagging]` does. Query embedding uses the model of `[embedding]`.
2. THE model, its reasoning effort when the model takes one, and the instructions of each LLM step SHALL be keys of `settings.toml`, in a table of query per step, as `[ingest.tagging]` and `[query.answering]` hold them.
3. THE design SHALL state the cost of one request with its conditions: the model calls, the tokens sent to each model (the question, the candidates, the kept chunks), the reasoning tokens paid as output given as a range, and the prices used; for the default run parameters, and for `rewriting` on with `rewriting_max_queries` (5) search queries and `search` `hybrid`.
4. THE query SHALL call OpenAI only through the strategies of its steps: per request at most one rewriting call; per search query one planning call and one embedding call; per request at most one reranking call and one answering call.
5. WHEN this stage adds or changes a key of `settings.toml`, THE settings module and its tests SHALL be updated by the `settings-from-toml` skill in the same change, and `uv run pytest` SHALL pass, the test that loads the real `settings.toml` among them.

## Requirement 13: db module operations of query

**User story:** As a developer, I want query to search through the same db module that ingest, the setup and the doctor use, so that the Weaviate client keeps one owner and no search can leave out the access filter.

#### Acceptance criteria

1. THE db module SHALL gain the search operations that query needs, and no others: a vector search, a BM25 search, and a hybrid search only when the design runs the fusion in Weaviate (Requirement 8.7). Each takes a limit, the groups, and optionally the subjects and the recency range: it finds only chunks whose `audience` is one of the groups, whose `subjects` hold one of the subjects when subjects are given, and whose `last_updated` lies in the range, both ends included, when `from`, `to` or both are given.
2. THE groups SHALL be a required input of every search operation; a search with no group finds no chunk.
3. THE operations SHALL take and return values of the project. A found chunk carries an identity that tells whether two searches found the same chunk (Requirement 9.1), its text, its `source`, `corpus`, `audience`, `last_updated` and `subjects`, and its rank. No object of `weaviate-client` leaves the db module (stage 1, Requirement 2.4).
4. THE search operations SHALL write nothing.
5. WHEN Weaviate stops answering during a search, THE db module SHALL raise the error of stage 1, Requirement 2.8.

## Requirement 14: Pipeline structure

**User story:** As a developer, I want one handler per step, built the same way for the command and the eval, so that each step is tested alone and the eval measures the pipeline that answers a user.

#### Acceptance criteria

1. THE query SHALL be a yapypl pipeline with these handlers, in this order: a feeder that returns one message per request, with its metadata (the id, the original question, the access level with its groups, and the recency range) and the original question as its one search query; a rewriting processor, only when `rewriting` is on; a subject planning processor; a query embedding processor; a retrieval processor; a reranking processor; an answering processor; a citation processor; and a collector. The message of a request never splits; the pipeline has no splitter.
2. Each search query SHALL gather its own planned subjects, vector and candidates along the pipeline.
3. `create_query_pipeline`, in `src/rag_advanced/query/main.py`, SHALL build the pipeline from the run's settings with a feeder and a collector it is given: the command passes its feeder of one request and its collector of one response, and the eval of stage 4 passes its own, with the same processors.
4. THE handlers SHALL live in `src/rag_advanced/query/query_pipeline/`, each in the folder of its role (`feeder/`, `processors/<area>/`, `collector/`) in a module named after it, and the messages they pass in `shared/messages/`, as `docs/PROJECT_MAP.md` lays out.
5. Each handler that calls a model SHALL hold a strategy, kept in `strategy/` beside the handler's module: the strategy's interface, its factory and one module per implementation.
6. THE query SHALL use only the public names of yapypl (`from yapypl import ...`).

## Requirement 15: Tests

**User story:** As a developer, I want tests that prove each step and the access filter without spending money, and tests that prove the searches on the real Weaviate without touching the real index.

#### Acceptance criteria

1. WHEN `uv run pytest` runs, THE tests SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model; the strategies are replaced by stubs, and `ChunkDatabase` by a stub.
2. THE tests of `uv run pytest` SHALL cover: each refusal of a request (not a JSON object, a missing field, an unknown field, an unknown access level, an empty question, a parameter that is not a run parameter, `access_employee` among them, and each malformed `updated`), each before any model call; a group of `[access]` that is not a value of `Audience`; each collection state and an empty collection; the groups passed to every search for each access level, the search again without the subject filter among them; the pipeline with `rewriting` on and off; each invalid answer of the rewriting; the planner's answers, valid and each invalid kind, and the search without the subject filter; the recency range passed to every search: `from` alone, `to` alone, both, none, and a `from` later than `to`, which is passed as written; vector and hybrid search, and the fusion of two fixed lists; the search again without the subject filter, which keeps the access filter and the recency filter; the reranking of the candidates of two search queries with a chunk found twice, `top_k` and fewer candidates, each invalid answer, and no candidate; what the answering strategy is given; the sorting of the citations; the final message and the printed response; the whole pipeline with stubs for an employee, down to the chunks the answering strategy is given.
3. Tests that call OpenAI SHALL carry the marker `integration`: one call of each OpenAI strategy (rewriting, planning, query embedding, reranking and answering). They run only on Yuri's word (`uv run pytest -m integration`).
4. Tests that need the local Weaviate SHALL carry the marker `weaviate` and SHALL run on `TestNovaOpsChunk`, as stage 2, Requirement 11.4, says: created from the collection definition, its collection check `matching` before any write, deleted at their end; `NovaOpsChunk` is never touched. They call no model; their vectors are fixed numbers.
5. THE `weaviate` tests SHALL cover: the vector search returns the chunks nearest to the vector first; the groups `all` find no chunk of the group `manager`, also when it is the nearest; the groups `all` and `manager` find both; no group finds no chunk; the subject filter finds the chunks that hold any of the subjects; the recency filter finds the chunks whose `last_updated` lies in the range, with `from` alone, `to` alone and both, both ends included, and a `from` later than `to` finds no chunk; the BM25 search finds a chunk by an exact term of its text (`O4`); the hybrid search, when the design runs the fusion in Weaviate.
6. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 16: Acceptance

**User story:** As Yuri, I want to see the first acceptance point of the brief on the real collection, so that stage 4 starts from a working pipeline.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass and `make doctor` reports `ready` on the collection that stage 2 filled, WHEN on Yuri's word `uv run query` runs with the question and the access level of `L6_PROMO` (employee) and of `PROMO_REPORT_MANAGER` (manager) from `evals/eval_questions.jsonl`, with the default run parameters, THEN each SHALL exit with code 0, and its response SHALL show the access level with its groups, the planned subjects, the candidates, the kept chunks, and the answer with its citations.
2. In the response for `L6_PROMO`, every candidate and every kept chunk SHALL have `audience` `all`.
3. WHEN on Yuri's word `L6_PROMO` runs with `search` `hybrid`, and `REWRITE_SIDE_JOB_LAPTOP` (employee) with `rewriting` on, THEN each SHALL exit with code 0; the second response SHALL show two search queries, each with its planned subjects and candidates.
4. For each run, the acceptance SHALL record whether the `expected_source` of the question is among the kept chunks and among the cited sources. These are recorded, not conditions of passing: measuring is the work of stage 4.
5. Each run calls OpenAI and costs what the design's cost of one request states, under its conditions.

## Requirement 17: Documentation

**User story:** As whoever reads the project next, I want the map and the README to match what this stage adds.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL list, in the same change, every place this stage adds, and SHALL remove from "Decided but not yet created" every place this stage creates.
2. THE "Development" section of `README.md` SHALL give `uv run query '<request>'` with an example request, the fields of a request and the run parameters, that it calls OpenAI, and what one request costs with its conditions.
