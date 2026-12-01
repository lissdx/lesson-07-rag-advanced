# Lesson 07 RAG Advanced: the homework

The homework of Lesson 07 (RAG Advanced) of the DevOps Experts AI Engineer course: one production RAG pipeline over the NovaOps employee handbook and manager playbook, with an eval harness that proves every change. It is the retrieval core of the course's final project, the NovaOps internal assistant.

Status: the project is set up; the specs and the code come next. Where everything lives: [`docs/PROJECT_MAP.md`](docs/PROJECT_MAP.md).

## The four exercises

1. **Assemble the pipeline.** `retrieve → filter → rerank → answer` over an index chunked the way the Lesson 06 study proved best: an access filter by access level that fails closed, an LLM subject planner, a recency filter, a wide retrieve, a listwise LLM reranker and an answer in which every claim cites its source file.
2. **Prove it works.** A labelled test set in [`evals/eval_questions.jsonl`](evals/eval_questions.jsonl) with an `expected_source` per answerable question, covering single-fact, cross-source, access and unanswerable cases; an eval that scores each answer with three LLM judges (faithfulness, context relevance, completeness) and computes Recall@k and MRR; a baseline, then one tuning lever at a time.
3. **Hybrid search.** BM25 and vector search, each top-N, fused with reciprocal-rank fusion, with the access filter on both; measured with the eval of exercise 2.
4. **Query rewriting.** One LLM call turns a conversational or two-part question into focused search queries before retrieval; measured with the eval of exercise 2.

The course models are Amazon Nova; this project uses OpenAI models for embeddings and for every LLM call instead.

## Data

[`data/handbook/`](data/handbook/) and [`data/manager_playbook/`](data/manager_playbook/) are copied unchanged on 2026-12-01 from the course lab, `practice/lessons/lesson-07-rag-advanced/original/code/data/` in the course repository. Each document starts with frontmatter: `last_updated`, `corpus` and `audience` (`all` in the handbook, `manager` in the manager playbook).

## Evals

[`evals/eval_questions.jsonl`](evals/eval_questions.jsonl) is the test set of exercise 2, 27 questions, one JSON object per line. The course lab ships its question set as `data/eval_questions.jsonl`; here it lives in `evals/`, as the questions of the Lesson 06 study did. It holds:

- the 10 questions of the course lab, with the lab's fields: `id`, `access_level` (`employee` or `manager`; the lab calls it `audience`), `question`, `expect_refusal`, `key_facts` (what a complete answer states; the completeness judge checks them);
- the 14 questions of our Lesson 06 study, ids starting with `L6_`, with their key facts checked against the documents; the question how a manager prepares for a 1:1 is asked by an employee too, who must get a refusal;
- 3 new questions: a manager's promotion question, a conversational question and a two-part one for query rewriting.

Two fields are added to every question:

- `expected_source`: every file that answers the question, as `<corpus>/<file>`; empty when the right answer is a refusal. For a `single_fact` question any one of the files is enough; for a `cross_source` question each file answers a part, and all are needed.
- `category`: `single_fact`, `cross_source`, `access` (the answer exists only in files the asker may not read) or `unanswerable` (no file answers it).

## Development

Prerequisites: uv, make, curl, and Docker with Compose v2, its daemon running.

The OpenAI API key comes from the environment variable `OPENAI_API_KEY`; before the first `make setup`, copy [`.env.example`](.env.example) to `.env` and fill it in. `.env` is never committed.

Run the commands from the repository root.

| Operation | Command |
| --- | --- |
| Bring the project into working order: install, start Weaviate, wait until it is ready, create the collection, run the doctor | `make setup` |
| Say whether the project is ready to run, and what to run when it is not; changes nothing | `make doctor` |
| Stop the local Weaviate; its data stays | `make weaviate-down` |
| Set up the environment | `uv sync` |
| Run the tests | `uv run pytest` |
| Run the integration tests, which call OpenAI | `uv run pytest -m integration` |

The settings module is built from `settings.toml` by the `settings-from-toml` skill in [`.agents/skills/settings-from-toml/`](.agents/skills/settings-from-toml/), linked for Claude Code from `.claude/skills/`.

Pipelines are built on [yapypl](https://github.com/lissdx/yapypl), taken from its tag `v0.1.0` (see `[tool.uv.sources]` in [`pyproject.toml`](pyproject.toml)).
