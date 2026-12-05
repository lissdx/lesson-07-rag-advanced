# Engineering case study: from a lucky RAG to a measured one

Lesson 07 homework, the NovaOps RAG. Written on 2026-12-05 from the stage specs in [`.kiro/specs/`](../.kiro/specs/), [`evals/EXPERIMENTS.md`](../evals/EXPERIMENTS.md) and [`evals/RESULTS.md`](../evals/RESULTS.md), which hold every number below with its conditions. Each step is told in the same order: the job someone needs done, the pain that stood in its way, what we built, and what we measured.

![The journey: recall and completeness at each milestone](images/journey.svg)

## TL;DR

- **The first release answered well enough and drew the wrong conclusion.** The comparison plan said one chunking beat the other by 13 points of recall. The real cause was a broken vector index: 61 of 388 production chunks could not be reached by any search.
- **The subject filter was luck.** Two LLM calls, one tagging documents at ingest and one planning each question, picked topics anew every time. We replaced both with one deterministic method, subjects by vector, and then gave each chunk subjects of its own. Search now finds every expected file, in every run, while it searches about half of the chunks, and neither ingest nor planning calls an LLM.
- **Then the answer was the bottleneck.** In half of the key facts the answers missed, the fact was in front of the model. One sentence in the answer prompt raised completeness from 0.71 to 0.86, with faithfulness at 0.99.
- **With complete answers, three levers of the homework finally pay:** `sentence_packing`, hybrid search and rewriting raise the completeness of cross-source answers from 0.74 to about 0.9.
- **Access held from the first run to the last:** no leak in 51 runs, and in the 36 runs we audited chunk by chunk, not one manager chunk reached an employee question.

## 1. The jobs

| Who | The job: when …, I want …, so that … | How we measure it |
| --- | --- | --- |
| An employee or a manager | When I ask about a company policy, I want a complete answer with its sources, so that I can act without asking HR. | Recall and MRR of the expected files; faithfulness and completeness of the answer |
| The company | When an employee asks, I want manager-only text never to reach them, so that access rules hold without trust in the model. | Leaks; manager chunks among an employee's candidates, kept chunks and citations |
| The engineer | When I change one lever, I want a number that tells me whether it helped, so that I keep only what pays. | The eval: 41 labelled questions, three runs per configuration, the spread between runs as the noise band |
| The operator | When I fill or refill a collection, I want it either correct or refused, so that a refill never breaks search silently. | The doctor, the checks before ingest, and a reachability count after it |

## 2. The system, before and after

![The pipelines of version 1 and version 2](images/pipeline-v1-v2.svg)

- **Corpus:** 32 documents of a fictional company, a handbook (audience `all`) and a manager playbook (audience `manager`), in one Weaviate collection. Models are OpenAI's: `gpt-6-luna` in the pipeline, `gpt-6.1-terra` as the judge, `text-embedding-3-large` for vectors.
- **Subjects:** a fixed vocabulary of nine topics that comes with the homework, such as `pay_and_benefits` or `managing_people`. A chunk passes the subject filter of a search when it shares a subject with the search query.

## 3. The journey, step by step

### Step 1. Build it: stages 1 to 4, 2026-12-01 and 2026-12-02

**Job.** All four: a pipeline that answers, keeps access, and can be measured and refilled.

**What we built.**
- Setup and the doctor (stage 1): `make setup` on a fresh clone ends with "ready", or says what to run.
- Ingest (stage 2): every document is tagged with one to three subjects by `gpt-6-luna`, cut into chunks, embedded and written.
- Query (stage 3), with every lever of the homework: rewriting, an LLM subject planner, vector or hybrid search with filters on access, subjects and dates, a listwise LLM reranker that keeps 3 of 10 candidates, and an answer that cites a file after each fact.
- The eval (stage 4): 30 labelled questions run through the real pipeline; Recall and MRR by files; three judges for faithfulness, context relevance and completeness; refusals and leaks checked.

**Measured: the first comparison plan,** a baseline and six levers, three runs each.

| | Recall of the candidates | Completeness | Leaks |
| --- | --- | --- | --- |
| Baseline, `fixed_size` | 0.83 | 0.67 | 0 |
| `sentence_packing` | **0.96** | 0.68 | 0 |
| Hybrid search | 0.89 | 0.65 | 0 |

We wrote it down as the answer: `sentence_packing` wins, hybrid is second.

### Step 2. A result that did not fit: the broken index

