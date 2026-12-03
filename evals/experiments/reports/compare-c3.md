## Configurations

| Configuration | Collection | Chunks | Run parameters | Query steps | Judges | Test set | Runs | Results files |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T07-40-55Z.json, 2026-12-02T07-48-44Z.json, 2026-12-02T07-55-58Z.json |
| C2 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=20, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T08-25-05Z.json, 2026-12-02T08-33-01Z.json, 2026-12-02T08-41-28Z.json |
| C3 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=5 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T09-15-27Z.json, 2026-12-02T09-25-09Z.json, 2026-12-02T09-34-43Z.json |
| C4 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=1, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T09-43-55Z.json, 2026-12-02T09-52-51Z.json, 2026-12-02T10-01-00Z.json |
| C5 | NovaOpsChunk | 388 | search=hybrid, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T10-10-31Z.json, 2026-12-02T10-19-18Z.json, 2026-12-02T10-28-31Z.json |
| C6 | NovaOpsChunk | 388 | search=vector, rewriting=true, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T10-37-03Z.json, 2026-12-02T10-46-11Z.json, 2026-12-02T10-55-14Z.json |
| C7 | NovaOpsChunkSentencePacking | 281 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | evals/eval_questions.jsonl | 3 | 2026-12-02T11-06-06Z.json, 2026-12-02T11-15-47Z.json, 2026-12-02T11-27-21Z.json |

## C1 against C3

- top_k: 3 → 5

### All questions

| Metric | Category | C1 | C3 | C3 − C1 |
| --- | --- | --- | --- | --- |
| candidate_recall | all | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | +0.00 |
| candidate_recall | single_fact | 0.84 (0.84–0.84) | 0.84 (0.84–0.84) | +0.00 |
| candidate_recall | cross_source | 0.75 (0.75–0.75) | 0.75 (0.75–0.75) | +0.00 |
| candidate_recall | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| candidate_mrr | all | 0.81 (0.81–0.81) | 0.81 (0.81–0.81) | +0.00 |
| candidate_mrr | single_fact | 0.76 (0.76–0.76) | 0.76 (0.76–0.76) | +0.00 |
| candidate_mrr | cross_source | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| candidate_mrr | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| kept_recall | all | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | +0.00 |
| kept_recall | single_fact | 0.84 (0.84–0.84) | 0.84 (0.84–0.84) | +0.00 |
| kept_recall | cross_source | 0.75 (0.75–0.75) | 0.75 (0.75–0.75) | +0.00 |
| kept_recall | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| kept_mrr | all | 0.88 (0.88–0.88) | 0.88 (0.88–0.88) | +0.00 |
| kept_mrr | single_fact | 0.84 (0.84–0.84) | 0.84 (0.84–0.84) | +0.00 |
| kept_mrr | cross_source | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| kept_mrr | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| faithfulness | all | 0.98 (0.98–0.99) | 0.99 (0.98–0.99) | +0.01 |
| faithfulness | single_fact | 0.99 (0.98–1.00) | 0.99 (0.98–0.99) | -0.00 |
| faithfulness | cross_source | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) | +0.03 |
| faithfulness | recency | 0.94 (0.83–1.00) | 1.00 (1.00–1.00) | +0.06 |
| context_relevance | all | 0.96 (0.93–0.97) | 0.92 (0.90–0.93) | -0.04 |
| context_relevance | single_fact | 0.95 (0.93–0.96) | 0.90 (0.87–0.91) | -0.06 |
| context_relevance | cross_source | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) | +0.03 |
| context_relevance | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| completeness | all | 0.67 (0.64–0.69) | 0.64 (0.61–0.66) | -0.02 |
| completeness | single_fact | 0.65 (0.61–0.68) | 0.64 (0.61–0.65) | -0.02 |
| completeness | cross_source | 0.71 (0.66–0.75) | 0.67 (0.61–0.75) | -0.03 |
| completeness | recency | 0.75 (0.75–0.75) | 0.58 (0.25–0.75) | -0.17 |
| Failed questions | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: faithfulness | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: context_relevance | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: completeness | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: refusal | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Refused: all | all | 4.7 (4–5) | 5.0 (5–5) | +0.3 |
| Refused: access | all | 0.7 (0–1) | 1.0 (1–1) | +0.3 |
| Refused: unanswerable | all | 2.0 (2–2) | 2.0 (2–2) | +0.0 |
| Refused: recency | all | 2.0 (2–2) | 2.0 (2–2) | +0.0 |
| Refused citing a source | all | 1.7 (1–3) | 1.7 (1–2) | +0.0 |
| Leaks | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Questions with a repair | all | 1.3 (1–2) | 0.7 (0–1) | -0.7 |
| Subject filter retries | all | 2.0 (2–2) | 2.0 (2–2) | +0.0 |
| Drop-out: search | all | 4.0 (4–4) | 4.0 (4–4) | +0.0 |
| Drop-out: reranker | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Drop-out: answer | all | 4.0 (3–6) | 2.7 (2–4) | -1.3 |
| Drop-out: cited | all | 21.0 (19–22) | 22.3 (21–23) | +1.3 |

### Without repairs (28 questions)

