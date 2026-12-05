# Experiments after the comparison plan

What we checked on 2026-12-02 and 2026-12-03, after the comparison plan of [`RESULTS.md`](RESULTS.md), under which conditions, and what we found. The investigation started from one question: why does `sentence_packing` win the comparison plan so clearly? The answer was a broken vector index in the production collection, not the chunking.

## Verdict

1. **The vector index of `NovaOpsChunk` was broken.** 61 of its 388 chunks could not be reached by any vector search. They were all from `manager_playbook/`, whole documents among them. Recreating the collection fixed it.
2. **On healthy indexes, both chunkings retrieve every expected file.** `fixed_size` and `sentence_packing` are nearly equal. `sentence_packing` ranks the expected file first more often.
3. **The `sentence_packing` win in `RESULTS.md` came mostly from the broken index**, and so did issue #1 (`PROMO_REPORT_MANAGER`).
4. **Plain retrieval is deterministic.** The same question returns the same chunks in the same order every time.
5. **Subject tags are not stable.** Two ingests in a row tag 11 of 32 documents differently.
6. **Our pipeline beats naive RAG through the reranker.** Context relevance rises from 0.85 to 0.95–0.96. On `sentence_packing`, the answers are better too: completeness 0.60 → 0.68.
7. **The planner hurts.** It costs 4–6% of recall. Without it, every expected file reaches the answer model, and completeness rises to 0.70–0.71 on both chunkings.
8. **Subjects by vector, on both sides, cut no expected file (offline).** The vocabulary of the lab, kept as it is, is not optimal: some subjects are too broad or follow the audience, and the test set has no question for two of them.
9. **The vector planner in the eval: recall 1.00 with the filter on, deterministic.** On answer quality it equals the pipeline without the planner and beats the LLM planner (completeness 0.68 against 0.64).

## 1. The broken vector index

**How it was found.** A plain vector search was run with only the access filter: no planner, no reranker. On `NovaOpsChunk` it missed exactly the three manager files that the pipeline missed. The files were absent even from the first 50 results, for questions about their own topic.

**Evidence:**

- The chunks were stored correctly. Text, audience and vectors were present, and each stored vector matched a fresh embedding of its text (cosine 1.000).
- A search with a limit of all 388 objects returned only 327 (no filter) or 341 (access filter). Five searches from different points reached the same 327 chunks.
- The 61 unreachable chunks came from 12 documents of `manager_playbook/`:
  - all chunks of `promotion.md`, `underperformance-and-terminations.md`, `onboarding.md`, `performance-reviews.md`, `performance-management-model.md`, `navigating-difficult-conversations.md` and `recognition.md`;
  - part of `manager-standards.md`, `multiplier-managers.md`, `hiring.md`, `coaching.md` and `boundaries.md`.
- All 388 chunks were written in one batch on 2026-12-01 at 11:43 UTC and never updated. The Weaviate log of that time was gone after a container restart. Weaviate is version 1.40.5.
- `NovaOpsChunkSentencePacking`, ingested once into a new collection, had all 281 of 281 chunks reachable.