**Job.** The engineer's: trust a number only when its cause is known.

**Pain.** Three manager questions lost their files at search in every run, among them an open issue, `PROMO_REPORT_MANAGER`. Taking 20 candidates instead of 10 did not bring them back. The files were not ranked low; they were absent.

**What we did.** We stripped the pipeline down to a plain vector search, with no planner and no reranker. On the experiment collection it found 29 of 29 expected files. On production it missed exactly the three manager files, which were not even among the first 50 results.

**Measured.**
- The data was fine: each stored vector matched a fresh embedding of its text, cosine 1.000.
- The index was not: a search asking for all 388 objects returned 327, and five searches from different points reached the same 327. The 61 missing chunks were all from `manager_playbook/`, whole documents such as `promotion.md` among them.
- The likely cause is a known failure of HNSW graphs, *unreachable points*: after many cycles of deleting and inserting, a node can keep its outgoing links and lose every incoming one. Our ingest refilled the collection in place, and an open Weaviate issue reports the same symptom.
- Recreating the collection and ingesting again made all 388 chunks reachable. On healthy indexes both chunkings found 29 of 29 files: **the chunking "win" had come from comparing a broken index with a fresh one.**

**What we kept from it.** A collection is refilled by recreating it, never in place, and every acceptance since then counts the chunks that no search returns.

### Step 3. The subject filter was luck

**Job.** The user's: the same question should find its document every time.

**Pain.** On the healthy index the pipeline still lost files, and not always the same ones.
- **The tags changed from ingest to ingest.** Two ingests in a row, with the same code and text, tagged 11 of 32 documents differently.
- **The tagger and the planner answered different questions** in their prompts, "where would a reader look for this document" against "where would a company file the answer", so they agreed by chance.
- **Tags belonged to the whole document, but search finds chunks.** `L6_O4_MEETING` asks about a section of `handbook/titles-for-ops.md`, a 32-chunk document whose tags never mention it. It was lost in all 21 runs of the first comparison plan.

**Measured.** We swapped one step at a time, three runs each:

| `fixed_size`, 30 questions | Naive RAG: no planner, no reranker | The pipeline | The pipeline without the planner |
| --- | --- | --- | --- |
| Recall of the candidates | 1.00 | 0.94 | **1.00** |
| Context relevance | 0.85 | 0.96 | 0.94 |
| Completeness | 0.62 | 0.64 | **0.70** |

- **The reranker earned its place:** context relevance 0.85 → 0.96.
- **The planner hurt:** it cost 6 points of recall and completeness, and gave nothing back. But the homework requires one.

### Step 4. Subjects by vector: stages 5 to 8

**Job.** Keep the planner, as the homework asks, and make it deterministic.

| Option | Why not, or why |
| --- | --- |
| Drop the planner | Recovers recall, but the homework requires a planner. |
| Keep the LLM, cache its tags | Stable tags, but the planner still guesses per question, and the two prompts still disagree. |
| **Subjects by vector** (course, lecture 7) | **Chosen:** deterministic, no LLM call, and the same method on both sides of the match. |

**What we built.**
- **Stage 5, the subject collection:** `NovaOpsSubject`, nine objects with the embedding of `"<name>: <description>"`, a flat index, so the search compares every subject and keeps no graph that could break.
- **Stage 6, the subject ingest:** nine embeddings fill it; `data/subjects.json` is the one vocabulary.
- **Stage 7, tagging by vector at ingest:** the vector of a document is the mean of its chunk vectors, which are computed anyway; the document takes the subjects within 0.04 of its best one, at least 3. No LLM call per document.
- **Stage 8, the vector planner at query:** the search query is embedded first, and the planner reuses that vector to keep the subjects within 0.04 of the best one. The LLM planner and its settings are removed.

**Why a sector and not a fixed count.** The best similarity of a question ranges from 0.13 to 0.54, so no fixed threshold fits. A question that fits no topic has low, close scores, its sector widens to four or five subjects, and the search becomes nearly unfiltered by itself, with no special case in code.

**Measured.**
- Offline, with no LLM call: vector subjects on both sides cut no expected file, while the vector planner against the stored LLM tags still cut three: **mixing methods is what hurt.**
- In the eval, five runs on a copy of the chunks: recall 0.94 → **1.00 in every run**, completeness 0.64 → 0.68.
- `gpt-6-luna` calls per run of 30 questions: 89 → 59. Ingest: one `xhigh` LLM call per document → none.
- The stage 8 acceptance on production picked the same subjects as the experiment for 30 of 30 questions, with recall 1.00.

