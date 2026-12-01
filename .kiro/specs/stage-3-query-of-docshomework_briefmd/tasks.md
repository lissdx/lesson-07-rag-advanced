# Tasks: Stage 3, Query

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report). In every task:

- No call to OpenAI or any other model, except in task 16, and there only on Yuri's explicit word.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing code, then write the code until they pass.
- Each new package folder under `src/` gets an `__init__.py` that holds only a docstring, as in stages 1 and 2; `tests/` gets none, and every test file name is unique in the project.
- Where `requirements.md` and `design.md` differ, the design is followed: Requirement 15.2 still names the invalid answers of the rewriting and the reranking as errors, while Requirements 4.4 and 9.5 and the design repair them; task 15 reports the difference.

The build runs on `main` in this repository, without a worktree, as stages 1 and 2 did. Every path below is relative to the repository root. `query_pipeline/` stands for `src/rag_advanced/query/query_pipeline/`, and `tests/query_pipeline/` for `tests/query/query_pipeline/`.

- [x] 1. Add the new settings
  - Edit `settings.toml` as design "Settings" shows. In `[query.defaults]`: the new comment above the table, the comments of its keys, and `rewriting_max_queries = 5` after `rewriting`. After it, `[query.rewriting]`, `[query.planning]` and `[query.reranking]`. In `[query.answering]`: `model` and `reasoning_effort` above the present `instructions`, which stay as they are. In "Shared", before `[embedding]`: `[access]` with its comment. The comment at the top of the file names only the eval's judges as not yet chosen.
  - Run the `settings-from-toml` skill, **Update**: it adds `rewriting_max_queries` to `QueryDefaults`, the models `QueryRewriting`, `QueryPlanning` and `QueryReranking` (fields of `Query`), `model` and `reasoning_effort` to `QueryAnswering`, and `Access` (field `access` of `Settings`), with their values in `settings_data()` of `tests/test_settings.py`. `reasoning_effort` is `Literal["none", "low", "medium", "high", "xhigh", "max"]`, the closed set of its comment; the groups of `Access` are `tuple[str, ...]`.
  - Then by hand (D13): type `rewriting_max_queries`, `retrieve_n` and `top_k` as `PositiveInt`, and add to `tests/test_settings.py` one test per key that a value of 0 is refused by `apply_parameters(..., "query", ...)`.
  - Verify: `uv run pytest` passes, the test that loads the real `settings.toml` among them; `load_settings().access.manager` is `("all", "manager")`; `load_settings().query.reranking.model` is `gpt-6-luna`.
  - _Requirements: 2.1, 3.1, 3.4, 4.3, 4.7, 5.4, 9.7, 10.5, 12.1, 12.2, 12.5_

- [x] 2. Extend the db module
  - [x] 2.1 Add to `tests/db/test_collection_definition.py`: the fields of `FoundChunk` without `chunk_id` and `rank` are the property names of `CHUNK_COLLECTION_DEFINITION`, in the same order. Add to `tests/db/test_chunk_database.py`: `search_by_vector` and `search_by_keywords` with a `ChunkFilter` of no group return `[]` and never reach the client. Run them and see them fail.
    - _Requirements: 13.2, 13.3, 15.1_
  - [x] 2.2 Add `FoundChunk` to `src/rag_advanced/db/collection_definition.py`, as design "`collection_definition.py` (addition)" says.
    - Verify: `uv run pytest -k collection_definition` passes.
    - _Requirements: 13.3_
  - [x] 2.3 Add to `tests/db/test_chunk_database_weaviate.py`, every test marked `weaviate`, on `TestNovaOpsChunk` with fixed vectors and chunks of both groups and of several dates and subjects, the cases of Requirement 15.5 and design "Testing":
    - the nearest chunk comes first;
    - the groups `all` find no chunk of the group `manager`, also when it is the nearest;
    - the groups `all` and `manager` find both;
    - no group finds none;
    - the subjects find the chunks that hold any of them;
    - `from` alone, `to` alone and both find the chunks in the range, with both ends included;
    - `from` later than `to` finds none;
    - `search_by_keywords` finds a chunk by `O4` in its text.
    
    Start the local Weaviate (`make weaviate-up`, `make weaviate-ready`), run `uv run pytest -m weaviate` and see the new tests fail for the missing operations.
    - _Requirements: 15.4, 15.5_
  - [x] 2.4 Add `RecencyRange`, `ChunkFilter`, `search_by_vector` and `search_by_keywords` to `src/rag_advanced/db/chunk_database.py`, as design "`chunk_database.py` (additions)" and D6 say:
    - the filters are built by `_where`;
    - the date bounds are built by `_property_value`;
    - the private context turns `WeaviateConnectionError` and `WeaviateGRPCUnavailableError` into `DatabaseUnavailableError`.
    - Verify: `uv run pytest -m weaviate` passes, the tests of stage 2 among them; `make doctor` still reports `ready` and `NovaOpsChunk` `matching`; searching `src/` and `tests/` for `import weaviate` and `from weaviate` finds only `chunk_database.py`; `uv run pytest` passes.
    - _Requirements: 2.3, 6.3, 13.1, 13.2, 13.3, 13.4, 13.5_

