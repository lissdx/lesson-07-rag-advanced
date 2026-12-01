# Homework brief

The starting point for writing the spec of this project. It says what the homework asks for, what is already decided, with the place in the repository where each decision lives, and what is still open. It is not the spec: the requirements and the design are written from it, together with Yuri.

Read with it: [`README.md`](../README.md), [`docs/PROJECT_MAP.md`](PROJECT_MAP.md), [`CLAUDE.md`](../CLAUDE.md) and [`src/CLAUDE.md`](../src/CLAUDE.md).

## Goal

An employee or a manager of NovaOps asks a question about company rules. The assistant searches only the documents this person may read, picks the passages that answer the question, and cites the source file of every claim. When the readable documents do not answer the question, it says so. An eval shows, with numbers, whether a change improved the search and the answer.

This pipeline is the retrieval core of the course's final project, the NovaOps internal assistant.

**First acceptance point.** The question how to get promoted, asked by an employee and by a manager (`L6_PROMO` and `PROMO_REPORT_MANAGER` in the eval set). For each, we can see the documents the role may read, the passages the reranker kept, and the files the answer cites. When this works, it is the baseline for the rest of the homework.

## What the course asks

The assignment: `practice/lessons/lesson-07-rag-advanced/original/homework/README.md` in the course repository (`/Users/lissdx/dev/ClaudeCode/bmad-devops-experts-ai-engineer-2026`). All four exercises are required. The result is one working pipeline, a repeatable eval and a comparison of configurations. An honest result may be that a lever did not help on this corpus.

| Exercise | What we build | Done when |
| --- | --- | --- |
| 1. Assemble the pipeline | Re-index both corpora with the chunking of the Lesson 06 study. At query time: an access filter by role that fails closed, an LLM subject planner whose filter fails open, a recency filter by document date; a wide retrieve, a listwise LLM reranker that keeps a small top-k, and an answer in which every claim cites its file. | One employee question and one manager question run end to end and show the access filter, the planned subjects, the reranked top-k and the cited answer. Manager-only text never reaches an employee's context. |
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
| The driver of the database is the official Weaviate Python client, `weaviate-client`. A public module of the project in `src/rag_advanced/db/` opens it with the connection from the settings and gives it to ingest, query, the setup and the doctor; none of them opens its own (one owner, `src/CLAUDE.md` rule 2). Its version, compatible with Weaviate 1.40.5, is chosen in the spec. | `src/rag_advanced/db/`, `pyproject.toml` |
| Preparing the database is a step of its own, akin to a migration, and a task of the spec: a setup command creates the collection from the definition in `src/rag_advanced/db/` before the first ingest. How the setup works is designed in the spec ("Database setup" below). | `src/rag_advanced/db/`, `Makefile` |
| A doctor command says whether everything is ready to run, and changes nothing. It reads the Weaviate connection and the collection name from the settings, connects with the same client and settings that ingest and query use, REST and gRPC, and checks that Weaviate answers and that the collection exists with the properties defined in `src/rag_advanced/db/`. It reports each check; on a failure it says what is wrong and what to run. It calls no model. | `Makefile` |
| A `Makefile` runs the developer's commands, `make setup` and `make doctor`. Each target is one call of a command of our application through `uv run`; the logic stays in Python, so the collection's properties are written in one place only. | `Makefile` |
| OpenAI for the embeddings and for every LLM call: subject tagging, subject planning, reranking, answering, query rewriting and the judges. The key comes from `OPENAI_API_KEY`. The budget is a USD 100 OpenAI credit. | `.env.example` |
| No model call without Yuri's word; integration tests that call OpenAI run only when he says so. | `CLAUDE.md`, `pyproject.toml` (`integration` marker) |
| Ingest = the Lesson 06 ingest plus three changes: Weaviate instead of FAISS; OpenAI embeddings instead of Titan; metadata on every chunk: `audience` and `last_updated` from the document's frontmatter, `corpus`, `source` (the file), and `subjects`, one to three labels an LLM picks per document from a fixed vocabulary. The frontmatter is stripped before chunking. | — |
| The corpus: `data/handbook/` (15 documents, `audience: all`) and `data/manager_playbook/` (17 documents, `audience: manager`), each with `last_updated`, `corpus` and `audience` frontmatter. | `data/`, README "Data" |
| The test set: 27 questions with `audience`, `expect_refusal`, `key_facts`, `expected_source` and `category` (`single_fact`, `cross_source`, `access`, `unanswerable`). Recall@k counts a `single_fact` question as found when any of its files is in the top k; a `cross_source` question needs all of its files. | `evals/eval_questions.jsonl`, README "Evals" |
| Settings live in `settings.toml`; the settings module and its tests are built from it by the `settings-from-toml` skill. Secrets are never in `settings.toml`. | `.agents/skills/settings-from-toml/`, `CLAUDE.md` |
| Code rules: names by role, one verb per action, test names, the Implementation Agent Rules and the required report. | `CLAUDE.md`, `src/CLAUDE.md` |

