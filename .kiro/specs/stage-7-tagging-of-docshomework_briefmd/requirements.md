# Requirements: Stage 7, Subjects by vector at ingest

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages", item 7: "`ingest chunks` picks the subjects of a document by vector instead of an LLM call: chunking, then the embedding of every chunk of the document, then subject tagging, which takes the mean of the chunk vectors, searches the subject collection with it and keeps the subjects within the sector Δ of the best subject, at least a minimum number (`evals/EXPERIMENTS.md`, sections 6 and 8); the splitter comes after it. Δ, 0.04 by default, and the minimum, 3 by default, are settings with command-line parameters. The LLM tagger is removed. `ingest chunks` fills only an empty collection, as `ingest subjects` does, and a refill is `migrate chunks --recreate` first: deleting and writing anew is the pattern under which the HNSW index of `NovaOpsChunk` lost 61 chunks (`evals/EXPERIMENTS.md`, section 1)."

The brief's "Already decided" adds:

- the ingest row: every chunk carries `subjects`, "the subjects of its document, picked by vector from the subject collection (stage 7)";
- the row of the levers: "the subject sector Δ of a document (0.04 by default) and its minimum number of subjects (3 by default)" are keys of `settings.toml`, beside the chunking strategy and its parameters;
- the subject vocabulary row: a second Weaviate collection holds the subjects, each with the vector of its name and description, "so that ingest and query can pick subjects by vector"; "Until query picks subjects by vector, `[subjects]` of `settings.toml` keeps the names that the LLM planner reads";
- the production collection row: "An ingest fills only an empty collection; to fill a collection again, `migrate <kind> --recreate` empties it first."

Its "Structure", "Ingest handlers and their order": "The feeder gives one message per document, with `audience`, `last_updated`, `corpus` and `source` from the frontmatter and the file; chunking cuts the document into its chunks, still in the document's message; embedding gives every chunk its vector; subject tagging takes the mean of the chunk vectors and picks the document's `subjects` from the subject collection; a splitter then gives one message per chunk, each with its document's metadata and subjects; the collector writes the chunks into an empty collection."

The method is the one the experiments measured. [`evals/experiments/scripts/copy_with_vector_subjects.py`](../../../evals/experiments/scripts/copy_with_vector_subjects.py), lines 30 to 64, computed a document's vector from the stored vectors of its chunks in `NovaOpsChunk`, searched `NovaOpsSubject` with it and kept the sector of Δ = 0.04 around the best subject, at least 3. It wrote the result into `NovaOpsChunkVectorSubjects`, a copy of the 388 chunks with the new subjects ([`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 7). With subjects by vector on both sides, no expected file of the test set was cut (section 6). Section 8 proposes the order of this stage: the splitter moves after embedding and tagging, because tagging needs all chunks of a document at once.

Today `ingest chunks` tags each document with one `gpt-6-luna` call at `reasoning_effort = "xhigh"` before chunking, and replaces all chunks of its collection by deleting them and writing anew. Stage 6 ([`.kiro/specs/stage-6-ingest-of-docshomework_briefmd/`](../stage-6-ingest-of-docshomework_briefmd/)) is the template for the second change: `ingest subjects` counts the subjects of its collection before any model call, refuses a collection that holds any, and its collector only inserts and reads the count back.

After this stage, a chunk's subjects come from the subject collection, while the LLM planner of query still picks from `names` of `[subjects]`. `NovaOpsSubject` holds the nine names of `[subjects]`, filled from `data/subjects.json` (stage 6). `ingest chunks` does not compare the two lists, as `ingest subjects` does not (stage 6, decision `vocabulary-check`); a subject collection with other names would give the chunks subjects that the planner never picks, until the next stage moves the planner to the subject collection too.

### Scope

In scope:

