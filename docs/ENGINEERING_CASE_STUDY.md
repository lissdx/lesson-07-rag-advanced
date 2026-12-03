# Engineering case study: a RAG planner that searches less and finds more

Lesson 07 homework, NovaOps RAG. Written on 2026-12-03 from [`evals/RESULTS.md`](../evals/RESULTS.md) and [`evals/EXPERIMENTS.md`](../evals/EXPERIMENTS.md), which hold every number below with its conditions.

## TL;DR

- **The first release looked fine but drew the wrong conclusion.** The eval said that one chunking strategy beat the other by 13 points of recall. It was not true.
- **Root cause 1: a broken vector index.** 61 of the 388 chunks in production could not be reached by any vector search. Rebuilding the collection fixed it, and the chunking "win" disappeared.
- **Root cause 2: the subject planner.** Two LLM calls, one tagging documents at ingest and one planning each query, picked topics anew every time. Whether a question found its document was luck. The planner cost 4–6% of recall and gave nothing back.
- **One problem we left as it is:** the subject vocabulary. It comes with the homework, and some of its topics are too broad.
- **The fix:** subjects by vector, a method from the course. One table of subject vectors serves both sides, documents and questions. The search is now filtered to about 28% of the documents. It finds every expected file in every run, and it plans without an LLM call.

## 1. Context

- **The homework.** Build an advanced RAG over two corpora of a fictional company: an employee handbook (audience `all`) and a manager playbook (audience `manager`), 32 documents. The vector database is Weaviate, and the models are OpenAI's.
- **The query pipeline:** optional query rewriting → a **subject planner** that picks topics for the search → embedding → vector search with filters for access, subjects and dates → an LLM **reranker** that keeps 3 of 10 candidates → an answer with citations.
- **Subjects.** Each document is tagged with 1 to 3 of 9 fixed topics, such as `pay_and_benefits` or `managing_people`. The planner filters the search by the question's topics, which is meant to narrow the search.
- **The eval.** 30 labelled questions run through the real pipeline. Recall and MRR are counted by files, and three LLM judges score faithfulness, context relevance and completeness. Each configuration runs 3 to 5 times.

## 2. The first release

We ran the comparison plan the homework asks for: a baseline and six levers, three runs each.

- **Result:** `sentence_packing` chunking raised recall from 0.83 to 0.96. Hybrid search came second.
- **We wrote it down as the answer.** Three manager questions kept losing their documents at search, among them an open issue, `PROMO_REPORT_MANAGER`.
- **One detail did not fit.** Taking 20 candidates instead of 10 did not bring the lost documents back. The documents were not ranked low; they were simply absent.

## 3. Investigation

We tell it in order, with what we knew at each point.

### 3.1 Plain search finds what the pipeline misses, but not on production

We stripped the pipeline down to a plain vector search: question → embedding → top 10, no planner, no reranker. On the experiment collection it found 29 of 29 expected files. On production it missed exactly the three manager files, which were not even in the top 50.

### 3.2 Root cause 1: unreachable chunks in the HNSW index

- **The data was fine.** The chunks, their topics and their vectors were all there, and each stored vector matched a fresh embedding of its text exactly.
- **The index was not.** A search asking for all 388 objects returned 327. Five searches from different points reached the same 327. The 61 missing chunks were all from the manager playbook, including whole documents such as `promotion.md`.
- **This is a known HNSW failure, called *unreachable points*.** HNSW is a graph, and a search walks its links. After many cycles of deleting and re-inserting, some nodes keep their outgoing links but lose every incoming one, so no search can reach them. Our production collection had been refilled several times. An open Weaviate issue reports the same symptom.
- **The fix:** recreate the collection and ingest again, so that the graph is built from scratch. All 388 chunks became reachable.

### 3.3 Our headline was wrong

On healthy indexes, both chunking strategies find every expected file. The "win" of `sentence_packing` came from comparing a broken index with a fresh one. Hybrid search had looked good because its keyword part uses a separate index that was not broken. We corrected `RESULTS.md` and closed the issue with the real cause.

### 3.4 What each step is worth

On healthy indexes we checked:

- **Retrieval is deterministic.** The same question returns the same chunks in the same order, over 10 runs.
- **Naive RAG against the pipeline.** Without the planner and the reranker, the answer model gets the 3 most similar chunks. Context relevance drops from 0.95 to 0.85, and answers get worse. **The reranker earns its place.**
- **The pipeline without the planner.** Every expected file reaches the answer model, and completeness rises from 0.64 to 0.70. **The planner hurts.**

### 3.5 Root cause 2: the planner and its tags