### Step 5. The test set had blind spots: stage 9

**Job.** The engineer's: an eval that can see what the filter does to every topic.

**Pain.** No question of the 30 had `hiring_and_onboarding` or `company_culture_and_norms` as its subject, so the eval could not see the filter on two of the nine topics.

**What we built.** Eleven questions joined the test set, now 41: six narrow questions, two of them on topics outside the vocabulary, and five on the subjects with the fewest questions. Each names every file readable at its access level that states all its key facts.

**Measured.** The first run on 41 questions found a real bug the old set could not: `TOPIC_HOME_OFFICE` ("How much can I get for my home office setup?") lost `handbook/benefits-and-perks.md`, and recall fell to 0.97 (issue #2).

### Step 6. One subject per question is too narrow: stage 10

**Pain.** The planner kept `devices_security_and_systems` alone for `TOPIC_HOME_OFFICE` (0.24; the next subject, 0.18, lay outside the sector), and the document did not carry it.

**What we built.** At least two subjects per search query, `planner_min_subjects` in `settings.toml`.

**Measured, offline.** Not enough on its own: with the document's subjects, a planner minimum of 2 still lost the question, and only a minimum of 3 saved it, at the price of searching 72% of the chunks. The real cause sat one level lower.

### Step 7. A chunk is not its document: stage 11

**Pain.** Documents hold paragraphs on topics apart from their own. The home office paragraph of `benefits-and-perks.md` is, by its own vector, as near `devices_security_and_systems` as `pay_and_benefits` (0.39 each), but the document's mean vector is led by its time-off sections and never takes `devices_security_and_systems`. Long documents blur the same way: the mean of the 26 chunks of `titles-for-QA.md` has a best similarity of 0.31.

**What we built.** Each chunk takes the subjects nearest to its own vector: the whole sector of 0.04, at least 2. The mean vector of the document is gone; tagging is simpler than before.

**Measured.**

| Offline, 35 answerable questions | Questions passing the filter | Readable chunks searched |
| --- | --- | --- |
| The document's subjects, planner minimum 2 | 34 of 35 | 61% |
| The document's subjects, planner minimum 3 | 35 of 35 | 72% |
| **The chunk's own subjects, planner minimum 2** | **35 of 35** | **50%** |

- After the refill, 388 of 388 chunks carried the subjects the rule gives their stored vectors, 2.37 per chunk, and every chunk was reachable.
- In the eval, `TOPIC_HOME_OFFICE` found its file at rank 1, recall rose back to 1.00, and issue #2 was closed.

### Step 8. The comparison plan again: search at its ceiling

**Job.** The engineer's: the homework's comparison, on the system as it now is.

**Measured.** The baseline and six levers, on the same 30 questions as the first plan:

![Baseline, version 1 against version 2](images/results-baseline-v1-v2.svg)

- **Search:** recall 0.83 → **1.00**, MRR 0.81 → 0.91. Every expected file is found in every run; `L6_O4_MEETING`, lost in all 21 runs of version 1, is found in all of them.
- **No lever of the homework paid off.** Search had nothing left to win, and the answers did not move: hybrid and rewriting ranked the file higher, `top_k` 5 and one subject made things worse, `retrieve_n` 20 changed nothing.
- **Access held.** Across all 36 runs of the two plans, not one chunk of a manager document reached an employee question:

![The access filter: what the search returned to each access level](images/security-access-filter.svg)

### Step 9. The answer was the bottleneck: answer prompt 0.2.0

**Job.** The user's, again: a complete answer.

**Pain.** Completeness stayed at about 0.7 in every configuration of both versions. Of the 105 key facts the judge marked missing in three baseline runs, **52 were in the chunks the model had been given**, 4 were not, and the rest were unclear or judge errors. The model left out details it was handed: "plus 11 local holidays", "capped at 16 weeks". Its prompt asked for three things, answer only from the documents, cite them, and say when they do not answer, and nothing about completeness. The model did what it was asked.

**What we built.** One sentence in the answer prompt, version 0.2.0: state every fact in the documents that is relevant to the question, such as conditions, limits, amounts, deadlines, exceptions and who is responsible, and answer each part of the question.

**Measured,** three runs each, the same system on the same day:

![The answer prompt, version 0.1.0 against 0.2.0](images/lever-answer-prompt.svg)

- Completeness 0.71 → **0.86**: the lowest run of the new prompt is above the highest of the old one.
- Faithfulness 0.98 → 0.99: longer answers, no invented facts.
- Missing key facts 105 → 52, and those left in the model's context 52 → 16.
- The answer step costs USD 0.029 per run of 41 questions instead of 0.025.

### Step 10. With complete answers, the levers pay

**Pain.** With short answers, a lever that brought the model more material could not show it. Rewriting, for example, brought no new file (recall of the kept files was 1.00 either way), only other chunks of the same files, and a short answer did not use them.

**Measured.** Every lever again with prompt 0.2.0, 41 questions:

| Lever, prompt 0.2.0 | Runs | Completeness | Completeness, 4 cross-source questions |
| --- | --- | --- | --- |
| Baseline | 3 | 0.86 | 0.74 |
| `sentence_packing` | 3 | **0.88** | **0.94** |
| Hybrid search | 3 | **0.88** | **0.90** |
| Rewriting | 3 | **0.88** | **0.89** |
| `top_k` 5 | 1 | 0.86 | 0.85 |
| `retrieve_n` 20 | 1 | 0.86 | 0.74 |
| One subject | 1 | 0.83 | 0.67 |

The gains are small overall and rest on four cross-source questions. `sentence_packing` still loses `TOPIC_HOME_OFFICE`: its larger chunk puts the home office allowance together with time off, and the chunk loses the subject the planner picks. Which of the three goes to production is open.

## 4. Before and after

| | Version 1, 2026-12-02 | Version 2 with answer prompt 0.2.0, 2026-12-04 |
| --- | --- | --- |
| Expected files found by search, 30 questions | 0.83 | **1.00**, every run |
| Completeness, 30 questions | 0.67 | **0.86** |
| Faithfulness | 0.98 | 0.98–0.99 |
| Leaks | 0 in 21 runs | 0 in the 30 runs of version 2 |
| LLM calls at ingest | one per document, reasoning `xhigh` | **none** |
| LLM calls per question, default settings | planner, reranker, answer | reranker, answer |
| What the subject filter searches | a filter that loses files | about half of the readable chunks, losing none |
| Same question, same files | by luck | every run |
| Unreachable chunks in production | 61 of 388 | 0, counted after every refill |

## 5. What we kept, and what did not work

- **The vocabulary, kept as the homework gives it.** `company_culture_and_norms` is too broad, and `managing_people` follows the audience rather than a topic. Subjects by vector made this harmless, as no expected file is cut, but better descriptions would narrow the search further.
- **`retrieve_n` 20 and `top_k` 5 never helped.** Ten candidates already hold every file; five kept chunks only add noise.
- **Context relevance cannot see a wrong file.** It asks whether a chunk is on topic, so in version 1 it scored on-topic chunks of the wrong document 1.00. Only recall showed the miss.
- **`sentence_packing` answers best and still loses a question** to a chunk on two topics.

## 6. Lessons

1. **Check the index, not only the data.** Correct vectors are not reachable vectors. Counting the chunks no search returns would have caught the broken index on day one.
2. **Distrust a big win until you know its cause.** Our first headline came from a broken baseline.
3. **Read metrics in pipeline order.** Context relevance stayed high while the right document was missing; only recall showed it.
4. **Strip the system down to find a cause.** Plain search against the full pipeline, one step removed at a time.
5. **Use the same method on both sides of a match.** Vector topics against LLM tags still lost files; vector topics on both sides lost none.
6. **Tag the unit you retrieve.** Search finds chunks; subjects per document hid every paragraph on another topic.
7. **Prefer relative thresholds when the scale moves.** Similarities ranged from 0.13 to 0.65; a sector around the best one fits all of them.
8. **New questions find new bugs.** Five topic questions found the home office miss that 30 questions never showed.
9. **Find the bottleneck before tuning the levers.** Half of the missing facts were in the model's hands; no lever of search could fix that, one sentence of the prompt did.
10. **A lever shows only what the next step uses.** With short answers, three levers looked useless; with complete answers they paid.

## 7. What is next

- **Production:** choose among `sentence_packing`, hybrid search and rewriting, and measure them together; `sentence_packing` first needs a fix for a chunk on two topics.
- **A context judge against the key facts** of each question, which would see a wrong file where context relevance cannot.
- **A reranker that may keep fewer than three chunks,** measured by completeness, not by context relevance.
- **Harder questions for search,** so that its levers can be measured above a recall of 1.00.
- **The vocabulary:** better descriptions, and the broad subjects split.