- the new order of the pipeline of `ingest chunks`, with the messages its handlers pass;
- subject tagging by vector, with its two levers in `[ingest.defaults]` and their command-line parameters, and the settings module and its tests through the `settings-from-toml` skill;
- the removal of the LLM tagger: its strategy, `[ingest.tagging]` and their tests;
- the search of the subject collection, in `src/rag_advanced/db/`;
- the checks of `ingest chunks` on the subject collection and on an empty chunk collection, before any model call;
- a chunk collector that only inserts into an empty collection and reads the count back, and the end of the replacement of chunks in the database module;
- the texts of `db/collection_hints.py` that change with them;
- the comment of `[subjects]` in `settings.toml`; its names stay;
- the tests of all of the above, `weaviate` tests among them;
- `README.md`, "Development", and `docs/PROJECT_MAP.md`, brought up to date.

Out of scope:

- query: the LLM planner, `[query.planning]`, `planner_max_subjects` and the names of `[subjects]` stay as they are; picking subjects by vector at query time is the next stage;
- `ingest subjects`, `data/subjects.json` and the subject vocabulary;
- a parameter of `ingest chunks` that names another subject collection: it reads the one of `[weaviate.collections]`;
- subjects per chunk or per section, and subjects that rank results instead of filtering them (`evals/EXPERIMENTS.md`, section 3, "Ideas, not decided");
- measuring the stability of the tags between ingests (brief, "Open");
- `migrate`, the doctor and `make setup`: `doctor chunks` does not check the subject collection, and `make setup` neither creates nor fills it;
- the eval and its results files;
- a refill of `NovaOpsChunk` with subjects by vector, which is Yuri's own run (Requirement 10.8);
- the scripts of `evals/experiments/`, kept as history;
- `docs/HOMEWORK_BRIEF.md`, and the requirements, designs and tasks of stages 1 to 6, which stay as the record of what was built;
- any model call, apart from the paid acceptance step of Requirement 10.4, which runs only on Yuri's word.

## Glossary

- **Kind**, **chunk ingest**, **subject ingest**, **subject collection**, **subject definition**, **chunk collection**, **production collections**, **guard**, **collection check**: as in the requirements of stages 5 and 6.
- **Refill** of a collection: `uv run migrate <kind> --recreate --weaviate-collection <name>`, which deletes the collection and creates it anew, empty, then `uv run ingest <kind> --weaviate-collection <name>`. Stage 6 made it the way to fill a subject collection again; this stage makes it the way for a chunk collection too.
- **Chunk vector**: the vector of a chunk's text, made by the embedding model of `[embedding]`; the vector the collection holds for that chunk.
- **Document vector**: the chunk vectors of a document, each divided by its length, then their mean, divided by its own length.
- **Similarity** of a subject: the cosine similarity of the document vector and the subject's vector, 1 minus the cosine distance that the search of the subject collection returns.
- **Best subject**: the subject with the highest similarity.
- **Sector**: every subject whose similarity is at least the best similarity minus Δ, the best subject included.
- **Δ**: the setting `tagging_sector`, 0.04 by default.
- **Minimum**: the setting `tagging_min_subjects`, 3 by default.
- **Subjects of a document**: the sector, when it holds at least the minimum; otherwise the minimum number of subjects with the highest similarity; every subject of the collection, when it holds fewer than the minimum.
- **Vector tagging**: the step of the chunk ingest that picks the subjects of a document by its document vector.

## Requirement 1: The chunk ingest in its new order

**User story:** As a developer, I want the chunk ingest to embed every chunk of a document before it tags the document, so that the document's subjects come from its chunk vectors, with no model call of their own.

#### Acceptance criteria

1. THE chunk ingest SHALL be a yapypl pipeline of six handlers, in this order:

   | Step | Takes | Passes on |
   | --- | --- | --- |
   | feeder | the corpora of `source` | one message per document, as today |
   | chunking, a processor | a document | the document with the texts of its chunks, in their order |
   | embedding, a processor | the document with its chunks | the document with the vector of each chunk |
   | subject tagging, a processor | the document with its chunk vectors | the document with its subjects and the similarity of each |
   | splitter | the tagged document | one message per chunk, in the order of the chunks: its text, its vector, and its document's metadata and subjects |
   | collector | the chunk messages | the result of the run, after the insert of Requirement 6.1 |

   Each handler SHALL be in the folder of its role (`feeder/`, `processors/<area>/`, `splitters/<area>/`, `collector/`), in a module of its own named after it; the messages SHALL be in `shared/messages/`.
