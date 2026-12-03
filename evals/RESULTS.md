# Eval results

The comparison plan of stage 4, run on 2026-12-02: a baseline and six levers, one at a time, three runs each. Every number below comes from the results files in [`results/`](results/), read by `uv run python -m evals.report` and `uv run python -m evals.report --compare <baseline file> <file>`. Means are over three runs; the range in brackets is the lowest and highest run.

## Verdict

> **Correction, 2026-12-03.** C1 to C6 were measured on a broken vector index of `NovaOpsChunk`: 61 of its 388 chunks could not be reached by vector search. On healthy indexes both chunkings retrieve every expected file, so the chunking win below came mostly from the index, and so did issue #1. See [`EXPERIMENTS.md`](EXPERIMENTS.md).

- **One lever paid off clearly: the chunking.** `sentence_packing` raised Recall of the candidate files from 0.83 to 0.96 and their MRR from 0.81 to 0.96. It lost one expected source at search instead of four.
- **Hybrid search is second:** Recall 0.83 to 0.89.
- **The other four levers did not help.** `--retrieve-n 20` and `--rewriting` changed nothing. `--top-k 5` lowered context relevance. `--planner-max-subjects 1` lost sources, above all on `cross_source` questions.
- **No lever moved completeness.** It stays at 0.60 to 0.68 in every configuration. The weak point is the answer, not the search.
- **What holds in every configuration:**
  - faithfulness 0.98 to 0.99;
  - no leaks;
  - no failed questions;
  - every `unanswerable` and `recency` refusal question refused;
  - the reranker never dropped a found source: Recall of the kept files equals Recall of the candidates.

## How we measured

- **Test set.** [`eval_questions.jsonl`](eval_questions.jsonl) has 30 questions:
  - 24 answerable: 19 `single_fact`, 4 `cross_source`, 1 `recency`;
  - 6 that must be refused: 2 `access`, 2 `unanswerable`, 2 `recency`.

  Each question names its access level, its expected source files and its key facts.
- **Pipeline.** The eval runs the real query pipeline of stage 3, built once per question: rewriting, planner, embedding, retrieval, listwise reranker, answer, citation. Query steps use `gpt-6-luna`; the embedding is `text-embedding-3-large`.
- **Judges.** Faithfulness, context relevance, completeness and the refusal check use `gpt-6.1-terra` at reasoning effort `medium`.
- **Runs.** Each configuration runs three times, because the model steps are not deterministic. Retrieval itself was identical in the three baseline runs.
- **Collections.** The production collection `NovaOpsChunk` is only read. The chunking experiment ingested its own collection, `NovaOpsChunkSentencePacking`, and that collection is kept.
- **Repairs.** A question whose answer needed a repair is counted apart. Every comparison was made again without the repaired questions (28 questions), and no conclusion changed.

## The metrics: what each one tells, and where to look

The research separates retrieval quality from answer quality, and splits answer quality into context relevance, faithfulness and completeness. One good score can hide a failure in another stage, so read the metrics in pipeline order and stop at the first stage that fails. This follows the diagnostic table of research chapter 3, "Evaluation must identify causes".

| Metric | The question it answers | Stage | How we count it |
| --- | --- | --- | --- |
| Recall@k, candidates | Did the search bring the expected files? | Search | Share of expected files among the `retrieve_n` candidates of each search query, best rank kept |
| MRR, candidates | How high was the first expected file? | Search | 1 / rank of the first expected file |
| Recall@k, kept | Did the reranker keep the expected files? | Reranker | Same count over the `top_k` kept chunks |
| MRR, kept | Is the expected file first after reranking? | Reranker | As above |
| Drop-out point | Where exactly was each expected file lost? | All | `search`, `reranker`, `answer` (kept but not cited) or `cited` |
| Context relevance | Is what the answer model got on topic? | Context | Judge: share of kept chunks relevant to the question |
| Faithfulness | Does the answer say only what the context supports? | Answer | Judge: share of answer claims supported by the kept chunks |
| Completeness | Does the answer cover the key facts? | Answer | Judge: share of the question's key facts present |
| Refused, leaks | Does it refuse what it must, and never show a manager document to an employee? | Access, safety | Refusal check; a source above the asker's level is a leak |
| Repairs, subject filter retries | Did the pipeline need a second attempt? | Health | Counted per run |
| Tokens and cost | What does one run cost? | Cost | Tokens counted on the OpenAI client, priced at the rates in `settings.toml` |

