# Requirements: Stage 11, Subjects of a chunk

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages", item 11: "Each chunk carries subjects of its own instead of its document's. Subject tagging takes the vector that embedding gave the chunk, searches the subject collection with it, once per chunk, and keeps the subjects within `tagging_sector` of the best one, all of the sector, at least `tagging_min_subjects`; the mean vector of the document is no longer computed. The levers stay `tagging_sector` and `tagging_min_subjects` of `[ingest.defaults]`, with their command-line parameters of `ingest chunks`; the default of `tagging_min_subjects` goes from 3 to 2. Documents hold paragraphs on topics apart from their own (`evals/EXPERIMENTS.md`, section 9): `TOPIC_HOME_OFFICE` lost `handbook/benefits-and-perks.md`, whose chunk on the home office allowance is as near `devices_security_and_systems` as `pay_and_benefits`, a subject its document does not carry. Offline, on the 35 answerable questions with the planner minimum of 2, every expected file passes the subject filter at 50% of the readable chunks, against 61% and one miss with the document's subjects. After the build, Yuri refills `NovaOpsChunk` (`migrate chunks --recreate`, then `ingest chunks`); `NovaOpsSubject` stays. Then one eval run of the 41 questions, on his word, measures stages 10 and 11 together against the stage 9 run."

The brief's "Already decided" adds:

- the ingest row: every chunk carries `subjects`, "the chunk's own subjects, picked by vector from the subject collection (stage 11)";
- the row of the levers: "the subject sector Δ of a chunk (0.04 by default) and its minimum number of subjects (2 by default)";

and its "Structure", "Ingest handlers and their order": "chunking cuts the document into its chunks, still in the document's message; embedding gives every chunk its vector; subject tagging picks the `subjects` of each chunk by its own vector from the subject collection; a splitter then gives one message per chunk, each with its document's metadata and its own subjects; the collector writes the chunks into an empty collection."

Today, since stage 7, the vector tagging computes one document vector, the mean of the document's chunk vectors, each normalized, searches the subject collection once per document, and gives every chunk of the document the same subjects: the sector of `tagging_sector` around the best subject, at least `tagging_min_subjects`, 3 by default ([`subject_tagging_processor_handler.py`](../../../src/rag_advanced/ingest/ingest_pipeline/processors/tagging/subject_tagging_processor_handler.py)). This stage keeps that rule and its levers and applies it to each chunk's own vector.