| Metric | Category | C1 | C3 | C3 − C1 |
| --- | --- | --- | --- | --- |
| candidate_recall | all | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | +0.00 |
| candidate_recall | single_fact | 0.84 (0.84–0.84) | 0.84 (0.84–0.84) | +0.00 |
| candidate_recall | cross_source | 0.75 (0.75–0.75) | 0.75 (0.75–0.75) | +0.00 |
| candidate_recall | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| candidate_mrr | all | 0.81 (0.81–0.81) | 0.81 (0.81–0.81) | +0.00 |
| candidate_mrr | single_fact | 0.76 (0.76–0.76) | 0.76 (0.76–0.76) | +0.00 |
| candidate_mrr | cross_source | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| candidate_mrr | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| kept_recall | all | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | +0.00 |
| kept_recall | single_fact | 0.84 (0.84–0.84) | 0.84 (0.84–0.84) | +0.00 |
| kept_recall | cross_source | 0.75 (0.75–0.75) | 0.75 (0.75–0.75) | +0.00 |
| kept_recall | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| kept_mrr | all | 0.88 (0.88–0.88) | 0.88 (0.88–0.88) | +0.00 |
| kept_mrr | single_fact | 0.84 (0.84–0.84) | 0.84 (0.84–0.84) | +0.00 |
| kept_mrr | cross_source | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| kept_mrr | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| faithfulness | all | 0.98 (0.98–0.99) | 0.99 (0.98–0.99) | +0.01 |
| faithfulness | single_fact | 0.99 (0.98–1.00) | 0.99 (0.98–0.99) | -0.00 |
| faithfulness | cross_source | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) | +0.03 |
| faithfulness | recency | 0.94 (0.83–1.00) | 1.00 (1.00–1.00) | +0.06 |
| context_relevance | all | 0.96 (0.93–0.97) | 0.92 (0.90–0.93) | -0.04 |
| context_relevance | single_fact | 0.95 (0.93–0.96) | 0.90 (0.87–0.91) | -0.06 |
| context_relevance | cross_source | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) | +0.03 |
| context_relevance | recency | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 |
| completeness | all | 0.67 (0.64–0.69) | 0.64 (0.61–0.66) | -0.02 |
| completeness | single_fact | 0.65 (0.61–0.68) | 0.64 (0.61–0.65) | -0.02 |
| completeness | cross_source | 0.71 (0.66–0.75) | 0.67 (0.61–0.75) | -0.03 |
| completeness | recency | 0.75 (0.75–0.75) | 0.58 (0.25–0.75) | -0.17 |
| Failed questions | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: faithfulness | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: context_relevance | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: completeness | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Missing scores: refusal | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Refused: all | all | 2.7 (2–3) | 3.0 (3–3) | +0.3 |
| Refused: access | all | 0.7 (0–1) | 1.0 (1–1) | +0.3 |
| Refused: unanswerable | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Refused: recency | all | 2.0 (2–2) | 2.0 (2–2) | +0.0 |
| Refused citing a source | all | 0.7 (0–1) | 1.0 (1–1) | +0.3 |
| Leaks | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Questions with a repair | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Subject filter retries | all | 2.0 (2–2) | 2.0 (2–2) | +0.0 |
| Drop-out: search | all | 4.0 (4–4) | 4.0 (4–4) | +0.0 |
| Drop-out: reranker | all | 0.0 (0–0) | 0.0 (0–0) | +0.0 |
| Drop-out: answer | all | 4.0 (3–6) | 2.7 (2–4) | -1.3 |
| Drop-out: cited | all | 21.0 (19–22) | 22.3 (21–23) | +1.3 |

### Questions whose scores differ

| Question | Category | Metric | C1 | C3 |
| --- | --- | --- | --- | --- |
| L6_MONITOR | cross_source | context_relevance | 0.89 | 1.00 |
| L6_MONITOR | cross_source | completeness | 0.60 | 0.67 |
| REWRITE_SIDE_JOB_LAPTOP | cross_source | faithfulness | 0.89 | 1.00 |
| REWRITE_SIDE_JOB_LAPTOP | cross_source | completeness | 0.56 | 0.44 |
| XSRC_SEV_TERM | cross_source | completeness | 0.67 | 0.58 |
| RECENCY_SEV_2024 | recency | faithfulness | 0.94 | 1.00 |
| RECENCY_SEV_2024 | recency | completeness | 0.75 | 0.58 |
| K401_MATCH | single_fact | completeness | 0.33 | 0.44 |
| L6_EQUITY_HELP | single_fact | context_relevance | 1.00 | 0.93 |
| L6_EQUITY_HELP | single_fact | completeness | 0.89 | 0.78 |
| L6_HOLIDAY_PAYOUT | single_fact | context_relevance | 0.78 | 0.36 |
| L6_O4_MEETING | single_fact | context_relevance | 0.67 | 0.93 |
| L6_O4_MEETING | single_fact | completeness | 0.11 | 0.22 |
| L6_ONE21_PREP_MANAGER | single_fact | faithfulness | 0.96 | 1.00 |
| L6_PROMO | single_fact | faithfulness | 0.95 | 0.97 |
| L6_PROMO | single_fact | completeness | 1.00 | 0.92 |
| L6_PROMO_DECLINED | single_fact | context_relevance | 1.00 | 0.75 |
| L6_SEV_TIMING | single_fact | faithfulness | 1.00 | 0.94 |
| L6_SEV_TIMING | single_fact | completeness | 0.67 | 0.50 |
| PROMO_REPORT_MANAGER | single_fact | faithfulness | 0.91 | 0.94 |
| PROMO_REPORT_MANAGER | single_fact | completeness | 0.83 | 0.75 |
| PTO_ROLLOVER | single_fact | context_relevance | 1.00 | 0.67 |
| REWRITE_TIMEOFF_QUIT | single_fact | context_relevance | 1.00 | 0.73 |
| SEV_3YR | single_fact | faithfulness | 1.00 | 0.94 |
| TERM_STEPS | single_fact | faithfulness | 0.94 | 0.95 |
| TERM_STEPS | single_fact | completeness | 0.53 | 0.47 |