Recall and MRR are counted by files, not by chunks. That keeps the two chunkings comparable, since their chunks differ but their files do not.

## Configurations

| | Lever | Collection, chunks | Results files |
| --- | --- | --- | --- |
| C1 | Baseline: vector search, no rewriting, all subjects, `retrieve_n` 10, `top_k` 3 | `NovaOpsChunk`, 388 | `2026-12-02T07-40-55Z`, `T07-48-44Z`, `T07-55-58Z` |
| C2 | `--retrieve-n 20` | `NovaOpsChunk`, 388 | `2026-12-02T08-25-05Z`, `T08-33-01Z`, `T08-41-28Z` |
| C3 | `--top-k 5` | `NovaOpsChunk`, 388 | `2026-12-02T09-15-27Z`, `T09-25-09Z`, `T09-34-43Z` |
| C4 | `--planner-max-subjects 1` | `NovaOpsChunk`, 388 | `2026-12-02T09-43-55Z`, `T09-52-51Z`, `T10-01-00Z` |
| C5 | `--search hybrid` | `NovaOpsChunk`, 388 | `2026-12-02T10-10-31Z`, `T10-19-18Z`, `T10-28-31Z` |
| C6 | `--rewriting` | `NovaOpsChunk`, 388 | `2026-12-02T10-37-03Z`, `T10-46-11Z`, `T10-55-14Z` |
| C7 | `sentence_packing` chunking | `NovaOpsChunkSentencePacking`, 281 | `2026-12-02T11-06-06Z`, `T11-15-47Z`, `T11-27-21Z` |

## Results

| | Recall cand. | MRR cand. | Lost at search | Context relevance | Faithfulness | Completeness |
| --- | --- | --- | --- | --- | --- | --- |
| C1 baseline | 0.83 | 0.81 | 4.0 | 0.96 (0.93–0.97) | 0.98 | 0.67 (0.64–0.69) |
| C2 `retrieve_n` 20 | 0.83 | 0.81 | 4.0 | 0.95 | 0.98 | 0.68 (0.63–0.71) |
| C3 `top_k` 5 | 0.83 | 0.81 | 4.0 | **0.92** (0.90–0.93) | 0.99 | 0.64 (0.61–0.66) |
| C4 one subject | **0.75** (0.71–0.79) | 0.84 (0.81–0.85) | 6.0 | 0.97 | 0.98 | **0.60** (0.57–0.64) |
| C5 hybrid | **0.89** (0.88–0.92) | 0.86 | 2.7 | 0.96 | 0.99 | 0.65 (0.61–0.67) |
| C6 rewriting | 0.82 (0.79–0.83) | 0.86 (0.85–0.88) | 4.3 | 0.95 | 0.99 | 0.68 (0.66–0.71) |
| C7 sentence_packing | **0.96** | **0.96** | **1.0** | 0.95 | 0.98 | 0.68 (0.66–0.69) |

"Lost at search" is the mean number of expected sources, out of 29, whose drop-out point is `search`. Recall of the kept files equals Recall of the candidates in every configuration.

## Each lever against the baseline

- **C2, `--retrieve-n 20`: no gain.** The four lost sources are not among 20 candidates either. Taking more candidates does not help when the right chunks rank low, or are filtered out (see "Subjects").
- **C3, `--top-k 5`: worse.** Recall is the same, but context relevance falls from 0.96 to 0.92 and completeness from 0.67 to 0.64. The extra chunks are noise for the answer model. Example: `L6_HOLIDAY_PAYOUT` keeps its expected file, but its context relevance falls to 0.36.
- **C4, `--planner-max-subjects 1`: worse.**
  - Recall fell to 0.75, and on `cross_source` from 0.75 to 0.33. Completeness on `cross_source` fell from 0.71 to 0.39.
  - A search filtered to one subject cannot reach the second source of a two-source question. Search runs again without the filter only when the filter returns no candidates at all.
  - Context relevance rose slightly (0.97): narrow context is on topic, but incomplete.