2. THE feeder SHALL read and check the documents as it does today.
3. THE chunking SHALL cut a document with the chunking strategy of the run and drop blank chunk texts, as it does today, so that a document gets the same chunk texts as before this stage for the same chunking parameters.
4. THE embedding SHALL give each chunk the vector of its text, exactly as the collection will hold the text, made with the embedding model of `[embedding]`: one request per chunk, as today, through the embedding strategy beside its handler, which the ordinary tests replace with a stub. The vectors SHALL keep the order of the chunks.
5. WHEN an embedding request fails, the run SHALL stop before any write (Requirement 5.5).

## Requirement 2: Subject tagging by vector

**User story:** As Yuri, I want a document's subjects picked by the method the experiments measured, so that ingest needs no LLM call to tag and gives the same subjects for the same chunk vectors.

#### Acceptance criteria

1. THE vector tagging SHALL compute the document vector from the vectors of all chunks of the document, as `copy_with_vector_subjects.py` computes it: `normalized`, lines 30 to 32, and lines 50 to 54.
2. THE vector tagging SHALL search the subject collection with the document vector over every subject the collection holds, the number counted by the check of Requirement 5.2.10, and take the similarity of each subject.
3. THE subjects of a document SHALL follow the glossary: the sector; filled up to the minimum with the subjects of the highest similarity when the sector holds fewer; every subject of the collection when it holds fewer than the minimum. A subject whose similarity equals the best similarity minus Δ SHALL be in the sector.
4. THE subjects of a document SHALL be in the order of their similarity, the highest first; subjects of equal similarity SHALL be in the order of their names.
5. THE vector tagging SHALL call no model. It SHALL search through the database module in `src/rag_advanced/db/`; the Weaviate client SHALL NOT leave that package (brief, the database rows).
6. GIVEN the same chunk vectors, the same subjects in the subject collection, and the same Δ and minimum, THE vector tagging SHALL give the same subjects, in the same order.
7. EVERY chunk of a document SHALL carry the subjects of its document.
8. WHEN the search of the subject collection fails, the run SHALL stop before any write (Requirement 5.5).
9. WHEN a document reaches the vector tagging without a chunk, the run SHALL stop before any write with `ingest: <source>: no chunk to tag`. The feeder refuses a document with no text after its frontmatter, so this guards the rule of the document vector, which needs at least one chunk.

## Requirement 3: The levers of the vector tagging

**User story:** As Yuri, I want Δ and the minimum as levers of a run, as the chunking parameters are, so that an experiment with other values needs no change to the code.

#### Acceptance criteria

1. `[ingest.defaults]` of `settings.toml` SHALL gain two keys after `strategy` (decision `lever-names`):

   ```toml
   [ingest.defaults]
   source = "data"                           # folder with the corpora (--source of ingest chunks)
   subjects_source = "data/subjects.json"    # the subject file (--source of ingest subjects)
   strategy = "fixed_size"                   # chunking strategy, a table below (--strategy)
   tagging_sector = 0.04                     # subjects within this similarity of the best one; 0 or more (--tagging-sector)
   tagging_min_subjects = 3                  # subjects of a document at least; 1 or more (--tagging-min-subjects)
   ```

   The settings module and its tests SHALL be updated by the `settings-from-toml` skill.
2. `tagging_sector` SHALL be a number of 0 or more, and `tagging_min_subjects` a whole number of 1 or more. A number out of range, from `settings.toml` or from the command line, SHALL be refused by the settings module, and `ingest chunks` SHALL print `settings: <error>` and exit with a non-zero code, before the guard; a value that is not a number SHALL be refused by the command line with its usage message, as `--chunk-size` refuses one.
3. `ingest chunks` SHALL take `--tagging-sector <number>` and `--tagging-min-subjects <count>`, which set the two keys for the run through the settings module, as its other parameters do; a parameter left out SHALL keep its value from `settings.toml`. `ingest subjects` SHALL NOT take them: they are options of the other subcommand (stage 6, Requirement 1.3).
4. `uv run ingest chunks --help` SHALL list both parameters.

