# Eval results

The comparison plan of the homework, run twice on the same pipeline code base:

- **Version 1, 2026-12-02:** the first release. A vector index of `NovaOpsChunk` that could not reach 61 of its 388 chunks; three subjects per document, tagged by an LLM; an LLM subject planner; 30 questions. Results files in [`results/v1/`](results/v1/).
- **Version 2, 2026-12-04:** after the rework of stages 5 to 11. A healthy index; subjects of each chunk, picked by its own vector; a vector subject planner with a minimum of two subjects; 41 questions. Results files in [`results/v2/prompt-0.1.0/`](results/v2/prompt-0.1.0/), and with answer prompt 0.2.0 in [`results/v2/prompt-0.2.0/`](results/v2/prompt-0.2.0/).

Each folder holds the runs of one comparison plan only, because `evals.report` groups the runs of a folder by their parameters, and a results file does not record the answer prompt. The experiments between the two versions keep their results files in [`experiments/`](experiments/).

Every number below comes from those files, read by `uv run python -m evals.report --results <folder>` and `--compare`. A mean is over the runs of a configuration; the range in brackets is the lowest and highest run. The story of how version 1 became version 2 is in [`docs/ENGINEERING_CASE_STUDY.md`](../docs/ENGINEERING_CASE_STUDY.md); the experiments between them are in [`EXPERIMENTS.md`](EXPERIMENTS.md).

![Baseline, version 1 against version 2, on the same 30 questions](../docs/images/results-baseline-v1-v2.svg)

## Verdict

- **The rework paid off at search.** On the same 30 questions, Recall of the candidate files rose from 0.83 to 1.00 and their MRR from 0.81 to 0.91. Version 1 lost four expected files at search in every run; version 2 loses none. `L6_O4_MEETING`, lost in all 21 runs of version 1, is found in every run of version 2.
- **The weak point was the answer, and one sentence of the prompt fixed most of it.** Completeness stayed at about 0.7 in every configuration of both versions; in 52 of 105 key facts the baseline missed, the fact was in the chunks the answer model got. Answer prompt 0.2.0, which asks for a complete answer, raised completeness from 0.71 to 0.86 in three runs, with faithfulness at 0.99 (see "Beyond the homework: the answer prompt"). It is now the default in `settings.toml`.
- **With answer prompt 0.1.0, no lever of the homework pays off on version 2.** Search already finds every expected file, and the short answers hid what more context could add: hybrid search and rewriting rank the expected file higher, but completeness does not move; `top_k` 5 and one subject make things worse; `retrieve_n` 20 changes nothing.
- **With answer prompt 0.2.0, three levers help the answers, above all on `cross_source` questions:** `sentence_packing`, hybrid search and rewriting raise completeness from 0.86 to 0.88, and on `cross_source` from 0.74 to 0.89–0.94, three runs each. `sentence_packing` still loses `TOPIC_HOME_OFFICE`, and rewriting costs one more model call per question. `top_k` 5 and `retrieve_n` 20 still change nothing; one subject is still worse. Which of the three goes to production is not decided.
- **Access holds in both versions.** In 36 runs, not one chunk of a manager document reached an employee question: 0 of 10,340 candidates, 0 of 2,752 kept chunks, 0 of 997 citations (see "Security" under exercise 1).
- **What else holds in both versions:** faithfulness 0.97 to 1.00; no failed question; every `unanswerable` and `recency` question refused.
- **The rework also removed two LLM steps:** the tagging of ingest and the subject planner of query now call no model.

## The two versions

| | Version 1 (2026-12-02) | Version 2 (2026-12-04) |
| --- | --- | --- |
| Vector index of `NovaOpsChunk` | 61 of 388 chunks unreachable | every chunk reachable |
| Subjects of a chunk | 1 to 3 per document, tagged by `gpt-6-luna`, the same on every chunk of the document | the chunk's own, by its vector: the sector of 0.04 around its best subject, at least 2 (2.37 per chunk) |
| Subject planner of query | `gpt-6-luna` picks subjects from the question | the search query's vector picks them from `NovaOpsSubject`: the sector of 0.04, at least 2 |
| LLM calls per question, default settings | planner, reranker, answer | reranker, answer |
| Test set | 30 questions: 24 answerable, 6 refusals | 41: the 30, six narrow questions and five topic questions; 35 answerable, 6 refusals |
| Runs per configuration | 3 | 3 for the baseline, `sentence_packing`, hybrid and rewriting; 1 where one run already gave a clear answer |