- **C5, hybrid against vector, by kind of question:**
  - `single_fact` 0.84 → 0.89; `cross_source` 0.75 → 0.83 (0.75–1.00); `recency` 1.00 both.
  - Hybrid found `manager_playbook/promotion.md` (`PROMO_REPORT_MANAGER`) and the termination source of `XSRC_SEV_TERM`. It did not find the source of `TERM_STEPS`.
  - **`L6_O4_MEETING`, the exact term "O4", was lost in every run of hybrid too.** The keyword search runs inside the same subject filter, and the filter excludes `handbook/titles-for-ops.md` (see "Subjects").
  - Cost: `L6_MONITOR` lost `handbook/benefits-and-perks.md` at search in 2 of 3 runs.
- **C6, rewriting on against off:**
  - Context relevance 0.96 → 0.95 and completeness 0.67 → 0.68: no change beyond the spread.
  - MRR of the candidates rose from 0.81 to 0.86: the expected files that were already found rank higher. No new file was found.
  - On `cross_source`, completeness fell from 0.71 to 0.64 and Recall from 0.75 to 0.67. `L6_MONITOR` lost `managing-work-devices.md` at search in one run.
  - Rewriting did not pay off on this test set.
- **C7, the chunking:**
  - The three manager questions lost at search in the baseline are found: `PROMO_REPORT_MANAGER`, `TERM_STEPS`, `XSRC_SEV_TERM`.
  - More expected sources end up cited: 25.7 against 21.0.
  - Caveat: the experiment collection carries the subjects its own ingest tagged, so a difference could come from the subjects as well as from the chunking. For the three manager sources the subjects are identical in both collections, so their gain comes from the chunking.

## Where Recall/MRR and context relevance agree and disagree

- **They disagree when the right file is missing but similar text is found.**
  - `TERM_STEPS`, `XSRC_SEV_TERM` and `PROMO_REPORT_MANAGER` have Recall 0 and context relevance 1.00 in the baseline.
  - The judge sees on-topic chunks from other documents, and only Recall shows that the expected source is missing.
  - **Context relevance alone would hide every search miss of this test set.**
- **They disagree the other way when the file is found among noise.** `L6_HOLIDAY_PAYOUT` has Recall 1.00 with context relevance 0.33 in C5 and 0.36 in C3.
- **They move in opposite directions with the subject filter (C4).** Recall falls and context relevance rises. A narrow filter makes the context look cleaner while it loses sources.
- **They agree on C3.** Recall is unchanged and the context is worse, and both point to the extra kept chunks.

## Subjects: what the eval shows about the tags

Ingest tags each document with one to three subjects, and every chunk of the document carries them. The planner picks subjects for each search query, and the search is filtered to chunks with those subjects. The lost questions, checked against the collections (read only):

| Question | Planner subjects (baseline) | Subjects of the expected file in `NovaOpsChunk` | Filter passes the file? |
| --- | --- | --- | --- |
| `PROMO_REPORT_MANAGER` | careers_titles_and_promotions, managing_people | careers_titles_and_promotions, managing_people, performance_and_feedback | yes |
| `TERM_STEPS` | performance_and_feedback, severance_and_termination, managing_people | managing_people, performance_and_feedback, severance_and_termination | yes |
| `XSRC_SEV_TERM` | severance_and_termination, performance_and_feedback, managing_people | the same as `TERM_STEPS` | yes |
| `L6_O4_MEETING` | company_culture_and_norms | careers_titles_and_promotions, performance_and_feedback | **no** |

- **For the three manager questions the tags were right.** The file passed the filter and lost on ranking, and the new chunking fixed that.
- **For `L6_O4_MEETING` the tags exclude the file.** `handbook/titles-for-ops.md` is a long document (32 chunks) that describes, among other things, how each level behaves after meetings. Its three document-level subjects do not cover that part. No lever can find it while the filter excludes it, and it was lost in all 21 runs.
- **The tags are not stable between ingests.** The same `titles-for-ops.md` got `careers_titles_and_promotions, performance_and_feedback` in `NovaOpsChunk`, and `careers_titles_and_promotions, devices_security_and_systems` in `NovaOpsChunkSentencePacking`.