## Requirement 4: The LLM tagger goes

**User story:** As a developer, I want the LLM tagger removed with everything that only it used, so that nothing in the project names a step that no longer runs.

#### Acceptance criteria

1. `[ingest.tagging]` and its comment SHALL be removed from `settings.toml`, and its model from the settings module, by the `settings-from-toml` skill.
2. THE strategy of the LLM tagger, its interface, its factory and its OpenAI implementation, SHALL be removed with their tests, the `integration` test among them.
3. `ingest chunks` SHALL make no LLM call: its only model calls are the embedding requests of Requirement 1.4.
4. THE chunk ingest SHALL NOT read `[subjects]`. Its names SHALL stay as they are, and its comment SHALL say that the LLM planner picks from them, and that ingest takes the subjects of a document from the subject collection.
5. No text of the application, docstrings, help texts and the printed parameters among them, SHALL name the LLM tagger, its model or `[ingest.tagging]`.

## Requirement 5: Ingest chunks on the command line

**User story:** As Yuri, I want `ingest chunks` to check both collections before it spends anything, so that it fills only an empty chunk collection, and only when the subject collection can tag the documents.

#### Acceptance criteria

1. `ingest chunks` SHALL take the options it takes today, `--weaviate-collection`, `--source`, `--strategy` and the keys of the chosen strategy's table, and the two parameters of Requirement 3.3.
2. `ingest chunks` SHALL check, in this order, and stop at the first check that fails, with a non-zero exit code:
   1. without `--weaviate-collection`: print `--weaviate-collection is required: name the collection to write`, before it loads the settings;
   2. the settings: print `settings: <error>` when they cannot be loaded or a parameter is refused;
   3. the guard: WHEN the name is one of the production collections of `[weaviate.collections]`, ask "This is the production collection <name>. Are you sure? (yes/no)" and go on only after `yes`; any other answer, or no terminal to answer, prints `not confirmed; nothing was changed`, before it connects to Weaviate or calls a model;
   4. the secrets: print `secrets: <error>` and `Copy .env.example to .env and fill it in.`, never a value of a secret;
   5. it prints its parameters (Requirement 5.3);
   6. Weaviate: WHEN it does not answer over REST or gRPC, print the error and `Run: make weaviate-up`;
   7. the chunk collection against the chunk definition: WHEN it is missing, print its state and the hint of stage 5, Requirement 3.6, for a chunk collection; WHEN it differs, print its state with each difference and the note of Requirement 7;
   8. the chunks the chunk collection holds: WHEN it holds one or more, print `collection <name> already holds <n> chunks; ingest chunks fills only an empty collection` and the hint of Requirement 7 for a chunk collection that is not empty, which names the refill;
   9. the subject collection, the one `subjects` of `[weaviate.collections]` names, against the subject definition: WHEN it is missing, print its state and the hint of stage 5, Requirement 3.6, for a subject collection; WHEN it differs, print its state with each difference and the note of Requirement 7 for a subject collection;
   10. the subjects the subject collection holds: WHEN it holds none, print `subject collection <name> holds no subjects; ingest chunks takes the subjects of each document from it` and the hint of Requirement 7 for an empty subject collection.

   Each of the checks 7 to 10 SHALL write nothing and call no model. `ingest chunks` only reads the subject collection, so reading it asks no question, even for a production subject collection.