**Cause (hypothesis, not proven).** HNSW builds a graph in which each vector links to a few neighbours, and a search walks those links. After many cycles of deleting and inserting, some nodes keep their outgoing links but lose every incoming one, so no search can reach them. The literature calls them *unreachable points* (Xiao et al., arXiv 2407.07871). Our ingest replaces a collection's chunks by deleting the old ones and writing new ones, and the production collection had been refilled several times in stages 2 and 3. Weaviate describes its own HNSW the same way: an update deletes the object's old entry and imports it again, a delete leaves a tombstone, and a background cleanup repairs the graph (blog "Weaviate, a vector database with ANN Index and CRUD support"). An open Weaviate issue (#13609, version 1.38.15) reports our symptom: objects that can be read but that `nearVector` does not return. It mentions an earlier report after delete and reinsert (#4227), and asks for a supported way to rebuild the vector index.

**Fix.** `uv run migrate --weaviate-collection NovaOpsChunk --recreate`, then `uv run ingest --weaviate-collection NovaOpsChunk`. Both ask for confirmation, and Yuri ran them by hand on 2026-12-02. After the first rebuild (14:47 UTC) and after a second ingest (14:53 UTC), 388 of 388 chunks were reachable.

**How to work with the index from now on:**

- Refill a collection by recreating it, not in place, so that its graph is built from scratch.
- Check reachability after an ingest: run searches with a limit of all objects, and count the chunks that no search returns.
- Weaviate has no documented command that rebuilds a vector index from stored vectors. A debug endpoint (`POST /debug/index/rebuild/vector`) exists, but whether it is available in 1.40.5 was not checked. Copying the objects with their vectors and subjects into a new collection is a clean alternative: no new embedding, and the tags stay the same.

**Consequences:**

- The 3 baseline runs of `RESULTS.md` (C1) and the five levers C2–C6 were measured on the broken index.
- The baseline was run again on the rebuilt collection: results files `2026-12-03T03-34-03Z`, `T03-40-51Z` and `T03-47-27Z` in `experiments/results-healthy-index/`.
- The rebuilt collection carries the subjects of its second ingest, so it differs from the old one in its tags as well as in its index.
- These three files have the same configuration as the old C1, so `evals.report` groups the six runs into one configuration. Compare them in a folder of their own.

### Issue #1: `PROMO_REPORT_MANAGER`

- **The issue.** In the stage 3 acceptance, the manager question "How do I get one of my reports promoted?" did not retrieve `manager_playbook/promotion.md`. All ten candidates came from the handbook, and so did the answer. The issue named two possible causes: the file's chunks carry the wrong subjects, or handbook chunks are nearer to the question's vector.
- **What the investigation showed.** Neither cause was right.
  - The planner picked `careers_titles_and_promotions` and `managing_people`, and the file carries both, so the filter let it through.
  - Its chunks were not outranked either: its best chunk has cosine 0.383 to the question, while the tenth result of the search has 0.333.
  - All 7 chunks of the file were among the 61 unreachable chunks of the broken index, so no search could return them.
- **Result.** After the collection was recreated, the baseline retrieves and cites `promotion.md` for this question in all three runs. Issue #1 was closed on 2026-12-03 with this root cause.

## 2. Plain retrieval on healthy indexes

**Method.** Each of the 24 answerable questions is embedded as it is, and a vector search is run with the access filter only: no planner, no subject filter, no rewriting, no reranker. Recall is counted by files. Both collections were healthy (`NovaOpsChunk` after its second ingest).

| Plain search | `fixed_size` (`NovaOpsChunk`) | `sentence_packing` |
| --- | --- | --- |
| Expected files in the top 10 | 29 of 29 (1.00) | 29 of 29 (1.00) |
| MRR, first expected file | 0.91 | 1.00 |
| Expected files in the top 3 | 27 of 29 (0.93) | 29 of 29 (1.00) |

- **The expected file is first in both collections for 20 of 24 questions.** In the other four, `fixed_size` puts it second or third: `L6_HOLIDAY_PAYOUT`, `L6_PROMO`, `PROMO_REPORT_MANAGER`, `REWRITE_TIMEOFF_QUIT`.
- **The rest of the results differ.** In the top 10, the same file stands at the same position at 4.3 of 10 positions on average. In the top 3, the order is identical for 12 of 24 questions, and no question has completely different files.
- **`fixed_size` misses one of two expected files in the top 3 for two `cross_source` questions:** `XSRC_SEV_TERM` and `REWRITE_SIDE_JOB_LAPTOP`. `sentence_packing` misses none.

**Determinism.**

- Top 10, three runs, both collections: all 24 questions returned the same 10 chunks in the same order every time.
- Top 3, ten runs, `fixed_size`: the same for all 24 questions.
- The question vectors from OpenAI were not always bit-identical: 10 of 24 questions differed slightly over ten runs, lowest cosine between runs 0.999909. The results did not change.

**Conclusion.** Retrieval alone is reliable. The spread between eval runs comes from the model steps: planner, reranker, answer and judges.

## 3. Subject tags are not stable

**How tagging works.** Ingest asks `gpt-6-luna` (reasoning `xhigh`) once per **document** for one to three of the nine subjects, and every chunk of the document carries them. At query time, the planner picks subjects for each search query, and retrieval keeps a chunk when it has at least one of them.

**Measured.** The subjects per document were saved before the rebuild and after two ingests in a row:

- before against the first ingest: 6 of 32 documents differ;
- the first against the second ingest: **11 of 32** differ;
- over all three: 19 of 32 stable.

Usually one of the three subjects is added, dropped or swapped. For example, `titles-for-ops.md` got `performance_and_feedback` once and `devices_security_and_systems` the next time.

**Why it matters:**

- `L6_O4_MEETING` is lost in every pipeline run of every configuration. The planner picks `company_culture_and_norms`, and `titles-for-ops.md` (32 chunks) is tagged with other subjects, so the filter excludes the file. Plain search finds it first.
- Tags per document are too coarse for a long document whose sections cover different topics.
- The tagger and the planner answer two different questions in their prompts ("where a reader would look for this document" against "where a company would file the documents that answer the query"), so they agree only by chance.

**The lab does it differently.** The lab tags each article once and caches the result in `subjects.json`, so a re-ingest reuses the same tags. Our ingest tags again every time.

**Ideas, not decided:**

- tags from embeddings: a separate collection of the nine subjects with the vectors of their descriptions, and the nearest subjects by vector, for each chunk and for each question;
- tags per chunk or per section;
- subjects that rank results instead of filtering them.

## 4. Naive RAG against our pipeline

**Method.** The eval was run with two strategies swapped, and nothing else changed:

- subject planning picks no subject, so there is no subject filter;
- reranking keeps the first 3 candidates in vector order.

The answer step, the judges, the test set, the access and recency filters, and the 3 chunks given to the answer model are the same as in the pipeline. The results files name the two steps `none (naive)`. Three runs per collection.

| | `fixed_size`: naive | `fixed_size`: pipeline | `sentence_packing`: naive | `sentence_packing`: pipeline |
| --- | --- | --- | --- | --- |
| Expected files in the top 10 | 1.00 | 0.94 (0.92–0.96) | 1.00 | 0.96 |
| Expected files in the 3 kept | 0.92 (`cross_source` 0.50) | 0.94 | 1.00 | 0.96 |
| Context relevance | 0.85 | 0.96 | 0.85 | 0.95 |
| Faithfulness | 0.98 | 0.97 | 0.94 | 0.98 |
| Completeness | 0.62 (0.60–0.63) | 0.64 (0.60–0.66) | 0.60 (0.59–0.62) | 0.68 (0.66–0.69) |

No leaks and no failed questions in any run. The `fixed_size` pipeline is the rebuilt baseline of section 1. The `sentence_packing` pipeline is C7 of `RESULTS.md`, measured on a collection that was healthy from the start.

**Findings:**

- **The reranker earns its place:** context relevance 0.85 → 0.95–0.96 in both collections. Naive RAG gives the answer model the expected file plus two similar but unneeded chunks.
- **On `sentence_packing` the cleaner context gives better answers:** completeness 0.60 → 0.68 and faithfulness 0.94 → 0.98, with ranges that do not overlap. Naive `sentence_packing` always has the expected file first and still answers worse, so the extra chunks hurt the answer model.
- **On `fixed_size` the gain in answers is not visible:** completeness 0.62 against 0.64, with overlapping ranges. The reranker does bring the second source of `cross_source` questions into the 3 kept chunks: 0.50 → 0.92.
- **The planner costs 4–6% of recall:** naive retrieval finds every expected file, the pipeline does not.
- **Of the two, `sentence_packing` with our pipeline is better;** section 5 measures the pipeline without the planner.

## 5. The pipeline without the planner

**Method.** As in section 4, but only the subject planning is swapped (no subject filter). Vector search and the real reranker stay. The results files name the planning step `none (naive)`. Three runs per collection.

| | `fixed_size`: pipeline | `fixed_size`: **without planner** | `sentence_packing`: pipeline | `sentence_packing`: **without planner** |
| --- | --- | --- | --- | --- |
| Expected files in the top 10 | 0.94 (0.92–0.96) | 1.00 | 0.96 | 1.00 |
| Expected files in the 3 kept | 0.94 | 1.00 | 0.96 | 1.00 |
| Context relevance | 0.96 | 0.94 (0.93–0.96) | 0.95 | 0.95 (0.94–0.97) |
| Faithfulness | 0.97 | 0.96 | 0.98 | 0.96 |
| Completeness | 0.64 (0.60–0.66) | **0.70** (0.66–0.74) | 0.68 (0.66–0.69) | **0.71** (0.69–0.74) |

No leaks and no failed questions in any run.

**Findings:**

- **The planner hurts our results.** Without it, every expected file reaches the answer model in every run, in both collections, and completeness rises: `fixed_size` 0.64 → 0.70, `sentence_packing` 0.68 → 0.71.
- **The reranker alone keeps the context clean:** context relevance stays at 0.94–0.95.
- **Faithfulness is 1–2 points lower** without the planner. This is within the spread between runs.
- **Without the planner, the two chunkings are equal:** completeness 0.70 against 0.71.
- **The problem is the planner and the tags it relies on, not the idea of a filter:** a wrong but valid subject silently excludes the right file (section 3).
- **Best configuration measured: vector search with the reranker, without the planner**, on either chunking.

## 6. Subjects by vector, checked offline

**Idea.** Replace both LLM steps on subjects, the tagger at ingest and the planner at query time, with one deterministic method:

- each subject gets a vector, the embedding of `"<name>: <description>"` (underscores replaced by spaces; the descriptions are the comments of the lab's `02-filtering/subjects.py`);
- a document or a question takes the subjects whose vectors are nearest to its own vector.

These checks need no eval run. They read `NovaOpsChunk` (after its second ingest) and cost under USD 0.01 of embeddings in all. A document's vector is the mean of its chunk vectors.

**Rules that were compared:**

- **Question side.** The question takes its leading subject and every subject within Δ = 0.04 of it, a "sector" around the question. The threshold is relative because the leader's cosine ranges from 0.20 to 0.54 across the 24 answerable questions. A subject inside the sector passes the filter.
- **Document side.** Four rules: the top 3 subjects; the sector alone; the sector filled up to 2 or 3 subjects; the sector plus at least one narrow subject.
- **Measure.** A question is cut when an expected file carries none of the question's subjects. The narrowing is the share of the 32 documents that pass the filter.

**Results:**

| Document rule | Subjects per document | Questions cut | Documents passing the filter |
| --- | --- | --- | --- |
| top 3 | 3.00 | **0** | 28% |
| sector (Δ 0.04) | 1.62 | 5 | 18% |
| sector, at least 2 | 2.25 | 1 | 23% |
| sector, at least 3 | 3.06 | **0** | 29% |
| sector, at least 1 narrow | 1.94 | 5 | 21% |

The filter here is always on. An earlier variant that dropped the filter when the sector held a broad subject, from a fixed list, cut nothing either, but needed that list in code. With the same method on both sides it is not needed: `L6_O4_MEETING` passes, because `titles-for-ops.md` carries `managing_people` by vector as well.

**Findings:**

- **Vector subjects on both sides cut no expected file,** while the LLM planner lost 4–6% of recall (section 5).
- **Mixing methods is what hurts:** the vector planner with the stored LLM tags cuts 3 questions. For example, the LLM tagged `severance.md` without `time_off_and_leave`, which the vector planner picks for `L6_HOLIDAY_PAYOUT`.
- **Long documents blur.** The mean vector of a 22–32-chunk `titles-for-*` document has a low best cosine (0.31 for `titles-for-QA.md`), and its leader is not `careers_titles_and_promotions`. Weaviate's FAQ says the same: a vector of a large unit is "essentially just the mean" of its sentences. Subjects per chunk would avoid this.
- **The subject text matters little:**
  - "name: description" against the description alone changes the leading subject of 2 of 24 questions, both near-ties;
  - adding a template phrase ("related to the topics") or an audience phrase ("mostly relevant to managers") makes all subjects more alike (mean cosine between subjects 0.38 → 0.46–0.49), shrinks the gaps, and changes no leader.

**The subject vocabulary is not optimal.** It is taken as it is from the lab and the brief, and these experiments did not change it. They show where it is skewed:

- **`company_culture_and_norms` is too broad.** Its description "…getting started, general guidance" matches the advisory style of most documents, not a topic: it is among the top 3 subjects of 25 of 32 documents. No question of the test set has it as its subject.
- **`managing_people` follows the audience, not a topic:** it is near 15 of the 17 `manager_playbook/` documents. It repeats the access filter instead of telling what a document is about.
- **`devices_security_and_systems` mixes topics:** its description includes "moonlighting/conflicts".
- **The test set misses two subjects:** no question has `hiring_and_onboarding` or `company_culture_and_norms` as its subject, so the eval cannot see how the filter behaves for them.

The fix belongs to the vocabulary, not to the pipeline: rewrite the descriptions and split the broad subjects. No special cases in code.

**Narrow questions outside the test set.** Six precise questions, written from the documents with their expected file and key facts, cover the two subjects that the test set lacks and two topics outside the vocabulary. They are kept apart from the test set, in `evals/experiments/data/eval_questions_narrow.jsonl`.

| Question | Topic | Leading subject (cosine) | Subjects in the sector | Expected file passes |
| --- | --- | --- | --- | --- |
| `NARROW_COMPANY_UPDATE` | weekly company update | company_culture 0.25 | 1 | yes |
| `NARROW_CORE_HOURS` | core collaboration window | company_culture 0.25 | 2 | yes |
| `NARROW_INCIDENT_FIRST_UPDATE` | incidents, outside the vocabulary | devices 0.13 | 4 | yes |
| `NARROW_RESPONSE_TIME` | response expectations | company_culture 0.24 | 3 | yes |
| `NARROW_FINANCE_APPROVAL` | finance approval, outside the vocabulary | company_culture 0.17 | 5 | yes |
| `NARROW_SCORECARD` | hiring scorecard | hiring 0.29 | 1 | yes |

No expected file is cut, with the vector tags or with the stored LLM tags. A question that fits no subject protects itself: all cosines are low and close together, so the sector takes 4–5 subjects and the search is nearly unfiltered. The relative rule turns uncertainty into a wide search with no special case in code.

The six questions were then run through the eval on `NovaOpsChunk`, five runs per configuration (about USD 0.27 in all):

| | Pipeline with the LLM planner | Pipeline without the planner |
| --- | --- | --- |
| Expected files in the top 10 | 0.73 (0.67–0.83) | 0.83 (0.83–0.83) |
| Faithfulness | 0.85 (0.67–1.00) | 0.97 (0.83–1.00) |
| Context relevance | 0.88 (0.78–0.94) | 0.89 (0.81–0.94) |
| Completeness | 0.67 (0.65–0.71) | **0.76 (0.76–0.76)** |

- **`NARROW_INCIDENT_FIRST_UPDATE` shows the luck of the LLM steps.** The LLM planner picked `devices_security_and_systems`, and the LLM tags of `our-rituals.md` do not hold it, so the file was cut in all five runs. The answer then came from `titles-for-ops.md`, which describes incident updates in its own way. Without the planner the file is found every time. The vector planner lets it through (offline check above).
- **`NARROW_FINANCE_APPROVAL` is a labelling error of the new question, not a retrieval miss.** The same spend rules (equipment above USD 1,500, recurring spend above USD 500 per month or USD 2,500 per year) also stand in `manager_playbook/boundaries.md`. Retrieval found that file, and the answer was right and cited it. Its expected sources should name both files. With that fixed, retrieval without the planner finds 6 of 6.
- **Without the planner the runs barely move:** recall 0.83 and completeness 0.76 in all five runs. With the planner, recall ranges from 0.67 to 0.83 and faithfulness from 0.67 to 1.00. The spread comes from the planner.

**Why results jumped between runs with the LLM steps.** The broad subjects make the outcome a matter of luck. A question whose planner happened to pick a broad subject was searched almost without a filter and found its file. A question that got a narrow subject, while the document's LLM tags happened to miss it, lost the file. Both the tagger and the planner pick again on every ingest and every call, so the same question fared differently from run to run. With subjects by vector on both sides the picks are deterministic, and the offline check cuts nothing.

## 7. The vector planner in the eval

**Setup:**

- **`NovaOpsSubject`:** a new collection of the nine subjects. Each object holds `name` (the key; its UUID is derived from it), `description` and one self-provided vector, the embedding of `"<name>: <description>"`. The index is flat with cosine distance, so the search compares every subject and keeps no graph.
- **`NovaOpsChunkVectorSubjects`:** a copy of the 388 chunks of `NovaOpsChunk`, made with `migrate` and a copy script. Text, properties, UUIDs and vectors are unchanged. The subjects are replaced: a document's vector is the mean of its chunk vectors, and its subjects are the sector (Δ = 0.04) around its best subject from `NovaOpsSubject`, at least 3; every chunk carries its document's subjects, as the brief asks. 30 documents got 3 subjects and 2 got 4. All 388 chunks are reachable, and the copy needed no embedding.
- **The vector planner:** a subject planning strategy that embeds the search query, searches `NovaOpsSubject` by vector and keeps the sector of Δ = 0.04 around the best subject. There is no LLM call and no special case for broad subjects. Everything else is the pipeline unchanged, the reranker included. Five runs per test set; about USD 0.79 in all.

**The 30 questions of the test set:**

| | Pipeline, LLM planner | Pipeline without planner | **Pipeline, vector planner** |
| --- | --- | --- | --- |
| Expected files in the top 10 | 0.94 (0.92–0.96) | 1.00 | **1.00** |
| MRR of the 3 kept | 0.95 | 1.00 | **1.00** |
| Context relevance | 0.96 | 0.94 | 0.94 (0.90–0.96) |
| Faithfulness | 0.97 | 0.96 | 0.95 (0.92–0.97) |
| Completeness | 0.64 (0.60–0.66) | 0.70 (0.66–0.74) | 0.68 (0.62–0.72) |
| Refused, of 6 | 5.0 | 5.0 | 5.0 |

There were no leaks and no failed questions. The first two columns are `fixed_size` on `NovaOpsChunk` from section 5; the vector planner runs on the copy, the same chunks with vector subjects.

**The six narrow questions:** with the vector planner, the expected files in the top 10 are 0.83 in all five runs, as without the planner. The missing 0.17 is the labelling error of `NARROW_FINANCE_APPROVAL`. Faithfulness is 0.97, context relevance 0.91, completeness 0.77 (0.76–0.82). The LLM planner reached 0.73, 0.85, 0.88 and 0.67.

**Findings:**

- **The vector planner fixes the planner.** Measured right after the planner and the search, where the planner acts directly, it is clearly better than the LLM planner:
  - recall 0.94 → 1.00 on the test set, and 0.73 → 0.83 on the narrow questions, where 0.83 is the most possible with the labelling error;
  - the same result in every run;
  - every expected file reaches the answer model, and it comes first among the kept chunks;
  - it does this while filtering: a filtered question searches about 28% of the documents (section 6).

  Further down the pipeline, the reranker and the answer model narrow the difference.
- **On answer quality it equals the pipeline without the planner, not more.** Completeness is 0.68 against 0.70 and context relevance 0.94 against 0.94, within the spread. On our corpus the reranker already keeps the context clean, so a filter cannot add quality. Its gain would be cost and speed on a large corpus, where searching 28% of the documents matters; here it is not measured.
- **`cross_source` completeness is low** (0.51, range 0.38–0.63, against 0.62 without the planner). With 4 such questions the range is wide, and the cause was not examined.
- **It is deterministic,** unlike the LLM planner: recall is 1.00 in every run.
- **It removes LLM requests:**
  - at query time, one LLM call per search query: a run of the test set makes 59 `gpt-6-luna` calls instead of 89;
  - at ingest, one LLM call per document with reasoning `xhigh`: the copy with vector subjects needed no model call at all.

  The planner now makes an embedding call per search query instead. That call could go too if the query embedding step ran before the planner and the planner reused its vector.

**What this work did, in short.** The planner of the lab was not deterministic: two LLM calls, the tagger at ingest and the planner at query time, picked subjects anew every time, and the same question was found or lost by luck. We replaced both with one method from the course, subjects by vector (lecture 7, slide 36), applied to both sides. We measured how to build the subject vectors, how many subjects to keep and how to choose them: a sector relative to the best subject, at least 3 for a document. The result filters the search to about 28% of the documents, finds every expected file in every run, answers as well as the pipeline without a filter, and needs no LLM call to plan.

## 8. Next: ingest and query with subjects by vector

The experiments of sections 6 and 7 ran on a copy made by scripts. Built into the project, the two pipelines would change as below. This is a proposal, not a decision. The subject vocabulary keeps its problems (section 6), but the method makes them harmless: no expected file is cut.

**Setup, before any ingest:**

- `[subjects]` in `settings.toml` gains a description for each name. It stays the one owner of the vocabulary.
- `migrate` creates the subject collection: flat index, cosine distance, one self-provided vector per subject.
- A setup step fills it: one embedding of `"<name>: <description>"` per subject, nine calls. It is filled again whenever the vocabulary or the embedding model changes.

**Ingest:**

1. The feeder reads each document, as now.
2. Chunking cuts the document into its chunks, as now. There is no LLM tagging before it.
3. Embedding gives every chunk its vector, still inside the one message of its document.
4. Subject tagging computes the mean of the document's chunk vectors and searches the subject collection with it. The document's subjects are the sector Δ around its best subject, at least 3.
5. The splitter gives one message per chunk, each carrying its document's subjects, and the collector writes them.

This reverses the lab's order. The lab tags the whole document first, which needs the whole text in one model call. Here the document is rebuilt from its chunks afterwards, which works for a document of any length and costs no model call. Tagging needs all chunks of a document at once, so the splitter moves after embedding and tagging.

**Query:**

1. Rewriting, as now (off by default).
2. Query embedding moves before planning, so the planner reuses the vector instead of making a second embedding call.
3. Subject planning by vector: the sector Δ around the best subject, at most `planner_max_subjects`.
4. Retrieval with the subject filter, then the reranker, answering and citation, as now.

**New levers for `settings.toml`:**

- the sector Δ of the planner;
- the sector Δ and the minimum number of subjects of a document.

Their values here (0.04, 0.04 and 3) were tuned on the test set itself.

## 9. Subjects per chunk, checked offline

What we checked on 2026-12-04, after the stage 9 acceptance run.

**Why.** The stage 9 run (`evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json`) lost `TOPIC_HOME_OFFICE` ("I work remotely. How much can I get for my home office setup?"). The planner kept `devices_security_and_systems` alone (0.24; the next subject, 0.18, lay outside Δ = 0.04). `handbook/benefits-and-perks.md` carries the subjects of the whole document, `time_off_and_leave`, `pay_and_benefits` and `company_culture_and_norms`, so the subject filter dropped it.

**A chunk is not its document.** By its own vector, the chunk on the home office allowance is as near `devices_security_and_systems` as `pay_and_benefits` (0.39 each). The document's mean vector is led by its time off sections and never takes `devices_security_and_systems`. Documents hold paragraphs on topics apart from their own; with subjects per document the filter drops them, and only a wider search finds them.

**Measure.** No LLM call: the 35 answerable questions, each embedded once; the chunk vectors and subjects of `NovaOpsChunk` (refilled on 2026-12-04); Δ = 0.04 on both sides; a sector is kept whole and filled up to its minimum. A chunk passes when it shares a subject with the question and is readable at its access level; a `single_fact` question passes when one expected file has a passing chunk, any other when all do. "Searched" is the mean share of the readable chunks that pass.

| Subjects of a chunk | Per chunk | Planner minimum | Questions passing | Searched |
| --- | --- | --- | --- | --- |
| its document's (today) | 3.1 | 1 | 34 of 35 | 49% |
| its document's | 3.1 | 2 | 34 of 35 | 61% |
| its document's | 3.1 | 3 | 35 of 35 | 72% |
| its document's and its own sector | 3.4 | 2 | 35 of 35 | 63% |
| its own sector, at least 1 | 1.8 | 1 | 33 of 35 | 34% |
| its own sector, at least 2 | 2.4 | 1 | 35 of 35 | 41% |
| its own sector, at least 2 | 2.4 | 2 | 35 of 35 | 50% |
| its own sector, at least 3 | 3.1 | 2 | 35 of 35 | 59% |
| its own sector, 2 to 3 | 2.2 | 1 | 35 of 35 | 39% |
| its own sector, 2 to 3 | 2.2 | 2 | 35 of 35 | 49% |
| its own 3 nearest | 3.0 | 2 | 35 of 35 | 57% |

- The chunk's own subjects pass every question and narrow the search more than any rule that keeps the document's subjects: 50% of the chunks against 63%.
- With no margin on either side, two time off questions miss (`L6_HOLIDAY_PAYOUT`, `REWRITE_TIMEOFF_QUIT`); a minimum of 2 on either side holds them. With one subject per question the answer is found too, but the margin then rests on the chunk alone.
- With the document's subjects, only a planner minimum of 3 saves `TOPIC_HOME_OFFICE`, and the filter then keeps 72% of the chunks.
- A cap of 3 subjects per chunk narrows the search by one point only; a subject inside the sector is a close one, so the whole sector is kept.

**Conclusion.** Subjects per chunk: the chunk's own sector, all of it, at least 2 subjects; at least 2 subjects per search query; about half of the chunks searched (50%). Both minimums are levers of `settings.toml`. The check measures the filter, not the answers, and Δ and the minimums were tuned on the same 35 questions; the eval measures the answers.

Scripts: `evals/experiments/scripts/chunk_own_subjects.py`, `one_query_subjects.py`, `chunk_only_variants.py`.

## Conditions and limits

- **Test set:** 30 questions (24 answerable, 6 to refuse); one question moves a recall by 3 to 4 points. The numbers show directions, not proof.
- **Models:** answers by `gpt-6-luna`; judges and the refusal check by `gpt-6.1-terra` at reasoning effort `medium`, as in `RESULTS.md`.
- **Where the material is:** the scripts, data, reports and results files of sections 1 to 7 are in [`experiments/`](experiments/), copied there from the working folder where they ran. The results files of sections 4 to 7 are kept apart from `results/`, so that `evals.report` does not merge them with the runs of the comparison plan.
- **Thresholds tuned on the test set:** Δ = 0.04 and the document rules were chosen on the same 24 questions they were checked on. They are signals, not tested settings.
- **Cost:** at the rates noted in `settings.toml`, prompt caching not counted, so these are upper bounds:
  - the rebuilt baseline: about USD 0.39;
  - the six naive runs: about USD 0.73;
  - the six runs without the planner: about USD 0.82;
  - the plain searches and checks: under USD 0.01 of embeddings in all;
  - the two ingests of `NovaOpsChunk` were not measured.