- [x] 3. Write the messages
  - Write `query_pipeline/shared/messages/` with the modules of design "Messages": `request_metadata.py`, `question_message.py`, `planned_question_message.py`, `embedded_question_message.py`, `retrieved_chunks_message.py`, `reranked_chunks_message.py`, `answer_message.py` and `cited_answer_message.py`. Each value of the table goes in the module of the table; each message is a frozen dataclass that subclasses `Message` of yapypl, each value a frozen dataclass. Add the `__init__.py` files of `src/rag_advanced/query/`, `query_pipeline/`, `query_pipeline/shared/` and `query_pipeline/shared/messages/`.
  - The messages are tested through the handlers that create them (tasks 4 to 12).
  - Verify: `uv run pytest` passes.
  - _Requirements: 11.1, 14.2, 14.4_

- [x] 4. Write the check of a request
  - [x] 4.1 Write `tests/query_pipeline/shared/test_query_request.py`:
    - every row of the table of `check_query_request` in design "`query_pipeline/shared/query_request.py`", each with its line;
    - the order of the checks: a request with an unknown field and an unknown access level gets `access denied`;
    - a request without `id` gets a 32-character hex id;
    - `updated` absent and `updated: {}` give no range; `from` alone, `to` alone and both give their `RecencyRange`; `from` later than `to` is not refused;
    - the groups of each access level are `Audience` values;
    - `check_access_settings` refuses a group outside `Audience`, naming the access level and the group;
    - `create_question_message` returns one search query, the original question, no rewriting, and the run description of the settings.
    
    Run them and see them fail.
    - _Requirements: 1.2, 1.3, 1.4, 1.5, 2.2, 3.2, 6.1, 6.2, 6.4, 6.5, 15.2_
  - [x] 4.2 Write `query_pipeline/shared/query_request.py` with `AccessSettingsError`, `RequestRefusedError`, `AccessDeniedError`, `InvalidRequestError`, `QueryRequest`, `check_access_settings`, `check_query_request` and `create_question_message`, as design and D7, D14, D17 and D18 say.
    - Verify: `uv run pytest` passes.
    - _Requirements: 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 3.2, 6.1, 6.2, 6.5_

- [x] 5. Write the feeder and the collector
  - [x] 5.1 Write `tests/query_pipeline/feeder/test_question_feeder_handler.py` and `tests/query_pipeline/collector/test_cited_answer_collector_handler.py`: the messages in their order; `finish` with no message returns `()`. Run them and see them fail.
    - _Requirements: 14.1, 14.3_
  - [x] 5.2 Write `query_pipeline/feeder/question_feeder_handler.py` (`QuestionFeederHandler`, name `questions`) and `query_pipeline/collector/cited_answer_collector_handler.py` (`CitedAnswerCollectorHandler`, name `cited-answers`).
    - Verify: `uv run pytest` passes.
    - _Requirements: 14.1, 14.3, 14.4_

