## Configurations

| Configuration | Collection | Chunks | Run parameters | Query steps | Judges | Test set | Runs | Results files |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning gpt-6-luna (low), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | /private/tmp/claude-501/-Users-lissdx-dev-ClaudeCode-bmad-devops-experts-ai-engineer-2026/15791ce2-97a4-497d-b9f5-d9ab2846aec1/scratchpad/eval_questions_narrow.jsonl | 5 | 2026-12-03T07-53-24Z.json, 2026-12-03T07-55-25Z.json, 2026-12-03T07-57-34Z.json, 2026-12-03T07-59-26Z.json, 2026-12-03T08-01-27Z.json |
| C2 | NovaOpsChunk | 388 | search=vector, rewriting=false, rewriting_max_queries=5, planner_max_subjects=all, retrieve_n=10, top_k=3 | rewriting gpt-6-luna (low), planning none (naive), embedding text-embedding-3-large, reranking gpt-6-luna (medium), answering gpt-6-luna (medium) | faithfulness gpt-6.1-terra (medium), context_relevance gpt-6.1-terra (medium), completeness gpt-6.1-terra (medium), refusal gpt-6.1-terra (medium) | /private/tmp/claude-501/-Users-lissdx-dev-ClaudeCode-bmad-devops-experts-ai-engineer-2026/15791ce2-97a4-497d-b9f5-d9ab2846aec1/scratchpad/eval_questions_narrow.jsonl | 5 | 2026-12-03T08-03-51Z.json, 2026-12-03T08-06-10Z.json, 2026-12-03T08-08-31Z.json, 2026-12-03T08-10-19Z.json, 2026-12-03T08-12-05Z.json |

## C1

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.73 (0.67–0.83) | 0.73 (0.67–0.83) | - | - |
| candidate_mrr | 0.69 (0.67–0.72) | 0.69 (0.67–0.72) | - | - |
| kept_recall | 0.73 (0.67–0.83) | 0.73 (0.67–0.83) | - | - |
| kept_mrr | 0.62 (0.58–0.67) | 0.62 (0.58–0.67) | - | - |
| faithfulness | 0.85 (0.67–1.00) | 0.85 (0.67–1.00) | - | - |
| context_relevance | 0.88 (0.78–0.94) | 0.88 (0.78–0.94) | - | - |
| completeness | 0.67 (0.65–0.71) | 0.67 (0.65–0.71) | - | - |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 0.0 (0–0) |
| Refused: access | 0.0 (0–0) |
| Refused: unanswerable | 0.0 (0–0) |
| Refused: recency | 0.0 (0–0) |
| Refused citing a source | 0.0 (0–0) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 0.0 (0–0) |
| Subject filter retries | 0.0 (0–0) |
| Drop-out: search | 1.6 (1–2) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 0.0 (0–0) |
| Drop-out: cited | 4.4 (4–5) |
| Tokens: gpt-6-luna input | 28,117.8 (27,789–28,465) |
| Tokens: gpt-6-luna output | 2,022.0 (1,896–2,138) |
| Tokens: gpt-6-luna reasoning | 1,229.6 (1,080–1,313) |
| Tokens: gpt-6.1-terra input | 14,636.8 (14,107–15,487) |
| Tokens: gpt-6.1-terra output | 1,720.8 (1,587–1,885) |
| Tokens: gpt-6.1-terra reasoning | 589.4 (528–705) |
| Tokens: text-embedding-3-large input | 76.0 (76–76) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| NARROW_INCIDENT_FIRST_UPDATE | single_fact | 5 of 5 | 0.00 | 0.70 |
| NARROW_FINANCE_APPROVAL | single_fact | 3 of 5 | 0.40 | 1.00 |

## C2

| Metric | all | single_fact | cross_source | recency |
| --- | --- | --- | --- | --- |
| candidate_recall | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | - | - |
| candidate_mrr | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | - | - |
| kept_recall | 0.83 (0.83–0.83) | 0.83 (0.83–0.83) | - | - |
| kept_mrr | 0.78 (0.75–0.83) | 0.78 (0.75–0.83) | - | - |
| faithfulness | 0.97 (0.83–1.00) | 0.97 (0.83–1.00) | - | - |
| context_relevance | 0.89 (0.81–0.94) | 0.89 (0.81–0.94) | - | - |
| completeness | 0.76 (0.76–0.76) | 0.76 (0.76–0.76) | - | - |

| Per run | Mean (lowest–highest) |
| --- | --- |
| Failed questions | 0.0 (0–0) |
| Missing scores: faithfulness | 0.0 (0–0) |
| Missing scores: context_relevance | 0.0 (0–0) |
| Missing scores: completeness | 0.0 (0–0) |
| Missing scores: refusal | 0.0 (0–0) |
| Refused: all | 0.0 (0–0) |
| Refused: access | 0.0 (0–0) |
| Refused: unanswerable | 0.0 (0–0) |
| Refused: recency | 0.0 (0–0) |
| Refused citing a source | 0.0 (0–0) |
| Leaks | 0.0 (0–0) |
| Questions with a repair | 0.0 (0–0) |
| Subject filter retries | 0.0 (0–0) |
| Drop-out: search | 1.0 (1–1) |
| Drop-out: reranker | 0.0 (0–0) |
| Drop-out: answer | 0.0 (0–0) |
| Drop-out: cited | 5.0 (5–5) |
| Tokens: gpt-6-luna input | 26,942.2 (26,808–27,194) |
| Tokens: gpt-6-luna output | 1,628.4 (1,572–1,709) |
| Tokens: gpt-6-luna reasoning | 954.6 (883–1,044) |
| Tokens: gpt-6.1-terra input | 15,578.2 (15,252–16,062) |
| Tokens: gpt-6.1-terra output | 1,537.8 (1,288–1,916) |
| Tokens: gpt-6.1-terra reasoning | 387.0 (200–717) |
| Tokens: text-embedding-3-large input | 76.0 (76–76) |
| Tokens: text-embedding-3-large output | 0.0 (0–0) |
| Tokens: text-embedding-3-large reasoning | 0.0 (0–0) |

| Question | Category | Runs disagreeing | Found in kept files | Context relevance |
| --- | --- | --- | --- | --- |
| NARROW_FINANCE_APPROVAL | single_fact | 5 of 5 | 0.00 | 1.00 |
