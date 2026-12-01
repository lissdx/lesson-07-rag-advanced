# Homework brief

The starting point for writing the spec of this project. It says what the homework asks for, what is already decided, with the place in the repository where each decision lives, and what is still open. It is not the spec: the requirements and the design are written from it, together with Yuri.

Read with it: [`README.md`](../README.md), [`docs/PROJECT_MAP.md`](PROJECT_MAP.md), [`CLAUDE.md`](../CLAUDE.md) and [`src/CLAUDE.md`](../src/CLAUDE.md).

## Goal

An employee or a manager of NovaOps asks a question about company rules. The assistant searches only the documents this person may read, picks the passages that answer the question, and cites the source file of every claim. When the readable documents do not answer the question, it says so. An eval shows, with numbers, whether a change improved the search and the answer.

This pipeline is the retrieval core of the course's final project, the NovaOps internal assistant.

**First acceptance point.** The question how to get promoted, asked by an employee and by a manager (`L6_PROMO` and `PROMO_REPORT_MANAGER` in the eval set). For each, we can see the documents its access level may read, the passages the reranker kept, and the files the answer cites. When this works, it is the baseline for the rest of the homework.

## What the course asks

The assignment: `practice/lessons/lesson-07-rag-advanced/original/homework/README.md` in the course repository (`/Users/lissdx/dev/ClaudeCode/bmad-devops-experts-ai-engineer-2026`). All four exercises are required. The result is one working pipeline, a repeatable eval and a comparison of configurations. An honest result may be that a lever did not help on this corpus.

| Exercise | What we build | Done when |
| --- | --- | --- |
| 1. Assemble the pipeline | Re-index both corpora with the chunking of the Lesson 06 study. At query time: an access filter by access level that fails closed, an LLM subject planner whose filter fails open, a recency filter by document date; a wide retrieve, a listwise LLM reranker that keeps a small top-k, and an answer in which every claim cites its file. | One employee question and one manager question run end to end and show the access filter, the planned subjects, the reranked top-k and the cited answer. Manager-only text never reaches an employee's context. |
| 2. Prove it works | The labelled test set, an eval that computes Recall@k and MRR against `expected_source`, and three LLM judges: faithfulness, context relevance, completeness. | A baseline of the exercise 1 pipeline; then one lever at a time (chunk config, retrieve-N, rerank top-k, planner breadth), before and after on the same set, naming the lever that paid off. Where Recall@k/MRR and the judges' context relevance agree or disagree. |
| 3. Hybrid search | BM25 and vector search for the same query, each top-N, with the access filter on both, fused by reciprocal-rank fusion, then the same rerank and answer. | Hybrid against vector-only on the eval: which question types improve, for example an exact term such as a policy name or a level like O4, and where nothing changes or it gets worse. |
| 4. Query rewriting | One LLM call before retrieval turns a conversational question into a focused search query, or splits a two-part question into two; retrieve per query and merge; the answer still answers the original question. | Rewriting on and off with everything else equal, on context relevance and completeness, above all on the cross-source questions. |

The judges run only in the eval; a user's answer never waits for them.

## Already decided

