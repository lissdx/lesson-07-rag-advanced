# DRAFT session log, 2026-12-02 to 2026-12-03 (working notes, likely to be deleted)

Working notes of Athena with Yuri, written before a context compaction so that the work can continue. Not a
project document. The curated results are in `evals/EXPERIMENTS.md` (sections 1–8), `evals/RESULTS.md` (comparison
plan plus a correction note) and `docs/ENGINEERING_CASE_STUDY.md` (the story for course mates). This file adds what
those leave out: run conditions, collection state, file locations, commands, costs, open items.

## 1. State of the repository (uncommitted at the time of writing)

Last commit: `e07cb60` (comparison plan, RESULTS.md, 21 results files, tasks 18–19 marked), pushed.

Uncommitted:

- `evals/EXPERIMENTS.md` (new): sections 1–8 and the verdict, items 1–9.
- `evals/RESULTS.md`: a correction note at the top of the verdict.
- `docs/ENGINEERING_CASE_STUDY.md` (new).
- `docs/PROJECT_MAP.md`: rows and tree entries for EXPERIMENTS.md and the case study; the stale "Decided but not yet created" line removed.
- `evals/results/2026-12-03T03-34-03Z.json`, `T03-40-51Z.json`, `T03-47-27Z.json`: the baseline rerun on the rebuilt production. **Same configuration as the old C1 (broken index)**, so `evals.report` on `evals/results/` merges them with the old runs. Decide where to keep them before committing (for example a subfolder; the report globs only the files directly in a folder).
- `evals/experiments/` (new, this folder): scripts, data, reports and results files copied from the session scratchpad.
- Never commit: `.kiro/specs/*/STOP`, `.env`, `.kiro/specs/store-in-each-chunk-the/`.

GitHub issue #1 (`PROMO_REPORT_MANAGER`) closed on 2026-12-03 with the root cause (broken index) as a comment.

## 2. Weaviate state (local container `rag-advanced-weaviate-1`, Weaviate 1.40.5)

| Collection | What | Notes |
| --- | --- | --- |
| `NovaOpsChunk` | production, `fixed_size`, 388 chunks of 32 documents | Rebuilt by Yuri on 2026-12-02: `migrate --recreate` + ingest (14:47 UTC), then a second ingest (14:53 UTC). Tags are from the second ingest. All 388 reachable. Read only for experiments. |
| `NovaOpsChunkSentencePacking` | `sentence_packing`, 281 chunks | Ingested once on 2026-12-02; healthy; its own LLM tags. |
| `NovaOpsSubject` | 9 subjects: `name` (key, field tokenization, UUID5 from name), `description`, vector `subject` | Flat index, cosine. Vector = embedding of `"<name with spaces>: <description>"`, descriptions from the lab's `02-filtering/subjects.py`. Created by `scripts/create_subject_collection.py`. |
| `NovaOpsChunkVectorSubjects` | copy of `NovaOpsChunk` (388 chunks, same UUIDs, vectors, properties) with vector subjects | Created by `migrate`, filled by `scripts/copy_with_vector_subjects.py`: document vector = mean of its chunk vectors; subjects = sector Δ 0.04 around the best subject, at least 3; every chunk gets its document's subjects. 30 documents got 3 subjects, 2 got 4 (`titles-for-QA.md`, `titles-for-programmers.md`). All 388 reachable. |

## 3. Chronology and findings (short; details in EXPERIMENTS.md)

1. **Comparison plan (2026-12-02):** 21 runs; `sentence_packing` looked best (recall 0.83 → 0.96). RESULTS.md written and committed (`e07cb60`).
2. **Completeness analysis:** completeness stays near 0.67 in every configuration. Causes found by reading answers:
   - key facts ask more than the question (`K401_MATCH`: Vanguard, first paycheck; `LEAVE_PRIMARY`: the secondary caregiver);
   - the judge marks covered facts as missing (`MOON_PT`);
   - real omissions (`TERM_STEPS`, `L6_ONE21_PREP_MANAGER`).

   Not fixed. A review of the key facts was proposed (free).
