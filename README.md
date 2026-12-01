# Lesson 07 RAG Advanced: the homework

The homework of Lesson 07 (RAG Advanced) of the DevOps Experts AI Engineer course: one production RAG pipeline over the NovaOps employee handbook and manager playbook, with an eval harness that proves every change. It is the retrieval core of the course's final project, the NovaOps internal assistant.

Status: the project is set up; the specs and the code come next. Where everything lives: [`docs/PROJECT_MAP.md`](docs/PROJECT_MAP.md).

## The four exercises

1. **Assemble the pipeline.** `retrieve → filter → rerank → answer` over an index chunked the way the Lesson 06 study proved best: an access filter by role that fails closed, an LLM subject planner, a recency filter, a wide retrieve, a listwise LLM reranker and an answer in which every claim cites its source file.
2. **Prove it works.** A labelled test set in [`data/eval_questions.jsonl`](data/eval_questions.jsonl) with an `expected_source` per answerable question, covering single-fact, cross-source, access and unanswerable cases; an eval that scores each answer with three LLM judges (faithfulness, context relevance, completeness) and computes Recall@k and MRR; a baseline, then one tuning lever at a time.
3. **Hybrid search.** BM25 and vector search, each top-N, fused with reciprocal-rank fusion, with the access filter on both; measured with the eval of exercise 2.
4. **Query rewriting.** One LLM call turns a conversational or two-part question into focused search queries before retrieval; measured with the eval of exercise 2.

The course models are Amazon Nova; this project uses OpenAI models for embeddings and for every LLM call instead.

## Data

[`data/handbook/`](data/handbook/), [`data/manager_playbook/`](data/manager_playbook/) and [`data/eval_questions.jsonl`](data/eval_questions.jsonl) are copied unchanged on 2026-12-01 from the course lab, `practice/lessons/lesson-07-rag-advanced/original/code/data/` in the course repository. Each document starts with frontmatter: `last_updated`, `corpus` and `audience`.

## Development

Run the commands from the repository root.

| Operation | Command |
| --- | --- |
| Set up the environment | `uv sync` |
| Start the local Weaviate | `docker compose -f devenv/docker/compose.yaml up -d` |
| Stop it; the data stays | `docker compose -f devenv/docker/compose.yaml down` |
| Run the tests | `uv run pytest` |
| Run the integration tests, which call OpenAI | `uv run pytest -m integration` |

The OpenAI API key comes from the environment variable `OPENAI_API_KEY`; copy [`.env.example`](.env.example) to `.env` and fill it in. `.env` is never committed.

Pipelines are built on [yapypl](https://github.com/lissdx/yapypl), taken from its tag `v0.1.0` (see `[tool.uv.sources]` in [`pyproject.toml`](pyproject.toml)).