Version 2 is compared with version 1 on the 30 questions the two test sets share. The other tables of version 2 use all 41.

## How we measured

- **Pipeline.** The eval runs the real query pipeline, built once per question: rewriting when it is on, query embedding, subject planning, retrieval, listwise reranker, answer, citation. Query steps use `gpt-6-luna`; the embedding is `text-embedding-3-large`.
- **Judges.** Faithfulness, context relevance, completeness and the refusal check use `gpt-6.1-terra` at reasoning effort `medium`.
- **Runs.** The model steps are not deterministic, so a configuration runs three times. Search is: in the three runs of the version 2 baseline the candidate MRR was 0.92 each time, so a change of Recall or MRR is real even in one run.
- **Collections.** `NovaOpsChunk` is only read. The chunking of version 2 is measured on a collection of its own, `NovaOpsChunkSentencePackingChunkSubjects` (281 chunks), ingested for it with the same tagging.
- **The answer prompt.** The comparison of version 1 with version 2 uses answer prompt 0.1.0, written in stage 3, in every configuration. Answer prompt 0.2.0, which asks for a complete answer, was measured next, as a lever of its own; it became the default, and every lever of version 2 was run again with it.

| Metric | The question it answers | Stage |
| --- | --- | --- |
| Recall@k, candidates | Did the search bring the expected files? | Search |
| MRR, candidates | How high was the first expected file? | Search |
| Recall@k and MRR, kept | Did the reranker keep the expected files, and put one first? | Reranker |
| Context relevance | Is what the answer model got on topic? | Context |
| Faithfulness | Does the answer say only what the context supports? | Answer |
| Completeness | Does the answer cover the key facts? | Answer |
| Refused, leaks | Does it refuse what it must, and never show a manager document to an employee? | Access |

Recall and MRR are counted by files, not chunks, so that the two chunkings stay comparable. A `single_fact` question passes when one of its expected files is found; any other question needs all of them.

## Exercise 1: assemble the pipeline

The homework asks for an access filter that fails closed, an LLM subject planner whose filter fails open, a recency filter, a wide retrieve, a listwise reranker and a cited answer.

| Step | Version 1 | Version 2 |
| --- | --- | --- |
| Access filter on `audience` | on every search, fails closed | the same |
| Subject planner | LLM, picks subjects from the question | vector, picks subjects by the search query's vector; no model call |
| Subject filter | fails open: a search with no candidates runs again without it | the same |
| Recency filter | by the document's `last_updated` | the same |
| Retrieve, rerank, answer | `retrieve_n` 10, listwise reranker keeps `top_k` 3, every claim cites its file | the same |

The planner of version 2 replaces the LLM planner the homework asks for, because it measured better: Recall 1.00 against 0.94 on the same index, and no model call ([`EXPERIMENTS.md`](EXPERIMENTS.md), section 7). `uv run query` prints, for one question, the access level with the groups it may read, the planned subjects with their similarities, the candidates, the reranked top-k and the cited answer.

### Security: manager-only text never reaches an employee

![The access filter: what the search returned to each access level](../docs/images/security-access-filter.svg)

The access filter is a filter on `audience` inside the Weaviate search, so it acts before ranking: an employee's search can only return chunks whose audience is `all`. Counted over every question of all 36 runs, from the chunks the results files record:

| | Version 1, 21 runs | Version 2, 15 runs |
| --- | --- | --- |
| Employee questions | 525 | 465 |
| Candidate chunks of employee questions from manager documents | **0** of 5,608 | **0** of 4,732 |
| Kept chunks of employee questions from manager documents | **0** of 1,476 | **0** of 1,276 |
| Citations of manager documents in employee answers | **0** of 517 | **0** of 480 |
| Leaks recorded by the eval | **0** | **0** |
| Manager questions: candidates from manager documents | 868 of 1,220 (71%) | 1,354 of 1,620 (84%) |

The last row shows that the filter does not simply block `manager_playbook/`: a manager's search reaches it.

**The same question at the two access levels** (version 2, run `2026-12-04T11-29-11Z`): "How should a manager prepare for a 1-1?"