3. **Plain search** (no planner, no reranker, access filter only): production missed exactly 3 manager files, even in the top 50.
4. **Broken HNSW index in production:**
   - 61 of 388 chunks were unreachable, all from `manager_playbook/`;
   - the stored vectors were correct (cosine 1.000 with a fresh embedding);
   - all 388 chunks were written at 2026-12-01 11:43 UTC;
   - the logs were lost after a restart;
   - the hypothesis is HNSW unreachable points after repeated delete and insert (Xiao et al., arXiv 2407.07871; Weaviate issue #13609);
   - an update in Weaviate is a delete plus a reinsert (Weaviate blog on CRUD).

   Fixed by recreating the collection.
5. **On healthy indexes:**
   - plain search finds 29 of 29 files in the top 10 in both collections; MRR is 0.91 for `fixed_size` and 1.00 for `sentence_packing`;
   - in the top 3, `fixed_size` finds 27 of 29 (it misses the second file of `XSRC_SEV_TERM` and of `REWRITE_SIDE_JOB_LAPTOP`), `sentence_packing` 29 of 29;
   - the top-10 file overlap between the two chunkings is 0.66 on average, and 4.3 of 10 positions hold the same file;
   - the top 3 is identical in order for 12 of 24 questions, and no question has completely different files.
6. **Determinism:**
   - top 10: three runs, both collections, the same order for 24 of 24;
   - top 3: ten runs on `fixed_size`, the same for 24 of 24;
   - the embeddings are not always bit-identical (lowest cosine between runs 0.999909), which does not change the results.
7. **Tag stability:** before the rebuild against ingest 1, 6 of 32 documents differ; ingest 1 against ingest 2, 11 of 32; 19 of 32 are stable across all three. Saved in `data/subjects-*.json`.
8. **Baseline on the rebuilt production:** recall 0.94 (0.92–0.96), completeness 0.64 (0.60–0.66), about USD 0.39.
9. **Naive RAG against the pipeline** (6 runs): see EXPERIMENTS.md section 4. The reranker matters: context relevance 0.85 → 0.95.
10. **Pipeline without the planner** (6 runs): recall 1.00, completeness 0.70 (`fixed_size`) and 0.71 (`sentence_packing`). The planner hurts.
11. **Subjects by vector, offline:**
    - the document × subject matrix;
    - text variants: the description alone, "name: description", plus "related to the topics", plus an audience phrase. The last two only make the subjects alike; "name: description" was kept;
    - document rules: top 3 and sector + min 3 cut 0 questions; the sector alone and sector + 1 narrow cut 5; sector + min 2 cuts 1;
    - a broad gate (a fixed list of broad subjects) is not needed with the same method on both sides: filter always on, 0 cut, about 28% of the documents searched;
    - the question side uses a sector Δ 0.04 around the leader (a relative threshold, because the leader's cosine ranges from 0.20 to 0.54).
12. **Narrow questions** (`data/eval_questions_narrow.jsonl`, 6 questions, 5 runs each):
    - LLM planner: recall 0.73, completeness 0.67;
    - no planner: 0.83 and 0.76;
    - vector planner: 0.83 and 0.77.

    The 0.83 is a labelling error: `NARROW_FINANCE_APPROVAL` should also expect `manager_playbook/boundaries.md`, which holds the same spend rules.
13. **Vector planner in the eval** (`NovaOpsChunkVectorSubjects`, 5 runs): recall 1.00, MRR kept 1.00, context relevance 0.94, faithfulness 0.95, completeness 0.68 (0.62–0.72); 5 of 6 refused; no leaks. 59 Luna calls per run instead of 89. `cross_source` completeness is 0.51 (0.38–0.63) and not examined.

## 4. Run conditions (all eval runs)

- Test set `evals/eval_questions.jsonl`: 30 questions (24 answerable, 6 refusal). Narrow set: `data/eval_questions_narrow.jsonl` (6).
- Query parameters, unless stated: vector search, rewriting off, `planner_max_subjects` all, `retrieve_n` 10, `top_k` 3.
- Models:
  - rewriting and planning: `gpt-6-luna` (low);
  - reranking and answering: `gpt-6-luna` (medium);
  - embedding: `text-embedding-3-large`;
  - judges and the refusal check: `gpt-6.1-terra` (medium).
- Swapped strategies (`scripts/naive_eval.py`, mode argument):
  - `naive`: the planner returns no subject, and the reranker keeps the first 3 in retrieval order;
  - `no-planner`: only the planner swapped;
  - `vector-planner`: `VectorSubjectPlanning` (`scripts/vector_planning.py`).

  The configuration names the swapped step `none (naive)` or `vector: NovaOpsSubject, sector 0.04`, so `evals.report` keeps the runs apart.
- Prices from `settings.toml`: Luna USD 0.10 / 0.50, Terra 1.00 / 5.00 per 1M input / output; output includes reasoning.

## 5. Results folders (copied here) and their configurations

`results-healthy-index/` (report: `reports/report-naive.md`, numbering by first run):

| Report id | Configuration | Files |
| --- | --- | --- |
| C1 | `sentence_packing`, pipeline (copy of RESULTS.md C7) | `2026-12-02T11-06-06Z`, `T11-15-47Z`, `T11-27-21Z` |
| C2 | `fixed_size` rebuilt, pipeline (copy of the new baseline) | `2026-12-03T03-34-03Z`, `T03-40-51Z`, `T03-47-27Z` |
| C3 | `fixed_size`, naive | `2026-12-03T04-10-38Z`, `T04-15-42Z`, `T04-20-53Z` |
| C4 | `sentence_packing`, naive | `2026-12-03T04-25-59Z`, `T04-30-59Z`, `T04-35-58Z` |
| C5 | `fixed_size`, no planner | `2026-12-03T04-53-44Z`, `T04-59-54Z`, `T05-06-02Z` |
| C6 | `sentence_packing`, no planner | `2026-12-03T05-12-31Z`, `T05-18-56Z`, `T05-25-07Z` |
| C7 | `NovaOpsChunkVectorSubjects`, vector planner, 5 runs | `2026-12-03T08-53-17Z`, `T09-03-41Z`, `T09-12-30Z`, `T09-20-42Z`, `T09-29-24Z` |

`results-narrow-questions/` (report: `reports/report-narrow.md`, written before the vector planner runs):

- the LLM planner: `2026-12-03T07-53-24Z` to `T08-01-27Z`, 5 runs;
- no planner: `T08-03-51Z` to `T08-12-05Z`, 5 runs;
- the vector planner on `NovaOpsChunkVectorSubjects`: `T08-43-03Z` to `T08-50-26Z`, 5 runs.

Other reports:

- `reports/report-all.md`: the comparison plan;
- `reports/compare-c2.md` to `compare-c7.md`: the comparison plan against its baseline;
- `reports/retrieval-fixed-vs-sentence*.md`: the per-question top-10 and top-3 tables.

## 6. Costs (token based, upper bounds, prompt caching not counted)

- 2026-12-02 comparison plan: about USD 2.83 for 21 runs.
- 2026-12-03:
  - rebuilt baseline: 0.39;
  - naive: 0.73;
  - no planner: 0.82;
  - narrow questions, LLM planner and no planner: 0.27;
  - vector planner, narrow and main sets: 0.79;
  - total about USD 3.00, plus under USD 0.01 of embeddings for the checks.
- The ingests (`sentence_packing` once, `NovaOpsChunk` twice) were not measured.

## 7. How to rerun (from the repository root)

- Every script takes the repository folder or the collection names as arguments; see its docstring.
- Run a script with `uv --directory <repo> run python evals/experiments/scripts/<script>.py ...`.
- `naive_eval.py` adds the repository root to `sys.path` itself. It imports `vector_planning.py` from its own folder.
- A Weaviate index health check: `scripts/unreachable_chunks.py <collection>`. It uses no model, and its count must equal the number of objects.

## 8. Decisions and agreements of these sessions

- Production is read only for experiments; experiments write their own collections. Rebuilding production is Yuri's command, by hand (the guard needs a terminal).
- Subjects stay per document, from the fixed vocabulary of the brief. The vocabulary is kept as it is (a requirement), but its problems are documented.
- Subject vectors use "name: description". Documents take sector Δ 0.04, at least 3; questions take sector Δ 0.04. No fixed list of broad subjects in code.
- A subject collection in Weaviate, not FAISS. In Weaviate, a collection is the namespace; there is no level above it.
- Weaviate Docs MCP added to Claude Code at user scope (`weaviate-docs`, https://weaviate-docs.mcp.kapa.ai, run by Kapa.ai).
- The repository will go public later, after a check: git history for secrets, personal paths, course material rights, and yapypl separately.

## 9. Open items, in Yuri's order

1. **Change ingest and query** as in EXPERIMENTS.md section 8:
   - subjects with descriptions in settings;
   - the subject collection created by `migrate` and filled by a setup step;
   - ingest: chunk → embed inside the document message → mean → sector subjects → split → write;
   - query: embedding moves before the planner, and the vector planner reuses that vector;
   - new levers for Δ and the minimum.

   This goes through the spec builder (KiroCrew); the brief is edited first.
2. **Commit** today's work, after deciding where the rebuilt baseline files and `evals/experiments/` go.
3. **Exercises 3 and 4** (hybrid, rewriting) are still measured only on the broken index. Rerun them on a healthy index, probably after the planner change. The classifier blocked one attempt without an explicit "approve".
4. **Close the stage 4 spec** with KiroCrew; `.spec-state.json` still says that tasks 17–19 wait.
5. **Smaller items:**
   - fix the labelling of `NARROW_FINANCE_APPROVAL`;
   - add questions for `hiring_and_onboarding` and `company_culture_and_norms` to the test set;
   - review the key facts (completeness);
   - time the planners (LLM against vector) per step.
6. **Parked:**
   - skippable stages (a Decorator with `handle()`/`skip()`; Routing Slip; Null Object; the splitter is not skippable);
   - topic weights (IDF-like);
   - subjects per chunk;
   - rewriting the vocabulary;
   - a code review of stage 4 with `bmad-code-review` (scope undecided: the stage 4 build `0694e02` or only `evals/`);
   - KiroCrew notes in `~/.kiro/crew-original/workspace-member-athena/notes/`: a bmad-review note, `rag-labeling.md` updates, an index-health note, a skippable-stages note;
   - `bmad-review` for KiroCrew specs;
   - the BMAD update in the course repository;
   - the MENTOR-LOG entry for 2026-11-29 to 12-03.