| Decision | Where |
| --- | --- |
| The base is our Lesson 06 homework: its ingest and query pipelines, its layout and its rules. The lab's code is a reference only. Its own pipeline package is replaced by yapypl. | Lesson 06: `/Users/lissdx/dev/ClaudeCode/lesson-6-rag-work-labs/code/homework/` (code in `src/chunking_study/`, specs in `specs/`, results in `evals/RESULTS.md`) |
| Pipelines are built on yapypl `v0.1.0`, taken from its git tag; only its public names (`from yapypl import ...`). | `pyproject.toml`, `[tool.uv.sources]`; [yapypl](https://github.com/lissdx/yapypl) |
| The package is `src/rag_advanced/` with two applications, ingest and query, laid out as in Lesson 06. | "Structure" below |
| The vector store is Weaviate 1.40.5, one local node in Docker, ports bound to `127.0.0.1`, with no vectorizer module: our code computes the vectors and passes them in. Weaviate also gives BM25 and property filters. | `devenv/docker/compose.yaml` |
| All chunks of both corpora are in one Weaviate collection; the access filter is a filter on its `audience` property. The assignment asks for one index and keeps the `audience` filter on both searches of exercise 3. | Assignment `homework/README.md:32-33` and `:86` |
| Everything about the database lives in `src/rag_advanced/db/`: the properties of the collection and what each holds, and the creation of the collection. Ingest, query, the setup and the doctor take them from there; no other place repeats them. The connection, host and ports, and the collection name are settings in `[weaviate]` of `settings.toml`. | `src/rag_advanced/db/`, `settings.toml` |
| The driver of the database is the official Weaviate Python client, `weaviate-client`. A public module of the project in `src/rag_advanced/db/` opens and closes it, with the connection from the settings, and gives ingest, query, the setup and the doctor the operations they need on the database, such as creating the collection, writing chunks and searching. The client itself never leaves the module, as `CorpusIndex` of the Lesson 06 homework keeps its FAISS index inside; none of them opens a client of its own (one owner, `src/CLAUDE.md` rule 2). The module is an adapter over the client; no Strategy pattern. Its version, compatible with Weaviate 1.40.5, is chosen in the spec. | `src/rag_advanced/db/`, `pyproject.toml` |
| Preparing the database is a step of its own, akin to a migration, and a task of the spec: a setup command, `make migrate`, creates the collection from the definition in `src/rag_advanced/db/` before the first ingest. How the setup works is designed in the spec ("Database setup" below). | `src/rag_advanced/db/`, `Makefile` |
| A doctor command says whether everything is ready to run, and changes nothing. It first loads the settings through the settings module; when `settings.toml` and the settings module no longer match, for example a key added, removed or renamed without the `settings-from-toml` skill, it reports so with the module's error message. It reads the Weaviate connection and the collection name from the settings, connects with the same client and settings that ingest and query use, REST and gRPC, and checks that Weaviate answers and that the collection exists with the properties defined in `src/rag_advanced/db/`. It reports each check; on a failure it says what is wrong and what to run. It calls no model. | `Makefile` |
| A `Makefile` runs the developer's commands. `make setup` brings the project into working order by running, in this order, `bootstrap` (`uv sync`), `weaviate-up` (`docker compose up -d`), `weaviate-ready`, `migrate` (the database setup) and `doctor`. `make weaviate-down` stops Weaviate and keeps its data volume. `weaviate-ready` pings `/v1/.well-known/ready` with `curl` every 2 seconds and fails with a clear error when Weaviate is not ready within 10 seconds. `migrate` and `doctor` are each one call of a command of our application through `uv run`, so the collection's properties stay in Python, in one place. `make` does not build the settings module: the `settings-from-toml` skill is an agent and runs by hand after a change to `settings.toml`; the doctor reports a mismatch. | `Makefile`, `devenv/docker/compose.yaml` |
| OpenAI for the embeddings and for every LLM call: subject tagging, subject planning, reranking, answering, query rewriting and the judges. The key comes from `OPENAI_API_KEY`. The budget is a USD 100 OpenAI credit. | `.env.example` |
| No model call without Yuri's word; integration tests that call OpenAI run only when he says so. | `CLAUDE.md`, `pyproject.toml` (`integration` marker) |
| Ingest = the Lesson 06 ingest plus three changes: Weaviate instead of FAISS; OpenAI embeddings instead of Titan; metadata on every chunk: `audience` and `last_updated` from the document's frontmatter, `corpus`, `source` (the file), and `subjects`, one to three labels an LLM picks per document from a fixed vocabulary. The frontmatter is stripped before chunking. | — |
| The corpus: `data/handbook/` (15 documents, `audience: all`) and `data/manager_playbook/` (17 documents, `audience: manager`), each with `last_updated`, `corpus` and `audience` frontmatter. | `data/`, README "Data" |
| The test set: 27 questions with `access_level`, `expect_refusal`, `key_facts`, `expected_source` and `category` (`single_fact`, `cross_source`, `access`, `unanswerable`). Recall@k counts a `single_fact` question as found when any of its files is in the top k; a `cross_source` question needs all of its files. | `evals/eval_questions.jsonl`, README "Evals" |
| Settings live in `settings.toml`; the settings module and its tests are built from it by the `settings-from-toml` skill. Secrets are never in `settings.toml`. | `.agents/skills/settings-from-toml/`, `CLAUDE.md` |
| Every lever of exercises 2–4 is a key in `settings.toml`: the chunking strategy and its parameters, rewriting, rewriting_max_queries (5 by default: the most search queries the rewriting may make), planner_max_subjects ("all" by default, or a number to narrow the planner), search (vector or hybrid), retrieve_n and top_k. | `settings.toml`: `[ingest.defaults]`, `[ingest.chunking.*]`, `[query.defaults]` |
| A query request is a JSON object shaped like an API request. It has two required fields, the question and the access level (`employee` or `manager`); a request without them, or with an unknown access level, is refused (access denied). It may also carry parameters; a parameter left out keeps its value from `settings.toml`, and the given ones are applied by the settings module (`apply_parameters`), which refuses an unknown one. The command `query` takes this request, and the eval builds the same request for each question. There is no HTTP server for now. | `src/rag_advanced/query/`, `settings.toml` |
| The access filter is a membership of groups. A document's `audience` (`all` or `manager`, from its frontmatter, kept on every chunk) names the group that may read it. Each access level is a member of groups, listed in `[access]` of `settings.toml`: `employee` of `all`; `manager` of `all` and `manager`. Query reads only the chunks whose `audience` is one of the groups of the request's access level; an access level that `[access]` does not list is refused (access denied). The collection and ingest stay as stage 2 built them; a new access level is one line in `[access]`. | `settings.toml` (`[access]`, added in stage 3) |
| The query pipeline carries one message per request, which never splits: metadata (the request's id, the original question, the access level with its groups from `[access]`) and a list of search queries. The feeder reads the request and puts the original question as the one search query. Each search query gathers its own subjects, vector and candidates along the pipeline. | `src/rag_advanced/query/` |
| Rewriting is the one step that is switched on or off: `create_query_pipeline` adds it only when `rewriting` is on, and then it replaces the search queries with one to `rewriting_max_queries`. A model answer that breaks the form stops no step: the rewriting and the reranking repair it by their rule (cut to the limit, drop repeats, fall back to the original question or to the retrieval order) and the final message records the repair; only a failed model call stops the query. The other steps are always in the pipeline. | `src/rag_advanced/query/`, `settings.toml` |
| Subject planning, query embedding and retrieval work on each search query: the planner picks the subjects of that query, and its retrieval filters by the groups of the access level and by those subjects. | `src/rag_advanced/query/` |
| Reranking takes the candidates of all search queries together, without repeats, scores them against the original question and keeps `top_k` in all. Answering writes one answer to the original question from the kept chunks, each marked with its source. Citation is code, as in Lesson 06: it reads the files the answer cites and sorts them into sources, the files given to the model, and unknown citations; it calls no model. | `src/rag_advanced/query/` |
| The recency bounds come from the request, as in the lab (`02-filtering/search.py`: "a cutoff the USER picks"), not from the question: an optional field `updated` with two optional dates, `from` and `to`. Retrieval keeps the chunks whose `last_updated` is on or after `from`, on or before `to`, or between both, ends included; without `updated` there is no recency filter. A `from` later than `to`, or a range with no document, finds nothing, and the answer says the documents do not answer. | `src/rag_advanced/query/` |
| The levers of query are settings of a run: the parameters of the request are applied by `apply_parameters`, and each handler takes its own when the pipeline is built; one run has one set of parameters. | `settings.toml`, `src/rag_advanced/query/` |
| Code rules: names by role, one verb per action, test names, the Implementation Agent Rules and the required report. | `CLAUDE.md`, `src/CLAUDE.md` |

## Structure

The places of the package, `evals/` and `tests/` are in [`docs/PROJECT_MAP.md`](PROJECT_MAP.md). The layout follows the Lesson 06 homework; the difference is that Lesson 06 had its own pipeline package, `src/chunking_study/pipeline/`, and here yapypl takes its place. Chunking, one document in and its chunks out, is a yapypl splitter, so the handlers have a `splitters/` folder that Lesson 06 did not need. Handler and message names follow the naming of Lesson 06; the spec fixes them.

Why it is cut this way:

- **One handler per step.** Each step of the homework is one handler, so one lever is changed and measured at a time: the same question shows what the access filter removed, and the same candidates show what the reranker reordered.
- **A handler that calls a model holds a strategy.** As in Lesson 06, the handler is in the folder of its role, and the model call is a strategy beside it in `strategy/`: the strategy's interface, its factory and one module per implementation (here the OpenAI ones). A test replaces the strategy with a stub, so the ordinary tests call no model.
- **Ingest handlers and their order.** The feeder gives one message per document, with `audience`, `last_updated`, `corpus` and `source` from the frontmatter and the file; subject tagging adds the document's `subjects`; the chunking splitter gives one message per chunk, each with its document's metadata; embedding adds the vector; the collector writes the chunk to Weaviate.
- **Query handlers and their order.** Rewriting (exercise 4, switched on or off by the settings) turns the question into one to `rewriting_max_queries` search queries; subject planning picks the subjects of each search query; query embedding gives each search query its vector; retrieval searches Weaviate for each search query, vector-only or hybrid (exercise 3, by the settings), always with the access filter of the access level, the subject filter and the recency filter; reranking keeps the top-k of the candidates of all search queries, scored against the original question; answering asks the LLM with the kept chunks; citation ties every claim to its file. The final message carries the cited answer and, for the eval, the retrieved files with their ranks and the texts of the chunks the answer was built from, which the judges read.
- **The eval uses the real query pipeline, as in Lesson 06.** `evals/` builds the pipeline with `create_query_pipeline`, with its own feeder, which gives the questions of the test set with their access levels, and its own collector, which keeps the results; the processors are the same as in `query`. One eval run saves one JSON file, `evals/results/<UTC time>.json`, with the run's parameters and everything per question: the answer, the retrieved files with their ranks, the chunk texts, and the scores. A question with `expect_refusal` gets our own refusal check, not the lab's word list; every other question gets the three judges, a module of the eval, and Recall@k/MRR. Tables and comparisons, `evals/RESULTS.md` among them, are read from these files, without a new run. The answer a user gets is the same with or without the eval.

## Open, to decide in the spec

- **Chunking.** In the Lesson 06 study `fixed_size` (words, 250 per chunk, 50 overlap) and `sentence_packing` (characters, 2048 per chunk, whole sentences) tied: 11 of 12 expected files ranked first and 14 of 14 right answers (`evals/RESULTS.md` there). Pick one, with its parameters and the reason.
- **Models.** Which OpenAI embedding model and dimension, and which model for each LLM role; their prices, checked on OpenAI's site when chosen.
- **Subject vocabulary.** The list of subjects shared by the tagger and the planner. The lab's nine broad subjects (`code/02-filtering/subjects.py`) are a starting point.
- **Retrieval numbers.** retrieve-N and the rerank cut (a fixed top-k or a score threshold).
- **Hybrid fusion.** Exercise 3 asks for reciprocal-rank fusion: Weaviate's own hybrid query, or two result lists fused by our code.
- **Weaviate schema.** The properties of the collection and their types, and how a re-ingest replaces the chunks of a changed document.
- **Database setup.** Versioned migrations that record the applied version, or one command that creates the collection anew, as the lab's `code/02-filtering/create_index.py` does.
- **The database client module.** Its operations: which ones ingest, query, the setup and the doctor need, with their inputs and outputs; when the client is opened and closed.
- **Entry points.** The commands for ingest, query, eval, setup and doctor (Lesson 06 had `ingest` and `query` scripts).

## Stages

The spec is written and built in stages; each stage works before the next starts.

1. **Setup.** The database client module, the database setup, the doctor and the Makefile. Done when `make setup` on a fresh clone ends with the doctor reporting ready.
2. **Ingest.**
3. **Query**, with all its levers: rewriting, the planner, hybrid search and the reranker.
4. **Eval.** Runs over the test set with different parameters, and the report.

## Reference only

These may be read, never changed or copied in as they are. Paths are in the course repository.

- The labs: `practice/lessons/lesson-07-rag-advanced/original/code/` — `01-opensearch-setup` (index and ingest), `02-filtering` (metadata ingest, subject tagger, planner, filters), `03-reranking` (listwise reranker, `judges.py`, `eval.py`).
- The spec-driven exercise: `practice/lessons/lesson-07-rag-advanced/original/SDD/` (`PROMPT.md`).
- The lab's version of the question set: `practice/lessons/lesson-07-rag-advanced/original/code/data/eval_questions.jsonl`; ours in `evals/` replaces it.

The course labs use Amazon OpenSearch Serverless and Amazon Nova; this project uses neither.