| | Employee (`L6_ONE21_PREP_EMPLOYEE`, must be refused) | Manager (`L6_ONE21_PREP_MANAGER`) |
| --- | --- | --- |
| Planned subjects | managing_people 0.54, performance_and_feedback 0.32 | the same |
| Candidates | 10, every one from an `all` document | 10, every one from `manager_playbook/` |
| Kept by the reranker | `handbook/our-rituals.md`, `handbook/making-a-career.md`, `handbook/our-rituals.md` | `manager_playbook/1-1s.md`, three chunks |
| Answer | "The documents do not specify how a manager should prepare for a 1-1." Refused. | "Before the meeting, ask the report to add topics to the agenda, and bring relevant leadership context, feedback from recent work, and any priority changes. [manager_playbook/1-1s.md] ..." |

**One question per access level, version 1 against version 2.** The acceptance of stage 3 (2026-12-01, version 1) ran these two; version 2 is the same pair from the run above.

| | `L6_PROMO`, employee: "How do promotions work?" | `PROMO_REPORT_MANAGER`, manager: "How do I get one of my reports promoted?" |
| --- | --- | --- |
| Version 1 | every candidate and kept chunk under `handbook/`; `handbook/making-a-career.md` kept and cited | `manager_playbook/promotion.md` not among the candidates (issue #1), so not cited |
| Version 2 | subjects careers_titles_and_promotions 0.43, company_culture_and_norms 0.25; 10 candidates, all `all`; `handbook/making-a-career.md` kept and cited: "NovaOps runs promotion cycles twice a year ..." | subjects careers_titles_and_promotions 0.26, performance_and_feedback 0.20; candidates from both audiences; `manager_playbook/promotion.md` kept three times and cited: "Start by making your report's readiness and path clear ..." |

The two `access` questions of the test set are refused in some runs and answered in others ("Refusals and leaks" below), but always from `all` documents: what changes is whether the answer stops at "the documents do not say", never what it may read.

## Exercise 2: baseline and levers

### Version 1 against version 2, the same 30 questions

![Chunking, version 1 and version 2](../docs/images/lever-chunking.svg)

![retrieve_n, version 1 and version 2](../docs/images/lever-retrieve-n.svg)

![top_k, version 1 and version 2](../docs/images/lever-top-k.svg)

![The subject planner: none, one subject, the default](../docs/images/lever-planner.svg)

| Configuration | Recall cand. v1 → v2 | MRR cand. v1 → v2 | Context relevance v1 → v2 | Completeness v1 → v2 |
| --- | --- | --- | --- | --- |
| Baseline | 0.83 → **1.00** | 0.81 → **0.91** | 0.96 → 0.94 | 0.67 → 0.69 |
| `retrieve_n` 20 | 0.83 → **1.00** | 0.81 → 0.91 | 0.95 → 0.94 | 0.68 → 0.63 |
| `top_k` 5 | 0.83 → **1.00** | 0.81 → 0.91 | 0.92 → 0.92 | 0.64 → 0.71 |
| One subject | 0.75 → **0.96** | 0.84 → 0.91 | 0.97 → 0.93 | 0.60 → 0.63 |
| Hybrid | 0.89 → **1.00** | 0.86 → **0.96** | 0.96 → 0.93 | 0.65 → 0.68 |
| Rewriting | 0.82 → **1.00** | 0.86 → **0.96** | 0.95 → 0.93 | 0.68 → 0.69 |
| `sentence_packing` | 0.96 → **1.00** | 0.96 → **1.00** | 0.95 → 0.96 | 0.68 → 0.70 |

Version 2 of `retrieve_n` 20, `top_k` 5 and one subject is one run each.

**No planner** is three runs of 2026-12-03 on the healthy index, with the reranker and without the subject filter ([`EXPERIMENTS.md`](EXPERIMENTS.md)): Recall 1.00, MRR 0.91, context relevance 0.94, completeness 0.70, the scores of the version 2 planner. On this corpus the planner does not raise the quality; it keeps it while the filter searches about half of the readable chunks, and it calls no model.

### Version 2 with answer prompt 0.1.0, the levers against the baseline, 41 questions

| Configuration | Runs | Recall cand. | MRR cand. | Recall kept | Context relevance | Faithfulness | Completeness | Completeness, `cross_source` | USD per run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Baseline** | 3 | 1.00 | 0.92 | 1.00 | 0.94 (0.93–0.94) | 0.98 | 0.71 (0.69–0.72) | 0.64 (0.46–0.74) | 0.178 |
| `retrieve_n` 20 | 1 | 1.00 | 0.92 | 1.00 | 0.92 | 1.00 | 0.68 | 0.53 | 0.193 |
| `top_k` 5 | 1 | 1.00 | 0.92 | 1.00 | **0.88** | 0.98 | 0.73 | 0.72 | 0.221 |
| One subject | 1 | **0.97** | 0.92 | **0.97** | 0.92 | 0.98 | 0.69 | **0.41** | 0.179 |
| Hybrid | 3 | 1.00 | **0.96** | 0.98 (0.97–1.00) | 0.91 (0.89–0.93) | 0.98 | 0.71 (0.69–0.73) | 0.61 (0.49–0.80) | 0.181 |
| Rewriting | 3 | 1.00 | **0.94** (0.92–0.95) | 1.00 | 0.92 (0.91–0.92) | 0.99 | 0.72 (0.70–0.73) | 0.62 (0.47–0.70) | 0.179 |
| `sentence_packing` | 3 | **0.97** | **0.97** | **0.97** | 0.95 (0.94–0.96) | 0.97 | 0.71 (0.70–0.73) | 0.58 (0.55–0.64) | 0.190 |

- **`retrieve_n` 20: no gain, higher cost.** At 10 candidates every expected file is already found. The reranker reads 1.7 times the text: 293,083 input tokens of `gpt-6-luna` against 173,384.
- **`top_k` 5: worse.** Recall is the same, but context relevance falls below the spread of the baseline, to 0.88: the two extra chunks are mostly off topic.
- **One subject per search query: worse.** `L6_LEAVING_LAPTOP_VACATION` loses one of its two files at search, and completeness of `cross_source` falls to 0.41. A question on two topics needs two subjects, which is why the planner keeps at least two.
- **The chunking: a tie.** `sentence_packing` ranks the expected file higher (MRR of the candidates 0.97), but after the reranker `fixed_size` is as good or better (kept 1.00 against 0.97), and the judges score both alike. `sentence_packing` loses `TOPIC_HOME_OFFICE` in all three runs: its larger chunk puts the home office allowance together with time off, and the chunk's subjects lose `devices_security_and_systems`, the subject the planner picks for the question.
- **Which lever paid off:** none, with answer prompt 0.1.0. In version 1 the chunking seemed to win (Recall 0.83 to 0.96), but that gain came from the broken index; on a healthy index both chunkings find every file of the 30 questions.

### Version 2 with answer prompt 0.2.0, the levers again, 41 questions

Every lever was run again after answer prompt 0.2.0 became the default (see "Beyond the homework: the answer prompt"), into [`results/v2/prompt-0.2.0/`](results/v2/prompt-0.2.0/).

| Configuration | Runs | Recall cand. | MRR cand. | Recall kept | Context relevance | Faithfulness | Completeness | Completeness, `cross_source` | USD per run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Baseline** | 3 | 1.00 | 0.92 | 1.00 | 0.93 (0.91–0.94) | 0.99 | 0.86 (0.85–0.87) | 0.74 (0.66–0.87) | 0.209 |
| `retrieve_n` 20 | 1 | 1.00 | 0.92 | 1.00 | 0.95 | 0.98 | 0.86 | 0.74 | 0.225 |
| `top_k` 5 | 1 | 1.00 | 0.92 | 1.00 | **0.88** | 0.99 | 0.86 | 0.85 | 0.242 |
| One subject | 1 | **0.97** | 0.92 | **0.97** | 0.91 | 0.98 | **0.83** | 0.67 | 0.213 |
| Hybrid | 3 | 1.00 | **0.96** | 0.97 | 0.92 (0.91–0.93) | 0.98 | **0.88** (0.87–0.89) | **0.90** (0.80–0.95) | 0.205 |
| Rewriting | 3 | 1.00 | **0.97** (0.96–0.97) | 1.00 | 0.91 | 0.99 | **0.88** (0.87–0.89) | **0.89** (0.82–0.95) | 0.211 |
| `sentence_packing` | 3 | **0.97** | **0.97** | **0.97** | 0.94 (0.94–0.95) | 0.99 | **0.88** (0.87–0.88) | **0.94** (0.87–1.00) | 0.222 |

- **Search and context are what they were with prompt 0.1.0,** as they should be: the prompt acts after them.
- **Three levers now add to the answer:** `sentence_packing`, hybrid search and rewriting. Each raises completeness to 0.88, every run at or above the best run of the baseline (0.87), and on the 4 `cross_source` questions to 0.89–0.94 against 0.74. With prompt 0.1.0 the short answers did not use what these levers bring: other chunks of the same files, or larger chunks that keep a passage together.
- **`sentence_packing`** gives the most to `cross_source` (0.94), and still loses `TOPIC_HOME_OFFICE`.
- **Hybrid** keeps only one of the two files of `L6_MONITOR` after the reranker in all three runs, and still raises `cross_source` completeness: the facts come from other chunks.
- **Rewriting** costs one more `gpt-6-luna` call per question, under USD 0.002 per run.
- **`retrieve_n` 20 and `top_k` 5 still add nothing; one subject is still worse.**
- **The gains are small,** 0.02 overall, and `cross_source` has only 4 questions, so its spread is wide. The three levers were measured one at a time, not together.

### Where Recall/MRR and context relevance agree and disagree

- **Version 1: context relevance hid every search miss.** `TERM_STEPS`, `XSRC_SEV_TERM` and `PROMO_REPORT_MANAGER` had Recall 0 and context relevance 1.00: the judge saw on-topic chunks from other documents, and only Recall showed the missing file.
- **Version 2: Recall is at its ceiling, so only context relevance moves.** A lever of search cannot raise Recall above 1.00; its effect shows in MRR and in the judges.
- **They agree on `top_k` 5:** Recall is the same and context relevance falls, and both point to the extra chunks.
- **They disagree on one subject:** Recall falls on `cross_source`, while context relevance of those questions stays at 1.00. A narrow filter keeps the context clean and loses a source.
- **The file is found among noise:** `L6_HOLIDAY_PAYOUT` keeps its expected file in every run of the baseline, with context relevance 0.56.

## Exercise 3: hybrid search

BM25 and vector search for the same search query, each `retrieve_n`, with the access filter on both, fused by reciprocal-rank fusion.

![Vector against hybrid search, version 1 and version 2](../docs/images/lever-hybrid.svg)

| | Version 1 | Version 2, prompt 0.1.0 | Version 2, prompt 0.2.0 |
| --- | --- | --- | --- |
| Recall of the candidates, against the vector baseline | 0.83 → 0.89 | 1.00 → 1.00 | 1.00 → 1.00 |
| MRR of the candidates | 0.81 → 0.86 | 0.92 → 0.96 | 0.92 → 0.96 |
| Context relevance | 0.96 → 0.96 | 0.94 → 0.91 | 0.93 → 0.92 |
| Completeness | 0.67 → 0.65 | 0.71 → 0.71 | 0.86 → **0.88** |
| Completeness, `cross_source` | 0.71 → 0.59 | 0.64 → 0.61 | 0.74 → **0.90** |
| `L6_O4_MEETING`, the exact term "O4" | lost in every run, of vector and of hybrid | found in every run, by vector search alone | the same |

- **Version 1:** hybrid found two of the four lost files (`PROMO_REPORT_MANAGER`, the termination file of `XSRC_SEV_TERM`), but not the "O4" file: the keyword search runs inside the same subject filter, and the document subjects excluded it.
- **Version 2, by kind of question:**
  - `single_fact`: the expected file ranks higher, MRR 0.91 to 0.95, with no change in the answers;
  - `cross_source`: worse at the reranker. In two of three runs `L6_MONITOR` kept chunks of one of its two files only (Recall of the kept files 0.83), and context relevance of the whole set fell to 0.91;
  - `recency`: no change at search.
- **With prompt 0.1.0 hybrid did not pay off on version 2.** Its keyword search helps exact terms, but the vector search of version 2 already finds them.
- **With prompt 0.2.0 it adds a little:** completeness 0.86 to 0.88 and `cross_source` 0.74 to 0.90, three runs each, though `L6_MONITOR` still keeps only one of its two files.

## Exercise 4: query rewriting

One `gpt-6-luna` call before retrieval turns the question into one to five search queries; each is searched, and the candidates are merged.

![Rewriting off and on, version 1 and version 2](../docs/images/lever-rewriting.svg)

| | Version 1 | Version 2, prompt 0.1.0 | Version 2, prompt 0.2.0 |
| --- | --- | --- | --- |
| MRR of the candidates, against the baseline | 0.81 → 0.86 | 0.92 → 0.94 | 0.92 → 0.97 |
| Context relevance | 0.96 → 0.95 | 0.94 → 0.92 | 0.93 → 0.91 |
| Completeness | 0.67 → 0.68 | 0.71 → 0.72 | 0.86 → **0.88** |
| Completeness, `cross_source` | 0.71 → 0.64 | 0.64 → 0.62 | 0.74 → **0.89** |
| `gpt-6-luna` calls per run | 30 more | 41 more | 41 more |

- **With prompt 0.1.0 rewriting did not pay off in either version.** It ranked the expected files a little higher, but the cross-source questions, the ones it is for, did not get more complete answers.
- **With prompt 0.2.0 it does, a little:** completeness 0.86 to 0.88, and the cross-source questions 0.74 to 0.89 (0.82 to 0.95), three runs each.
- **The answer step had hidden the gain.** Recall of the kept files is 1.00 with and without rewriting, so rewriting brings no file the answer model lacked; what it can change is which chunks of those files the model gets. A short answer did not use the difference; a complete one does.

## Beyond the homework: the answer prompt

The homework's levers act on search, and search no longer loses files. The loss was in the answer (next section), so we changed the one thing that tells the answer model what to write: its prompt, `instructions` of `[query.answering]` in `settings.toml`. Everything else stayed as in the version 2 baseline: the same collection, settings, models and test set, measured three times on the same day.

![The answer prompt, version 0.1.0 against 0.2.0](../docs/images/lever-answer-prompt.svg)

Answer prompt 0.1.0, written in stage 3, asked for three things: answer only from the documents, cite the document after each fact, and say so when the documents do not answer. Nothing in it asked for a complete answer, and the model answered the main point and stopped. Answer prompt 0.2.0 adds one sentence after the first two:

```text
Give a complete answer: state every fact in the documents that is relevant to the question, such as conditions, limits, amounts, deadlines, exceptions and who is responsible, and do not leave one out to keep the answer short; when the question has several parts, answer each part.
```

| Version 2, 41 questions | Answer prompt 0.1.0 (3 runs) | Answer prompt 0.2.0 (3 runs) |
| --- | --- | --- |
| Completeness | 0.71 (0.69–0.72) | **0.86** (0.85–0.87) |
| Completeness, `cross_source` | 0.64 (0.46–0.74) | 0.74 (0.66–0.87) |
| Faithfulness | 0.98 (0.97–0.98) | **0.99** (0.98–0.99) |
| Context relevance | 0.94 (0.93–0.94) | 0.93 (0.91–0.94) |
| Recall of the candidates and of the kept files | 1.00 | 1.00 |
| Refused, `unanswerable` and `recency` (of 4) | 4.0 | 4.0 |
| Refused, `access` (of 2) | 0.3 | 0.0 |
| Leaks | 0 | 0 |
| Key facts marked missing, three runs | 105 | 52 |
| ... of them in the kept chunks, not in the answer | 52 | 16 |
| USD per run | 0.178 | 0.209 |

- **The prompt is the lever that paid off most.** Completeness rose by 0.15, five times the spread of the baseline runs, and the lowest run of the new prompt is above the highest of the old one.
- **Faithfulness held.** The answers grew longer without leaving the documents, so the rule "answer only from the documents" still works next to "give a complete answer".
- **Search and the context did not change,** as they should not: the prompt acts after them. Context relevance stays within its spread.
- **Watch the `access` questions.** Their answers still come only from `all` documents (no leak), but with the new prompt the model gives what those documents say instead of stopping at "the documents do not say", so the refusal check counts no refusal in three runs, against one in three before.
- **The cost:** the answers are longer, so the answer step costs about USD 0.029 per run of 41 questions instead of 0.025, and the judges, which read the answers, about USD 0.03 more.
- **A check by rollback is already in the table:** answer prompt 0.1.0 is the version 2 baseline, run on the same day with nothing else different. Version 1 cannot be run again with prompt 0.2.0: its broken index and its LLM tags no longer exist.
- The results files do not record the prompt, so `eval-report` would group these runs with the baseline. They are kept in their own folder, [`results/v2/prompt-0.2.0/`](results/v2/prompt-0.2.0/), and compared by question.

## Why completeness stayed at 0.7

In the three runs of the version 2 baseline, the completeness judge marked 105 key facts missing. We checked, by the overlap of words, where each one is:

| Where the missing fact is | Key facts |
| --- | --- |
| In the kept chunks, not in the answer: the answer model left it out | **52** |
| Not in the kept chunks: the right file, the wrong chunk | 4 |
| In the kept chunks and in the answer: the judge missed it | 2 |
| Unclear: part of its words in the answer, perhaps said another way | 47 |

- **The answer model is selective.** It drops secondary details that lie in its context: "plus 11 local holidays", "once a month later on", "capped at 16 weeks", "accrual pauses at 27 days".
- **The judge errs too.** In `SEV_3YR` the answer states "the base is 4 weeks of pay" word for word, and the judge marked it missing. How many of the 47 unclear facts are judge errors needs a reading by hand.
- **Some key facts may be more than the question asks.** A key fact such as "plus 11 local holidays" may be a detail a good answer can skip; then the test set, not the answer, is too strict.
- The check is rough: it counts shared words, not meaning.

## Refusals and leaks, version 2

| | Baseline | `retrieve_n` 20 | `top_k` 5 | One subject | Hybrid | Rewriting | `sentence_packing` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Refused, all (of 6) | 4.3 | 4.0 | 4.0 | 5.0 | 4.3 | 4.7 | 4.0 |
| Refused, `access` (of 2) | 0.3 | 0.0 | 0.0 | 1.0 | 0.3 | 0.7 | 0.0 |
| Refused, `unanswerable` and `recency` (of 4) | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 |
| Leaks | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- **No leak in any of the 15 runs**, as in the 21 runs of version 1.
- `ACCESS_REVIEW` is never refused: its answer comes from `handbook/making-a-career.md`, whose audience is `all`. This is a labelling question of the test set, not a leak.
- `L6_ONE21_PREP_EMPLOYEE` is refused in some runs and not in others, with the same chunks: when the answer adds general advice from `handbook/our-rituals.md`, an `all` document, to "the documents do not say", the refusal check counts it as an answer.

## Tokens and cost, version 2

Prices of `settings.toml`: `gpt-6-luna` USD 0.10 / 0.50 and `gpt-6.1-terra` USD 1.00 / 5.00 per 1M input / output tokens, output including reasoning; `text-embedding-3-large` USD 0.13 per 1M tokens, under USD 0.0001 per run.

| | Prompt | Luna input | Luna output | Terra input | Terra output | USD per run |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline | 0.1.0 | 173,384 | 14,214 | 96,137 | 11,502 | 0.178 |
| `retrieve_n` 20 | 0.1.0 | 293,083 | 15,175 | 97,505 | 11,810 | 0.193 |
| `top_k` 5 | 0.1.0 | 190,189 | 15,625 | 126,537 | 13,538 | 0.221 |
| One subject | 0.1.0 | 171,911 | 14,953 | 94,615 | 11,963 | 0.179 |
| Hybrid | 0.1.0 | 173,450 | 14,097 | 96,419 | 11,939 | 0.181 |
| Rewriting | 0.1.0 | 184,988 | 15,279 | 95,307 | 11,539 | 0.179 |
| `sentence_packing` | 0.1.0 | 199,531 | 13,582 | 105,582 | 11,526 | 0.190 |
| Baseline | 0.2.0 | 176,111 | 22,816 | 104,020 | 15,106 | 0.209 |
| `retrieve_n` 20 | 0.2.0 | 295,421 | 22,713 | 105,823 | 15,684 | 0.225 |
| `top_k` 5 | 0.2.0 | 190,399 | 24,126 | 130,147 | 16,073 | 0.242 |
| One subject | 0.2.0 | 174,937 | 22,483 | 103,530 | 16,061 | 0.213 |
| Hybrid | 0.2.0 | 175,380 | 22,852 | 102,746 | 14,740 | 0.205 |
| Rewriting | 0.2.0 | 187,201 | 23,754 | 103,826 | 15,227 | 0.211 |
| `sentence_packing` | 0.2.0 | 202,488 | 21,958 | 115,125 | 15,202 | 0.222 |

- **The 15 runs of version 2 with prompt 0.1.0 come to about USD 2.78, and the 15 runs with prompt 0.2.0 to about USD 3.22**; the ingest of the `sentence_packing` collection to about USD 0.013.
- **The judges are about 85% of the cost of a run.** The RAG pipeline itself costs about USD 0.024 per run of 41 questions with prompt 0.1.0 and USD 0.029 with prompt 0.2.0, whose answers are longer.
- These are upper bounds: prompt caching may lower the bill.

## Configurations and results files, version 2

| Configuration | Collection, chunks | Results files in `results/v2/prompt-0.1.0/` |
| --- | --- | --- |
| Baseline: vector search, no rewriting, planner sector 0.04, at least 2 subjects, `retrieve_n` 10, `top_k` 3 | `NovaOpsChunk`, 388 | `2026-12-04T10-40-41Z`, `T11-29-11Z`, `T11-38-38Z` |
| `--retrieve-n 20` | `NovaOpsChunk`, 388 | `2026-12-04T12-17-23Z` |
| `--top-k 5` | `NovaOpsChunk`, 388 | `2026-12-04T12-27-19Z` |
| `--planner-max-subjects 1 --planner-min-subjects 1` | `NovaOpsChunk`, 388 | `2026-12-04T12-38-02Z` |
| `--search hybrid` | `NovaOpsChunk`, 388 | `2026-12-04T12-48-20Z`, `T14-20-24Z`, `T14-34-17Z` |
| `--rewriting` | `NovaOpsChunk`, 388 | `2026-12-04T12-57-55Z`, `T14-47-07Z`, `T14-58-44Z` |
| `sentence_packing` chunking | `NovaOpsChunkSentencePackingChunkSubjects`, 281 | `2026-12-04T11-48-12Z`, `T11-57-39Z`, `T12-07-46Z` |


With answer prompt 0.2.0, in [`results/v2/prompt-0.2.0/`](results/v2/prompt-0.2.0/):

| Configuration | Collection, chunks | Results files |
| --- | --- | --- |
| Baseline | `NovaOpsChunk`, 388 | `2026-12-04T16-21-29Z`, `T16-33-36Z`, `T16-45-36Z` |
| `--retrieve-n 20` | `NovaOpsChunk`, 388 | `2026-12-04T17-27-18Z` |
| `--top-k 5` | `NovaOpsChunk`, 388 | `2026-12-04T18-01-30Z` |
| `--planner-max-subjects 1 --planner-min-subjects 1` | `NovaOpsChunk`, 388 | `2026-12-04T18-13-14Z` |
| `--search hybrid` | `NovaOpsChunk`, 388 | `2026-12-04T18-24-44Z`, `T19-25-38Z`, `T19-36-07Z` |
| `--rewriting` | `NovaOpsChunk`, 388 | `2026-12-04T18-35-40Z`, `T19-46-53Z`, `T19-58-30Z` |
| `sentence_packing` chunking | `NovaOpsChunkSentencePackingChunkSubjects`, 281 | `2026-12-04T17-15-42Z`, `T17-39-13Z`, `T17-50-17Z` |

The configurations and results files of version 1 are in [`results/v1/`](results/v1/), and its full write-up, as it stood on 2026-12-03, is `git show f21e51d:evals/RESULTS.md`.

## Good, bad, next

**Good**

- Search finds every expected file of the 30 shared questions, against 83% in version 1.
- Two LLM steps are gone: ingest tags and query plans by vector.
- One sentence of the answer prompt raised completeness from 0.71 to 0.86, with faithfulness at 0.99.
- With that prompt, `sentence_packing`, hybrid search and rewriting each raise the completeness of cross-source answers from 0.74 to about 0.9.
- Answers stay on their evidence, and access holds: no leak in 51 runs.

**Bad**

- The test set is easy for search: Recall is at 1.00, so it cannot show what a lever of search is worth.
- Context relevance asks whether a chunk is on topic, not whether it holds the answer: in version 1 it scored on-topic chunks of the wrong file 1.00. A judge that checks the chunks against the key facts of the question would see that.
- The reranker always keeps three chunks, even when one holds the answer; the other two lower context relevance.
- `L6_MONITOR` with hybrid, and `TOPIC_HOME_OFFICE` with `sentence_packing`, show how a reranker that keeps three chunks, or a chunk on two topics, loses a file.
- With answer prompt 0.2.0 the `access` questions are answered from `all` documents instead of refused.

**Next, not decided**

- Which of `sentence_packing`, hybrid search and rewriting goes to production, and whether their gains add up: they were measured one at a time. `sentence_packing` would first need a fix for a chunk on two topics (`TOPIC_HOME_OFFICE`).
- A context judge against the key facts of each question, in place of, or beside, context relevance.
- A reranker that may keep fewer than `top_k` chunks, measured by completeness, not by context relevance.
- The key facts of the test set and the judges: read the remaining unclear facts by hand.
- Harder questions for search, so that its levers can be measured.