- [x] 6. Write the rewriting
  - [x] 6.1 Write `tests/query_pipeline/processors/rewriting/test_query_rewriting_processor_handler.py` with `StubQueryRewritingStrategy`, covering design "Rewriting":
    - one and several search queries are kept, stripped;
    - empty and whitespace-only ones are dropped;
    - more than `rewriting_max_queries` are cut to the first;
    - no search query, and only empty ones, keep the original question;
    - each case gives its repair line, and a clean answer gives none;
    - `RewritingReport.returned` holds the answer as given.
    
    Run them and see them fail.
    - _Requirements: 4.2, 4.4, 4.5, 15.2_
  - [x] 6.2 Write `query_pipeline/processors/rewriting/strategy/query_rewriting_strategy.py` (`QueryRewritingStrategy`) and `query_pipeline/processors/rewriting/query_rewriting_processor_handler.py` (`QueryRewritingProcessorHandler`, name `query-rewriting`).
    - Verify: `uv run pytest` passes.
    - _Requirements: 4.2, 4.4, 4.5, 14.5_
  - [x] 6.3 Write `tests/query_pipeline/processors/rewriting/strategy/test_openai_query_rewriting_strategy.py`. With `StubOpenAIClient`, which records `requests`:
    - the request carries the model, `reasoning={"effort": "low"}`, the instructions, the input of design "Rewriting" and the schema `SearchQueries`;
    - a refusal returns `()`;
    - `QueryRewritingStrategyFactory.create` returns an `OpenAIQueryRewritingStrategy`.
    
    Add one test marked `integration`: a real call on the question of `REWRITE_SIDE_JOB_LAPTOP` returns at least one search query. Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 4.2, 4.7, 15.1, 15.3_
  - [x] 6.4 Write `query_pipeline/processors/rewriting/strategy/openai_query_rewriting_strategy.py` (`OpenAIQueryRewritingStrategy`, with `from openai import OpenAI as OpenAIClient`) and `strategy/query_rewriting_strategy_factory.py` (`QueryRewritingStrategyFactory`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 4.2, 4.7, 12.4, 14.5_

- [x] 7. Write the subject planning
  - [x] 7.1 Write `tests/query_pipeline/processors/planning/test_subject_planning_processor_handler.py` with `StubSubjectPlanningStrategy`:
    - one and several valid names are kept in the model's order;
    - an empty answer, a repeated name, a name outside `[subjects]` and more names than allowed each give `subjects=()` with their reason;
    - `planner_max_subjects` `"all"` asks for at most nine, and `2` asks for at most two;
    - each search query of a message is planned.
    
    Run them and see them fail.
    - _Requirements: 5.1, 5.2, 5.3, 15.2_
  - [x] 7.2 Write `query_pipeline/processors/planning/strategy/subject_planning_strategy.py` (`SubjectPlanningStrategy`) and `query_pipeline/processors/planning/subject_planning_processor_handler.py` (`SubjectPlanningProcessorHandler`, name `subject-planning`).
    - Verify: `uv run pytest` passes.
    - _Requirements: 5.1, 5.3, 5.5, 14.5_
  - [x] 7.3 Write `tests/query_pipeline/processors/planning/strategy/test_openai_subject_planning_strategy.py`. With `StubOpenAIClient`:
    - the model, `reasoning={"effort": "low"}`, the instructions and the input of design "Subject planning";
    - the nine names as the enum of the schema;
    - a refusal returns `()`;
    - the factory creates an `OpenAISubjectPlanningStrategy`.
    
    Add one test marked `integration`: a real call on the question of `L6_PROMO` returns names of the vocabulary only. Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 5.1, 5.4, 15.1, 15.3_
  - [x] 7.4 Write `strategy/openai_subject_planning_strategy.py` (`OpenAISubjectPlanningStrategy`) and `strategy/subject_planning_strategy_factory.py` (`SubjectPlanningStrategyFactory`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 5.1, 5.4, 12.4, 14.5_

- [x] 8. Write the query embedding
  - [x] 8.1 Write `tests/query_pipeline/processors/query_embedding/test_query_embedding_processor_handler.py` with `StubQueryEmbeddingStrategy`: one vector per search query, in order, with its planned search query. Write `strategy/test_openai_query_embedding_strategy.py` with `StubOpenAIClient`: the request holds exactly `model="text-embedding-3-large"` and `input=[text]` (D2), and `QueryEmbeddingStrategyFactory.create` returns an `OpenAIQueryEmbeddingStrategy`. Add one test marked `integration`: a real call returns 3072 floats. Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 7.1, 7.2, 15.1, 15.3_
  - [x] 8.2 Write `query_pipeline/processors/query_embedding/strategy/` (`query_embedding_strategy.py`, `openai_query_embedding_strategy.py`, `query_embedding_strategy_factory.py`) and `query_pipeline/processors/query_embedding/query_embedding_processor_handler.py` (`QueryEmbeddingProcessorHandler`, name `query-embedding`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 7.1, 7.2, 12.4, 14.5_

- [x] 9. Write the retrieval
  - [x] 9.1 Write the tests under `tests/query_pipeline/processors/retrieval/`:
    - `test_retrieval_processor_handler.py` with `StubRetrievalStrategy`, which records every `ChunkFilter` and limit it gets:
      - the groups of `employee` and of `manager`, the subjects and the recency range in every call, `limit=retrieve_n`;
      - an empty result with subjects is searched again with `subjects=()`, the groups and the range kept, and records `SubjectFilterRetry` with the subjects and the new count;
      - no retry without subjects, and none after a result;
      - an empty result with a recency range alone gives no candidate and no retry.
    - `strategy/test_hybrid_retrieval_strategy.py` with `StubChunkDatabase`:
      - both searches get the same filter and `retrieve_n`;
      - the reciprocal-rank fusion of two fixed lists, with the order, a tie broken by the vector rank, a chunk in one list only, the cut to the limit, and ranks from 1.
    - `strategy/test_vector_retrieval_strategy.py`: one vector search.
    - `strategy/test_retrieval_strategy_factory.py`: `vector` and `hybrid` each create their class.
    
    Run them and see them fail.
    - _Requirements: 2.3, 2.4, 6.3, 6.4, 8.1, 8.2, 8.3, 8.4, 8.5, 15.2_
  - [x] 9.2 Write `query_pipeline/processors/retrieval/strategy/`, as D4 and D9 say:
    - `retrieval_strategy.py`;
    - `vector_retrieval_strategy.py`;
    - `hybrid_retrieval_strategy.py`, with `_RRF_K = 60`;
    - `retrieval_strategy_factory.py`.
    
    Then write `query_pipeline/processors/retrieval/retrieval_processor_handler.py` (`RetrievalProcessorHandler`, name `retrieval`).
    - Verify: `uv run pytest` passes.
    - _Requirements: 2.3, 2.4, 6.3, 6.4, 8.1 to 8.7, 14.5_

- [x] 10. Write the reranking
  - [x] 10.1 Write `tests/query_pipeline/processors/reranking/test_reranking_processor_handler.py` with `StubRerankingStrategy`, which records its calls:
    - the candidates of two search queries, one chunk found by both, are given once, in retrieval order;
    - `top_k` are kept in the model's order; fewer named are kept as named;
    - an id that is not a candidate, a repeated id and more than `top_k` ids are each repaired with their line;
    - nothing valid, and a refusal `()`, keep the first `top_k` candidates in retrieval order with the fallback line;
    - no candidate makes no call and keeps none;
    - `candidate_count`.
    
    Run them and see them fail.
    - _Requirements: 9.1, 9.3, 9.4, 9.5, 15.2_
  - [x] 10.2 Write `query_pipeline/processors/reranking/strategy/reranking_strategy.py` (`RerankingStrategy`) and `query_pipeline/processors/reranking/reranking_processor_handler.py` (`RerankingProcessorHandler`, name `reranking`).
    - Verify: `uv run pytest` passes.
    - _Requirements: 9.1, 9.3, 9.4, 9.5, 14.5_
  - [x] 10.3 Write `tests/query_pipeline/processors/reranking/strategy/test_listwise_reranking_strategy.py`. With `StubOpenAIClient`:
    - the ids `p1` to `pN` in the order of the candidates, and the enum of the schema built for the call;
    - the input of design "Reranking", the model and `reasoning={"effort": "medium"}`;
    - the ids of the answer turned back into chunk ids, repeats kept;
    - a refusal returns `()`;
    - `RerankingStrategyFactory.create` returns a `ListwiseRerankingStrategy`.
    
    Add one test marked `integration`: a real call on five fixed passages returns ids among them. Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 9.1, 9.2, 9.7, 15.1, 15.3_
  - [x] 10.4 Write `strategy/listwise_reranking_strategy.py` (`ListwiseRerankingStrategy`) and `strategy/reranking_strategy_factory.py` (`RerankingStrategyFactory`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 9.1, 9.2, 9.7, 12.4, 14.5_

- [x] 11. Write the answering and the citation
  - [x] 11.1 Write the tests under `tests/query_pipeline/processors/`:
    - `answering/test_answering_processor_handler.py` with `StubAnsweringStrategy`: the original question and the kept chunks in order reach the strategy; the answer is carried.
    - `answering/strategy/test_openai_answering_strategy.py` with `StubOpenAIClient`:
      - the model, `reasoning={"effort": "medium"}` and the instructions of `[query.answering]`;
      - one `Document: <source>` block per chunk in order, then `Question:`; `Documents: none` with no chunk;
      - the factory creates an `OpenAIAnsweringStrategy`;
      - one test marked `integration`: a real call on two fixed chunks returns a text.
    - `citation/test_citation_processor_handler.py`:
      - sources and unknown citations;
      - two names in one pair of brackets, split at `,` and `;`;
      - each name once, in the order of first citation;
      - an answer without brackets gives none.
    
    Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 15.1, 15.2, 15.3_
  - [x] 11.2 Write `query_pipeline/processors/answering/strategy/` (`answering_strategy.py`, `openai_answering_strategy.py`, `answering_strategy_factory.py`), `query_pipeline/processors/answering/answering_processor_handler.py` (`AnsweringProcessorHandler`, name `answering`) and `query_pipeline/processors/citation/citation_processor_handler.py` (`CitationProcessorHandler`, name `citation`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 10.1 to 10.5, 12.4, 14.5_

- [x] 12. Write the command `query`
  - [x] 12.1 Write `tests/query/test_query_main.py`, with the cases of design "Testing" and in the way of `tests/ingest/test_ingest_main.py` (a `tmp_path` with a copy of `settings.toml`, a `.env.example` naming `OPENAI_API_KEY`, the variable set or removed with `monkeypatch`):
    - **`create_query_pipeline`** with stub strategies over a `StubChunkDatabase` that holds chunks of both groups and applies the groups, subjects and range it is given, run with `anyio.run`:
      - for an employee, no chunk of the group `manager` reaches `StubAnsweringStrategy`;
      - with `rewriting` off, no rewriting call; with it on, the rewritten search queries are each planned, embedded and retrieved.
    - **`main`**, with `ChunkDatabase`, `OpenAIClient` and `create_query_strategies` replaced (`monkeypatch`):
      - each row of the errors table of design "`src/rag_advanced/query/main.py`";
      - the refusals and the settings errors before any strategy is created;
      - a given `top_k` reaches the reranking;
      - every error returns 1, success 0, and no output shows the secret's value.
    - **`format_report`**:
      - each form of `Period:`;
      - the sources with their dates and chunk starts, and unknown citations;
      - `subjects:` with a reason, and the two retry lines;
      - the candidates wrapped at 80 characters;
      - the kept chunks under `Reranker:`, and no line with none kept;
      - the repairs in order, and the `none` forms;
      - an answer that says the documents do not answer, with every section shown.
    
    Run them and see them fail.
    - _Requirements: 1.3 to 1.11, 2.3, 2.4, 3.3, 4.1, 11.2, 11.3, 11.4, 11.6, 11.7, 14.1, 14.3, 15.2_
  - [x] 12.2 Write `src/rag_advanced/query/main.py` with `QueryStrategies`, `create_query_strategies`, `create_query_pipeline`, `format_report` and `main`, as design "`src/rag_advanced/query/main.py`", D11 and D12 say. Add `query = "rag_advanced.query.main:main"` under `[project.scripts]` in `pyproject.toml`.
    - Verify:
      - `uv run pytest` passes;
      - `uv run query --help` shows the one argument `request`;
      - `uv run query '{"question": "How do promotions work?", "access_level": "guest"}'` prints `access denied: access level 'guest' is not one of employee, manager` and exits with 1, before Weaviate and any model call.
    - _Requirements: 1.1 to 1.11, 11.2, 11.3, 11.4, 11.6, 14.1, 14.3, 14.6_

- [x] 13. Update the documentation
  - `docs/PROJECT_MAP.md`, as design "Documentation" says:
    - the tree shows `query/main.py`, the folders of `query_pipeline/` with their `strategy/` folders, `shared/query_request.py` and `shared/messages/`, and `tests/query/`;
    - "Decided but not yet created" keeps only the eval;
    - the row of `query_pipeline/` says it has no splitter.
  - `README.md`, "Development":
    - `uv run query '<request>'` with the example request of design "Documentation";
    - the fields of a request and the run parameters, with an example that has `updated` and `parameters`;
    - that it calls OpenAI, and that one request costs about USD 0.002 to 0.005 at the defaults and about USD 0.004 to 0.009 with rewriting into five search queries and hybrid search, under the conditions of design "Cost of one request".
  - _Requirements: 17.1, 17.2_

- [x] 14. Check the stage without a model call
  - Done with one gap, reported in task 15: the run with Weaviate stopped was not done, because `docker` is refused in the agent's sandbox (`~/.docker/config.json`: operation not permitted), as in stage 2; it is left to Yuri.
  - Run `uv run pytest` with Weaviate stopped (`make weaviate-down`): it passes. Bring Weaviate back (`make weaviate-up`, `make weaviate-ready`). When `docker` is refused in the agent's sandbox, as in stage 2, leave this step to Yuri and report it.
  - Run `uv run pytest -m weaviate`: it passes, and `make doctor` then reports `ready`, the collection `NovaOpsChunk` `matching`.
  - Run, each before any model call:
    - `uv run query '{"access_level": "employee"}'` → `access denied` and exit 1;
    - `uv run query '{"question": "x", "access_level": "employee", "parameters": {"access_employee": ["all", "manager"]}}'` → `invalid request` and exit 1;
    - `uv run query '{"question": "x", "access_level": "employee", "parameters": {"top_k": 0}}'` → `parameters:` and exit 1.
  - Check the imports:
    - `openai` is imported only by the OpenAI strategies, their factories (for the type of the client) and `query/main.py`, besides the files of ingest;
    - `weaviate` only by `chunk_database.py`.
  - _Requirements: 1.3, 1.4, 3.2, 3.3, 13.3, 15.1, 15.4_

- [x] 15. Write the required report
  - The report of `src/CLAUDE.md`:
    - what changed;
    - one line per new module with its responsibility and consumers: the request check, the nine handlers, the six strategy families with their factories, the messages, `FoundChunk`, `ChunkFilter`, the two search operations, and `query/main.py`;
    - the commands run in tasks 1 to 14, with what each showed;
    - the checks not run: task 16, which needs Yuri's word.
  - Problems outside the task:
    - design "Known behaviour": the hints of a collection state without a single owner, and the date rule repeated from ingest;
    - the lines of `requirements.md` that differ from the decisions taken after its approval: Requirement 15.2 on the invalid answers of the rewriting and the reranking; Requirement 16.2 on `audience`, which the report does not show; Requirement 16.3 on exactly two search queries.
  - Open decisions.
  - _Requirements: all_

- [x] 16. Run the acceptance with OpenAI (on Yuri's word)
  - Passed, run by Athena on Yuri's word: `uv run pytest -m integration tests/query` 5 passed; the four requests each exit 0, and each report shows the access level with its groups, the planned subjects, the candidates, the kept chunks under `Reranker:` and the cited answer. `L6_PROMO`, vector and hybrid: every candidate and kept chunk under `handbook/`; `handbook/making-a-career.md` kept and cited. `REWRITE_SIDE_JOB_LAPTOP`: two search queries; `handbook/moonlighting.md` and `handbook/managing-work-devices.md` both kept and cited. `PROMO_REPORT_MANAGER`: `manager_playbook/promotion.md` is not among the candidates, so neither kept nor cited (issue #1, for stage 4). Before them, task 14's run with Weaviate stopped: `uv run pytest` 317 passed; `uv run pytest -m weaviate` 17 passed; `make doctor` `ready`. The real reasoning tokens were not read, so "Cost of one request" stays an estimate.
  - The agent runs this task only when Yuri says so, each step at a time; each step spends money under the conditions of design "Cost of one request".
  - **Integration tests:** `uv run pytest -m integration tests/query`. The five query strategy tests pass. Cost: under USD 0.01. The ingest `integration` tests are left out, because they cost under USD 0.02 more and were run in stage 2.
  - **The two requests of the first acceptance point.** Each exits with 0 and its report shows the access level with its groups, the planned subjects, the candidates, the kept chunks under `Reranker:`, and the answer with its citations. Cost: about USD 0.002 to 0.005 each.
    - `uv run query '{"question": "How do promotions work?", "access_level": "employee", "id": "L6_PROMO"}'`
    - `uv run query '{"question": "How do I get one of my reports promoted?", "access_level": "manager", "id": "PROMO_REPORT_MANAGER"}'`
  - **Requirement 16.2, for `L6_PROMO`:** every candidate and every kept chunk is under `handbook/`, whose 15 documents all have the audience `all`. The report shows no `audience` (design, "Testing").
  - **Hybrid search:** `uv run query '{"question": "How do promotions work?", "access_level": "employee", "id": "L6_PROMO", "parameters": {"search": "hybrid"}}'`. Exits with 0. Cost: about USD 0.002 to 0.005.
  - **Rewriting:** `uv run query '{"question": "Can I take a part-time job at another software company, and how long do I have to return my laptop when I leave?", "access_level": "employee", "id": "REWRITE_SIDE_JOB_LAPTOP", "parameters": {"rewriting": true}}'`. Exits with 0 and shows each search query the rewriting kept, with its planned subjects and candidates. Requirement 16.3 expects two search queries; the model chooses the number (Requirement 4.2), so a different number is reported to Yuri, not counted as a failure. Cost: about USD 0.002 to 0.007 with two search queries, under the conditions of design "Cost of one request".
  - **Record for each run** whether the `expected_source` of the question is among the kept chunks and among the cited sources (Requirement 16.4):
    - `L6_PROMO`: `handbook/making-a-career.md`;
    - `PROMO_REPORT_MANAGER`: `manager_playbook/promotion.md`;
    - `REWRITE_SIDE_JOB_LAPTOP`: `handbook/moonlighting.md` and `handbook/managing-work-devices.md`.
  - Report the real reasoning tokens if Yuri reads them from OpenAI's usage, so design "Cost of one request" can be corrected.
  - _Requirements: 12.3, 15.3, 16.1, 16.2, 16.3, 16.4, 16.5_