- **Tags change from ingest to ingest.** Two ingests in a row, with the same code and the same text, tagged 11 of 32 documents differently.
- **The tagger and the planner answer different questions.** One asks "where would a reader look for this document", the other "where would a company file the answer". They agree only by chance.
- **Tags belong to the whole document, but the search finds chunks.** A 32-chunk document about job levels contains a section on what to do after a meeting. Its tags never mention it, so that section is filtered out of the very question it answers.
- **The result is luck.** A question whose planner happened to pick a broad topic searched almost unfiltered and found its file. A question that got a narrow topic its document's tags happened to miss lost the file, differently from run to run.

## 4. A constraint we kept

**The subject vocabulary is part of the homework, and we did not change it.** Our measurements show where it is skewed:

- `company_culture_and_norms` ("…general guidance") matches the advisory style of almost every document, not a topic;
- `managing_people` follows the audience, the manager playbook, rather than a subject;
- `devices_security_and_systems` mixes in "moonlighting";
- the test set has no question for two of the nine topics.

The right fix is better descriptions and splitting the broad topics. We left that for later and looked for a planner that works with the vocabulary as it is.

## 5. Options

| Option | Why not, or why |
| --- | --- |
| Drop the planner | It recovers recall, but the homework requires a planner. |
| Keep the LLM, cache its tags (the lab does this) | Stable tags, but the planner still guesses per query, and the two prompts still disagree. |
| **Subjects by vector** (shown in the course, lecture 7, slide 36) | **Chosen:** deterministic, no LLM call, and the same method on both sides. |

## 6. The solution

**A table of subject vectors.**
- A small Weaviate collection: 9 objects with `name` (the key), `description`, and the embedding of `"<name>: <description>"`.
- Flat index: an exact comparison with every subject, and no graph that could break.
- We measured the subject text. Adding the topic name helps weak descriptions. Adding template phrases or the audience only makes all topics look alike.

**Document subjects, built in reverse order.**
- The lab tags the whole document before chunking. A long document does not fit into one embedding, so we went the other way.
- A document's vector is the **mean of its chunk vectors**, which are already computed, so it is free and works for any length.
- The document takes the subjects nearest to that mean, and every chunk inherits them, as the homework asks: tags per document, from the fixed vocabulary.

**A sector instead of a fixed count.**
- A question takes its best subject and every subject within 0.04 of it. Below the best subject, not around it: the sector is centred on the question.
- A document does the same, with at least 3 subjects.
- When no topic clearly fits, all scores are low and close, so the sector widens to 4–5 topics and the search becomes nearly unfiltered. Uncertainty widens the search by itself, with no list of special topics in code.

**The vector planner.**
- It embeds the search query, searches the subject table, and keeps the sector.
- It is a drop-in strategy behind the planner's existing interface. Nothing else in the pipeline changed.

**Within the homework's rules:** the planner is still there, the tags are still per document from the same 9 topics, and production was never written by an experiment. We tested on a copy of the chunks, with the same vectors and new tags.

## 7. Results

30 questions, five runs, `fixed_size` chunking:

| | LLM planner | No planner | **Vector planner** |
| --- | --- | --- | --- |
| Expected files found | 0.94 (0.92–0.96) | 1.00 | **1.00, every run** |
| Expected file first among the 3 kept | 0.95 | 1.00 | **1.00** |
| Context relevance | 0.96 | 0.94 | 0.94 |
| Completeness | 0.64 | 0.70 | 0.68 |
| LLM calls per run of 30 questions | 89 | 59 | **59** |
| Documents searched per filtered question | filter loses files | 100% | **about 28%** |

On six new, narrow questions, including two whose topic is outside the vocabulary, the vector planner matched the pipeline without the planner. The LLM planner lost a document in every run.

**For the user of the service:**

- **Better:** no lost documents, and the same answer every time.
- **Cheaper:** a third fewer LLM calls on the query path, and no LLM call per document at ingest.
- **Faster:** one sequential LLM call removed before every search. This follows from the design; we have not timed it yet.

## 8. Lessons

1. **Check the index, not only the data.** Correct vectors do not mean reachable vectors. A cheap check — search for all objects, count what never comes back — would have caught this on day one.
2. **Distrust a big win until you know why.** Our headline came from a broken baseline.
3. **Read metrics in pipeline order.** Context relevance stayed at 1.00 while the right document was missing. Only recall showed the miss.
4. **Strip the system down to find the cause.** Plain search against the full pipeline, with one step removed at a time.
5. **Use the same method on both sides of a match.** Vector topics with LLM tags still lost documents; vector topics on both sides lost none.
6. **Prefer relative thresholds when the scale moves.** Similarity scores ranged from 0.13 to 0.65, so no fixed cut fits them.

## 9. What is next

- Build it into the project. Ingest becomes: chunk → embed → mean per document → subjects → split. In the query, embedding moves before the planner, so the planner reuses the vector.
- Improve the vocabulary, the problem we kept.
- Tune the sector width on questions other than the ones it was chosen on. Ours was tuned on the test set itself.
