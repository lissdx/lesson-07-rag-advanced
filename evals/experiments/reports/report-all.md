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

## C1

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.83 (0.83–0.83) | 0.84 (0.84–0.84) | 0.75 (0.75–0.75) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.81 (0.81–0.81) | 0.76 (0.76–0.76) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.83 (0.83–0.83) | 0.84 (0.84–0.84) | 0.75 (0.75–0.75) | 1.00 (1.00–1.00) |
| kept_mrr | 0.88 (0.88–0.88) | 0.84 (0.84–0.84) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.98 (0.98–0.99) | 0.99 (0.98–1.00) | 0.97 (0.92–1.00) | 0.94 (0.83–1.00) |
| context_relevance | 0.96 (0.93–0.97) | 0.95 (0.93–0.96) | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.67 (0.64–0.69) | 0.65 (0.61–0.68) | 0.71 (0.66–0.75) | 0.75 (0.75–0.75) |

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
| Refused citing a source | 1.7 (1–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.3 (1–2) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 4.0 (4–4) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 4.0 (3–6) |
| Drop-out: cited | 21.0 (19–22) |
| Tokens: gpt-6-luna input | 132,548.0 (132,058–132,864) |
| Tokens: gpt-6-luna output | 12,842.3 (12,153–13,408) |
| Tokens: gpt-6-luna reasoning | 8,088.7 (7,422–8,539) |
| Tokens: gpt-6.1-terra input | 66,724.0 (65,918–67,161) |
| Tokens: gpt-6.1-terra output | 8,529.7 (8,229–9,122) |
| Tokens: gpt-6.1-terra reasoning | 2,693.3 (2,367–3,245) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| TERM_STEPS | single_fact | 3 of 3 | 0.00 | 1.00 |
| XSRC_SEV_TERM | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_HOLIDAY_PAYOUT | single_fact | 1 of 3 | 1.00 | 0.78 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 0.67 |
| PROMO_REPORT_MANAGER | single_fact | 3 of 3 | 0.00 | 1.00 |

## C2

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.83 (0.83–0.83) | 0.84 (0.84–0.84) | 0.75 (0.75–0.75) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.81 (0.81–0.81) | 0.76 (0.76–0.76) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.83 (0.83–0.83) | 0.84 (0.84–0.84) | 0.75 (0.75–0.75) | 1.00 (1.00–1.00) |
| kept_mrr | 0.88 (0.88–0.88) | 0.84 (0.84–0.84) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.98 (0.97–0.99) | 0.99 (0.98–0.99) | 0.98 (0.95–1.00) | 0.93 (0.80–1.00) |
| context_relevance | 0.95 (0.94–0.95) | 0.95 (0.93–0.96) | 0.94 (0.92–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.68 (0.63–0.71) | 0.71 (0.69–0.73) | 0.56 (0.47–0.62) | 0.58 (0.25–0.75) |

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
| Refused citing a source | 2.3 (2–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 4.0 (4–4) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 3.3 (2–5) |
| Drop-out: cited | 21.7 (20–23) |
| Tokens: gpt-6-luna input | 205,445.3 (204,431–207,425) |
| Tokens: gpt-6-luna output | 13,040.7 (12,895–13,285) |
| Tokens: gpt-6-luna reasoning | 8,205.7 (8,070–8,286) |
| Tokens: gpt-6.1-terra input | 65,610.3 (65,007–66,514) |
| Tokens: gpt-6.1-terra output | 8,912.3 (8,625–9,244) |
| Tokens: gpt-6.1-terra reasoning | 3,003.0 (2,836–3,307) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| TERM_STEPS | single_fact | 3 of 3 | 0.00 | 1.00 |
| XSRC_SEV_TERM | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 1.00 |
| PROMO_REPORT_MANAGER | single_fact | 3 of 3 | 0.00 | 1.00 |

## C3

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.83 (0.83–0.83) | 0.84 (0.84–0.84) | 0.75 (0.75–0.75) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.81 (0.81–0.81) | 0.76 (0.76–0.76) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.83 (0.83–0.83) | 0.84 (0.84–0.84) | 0.75 (0.75–0.75) | 1.00 (1.00–1.00) |
| kept_mrr | 0.88 (0.88–0.88) | 0.84 (0.84–0.84) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.99 (0.98–0.99) | 0.99 (0.98–0.99) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| context_relevance | 0.92 (0.90–0.93) | 0.90 (0.87–0.91) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.64 (0.61–0.66) | 0.64 (0.61–0.65) | 0.67 (0.61–0.75) | 0.58 (0.25–0.75) |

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
| Refused citing a source | 1.7 (1–2) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 0.7 (0–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 4.0 (4–4) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.7 (2–4) |
| Drop-out: cited | 22.3 (21–23) |
| Tokens: gpt-6-luna input | 143,373.0 (142,240–144,348) |
| Tokens: gpt-6-luna output | 13,108.7 (12,703–13,457) |
| Tokens: gpt-6-luna reasoning | 8,172.7 (7,831–8,511) |
| Tokens: gpt-6.1-terra input | 85,647.3 (84,155–87,987) |
| Tokens: gpt-6.1-terra output | 9,571.7 (9,448–9,759) |
| Tokens: gpt-6.1-terra reasoning | 3,241.0 (3,073–3,356) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| TERM_STEPS | single_fact | 3 of 3 | 0.00 | 1.00 |
| XSRC_SEV_TERM | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_HOLIDAY_PAYOUT | single_fact | 2 of 3 | 1.00 | 0.36 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 0.93 |
| PROMO_REPORT_MANAGER | single_fact | 3 of 3 | 0.00 | 1.00 |

## C4

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.75 (0.71–0.79) | 0.82 (0.79–0.84) | 0.33 (0.25–0.50) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.84 (0.81–0.85) | 0.80 (0.76–0.82) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.75 (0.71–0.79) | 0.82 (0.79–0.84) | 0.33 (0.25–0.50) | 1.00 (1.00–1.00) |
| kept_mrr | 0.86 (0.83–0.88) | 0.82 (0.79–0.84) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.98 (0.97–0.99) | 0.98 (0.96–0.99) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| context_relevance | 0.97 (0.96–0.99) | 0.98 (0.96–0.98) | 0.94 (0.83–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.60 (0.57–0.64) | 0.64 (0.60–0.70) | 0.39 (0.36–0.45) | 0.75 (0.75–0.75) |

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
| Refused citing a source | 1.7 (1–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 6.0 (5–7) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 3.0 (2–4) |
| Drop-out: cited | 20.0 (18–21) |
| Tokens: gpt-6-luna input | 130,937.3 (130,480–131,604) |
| Tokens: gpt-6-luna output | 12,401.7 (12,161–12,650) |
| Tokens: gpt-6-luna reasoning | 7,720.0 (7,560–7,970) |
| Tokens: gpt-6.1-terra input | 64,524.7 (64,342–64,623) |
| Tokens: gpt-6.1-terra output | 8,781.3 (8,231–9,419) |
| Tokens: gpt-6.1-terra reasoning | 2,977.3 (2,514–3,618) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| TERM_STEPS | single_fact | 3 of 3 | 0.00 | 1.00 |
| XSRC_SEV_TERM | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_MONITOR | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 0.78 |
| PROMO_REPORT_MANAGER | single_fact | 3 of 3 | 0.00 | 1.00 |
| REWRITE_TIMEOFF_QUIT | single_fact | 1 of 3 | 0.67 | 0.78 |
| REWRITE_SIDE_JOB_LAPTOP | cross_source | 1 of 3 | 0.33 | 0.78 |

## C5

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.89 (0.88–0.92) | 0.89 (0.89–0.89) | 0.83 (0.75–1.00) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.86 (0.86–0.86) | 0.82 (0.82–0.82) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.89 (0.88–0.92) | 0.89 (0.89–0.89) | 0.83 (0.75–1.00) | 1.00 (1.00–1.00) |
| kept_mrr | 0.92 (0.92–0.92) | 0.89 (0.89–0.89) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.99 (0.97–1.00) | 1.00 (0.99–1.00) | 0.96 (0.88–1.00) | 1.00 (1.00–1.00) |
| context_relevance | 0.96 (0.94–0.97) | 0.95 (0.93–0.96) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.65 (0.61–0.67) | 0.66 (0.65–0.67) | 0.59 (0.40–0.70) | 0.75 (0.75–0.75) |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 4.3 (4–5) |
| Refused: access | 0.3 (0–1) |
| Refused: unanswerable | 2.0 (2–2) |
| Refused: recency | 2.0 (2–2) |
| Refused citing a source | 1.7 (1–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 2.7 (2–3) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.7 (1–5) |
| Drop-out: cited | 23.7 (22–25) |
| Tokens: gpt-6-luna input | 131,236.7 (130,828–131,657) |
| Tokens: gpt-6-luna output | 12,514.0 (12,223–12,815) |
| Tokens: gpt-6-luna reasoning | 7,758.3 (7,429–7,994) |
| Tokens: gpt-6.1-terra input | 65,878.7 (64,585–67,704) |
| Tokens: gpt-6.1-terra output | 8,133.3 (7,889–8,261) |
| Tokens: gpt-6.1-terra reasoning | 2,361.3 (2,083–2,509) |
| Tokens: text-embedding-3-large input | 465.0 (465–465) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| TERM_STEPS | single_fact | 3 of 3 | 0.00 | 1.00 |
| L6_HOLIDAY_PAYOUT | single_fact | 3 of 3 | 1.00 | 0.33 |
| L6_MONITOR | cross_source | 2 of 3 | 0.33 | 1.00 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 1.00 |

## C6

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.82 (0.79–0.83) | 0.84 (0.84–0.84) | 0.67 (0.50–0.75) | 1.00 (1.00–1.00) |
| candidate_mrr | 0.86 (0.85–0.88) | 0.82 (0.82–0.84) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| kept_recall | 0.82 (0.79–0.83) | 0.84 (0.84–0.84) | 0.67 (0.50–0.75) | 1.00 (1.00–1.00) |
| kept_mrr | 0.88 (0.88–0.88) | 0.84 (0.84–0.84) | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) |
| faithfulness | 0.99 (0.99–1.00) | 0.99 (0.99–1.00) | 0.99 (0.96–1.00) | 0.93 (0.80–1.00) |
| context_relevance | 0.95 (0.94–0.96) | 0.94 (0.93–0.95) | 0.97 (0.92–1.00) | 1.00 (1.00–1.00) |
| completeness | 0.68 (0.66–0.71) | 0.68 (0.64–0.73) | 0.64 (0.56–0.75) | 0.75 (0.75–0.75) |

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
| Refused citing a source | 2.7 (2–3) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 1.0 (1–1) |
| Subject filter retries | 2.0 (2–2) |
| Drop-out: search | 4.3 (4–5) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 2.3 (1–3) |
| Drop-out: cited | 22.3 (22–23) |
| Tokens: gpt-6-luna input | 143,198.7 (141,424–145,029) |
| Tokens: gpt-6-luna output | 13,334.7 (12,966–13,893) |
| Tokens: gpt-6-luna reasoning | 7,789.3 (7,530–8,152) |
| Tokens: gpt-6.1-terra input | 66,620.0 (65,920–67,221) |
| Tokens: gpt-6.1-terra output | 8,464.7 (8,075–8,719) |
| Tokens: gpt-6.1-terra reasoning | 2,554.3 (2,109–2,900) |
| Tokens: text-embedding-3-large input | 355.0 (343–364) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| TERM_STEPS | single_fact | 3 of 3 | 0.00 | 1.00 |
| XSRC_SEV_TERM | cross_source | 3 of 3 | 0.00 | 1.00 |
| L6_HOLIDAY_PAYOUT | single_fact | 1 of 3 | 1.00 | 0.56 |
| L6_MONITOR | cross_source | 1 of 3 | 0.67 | 0.89 |
| L6_O4_MEETING | single_fact | 3 of 3 | 0.00 | 0.89 |
| PROMO_REPORT_MANAGER | single_fact | 3 of 3 | 0.00 | 1.00 |

## C7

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
