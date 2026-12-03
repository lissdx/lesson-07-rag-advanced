## Configurations

| Configuration | Collection | Chunks | Run parameters | Query steps | Judges | Test set | Runs | Results files |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | NovaOpsChunkSentencePacking | 281 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T11-06-06Z.json, 2026-12-02T11-15-47Z.json, 2026-12-02T11-27-21Z.json |
| C2 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-03T03-34-03Z.json, 2026-12-03T03-40-51Z.json, 2026-12-03T03-47-27Z.json |
| C3 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning none (naive), embedding text-embedding-3-large, reranking none (naive), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-03T04-10-38Z.json, 2026-12-03T04-15-42Z.json, 2026-12-03T04-20-53Z.json |
| C4 | NovaOpsChunkSentencePacking | 281 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning none (naive), embedding text-embedding-3-large, reranking none (naive), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-03T04-25-59Z.json, 2026-12-03T04-30-59Z.json, 2026-12-03T04-35-58Z.json |
| C5 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning none (naive), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-03T04-53-44Z.json, 2026-12-03T04-59-54Z.json, 2026-12-03T05-06-02Z.json |
| C6 | NovaOpsChunkSentencePacking | 281 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning none (naive), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-03T05-12-31Z.json, 2026-12-03T05-18-56Z.json, 2026-12-03T05-25-07Z.json |
| C7 | NovaOpsChunkVectorSubjects | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning vector: NovaOpsSubject, sector 0.04, embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 5 | 2026-12-03T08-53-17Z.json, 2026-12-03T09-03-41Z.json, 2026-12-03T09-12-30Z.json, 2026-12-03T09-20-42Z.json, 2026-12-03T09-29-24Z.json |