3. THE parameters SHALL be printed one per line, as today: `source`, `strategy` with the values of its table, `embedding`, and in place of the model of the LLM tagger, `tagging` with the subject collection and the two levers of the run, `by vector from <subject collection>: tagging_sector=<Δ>, tagging_min_subjects=<minimum>`.
4. WHEN every chunk has been inserted, `ingest chunks` SHALL print one line per document, in the order of the sources, with its source, its audience, its `last_updated`, its subjects, each followed by its similarity with two decimals, `<subject> <similarity>`, joined by `, ` (decision `report-similarities`), and its number of chunks, in columns padded to the longest value; then `wrote <n> chunks of <m> documents to <collection>`, `<n>` being the number read back from the collection; and exit with code 0.
5. `ingest chunks` SHALL exit with a non-zero code after a failure of the pipeline:
   1. WHEN a model call fails, it SHALL print `OpenAI: <error>` and `The collection was not changed.`;
   2. WHEN the search of the subject collection fails, or a document has no chunk (Requirement 2.9), it SHALL print `ingest: <error>` and `The collection was not changed.`;
   3. WHEN the insert fails or leaves another number of chunks than was inserted, it SHALL print `ingest: ` with what went wrong and the hint of Requirement 7 for an incomplete chunk collection, which names the refill.
6. One run of `ingest chunks` SHALL make no LLM call and costs about USD 0.017 with the default `fixed_size` chunking and about USD 0.013 with `sentence_packing`: about 128,000 and 102,000 tokens of `text-embedding-3-large`, one request per chunk, at USD 0.13 per 1M tokens, the price of `[embedding]` in `settings.toml`, checked on 2026-12-01. The token counts assume the corpus of 32 documents and 78,324 words (`wc -w`, frontmatter included), 1.3 tokens per word, and for `fixed_size` 50 of every 250 words repeated, as "Cost of one run" of the stage 2 design computes them. The searches of the subject collection are queries to the local Weaviate and cost nothing. Before this stage, a run cost about USD 0.11 to 0.35, almost all of it the LLM tagger.

## Requirement 6: The chunk collection is filled only when it is empty

**User story:** As Yuri, I want a chunk collection written once, from empty, so that its vector index is built from scratch and no delete leaves chunks that no search reaches.

#### Acceptance criteria

1. THE collector SHALL keep every chunk of the run and, only once every chunk has passed every step, insert the chunks into the collection, which the check of Requirement 5.2.8 found empty: each with its text, `source`, `corpus`, `audience`, `last_updated`, `subjects` and vector, as the chunk definition holds them. It SHALL NOT delete or replace an object. A run that fails before that point SHALL leave the collection as it was, empty.
2. AFTER the insert, the collector SHALL read back how many chunks the collection holds. WHEN the insert fails, or the collection holds another number than was inserted, the run SHALL fail with the hint of Requirement 7 for an incomplete chunk collection.
3. THE database module SHALL insert and count chunks, and SHALL no longer replace them: after this stage, nothing in the application deletes a chunk, apart from `migrate chunks --recreate`, which deletes the whole collection.
4. THE collector SHALL insert and count through the database module in `src/rag_advanced/db/`; the Weaviate client SHALL NOT leave that package.

## Requirement 7: The hints follow the refill

**User story:** As a developer, I want every hint about a chunk collection to name the refill now that `ingest chunks` fills only an empty collection, and a hint for an empty subject collection, so that I can copy the command as it is.

#### Acceptance criteria

1. THE texts SHALL come from `db/collection_hints.py`, the one owner of the command texts, and SHALL be:

   | Text | Chunk collection | Subject collection |
   | --- | --- | --- |
   | hint for a collection that holds nothing | unchanged: `Run: uv run ingest chunks --weaviate-collection <name>`, printed by query and the eval | new: `Run: uv run ingest subjects --weaviate-collection <name>`, printed by `ingest chunks` (Requirement 5.2.10) |
   | hint after a failed or incomplete write | changed: `The collection may be incomplete; run "uv run migrate chunks --recreate --weaviate-collection <name>" first, then "uv run ingest chunks --weaviate-collection <name>".` | unchanged |
   | hint for a collection that already holds objects | new: `Run "uv run migrate chunks --recreate --weaviate-collection <name>" first, then "uv run ingest chunks --weaviate-collection <name>".`, printed by `ingest chunks` (Requirement 5.2.8) | unchanged |
   | end of the note for a differing collection, after `"uv run migrate <kind> --recreate --weaviate-collection <name>", run by hand,` | changed: `deletes the collection with all its chunks and creates it anew, empty; "uv run ingest chunks --weaviate-collection <name>" fills it again.` | unchanged |