The method is the one [`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 9, measured with [`evals/experiments/scripts/chunk_only_variants.py`](../../../evals/experiments/scripts/chunk_only_variants.py), the rule "chunk min 2": the sector of Δ = 0.04 around the best subject of the chunk's stored vector in `NovaOpsSubject`, filled up to 2. On the chunks of `NovaOpsChunk` it gave 2.4 subjects per chunk; with the planner minimum of 2, all 35 answerable questions passed the subject filter, and the filter kept 50% of the readable chunks. With the document's subjects and the same planner minimum, 34 of 35 passed, at 61%. The check measured the filter, not the answers, and Δ and both minimums were tuned on the same 35 questions; the eval run of Requirement 8.7 measures the answers.

Stage 10 set `planner_min_subjects` to 2 and made no paid run ([`.kiro/specs/stage-10-minimum-of-docshomework_briefmd/tasks.md`](../stage-10-minimum-of-docshomework_briefmd/tasks.md), task 4.3); the one eval run of this stage measures both stages together, so its result cannot tell their effects apart. Section 9 separates them on the filter only: with the document's subjects, the planner minimum of 2 alone passed 34 of 35.

A results file names its chunk collection and the number of chunks it holds, not how its chunks were tagged. After the refill, `NovaOpsChunk` keeps its name and, with the same chunking, its 388 chunks. The run of Requirement 8.7 is kept apart from the stage 9 run by `planner_min_subjects`, which the stage 9 run lacks, and no results file holds a run with `planner_min_subjects` on `NovaOpsChunk` before the refill. This stage does not add the tagging to the results file (Scope).

### Scope

In scope:

- subject tagging by each chunk's own vector, in place of the document vector;
- the messages of the chunk ingest that carry a chunk's subjects;
- the default of `tagging_min_subjects`, 3 to 2, and the comments of both levers in `settings.toml`, with the settings module and its tests through the `settings-from-toml` skill;
- the help texts and the printed parameters of `ingest chunks`;
- the report of `ingest chunks` (decision `report`);
- the tests of all of the above;
- `README.md`, "Development", and `docs/PROJECT_MAP.md`, brought up to date, and the docstrings that describe the tagging;
- the acceptance: the free checks, Yuri's refill of `NovaOpsChunk`, the free checks of the refilled collection, and one paid eval run on Yuri's word.

Out of scope:

- the order of the chunk ingest: the six handlers of stage 7 stay in their order, and the splitter stays after the tagging, as the brief's "Structure" gives it. The tagging no longer needs all chunks of a document at once, but this stage does not move the splitter;
- the chunk definition, `migrate`, the doctor and `make setup`: `subjects` stays a `text[]` property of the chunk collection, and a collection filled before this stage still matches the chunk definition;
- the checks of `ingest chunks` before any model call, its guard, its fill-only insert and its hints (stage 7, Requirements 5.2, 6 and 7), which stay as they are;
- a cap on the subjects of a chunk: section 9 found that a cap of 3 narrows the search by one point only, so the whole sector is kept;
- the document's subjects beside the chunk's (section 9, "its document's and its own sector"), and any record of the document vector;
- query, the vector planner and its levers, retrieval and the steps after it;
- the eval and its results files: the record of how a collection's chunks were tagged (Introduction);
- `ingest subjects`, `data/subjects.json` and `NovaOpsSubject`;
- a refill of a collection other than `NovaOpsChunk`: `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects` keep the subjects of their documents, as the record of stage 7;
- the scripts of `evals/experiments/`, kept as history; `evals/EXPERIMENTS.md`, `docs/ENGINEERING_CASE_STUDY.md` and the test set;
- `docs/HOMEWORK_BRIEF.md`, and the requirements, designs and tasks of stages 1 to 10, which stay as the record of what was built;
- any model call, apart from Yuri's refill of Requirement 8.5 and the paid eval run of Requirement 8.7, each on Yuri's word.

## Glossary

- **Kind**, **chunk ingest**, **subject collection**, **subject definition**, **chunk collection**, **chunk definition**, **production collections**, **guard**, **collection check**, **refill**: as in the requirements of stages 5 to 7.
- **Chunk vector**: the vector of a chunk's text, made by the embedding model of `[embedding]`; the vector the collection holds for that chunk.
- **Similarity** of a subject to a chunk: the cosine similarity of the chunk vector and the subject's vector, 1 minus the cosine distance that the search of the subject collection returns.
- **Best subject** of a chunk: the subject with the highest similarity to it.
- **Sector** of a chunk: every subject whose similarity to the chunk is at least the best similarity minus Δ, the best subject included.
- **Δ**: the setting `tagging_sector`, 0.04 by default.
- **Minimum**: the setting `tagging_min_subjects`, 2 by default after this stage (3 before it).
- **Subjects of a chunk**: the sector of the chunk, when it holds at least the minimum; otherwise the minimum number of subjects with the highest similarity to the chunk; every subject of the collection, when it holds fewer than the minimum.
- **Vector tagging**: the step of the chunk ingest that picks the subjects of each chunk by its chunk vector.
- **Document subjects**: what the vector tagging of stage 7 gave every chunk of a document, from the mean of the document's chunk vectors; the subjects that `NovaOpsChunk` holds before its refill.

## Requirement 1: Subjects by the chunk's own vector

**User story:** As Yuri, I want each chunk tagged by its own vector, so that a paragraph on a topic apart from its document's, such as the home office allowance in `handbook/benefits-and-perks.md`, carries the subjects of its own text and passes the subject filter of a question on that topic.

#### Acceptance criteria

1. THE vector tagging SHALL search the subject collection once for each chunk of a document, with the chunk vector that embedding gave that chunk, over every subject the collection holds, the number counted by the check of stage 7, Requirement 5.2.10, and take the similarity of each subject to that chunk.
2. THE subjects of each chunk SHALL follow the glossary: the sector of the chunk; filled up to the minimum with the subjects of the highest similarity when the sector holds fewer; every subject of the collection when it holds fewer than the minimum. A subject whose similarity equals the best similarity minus Δ SHALL be in the sector. This is the rule of stage 7, Requirement 2.3, applied to a chunk vector in place of the document vector.
3. THE subjects of a chunk SHALL be in the order of their similarity, the highest first; subjects of equal similarity SHALL be in the order of their names.
4. THE vector tagging SHALL NOT compute a document vector: the subjects of a chunk SHALL depend only on its own chunk vector, the subjects of the subject collection, Δ and the minimum, never on another chunk of its document. Two chunks of one document MAY carry different subjects.
5. THE vector tagging SHALL call no model. It SHALL search through the database module in `src/rag_advanced/db/`; the Weaviate client SHALL NOT leave that package.
6. GIVEN the same chunk vector, the same subjects in the subject collection, and the same Δ and minimum, THE vector tagging SHALL give the chunk the same subjects, in the same order.
7. EVERY chunk SHALL be inserted with its own subjects in the `subjects` property of the chunk definition, in the order of Requirement 1.3.
8. WHEN the search of the subject collection fails, the run SHALL stop before any write, with `ingest: <error>` and `The collection was not changed.` (stage 7, Requirement 5.5.2).
9. WHEN the search for a chunk returns no subject, the run SHALL stop before any write, with `ingest: <source>, chunk <n>: the subject collection returned no subject` and `The collection was not changed.`, `<n>` being the place of the chunk in its document, counted from 1.
10. WHEN a document reaches the vector tagging without a chunk, the run SHALL stop before any write with `ingest: <source>: no chunk to tag` and `The collection was not changed.`, as today. The rule no longer needs a chunk to compute a document vector, but without the stop the document would be read and leave no chunk in the collection and no line in the report.

## Requirement 2: The chunk ingest keeps its order

**User story:** As a developer, I want the chunk ingest to change only what the tagging gives each chunk, so that the chunks, their vectors and their metadata stay as stage 7 made them.

#### Acceptance criteria

1. THE chunk ingest SHALL keep the six handlers of stage 7, Requirement 1.1, in their order: the feeder, chunking, embedding, subject tagging, the splitter and the collector. The subject tagging SHALL pass on the document with each chunk's text, vector, subjects and the similarity of each subject to that chunk; the splitter SHALL give one message per chunk, in the order of the chunks, with its text, its vector, its document's metadata and its own subjects.
2. THE feeder, the chunking and the embedding SHALL work as today, so that a document gets the same chunk texts as before this stage for the same chunking parameters, and one embedding request per chunk.
3. THE collector SHALL insert each chunk with its text, `source`, `corpus`, `audience`, `last_updated`, its own `subjects` and its vector, only into an empty collection and only once every chunk has passed every step, and read the count back, as stage 7, Requirement 6, gives it.
4. `ingest chunks` SHALL run its checks in the order of stage 7, Requirement 5.2, each with its texts, before any model call; this stage changes none of them, apart from the refusal of an empty subject collection (stage 7, Requirement 5.2.10), which SHALL read `subject collection <name> holds no subjects; ingest chunks takes from it the subjects nearest to each chunk`, followed by its hint as today (design decision D11).

## Requirement 3: The levers of the vector tagging

**User story:** As Yuri, I want the same two levers, now for a chunk, with the minimum that section 9 measured, so that an ingest at the defaults gives the subjects the offline check passed.

#### Acceptance criteria

1. `[ingest.defaults]` of `settings.toml` SHALL read:

   ```toml
   [ingest.defaults]
   source = "data"                           # folder with the corpora (--source of ingest chunks)
   subjects_source = "data/subjects.json"    # the subject file (--source of ingest subjects)
   strategy = "fixed_size"                   # chunking strategy, a table below (--strategy)
   tagging_sector = 0.04                     # a chunk takes the subjects within this similarity of its best one; 0 or more (--tagging-sector)
   tagging_min_subjects = 2                  # subjects of a chunk at least; 1 or more (--tagging-min-subjects)
   ```

   The settings module and its tests SHALL be updated by the `settings-from-toml` skill. The names, types and ranges of both keys SHALL stay as stage 7, Requirement 3.2, gives them.
2. `ingest chunks` SHALL take `--tagging-sector <number>` and `--tagging-min-subjects <count>` as today. Their help texts SHALL speak of a chunk: `a chunk takes the subjects within this similarity of its best one; 0 or more ([ingest.defaults])` and `subjects of a chunk at least; 1 or more ([ingest.defaults])`. The description of the subcommand `chunks` in `uv run ingest chunks --help` SHALL say that each chunk is tagged by vector with the subjects of the subject collection.
3. THE printed parameters SHALL keep their lines, with the line `tagging` reading `each chunk by vector from <subject collection>: tagging_sector=<Δ>, tagging_min_subjects=<minimum>`.

## Requirement 4: The report of `ingest chunks`

**User story:** As Yuri, I want the report of a run to show how the subjects spread over the chunks of each document, so that I can see at a glance which documents carry subjects apart from their main ones.

#### Acceptance criteria (decision `report`, recommended answer A)

1. WHEN every chunk has been inserted, `ingest chunks` SHALL print one line per document, in the order of the sources, with its source, its audience, its `last_updated`, its subjects and its number of chunks, in columns padded to the longest value. Its subjects SHALL be every subject that one or more of its chunks carry, each followed by the number of its chunks that carry it, `<subject> <count>`, joined by `, `; the highest count first, equal counts in the order of their names.
2. AFTER the lines of the documents, `ingest chunks` SHALL print `subjects per chunk: <mean> on average, <fewest> to <most>`, over every chunk of the run, the mean with two decimals.
3. THEN `ingest chunks` SHALL print `wrote <n> chunks of <m> documents to <collection>`, `<n>` being the number read back from the collection, and exit with code 0, as today.
4. THE report SHALL print no text of a chunk.

## Requirement 5: Cost

**User story:** As Yuri, I want to know that subjects per chunk change no cost, so that the figures of the README still hold.

#### Acceptance criteria

1. THE vector tagging SHALL add no model call and no embedding request: it reuses the chunk vectors of the embedding, and its searches of the subject collection are queries to the local Weaviate, which cost nothing. A run makes one search per chunk, 388 at the default `fixed_size` chunking, in place of one per document, 32.
2. THE cost of one run of `ingest chunks` SHALL therefore stay as the README gives it: about USD 0.017 with the default `fixed_size` chunking and about USD 0.013 with `sentence_packing`; about 128,000 and 102,000 tokens of `text-embedding-3-large`, one request per chunk, at USD 0.13 per 1M tokens, the price of `[embedding]` in `settings.toml`, checked on 2026-12-01. The token counts assume the corpus of 32 documents and 78,324 words, 1.3 tokens per word, and for `fixed_size` 50 of every 250 words repeated ("Cost" of the stage 7 design).
3. THE costs of query and of an eval run SHALL not change: this stage changes only which subjects the chunks carry.

## Requirement 6: Tests

**User story:** As a developer, I want tests that prove the tagging of each chunk by its own vector without a model, so that the ordinary tests stay free.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of the settings SHALL check that the real `settings.toml` loads with `tagging_sector` 0.04 and `tagging_min_subjects` 2 in `[ingest.defaults]`; the tests of the ranges of stage 7, Requirement 8.2, SHALL pass.
3. THE tests of the vector tagging, with a stub in place of the search of the subject collection, SHALL cover:
   1. one search per chunk, each with that chunk's own vector and the number of subjects the collection holds, in the order of the chunks;
   2. two chunks of one document given different subjects by their own vectors;
   3. a chunk whose vector changes, which changes only its own subjects;
   4. a sector that holds more subjects than the minimum, kept whole; a sector that holds fewer, filled up by similarity; a collection that holds fewer subjects than the minimum; Δ = 0; a similarity exactly at the edge of the sector; equal similarities in the order of their names;
   5. a search that returns no subject for a chunk, stopped with the source and the place of the chunk; a document without a chunk, stopped as today.

   The tests of the document vector SHALL be removed with it.
4. THE tests of the splitter SHALL cover one message per chunk, in the order of the chunks, each with its text, its vector, its document's metadata and its own subjects.
5. THE tests of the collector SHALL cover each chunk inserted with the names of its own subjects, in their order.
6. THE tests of `ingest chunks`, with stubs in place of both databases and the embedding strategy, SHALL cover: the line `tagging` of the printed parameters, with the default minimum 2 and with levers given on the command line, and those levers reaching the vector tagging; the report of Requirement 4, with a document whose chunks carry different subjects and with equal counts; the failure of Requirement 1.9 with its texts and no write. The tests of the checks of stage 7, Requirement 5.2, SHALL pass unchanged.
7. THE tests of query and of the eval SHALL pass unchanged, and `uv run pytest -m weaviate` SHALL still pass.
8. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 7: Documentation

**User story:** As whoever reads the project next, I want the README, the map and the docstrings to describe the tagging as it now works.

#### Acceptance criteria

1. `README.md`, "Development", SHALL say that `ingest chunks` embeds every chunk and then tags each chunk by its own vector: it searches the subject collection of `[weaviate.collections]` with the chunk vector and gives the chunk the subjects within `tagging_sector` (0.04 by default) of the cosine similarity of its best subject, at least `tagging_min_subjects` (2 by default); and that a chunk collection filled before stage 11 carries the subjects of its documents until its refill. It SHALL keep the cost of a run of `ingest chunks` with its conditions (Requirement 5.2).
2. `docs/PROJECT_MAP.md` SHALL say, in the row of `data/subjects.json`, that `ingest chunks` takes the subjects of each chunk from the subject collection, and, in the row of `src/rag_advanced/ingest/`, that `ingest chunks` fills an empty chunk collection with each chunk's subjects taken by vector from the subject collection.
3. THE docstrings of the `ingest` entry point, of the module and the class of the vector tagging, and of the messages and the report that carry subjects SHALL describe the subjects of a chunk. No text of the application SHALL say that a chunk carries its document's subjects or that the tagging takes the mean of the chunk vectors.

## Requirement 8: Acceptance

**User story:** As Yuri, I want to see `NovaOpsChunk` refilled with subjects per chunk, checked against the rule without a model, and then measured on the whole test set against the stage 9 run.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass.
2. `uv run ingest chunks --weaviate-collection NovaOpsChunk`, run without a terminal to answer, SHALL print `not confirmed; nothing was changed` and exit with a non-zero code; it calls no model, and `NovaOpsChunk` still holds its 388 chunks.
3. `uv run ingest chunks --weaviate-collection NovaOpsChunkCheck` SHALL print `collection NovaOpsChunkCheck already holds 388 chunks; ingest chunks fills only an empty collection` and the hint of the refill, and exit with a non-zero code; it calls no model.
4. `uv run ingest chunks --help` SHALL show the help texts of Requirement 3.2.
5. Yuri's own run, each command after his `yes`, since `ingest chunks` calls OpenAI and costs about USD 0.017 under the conditions of Requirement 5.2: `uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk`, then `uv run ingest chunks --weaviate-collection NovaOpsChunk`. The ingest SHALL print its parameters with `tagging_min_subjects=2`, one line for each of the 32 documents, the line of Requirement 4.2 and `wrote 388 chunks of 32 documents to NovaOpsChunk`, and exit with code 0; `uv run doctor chunks` SHALL then end with `ready`.
6. AFTER the refill, without a model call, reading the local Weaviate only:
   1. THE subjects of every chunk of `NovaOpsChunk` SHALL equal the subjects of a chunk that the rule of the glossary gives its stored vector against the subjects of `NovaOpsSubject`, at Δ = 0.04 and a minimum of 2. A subject at the edge of a sector may differ by the rounding of the cosine; each difference SHALL be listed with the similarities, for Yuri to judge.
   2. THE mean number of subjects per chunk SHALL be listed beside the 2.4 of section 9. The chunk vectors of the refill are new embedding requests and differ slightly from those section 9 read, so the two may differ a little.
   3. THE subjects of each chunk of `handbook/benefits-and-perks.md` SHALL be listed with their similarities; the chunk on the home office allowance is expected to carry `devices_security_and_systems` and `pay_and_benefits`, which section 9 found at 0.39 each.
   4. EVERY one of the 388 chunks SHALL be reachable by vector search: five searches with stored chunk vectors and a limit of all objects return every chunk at least once, the check of `evals/EXPERIMENTS.md`, section 1.
   5. `NovaOpsSubject` SHALL still hold its 9 subjects, and `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects` their 388 chunks each.
7. On Yuri's word, since it calls OpenAI:
   1. `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` runs the 41 questions once on the refilled `NovaOpsChunk` with the defaults and writes its results file into `evals/experiments/results-healthy-index/`, beside the stage 9 run `2026-12-04T08-00-20Z.json`. Its configuration holds `planner_min_subjects` 2 and names the planning step `vector: NovaOpsSubject, sector 0.04`. About USD 0.18 if it spends as many tokens as the stage 9 run (81 `gpt-6-luna` calls, 111 `gpt-6.1-terra` calls and 41 embedding requests); at most about USD 2.58 when every judge call and every `"medium"` call of query spends 4,000 reasoning tokens. Both figures assume the prices of `settings.toml`: `gpt-6-luna` USD 0.10 per 1M input and USD 0.50 per 1M output tokens and `text-embedding-3-large` USD 0.13 per 1M tokens, checked on 2026-12-01; `gpt-6.1-terra` USD 1.00 per 1M input and USD 5.00 per 1M output tokens, checked on 2026-12-02; reasoning tokens paid as output.
   2. THE results file of 8.7.1 SHALL then be compared with the stage 9 run, without a model call:
      1. `handbook/benefits-and-perks.md` is among the candidates of `TOPIC_HOME_OFFICE`. When it is not, its planned subjects and the subjects of the chunks of `handbook/benefits-and-perks.md` in `NovaOpsChunk` SHALL be listed, for Yuri to judge;
      2. for each answerable question, Recall@k and MRR on the candidates and on the kept chunks, and the three judge scores, beside those of the stage 9 run; each question whose expected file the new run loses, or whose score falls, SHALL be listed, for Yuri to judge;
      3. no leak and no failed question.
   3. `uv run python -m evals.report --compare evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json <new file>` SHALL show the two configurations, with `- planner_min_subjects: None → 2` among the differences, and the metrics of both; it calls no model. The report SHALL say that the comparison measures stages 10 and 11 together.
8. Query and the eval write no collection; `NovaOpsChunk` SHALL hold 388 chunks after the eval run.

## Non-functional requirements

1. **Cost.** The ordinary and `weaviate` tests call no model. The vector tagging adds no model call and no embedding request (Requirement 5). The paid steps of this stage are Yuri's refill of Requirement 8.5 and the eval run of Requirement 8.7, each on his word.
2. **Determinism.** The subjects of a chunk depend only on its chunk vector, the subjects of the subject collection, Δ and the minimum (Requirement 1.6). The embedding model may return slightly different vectors for the same text (`evals/EXPERIMENTS.md`, section 2: the lowest cosine between ten requests was 0.999909), so only a subject at the edge of a chunk's sector, or where the filling stops, can change between two ingests.
3. **Time.** A run searches the local subject collection once per chunk, 388 times at the defaults, each a flat search over 9 subjects; the embedding requests remain the slow part of a run. No limit on the time of a run is set.
4. **Safety of the collections.** `ingest chunks` writes only a named chunk collection that matches the chunk definition and holds no chunk, a production one only after `yes`; it writes nothing before every chunk has been embedded and tagged, and it never deletes or replaces a chunk. It only reads the subject collection.
5. **Access.** The vector tagging does not touch `audience`: every chunk keeps the `audience` of its document, and the access filter of query works as today.
6. **Secrets.** `ingest chunks` reads `OPENAI_API_KEY` as it does today and never prints its value.
7. **Code rules.** The code follows `CLAUDE.md` and `src/CLAUDE.md`: names by role, one owner per concept, settings first.