## C1

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.96 (0.96–0.96) | 0.95 (0.95–0.95) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.96 (0.96–0.96) | 0.95 (0.95–0.95) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.96 (0.96–0.96) | 0.95 (0.95–0.95) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 0.96 (0.96–0.96) | 0.95 (0.95–0.95) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.98 (0.97–0.99) | 0.98 (0.97–0.99) | 0.96 (0.93–1.00) | 1.00 (1.00–1.00) |
| context_relevance | 0.95 (0.94–0.97) | 0.94 (0.92–0.96) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.68 (0.66–0.69) | 0.68 (0.65–0.71) | 0.65 (0.61–0.69) | 0.75 (0.75–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 4.7 (4–5) |
| Refused: access | 0.7 (0–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 1.7 (1–2) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 1.0 (1–1) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.3 (2–3) |
| Drop-out: cited | 25.7 (25–26) |
| Tokens: gpt-6-luna input | 148,556.0 (148,523–148,603) |
| Tokens: gpt-6-luna output | 12,378.7 (12,337–12,423) |
| Tokens: gpt-6-luna reasoning | 7,439.3 (7,333–7,493) |
| Tokens: gpt-6.1-terra input | 74,556.3 (74,339–74,704) |
| Tokens: gpt-6.1-terra output | 9,166.7 (8,850–9,486) |
| Tokens: gpt-6.1-terra reasoning | 2,997.3 (2,731–3,204) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 1.00 |

## C2

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.94 (0.92–0.96) | 0.95 (0.95–0.95) | 0.92 (0.75–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.87 (0.87–0.87) | 0.83 (0.83–0.83) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.94 (0.92–0.96) | 0.95 (0.95–0.95) | 0.92 (0.75–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 0.95 (0.94–0.96) | 0.94 (0.92–0.95) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.97 (0.97–0.98) | 0.97 (0.97–0.97) | 1.00 (1.00–1.00) | 0.93 (0.80–1.00) |
| context_relevance | 0.96 (0.94–0.97) | 0.96 (0.95–0.96) | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.64 (0.60–0.66) | 0.65 (0.63–0.67) | 0.59 (0.53–0.68) | 0.58 (0.25–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 5.0 (5–5) |
| Refused: access | 1.0 (1–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 2.7 (2–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 1.3 (1–2) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.7 (2–4) |
| Drop-out: cited | 25.0 (24–26) |
| Tokens: gpt-6-luna input | 128,894.3 (128,074–129,835) |
| Tokens: gpt-6-luna output | 12,660.3 (12,399–12,813) |
| Tokens: gpt-6-luna reasoning | 7,784.0 (7,669–7,891) |
| Tokens: gpt-6.1-terra input | 67,077.0 (65,831–67,828) |
| Tokens: gpt-6.1-terra output | 8,739.0 (8,632–8,879) |
| Tokens: gpt-6.1-terra reasoning | 2,784.0 (2,677–2,887) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| L6_MONITOR | cross_source | 1 of 3 | 0.67 | 0.89 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 1.00 |

## C3

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.91 (0.91–0.91) | 0.89 (0.89–0.89) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.92 (0.92–0.92) | 1.00 (1.00–1.00) | 0.50 (0.50–0.50) | 1.00 (1.00–1.00) |
| kept_mrr | 0.91 (0.91–0.91) | 0.89 (0.89–0.89) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.98 (0.97–1.00) | 0.98 (0.96–1.00) | 0.98 (0.94–1.00) | 1.00 (1.00–1.00) |
| context_relevance | 0.85 (0.85–0.86) | 0.83 (0.82–0.84) | 0.92 (0.92–0.92) | 1.00 (1.00–1.00) |
| completeness | 0.62 (0.60–0.63) | 0.64 (0.63–0.65) | 0.47 (0.41–0.51) | 0.75 (0.75–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 4.7 (4–5) |
| Refused: access | 0.7 (0–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 2.7 (1–4) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 0.0 (0–0) |
| Subject filter retries | 0.0 (0–0) |
| Drop-out: search | 0.0 (0–0) |
| Drop-out: reranker | 2.0 (2–2) |
| Drop-out: answer | 2.3 (2–3) |
| Drop-out: cited | 24.7 (24–25) |
| Tokens: gpt-6-luna input | 30,280.0 (30,280–30,280) |
| Tokens: gpt-6-luna output | 6,574.0 (6,452–6,665) |
| Tokens: gpt-6-luna reasoning | 3,231.0 (3,058–3,371) |
| Tokens: gpt-6.1-terra input | 66,684.7 (66,600–66,819) |
| Tokens: gpt-6.1-terra output | 8,583.0 (8,047–9,399) |
| Tokens: gpt-6.1-terra reasoning | 2,759.3 (2,221–3,593) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| XSRC_SEV_TERM | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_O4_MEETING | single_fact | 3 of 3 | 1.00 | 0.33 |
| L6_EQUITY_HELP | single_fact | 1 of 3 | 1.00 | 0.56 |
| REWRITE_SIDE_JOB_LAPTOP | cross_source | 3 of 3 | 0.00 | 0.67 |

## C4

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.94 (0.92–0.95) | 0.95 (0.91–0.96) | 0.97 (0.96–0.98) | 0.66 (0.50–0.80) |
| context_relevance | 0.85 (0.85–0.85) | 0.84 (0.84–0.84) | 0.83 (0.83–0.83) | 1.00 (1.00–1.00) |
| completeness | 0.60 (0.59–0.62) | 0.58 (0.57–0.60) | 0.67 (0.62–0.72) | 0.75 (0.75–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 4.0 (4–4) |
| Refused: access | 0.0 (0–0) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 2.3 (1–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 0.0 (0–0) |
| Subject filter retries | 0.0 (0–0) |
| Drop-out: search | 0.0 (0–0) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.7 (2–3) |
| Drop-out: cited | 26.3 (26–27) |
| Tokens: gpt-6-luna input | 35,838.0 (35,838–35,838) |
| Tokens: gpt-6-luna output | 6,774.7 (6,665–6,830) |
| Tokens: gpt-6-luna reasoning | 3,353.7 (3,219–3,454) |
| Tokens: gpt-6.1-terra input | 75,902.3 (75,802–75,976) |
| Tokens: gpt-6.1-terra output | 9,238.0 (8,803–9,874) |
| Tokens: gpt-6.1-terra reasoning | 3,224.7 (2,773–3,810) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| L6_HOLIDAY_PAYOUT | single_fact | 3 of 3 | 1.00 | 0.33 |
| L6_O4_MEETING | single_fact | 3 of 3 | 1.00 | 0.33 |

## C5

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.91 (0.91–0.91) | 0.89 (0.89–0.89) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 0.99 (0.98–1.00) | 0.99 (0.97–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.96 (0.95–0.97) | 0.95 (0.93–0.96) | 0.98 (0.95–1.00) | 1.00 (1.00–1.00) |
| context_relevance | 0.94 (0.93–0.96) | 0.94 (0.93–0.95) | 0.94 (0.92–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.70 (0.66–0.74) | 0.71 (0.69–0.76) | 0.62 (0.50–0.69) | 0.75 (0.75–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 5.0 (5–5) |
| Refused: access | 1.0 (1–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 2.7 (2–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 0.0 (0–0) |
| Drop-out: search | 0.0 (0–0) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.3 (2–3) |
| Drop-out: cited | 26.7 (26–27) |
| Tokens: gpt-6-luna input | 125,199.7 (124,977–125,388) |
| Tokens: gpt-6-luna output | 11,360.0 (11,253–11,536) |
| Tokens: gpt-6-luna reasoning | 7,137.7 (6,997–7,273) |
| Tokens: gpt-6.1-terra input | 67,268.3 (66,970–67,672) |
| Tokens: gpt-6.1-terra output | 8,955.3 (8,524–9,567) |
| Tokens: gpt-6.1-terra reasoning | 2,910.3 (2,527–3,433) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| L6_HOLIDAY_PAYOUT | single_fact | 2 of 3 | 1.00 | 0.44 |

## C6

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.96 (0.95–0.97) | 0.96 (0.96–0.97) | 0.97 (0.95–1.00) | 0.92 (0.75–1.00) |
| context_relevance | 0.95 (0.94–0.97) | 0.94 (0.92–0.96) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.71 (0.69–0.74) | 0.72 (0.71–0.74) | 0.68 (0.61–0.78) | 0.58 (0.25–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 4.7 (4–5) |
| Refused: access | 0.7 (0–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 2.0 (2–2) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 0.0 (0–0) |
| Drop-out: search | 0.0 (0–0) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 3.3 (3–4) |
| Drop-out: cited | 25.7 (25–26) |
| Tokens: gpt-6-luna input | 146,747.0 (146,326–147,112) |
| Tokens: gpt-6-luna output | 10,389.3 (10,180–10,506) |
| Tokens: gpt-6-luna reasoning | 6,064.3 (5,932–6,223) |
| Tokens: gpt-6.1-terra input | 74,831.3 (73,876–75,576) |
| Tokens: gpt-6.1-terra output | 9,462.3 (8,753–10,034) |
| Tokens: gpt-6.1-terra reasoning | 3,281.3 (2,552–3,796) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

No question disagrees: Recall@k on the kept files and context relevance agree in every run.

## C7

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.91 (0.91–0.91) | 0.89 (0.89–0.89) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.95 (0.92–0.97) | 0.95 (0.92–0.97) | 0.98 (0.92–1.00) | 0.97 (0.83–1.00) |
| context_relevance | 0.94 (0.90–0.96) | 0.94 (0.89–0.96) | 0.93 (0.92–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.68 (0.62–0.72) | 0.71 (0.66–0.76) | 0.51 (0.38–0.63) | 0.75 (0.75–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 5.0 (5–5) |
| Refused: access | 1.0 (1–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 1.8 (1–2) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 0.0 (0–0) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 3.4 (3–4) |
| Drop-out: cited | 25.6 (25–26) |
| Tokens: gpt-6-luna input | 125,978.6 (125,443–126,364) |
| Tokens: gpt-6-luna output | 11,149.2 (10,801–11,478) |
| Tokens: gpt-6-luna reasoning | 6,954.8 (6,612–7,359) |
| Tokens: gpt-6.1-terra input | 67,192.0 (66,156–68,026) |
| Tokens: gpt-6.1-terra output | 9,124.0 (8,617–10,100) |
| Tokens: gpt-6.1-terra reasoning | 3,077.2 (2,536–4,173) |
| Tokens: text-embedding-3-large input | 930.0 (930–930) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| L6_HOLIDAY_PAYOUT | single_fact | 2 of 5 | 1.00 | 0.67 |