2. THE hints for a missing collection SHALL stay as stage 5, Requirement 3.6, gives them.
3. No text of the application SHALL tell to run `ingest chunks` again on a collection that holds chunks.

## Requirement 8: Tests

**User story:** As a developer, I want tests that prove the new order, the vector tagging and both new checks without a model, and the new database operations on the real Weaviate without touching the production collections.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of the settings SHALL check that the real `settings.toml` loads with `tagging_sector` 0.04 and `tagging_min_subjects` 3 in `[ingest.defaults]` and without `[ingest.tagging]`; that both parameters set their keys for a run; and that a negative `tagging_sector`, a `tagging_min_subjects` of 0 and one that is not a whole number are refused.
3. THE tests of `ingest chunks`, with stubs in place of both databases and the embedding strategy, SHALL cover: each check of Requirement 5.2 that fails, the four checks of the collections among them, each without a model call or a write; the printed parameters with the levers given on the command line, and those levers reaching the vector tagging; the report of Requirement 5.4; a failed model call, a failed search, a failed insert and another number read back; and `ingest subjects --tagging-sector 0.1` refused before the settings load.
4. THE tests of the handlers of the chunk ingest SHALL cover:
   1. the chunking: the chunk texts in the document's message, blank texts dropped;
   2. the embedding: one strategy call per chunk, in the order of the chunks, each vector passed on beside its chunk;
   3. the vector tagging, with a stub in place of the search: the document vector from chunk vectors of different lengths, so that a mean without the normalization would point another way; the search given that vector and the number of subjects the collection holds; a sector that holds more subjects than the minimum; a sector that holds fewer, filled up by similarity; a collection that holds fewer subjects than the minimum; Δ = 0; a similarity exactly at the edge of the sector; equal similarities in the order of their names; the same input twice giving the same subjects; a document without a chunk;
   4. the splitter: one message per chunk, in the order of the chunks, each with its text, its vector, and its document's metadata and subjects;
   5. the collector: nothing inserted before the input ends; then every chunk inserted in the order it came, and nothing deleted or replaced; a failed insert and another number read back, each reported with the hint of Requirement 7 for an incomplete chunk collection.
5. THE tests of `db/collection_hints.py` SHALL check every cell of the table of Requirement 7.1.
6. THE tests of `uv run pytest -m weaviate` SHALL work on collections of their own, `TestNovaOpsChunk` and `TestNovaOpsSubject`, created empty from their definitions and deleted at the end, with vectors written by the test, and SHALL check: an empty chunk collection counts 0, and after an insert of three chunks it counts 3, each read back with its properties; a search of the subject collection returns every subject it holds, the nearest first, each with a similarity equal, within 0.000001, to the cosine similarity the test computes from the vectors it wrote. They call no model and never touch `NovaOpsChunk`, `NovaOpsSubject` or another collection of an experiment.
7. THE tests of the LLM tagger SHALL be removed with it, and no test SHALL import a removed module.
8. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 9: Documentation

**User story:** As whoever reads the project next, I want the README and the map to describe the chunk ingest as it now works.

#### Acceptance criteria

1. `README.md`, "Development", SHALL say that `ingest chunks` chunks and embeds every document and takes its subjects by vector from the subject collection, which `migrate subjects` and `ingest subjects` prepare first; that it fills only an empty chunk collection and a refill is `migrate chunks --recreate` first; and SHALL give `--tagging-sector` and `--tagging-min-subjects`, and the cost of one run of Requirement 5.6 with its conditions, in place of the cost of the LLM tagger.
2. `docs/PROJECT_MAP.md` SHALL drop `strategy/` from `processors/tagging/`, give the new collector, name the two levers in the `settings.toml` row and no longer `[ingest.tagging]`, say in the `data/subjects.json` row that only the LLM planner reads `[subjects]`, and say in the rows of `db/` and `ingest/` that the chunk database inserts and counts chunks and never deletes one, that the subject database also searches subjects by vector, and that `ingest chunks` fills only an empty chunk collection.
3. THE docstring of the `ingest` entry point SHALL describe `ingest chunks` as it now works.