## Structure

The places of the package, `evals/` and `tests/` are in [`docs/PROJECT_MAP.md`](PROJECT_MAP.md). The layout follows the Lesson 06 homework; the difference is that Lesson 06 had its own pipeline package, `src/chunking_study/pipeline/`, and here yapypl takes its place. Chunking, one document in and its chunks out, is a yapypl splitter, so the handlers have a `splitters/` folder that Lesson 06 did not need. Handler and message names follow the naming of Lesson 06; the spec fixes them.

Why it is cut this way:

- **One handler per step.** Each step of the homework is one handler, so one lever is changed and measured at a time: the same question shows what the access filter removed, and the same candidates show what the reranker reordered.
- **A handler that calls a model holds a strategy.** As in Lesson 06, the handler is in the folder of its role, and the model call is a strategy beside it in `strategy/`: the strategy's interface, its factory and one module per implementation (here the OpenAI ones). A test replaces the strategy with a stub, so the ordinary tests call no model.
- **Ingest handlers and their order.** The feeder gives one message per document, with `audience`, `last_updated`, `corpus` and `source` from the frontmatter and the file; subject tagging adds the document's `subjects`; the chunking splitter gives one message per chunk, each with its document's metadata; embedding adds the vector; the collector writes the chunk to Weaviate.
- **Query handlers and their order.** Rewriting (exercise 4, switched on or off by the settings) turns the question into one or two search queries; subject planning picks the subjects of the question; query embedding gives the vector; retrieval searches Weaviate, vector-only or hybrid (exercise 3, by the settings), always with the access filter of the role, the subject filter and the recency filter; reranking keeps the top-k of the candidates; answering asks the LLM with the kept chunks; citation ties every claim to its file. The collector gives back the cited answer and, for the eval, the retrieved files with their ranks.
- **The eval uses the real query pipeline.** `evals/` builds the pipeline with `create_query_pipeline`, as in Lesson 06, and runs it over every question of the test set with its role; the judges and Recall@k/MRR read what the collector gives back. The answer a user gets is the same with or without the eval.

## Open, to decide in the spec

- **Chunking.** In the Lesson 06 study `fixed_size` (words, 250 per chunk, 50 overlap) and `sentence_packing` (characters, 2048 per chunk, whole sentences) tied: 11 of 12 expected files ranked first and 14 of 14 right answers (`evals/RESULTS.md` there). Pick one, with its parameters and the reason.
- **Models.** Which OpenAI embedding model and dimension, and which model for each LLM role; their prices, checked on OpenAI's site when chosen.
- **Subject vocabulary.** The list of subjects shared by the tagger and the planner. The lab's nine broad subjects (`code/02-filtering/subjects.py`) are a starting point.
- **Recency filter.** How a question states recency, and what the filter does with it.
- **Retrieval numbers.** retrieve-N, the rerank cut (a fixed top-k or a score threshold) and the planner's breadth.
- **Hybrid fusion.** Exercise 3 asks for reciprocal-rank fusion: Weaviate's own hybrid query, or two result lists fused by our code.
- **Weaviate schema.** The properties of the collection and their types, and how a re-ingest replaces the chunks of a changed document.
- **Database setup.** Versioned migrations that record the applied version, or one command that creates the collection anew, as the lab's `code/02-filtering/create_index.py` does; and whether `make setup` starts Weaviate first or expects it running.
- **The database client module.** Its interface: what it gives to ingest, query, the setup and the doctor, and how it opens and closes the client; and whether the interface is made extensible, for example with a Strategy pattern.
- **Entry points and the eval report.** The commands for ingest, query, eval, setup and doctor (Lesson 06 had `ingest` and `query` scripts), and where eval results are kept (Lesson 06: `evals/results/` and `evals/RESULTS.md`).

## Reference only

These may be read, never changed or copied in as they are. Paths are in the course repository.

- The labs: `practice/lessons/lesson-07-rag-advanced/original/code/` — `01-opensearch-setup` (index and ingest), `02-filtering` (metadata ingest, subject tagger, planner, filters), `03-reranking` (listwise reranker, `judges.py`, `eval.py`).
- The spec-driven exercise: `practice/lessons/lesson-07-rag-advanced/original/SDD/` (`PROMPT.md`).
- The lab's version of the question set: `practice/lessons/lesson-07-rag-advanced/original/code/data/eval_questions.jsonl`; ours in `evals/` replaces it.

The course labs use Amazon OpenSearch Serverless and Amazon Nova; this project uses neither.