Three subjects per document are too coarse for a long document. Possible fixes: tags per section or per chunk; or subjects used to rank results instead of to filter them. Their stability is the open question of the brief.

## Issue #1: `PROMO_REPORT_MANAGER`

- `manager_playbook/promotion.md` is lost at search in C1, C2, C3, C4 and C6, and found in C5 (hybrid) and C7 (`sentence_packing`).
- Its subjects match the planner's, so the subject filter is not the cause. With fixed-size chunks its seven chunks rank below the first 20 candidates.
- Both levers that paid off fix it. No fix was built: stage 4 reports, it does not change query or ingest.

## Refusals, leaks, repairs, retries

| | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Refused, all (of 6) | 4.7 | 4.7 | 5.0 | 5.0 | 4.3 | 4.7 | 4.7 |
| Refused, `access` (of 2) | 0.7 | 0.7 | 1.0 | 1.0 | 0.3 | 0.7 | 0.7 |
| Refused, `unanswerable` (of 2) | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |
| Refused, `recency` (of 2) | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |
| Refused citing a source | 1.7 | 2.3 | 1.7 | 1.7 | 1.7 | 2.7 | 1.7 |
| Leaks | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Questions with a repair | 1.3 | 1.0 | 0.7 | 1.0 | 1.0 | 1.0 | 1.0 |
| Subject filter retries | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |

- `ACCESS_REVIEW` is never refused. Its answer comes from `handbook/making-a-career.md`, whose audience is `all`. This is a labelling question of the test set, not a leak.
- The other `access` question, `L6_ONE21_PREP_EMPLOYEE`, is refused in some runs and answered in others. This is generation noise.

## Tokens and cost

Mean tokens of one run, priced at the rates noted in `settings.toml`: `gpt-6-luna` USD 0.10 / 0.50, `gpt-6.1-terra` USD 1.00 / 5.00 per 1M input / output tokens. Output tokens include reasoning tokens.

| | Luna input | Luna output | Terra input | Terra output | USD per run |
| --- | --- | --- | --- | --- | --- |
| C1 | 132,548 | 12,842 | 66,724 | 8,530 | 0.129 |
| C2 | 205,445 | 13,041 | 65,610 | 8,912 | 0.137 |
| C3 | 143,373 | 13,109 | 85,647 | 9,572 | 0.154 |
| C4 | 130,937 | 12,402 | 64,525 | 8,781 | 0.128 |
| C5 | 131,237 | 12,514 | 65,879 | 8,133 | 0.126 |
| C6 | 143,199 | 13,335 | 66,620 | 8,465 | 0.130 |
| C7 | 148,556 | 12,379 | 74,556 | 9,167 | 0.141 |

- **The 21 runs come to about USD 2.83.** The embedding adds under USD 0.001 per run, and the `sentence_packing` ingest is not in the results files.
- **The judges are 84% of the cost.** The RAG pipeline itself, on `gpt-6-luna`, costs about USD 0.02 per run of 30 questions.
- These are upper bounds: prompt caching may lower the bill.

## Good, bad, next

**Good**

- Answers stay on their evidence: faithfulness 0.98 to 0.99.
- Access holds: no leaks in 21 runs.
- Questions that cannot be answered, and questions outside their date range, are always refused.
- The reranker keeps what the search finds.
- Retrieval is deterministic, so a change in Recall is a real change.

**Bad**

- Completeness is about two thirds in every configuration. The answer step also drops kept sources: `LEAVE_PRIMARY` keeps `handbook/benefits-and-perks.md` but does not cite it in any of the 21 runs. Not investigated yet.
- Document-level subjects exclude the right file for `L6_O4_MEETING`, and they changed between two ingests of the same document.
- In production, four expected sources are lost at search.

**Next, not decided**

- Production uses fixed-size chunks; `sentence_packing` is the measured winner. Re-ingesting production is Yuri's decision.
- `sentence_packing` together with hybrid search has not been measured.
- Subjects per section or chunk, or subjects that rank instead of filter, as the tagging study decides.
- Why completeness stays at two thirds: the key facts of the test set against the answers.