## Requirement 10: Acceptance

**User story:** As Yuri, I want to see `ingest chunks` fill a new collection with the subjects the experiment measured, every chunk reachable, without touching the production collections.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass.
2. `uv run ingest chunks --weaviate-collection NovaOpsChunk`, run without a terminal to answer, SHALL print `not confirmed; nothing was changed` and exit with a non-zero code; it calls no model, and `NovaOpsChunk` still holds its 388 chunks.
3. `uv run ingest chunks --weaviate-collection NovaOpsChunkVectorSubjects` SHALL print `collection NovaOpsChunkVectorSubjects already holds 388 chunks; ingest chunks fills only an empty collection` and the hint of the refill, and exit with a non-zero code; it calls no model, and the collection still holds its 388 chunks.
4. On Yuri's word, since it calls OpenAI and costs about USD 0.017 with the conditions of Requirement 5.6: `uv run migrate chunks --weaviate-collection NovaOpsChunkCheck` creates a chunk collection of its own; `uv run ingest chunks --weaviate-collection NovaOpsChunkCheck` then prints its parameters, one line for each of the 32 documents and `wrote 388 chunks of 32 documents to NovaOpsChunkCheck`, and exits with code 0; and `uv run doctor chunks --weaviate-collection NovaOpsChunkCheck` ends with `ready`.
5. THE subjects of each document in `NovaOpsChunkCheck` SHALL be compared with those in `NovaOpsChunkVectorSubjects`, the copy the experiment made with the same method from the same chunk texts, read through Weaviate's REST API without a model call. The expected result is the same subjects for all 32 documents. Two embedding requests of the same text differ slightly, so a subject at the edge of a sector may differ; each difference SHALL be listed with the similarities of the document in both collections, for Yuri to judge.
6. EVERY one of the 388 chunks of `NovaOpsChunkCheck` SHALL be reachable by vector search: five searches with stored chunk vectors and a limit of all objects return every chunk at least once, the check of `evals/EXPERIMENTS.md`, section 1; it calls no model.
7. `uv run ingest chunks --weaviate-collection NovaOpsChunkCheck`, run a second time, SHALL print `collection NovaOpsChunkCheck already holds 388 chunks; ingest chunks fills only an empty collection` and the hint of the refill, and exit with a non-zero code; it calls no model, and the collection still holds its 388 chunks.
8. `make setup` SHALL still end with the `ready` of `doctor chunks`; `NovaOpsChunk` SHALL still hold its 388 chunks, `NovaOpsSubject` its 9 subjects and `NovaOpsChunkVectorSubjects` its 388 chunks. `NovaOpsChunkCheck` is kept, as the collections of experiments are. A refill of `NovaOpsChunk` with subjects by vector, `migrate chunks --recreate` and `ingest chunks` each after his `yes`, is Yuri's own run and not part of the acceptance; until the next stage, query would then run the LLM planner over subjects by vector, a combination the experiments did not measure.

## Non-functional requirements

1. **Cost.** The ordinary and `weaviate` tests call no model. A run of `ingest chunks` makes one embedding request per chunk and no other model call (Requirement 5.6); a run of `ingest subjects` costs what it cost before this stage.
2. **Determinism.** The subjects of a document depend only on its chunk vectors, the subjects of the subject collection, Δ and the minimum (Requirement 2.6). The embedding model may return slightly different vectors for the same text (`evals/EXPERIMENTS.md`, section 2: the lowest cosine between ten requests was 0.999909), so only a subject at the edge of a sector can change between two ingests.
3. **Safety of the collections.** `ingest chunks` writes only a named chunk collection that matches the chunk definition and holds no chunk, a production one only after `yes`; it writes nothing before every chunk has been embedded and tagged, and it never deletes or replaces a chunk. It only reads the subject collection.
4. **Secrets.** `ingest chunks` reads `OPENAI_API_KEY` as it does today and never prints its value.
5. **Code rules.** The code follows `CLAUDE.md` and `src/CLAUDE.md`: names by role, one owner per concept, settings first.
