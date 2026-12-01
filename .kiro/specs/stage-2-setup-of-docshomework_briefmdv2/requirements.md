# Requirements: Stage 2, Ingest

## Introduction

Stage 2 of [`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages": ingest. The command `ingest` reads the two corpora of `data/`, tags each document with its subjects, cuts it into chunks, embeds each chunk and writes the chunks with their metadata into the collection that stage 1 created. Stage 3 (query) searches what this stage writes.

The brief decides what ingest is: the Lesson 06 ingest plus three changes, Weaviate instead of FAISS, OpenAI embeddings instead of Titan, and metadata on every chunk (`audience`, `last_updated`, `corpus`, `source` and `subjects`). The order of the handlers is in its "Structure".

This stage builds on what stage 1 left: the settings module, `ChunkDatabase` with the collection definition, `migrate`, `doctor` and the `Makefile`. It changes neither the collection definition nor the two commands.

It settles, for this stage, these open items of the brief: the chunking (Requirement 4), the embedding and tagging models (Requirement 6), the subject vocabulary (Requirement 3), how a re-ingest replaces the chunks (Requirement 8), the db module operations that ingest needs (Requirement 7) and the entry point of ingest (Requirement 1).

### Scope

In scope:

- the command `ingest` and its yapypl pipeline in `src/rag_advanced/ingest/`;
- the subject tagging, chunking and embedding strategies, with their factories;
- the operations of the db module that ingest needs;
- the new keys of `settings.toml`, with the settings module and its tests updated by the `settings-from-toml` skill;
- the `chonkie` dependency;
- the tests of all of the above;
- `docs/PROJECT_MAP.md` and the "Development" section of `README.md`, brought up to date.

Out of scope:

- searching, the query application and the eval (stages 3 and 4);
- any change to the collection definition, `migrate` or `doctor`;
- a record of the ingest's parameters kept with the collection; the ingest prints them in its report (Requirement 9);
- ingesting only the documents that changed since the last run, and any cache of subjects or vectors from an earlier run;
- batching the embedding requests, left for a later version;
- a `Makefile` target for ingest: ingest calls OpenAI and spends money, so it is run on purpose with `uv run ingest`.

## Glossary

- **Ingest**: the command `ingest`, run by `uv run ingest`.
- **Source folder**: the folder named by `source` of `[ingest.defaults]` or by `--source`; `data/` by default.
- **Corpus folder**: a folder directly under the source folder; `data/handbook/` and `data/manager_playbook/`.
- **Document**: one `*.md` file of a corpus folder.
- **Frontmatter**: the block between the first two `---` lines at the start of a document.
- **Document text**: the document without its frontmatter.
- **Source**: a document's place as `<corpus>/<file>` (`manager_playbook/promotion.md`), the form of `expected_source` in the eval set.
- **Subject vocabulary**: `names` of `[subjects]` in `settings.toml`.
- **Chunk**: a part of a document text that the chunking strategy returns, with its document's metadata and, after embedding, its vector.
- **Chunking strategy**: `fixed_size` or `sentence_packing`, the tables of `[ingest.chunking.*]`.
- **Collection**, **collection state**, **db module**, **settings module**: as in the stage 1 requirements.
- **Model call**: a request to the OpenAI API.

## Requirement 1: The command `ingest`

**User story:** As a developer, I want one command that fills the collection from `data/` with the parameters I choose, so that I can rebuild the index for each chunk configuration of exercise 2.

#### Acceptance criteria

1. `uv run ingest` SHALL run the ingest; `pyproject.toml` declares the command in `[project.scripts]`, and its entry point is in `src/rag_advanced/ingest/main.py`.
2. THE ingest SHALL take the parameters `--source`, `--strategy` and, for the chosen strategy, a parameter per key of its table, named after the key with hyphens (`chunk_size` → `--chunk-size`), as the comments of `settings.toml` name them. A parameter left out keeps its value from `settings.toml`; the given ones are applied by `apply_parameters` of the settings module.
3. WHEN a given parameter belongs to a strategy other than the chosen one, or its value is not valid, THE ingest SHALL report the settings module's error message and exit with a non-zero code, before any model call.
4. WHEN the settings cannot be loaded, THE ingest SHALL report the settings module's error message and exit with a non-zero code.
5. THE ingest SHALL load the secrets with `load_secrets` of the settings module; WHEN a secret is missing, it SHALL report its name, never a value, and exit with a non-zero code, before any model call.
6. Before any model call, THE ingest SHALL take the collection state from the db module's collection check. WHEN the state is not `matching`, it SHALL report the state's message with what to run, as the doctor does (`make migrate` for `missing`; the note of `migrate` for `differing`), and exit with a non-zero code.
7. WHEN Weaviate does not answer, THE ingest SHALL report the protocol, host and port it tried, say to run `make weaviate-up`, and exit with a non-zero code.
8. WHEN the ingest succeeds, it SHALL exit with code 0.

## Requirement 2: Documents and their metadata

**User story:** As a developer, I want every chunk to carry the metadata of its document's frontmatter, so that query can filter by access level, subject and date.

#### Acceptance criteria

1. THE ingest SHALL read every `*.md` file of every corpus folder, in the order of their sources; each file is one document.
2. THE frontmatter of each document SHALL hold exactly three keys: `last_updated`, a date written `YYYY-MM-DD`; `corpus`, equal to the name of the document's corpus folder; and `audience`, `all` or `manager`.
3. THE source of a document SHALL be `<corpus>/<file>`, its file name kept as it is (`handbook/stateFMLA.md`).
4. THE frontmatter SHALL be stripped before tagging and chunking; no chunk text holds any of it.
5. Before any model call, THE ingest SHALL check every document. WHEN a document has no frontmatter, misses a key, has a key other than the three, has a value that is not valid, or has an empty document text, THE ingest SHALL report the file and what is wrong, write nothing and exit with a non-zero code.
6. WHEN the source folder holds no document, THE ingest SHALL report the source folder, write nothing and exit with a non-zero code.
7. THE `audience` of a document SHALL come only from its frontmatter; the ingest does not derive it from the corpus.

## Requirement 3: Subject vocabulary and subject tagging

**User story:** As a developer, I want each document tagged with one to three subjects from a fixed list, so that the planner of stage 3 can narrow the search to the subjects of a question.

#### Acceptance criteria

1. THE subject vocabulary SHALL be the nine names of `[subjects]` in `settings.toml` as they are at the start of this stage, the lab's nine broad subjects; the tagger of this stage and the planner of stage 3 read the same list, and no other place repeats it.
2. THE ingest SHALL tag each document with one model call that is given the document text and the subject vocabulary, and returns the document's subjects. Every run tags every document anew; no subjects are kept from an earlier run.
3. THE tagging model and the instructions it is given SHALL be settings of `settings.toml`, as the answering instructions of `[query.answering]` are.
4. WHEN the model returns anything other than one to three different names of the subject vocabulary, THE ingest SHALL report the document's source and what the model returned, write nothing and exit with a non-zero code.
5. Every chunk of a document SHALL carry the document's subjects.

## Requirement 4: Chunking

**User story:** As a developer, I want the chunking strategy and its parameters chosen by the settings or the command line, so that the chunk configuration is a lever of exercise 2.

#### Acceptance criteria

1. THE ingest SHALL offer the two chunking strategies of `settings.toml`: `fixed_size`, Chonkie's `TokenChunker`, and `sentence_packing`, Chonkie's `SentenceChunker`, each created with the keys of its table, which follow Chonkie's own parameters.
2. THE default strategy SHALL be the one `strategy` of `[ingest.defaults]` names; the design chooses it from the two strategies that tied in the Lesson 06 study, with its parameters and the reason. The other stays available through `--strategy`.
3. THE chunking SHALL take one document text and return its chunks in their order; each chunk carries its text and the `source`, `corpus`, `audience`, `last_updated` and `subjects` of its document.
4. THE chunking SHALL call no model and need no network.
5. THE version of `chonkie` SHALL accept the keys of both strategy tables of `settings.toml`, support Python 3.14, and be pinned through `pyproject.toml` and `uv.lock`.

## Requirement 5: Embedding

**User story:** As a developer, I want each chunk embedded by the same model that query will use for the question, so that the vector search of stage 3 compares like with like.

#### Acceptance criteria

1. THE ingest SHALL give each chunk one vector, computed by the OpenAI embedding model of `settings.toml` from the chunk's text exactly as it is written to the collection.
2. THE embedding model SHALL be named in one place, a table of `settings.toml` shared by ingest and query; no other place of the project names it. The whole homework uses this one embedding model.
3. THE ingest SHALL embed each chunk with one request to the embedding model.
4. THE vectors SHALL have the model's own dimension; the collection takes it from the first vector written, as the collection definition of stage 1 leaves it unset.

## Requirement 6: Models, settings and cost

**User story:** As Yuri, I want to know which models ingest calls and what one run costs, so that the USD 100 OpenAI credit lasts the whole homework.

#### Acceptance criteria

1. THE design SHALL choose the embedding model and the tagging model, each with its price, checked on OpenAI's site on the day of the choice; `settings.toml` SHALL name each model with that price and date in a comment.
2. THE design SHALL state the cost of one full ingest of `data/` with its conditions: the number of documents and words, the tokens sent to each model, and the prices used.
3. THE ingest SHALL call OpenAI only through the tagging and embedding strategies: one tagging call per document and one embedding call per chunk.
4. WHEN this stage adds or changes a key of `settings.toml`, THE settings module and its tests SHALL be updated by the `settings-from-toml` skill in the same change, and `uv run pytest` SHALL pass, the test that loads the real `settings.toml` among them.

## Requirement 7: db module operations of ingest

**User story:** As a developer, I want ingest to write through the same db module that the setup and the doctor use, so that the Weaviate client keeps one owner.

#### Acceptance criteria

1. THE db module SHALL gain the operations ingest needs, and no others: replace all chunks of the collection with the given chunks, which deletes the chunks and keeps the collection, and count the chunks the collection holds.
2. THE operations SHALL take and return values of the project; a chunk is passed with its text, its five metadata values and its vector. No object of `weaviate-client` leaves the db module (stage 1, Requirement 2.4).
3. A write SHALL write only the properties of the collection definition and SHALL NOT add a property to the collection; after any ingest, the collection check still returns `matching`.
4. WHEN Weaviate refuses one or more chunks of a write, THE db module SHALL raise an error of the db module that names the number of refused chunks and the first reason Weaviate gave.
5. WHEN Weaviate stops answering during an operation, THE db module SHALL raise the error of stage 1, Requirement 2.8.

## Requirement 8: Replacing the chunks on every run

**User story:** As a developer, I want every ingest run to leave the collection holding exactly the chunks of that run, so that the index never mixes two chunk configurations and an eval knows what it searched.

#### Acceptance criteria

1. WHEN the ingest succeeds, THE collection SHALL hold exactly the chunks of this run; no chunk of an earlier run remains, whatever its document.
2. THE ingest SHALL change the collection only after every document has been tagged, chunked and embedded. WHEN the ingest stops on an error before that point, THE collection SHALL stay as it was.
3. WHEN the replacement itself fails, THE ingest SHALL report that the collection may be incomplete and that `uv run ingest` has to run again, and exit with a non-zero code.
4. After the replacement, THE ingest SHALL count the chunks of the collection; WHEN the count differs from the number of chunks written, it SHALL report both numbers and exit with a non-zero code.
5. THE ingest SHALL delete chunks only: it SHALL never delete, create or recreate the collection itself, which stays with `migrate`.

## Requirement 9: Report

**User story:** As a developer, I want the ingest to show what it did, document by document, so that I can see the metadata of every document without querying Weaviate.

#### Acceptance criteria

1. THE ingest SHALL print first the parameters of the run: the source folder, the strategy with the values of its keys, the embedding model and the tagging model.
2. THE ingest SHALL print one line per document with its source, `audience`, `last_updated`, subjects and number of chunks.
3. THE last line of a successful run SHALL be `wrote <N> chunks of <M> documents to <collection>`, with `N` the count of Requirement 8.4.
4. THE report SHALL go to standard output and the errors to standard error; neither shows the value of a secret.

## Requirement 10: Pipeline structure

**User story:** As a developer, I want one handler per step, so that each step is tested alone and the query pipeline of stage 3 follows the same layout.

#### Acceptance criteria

1. THE ingest SHALL be a yapypl pipeline with these handlers, in this order: a feeder that returns one message per document with its metadata and text; a subject tagging processor; a chunking processor that returns the document with all its chunks; a splitter that returns one message per chunk, with the document's metadata and subjects, and holds no strategy; an embedding processor; a collector that replaces the chunks of the collection and returns the result of the run.
2. THE handlers SHALL live in `src/rag_advanced/ingest/ingest_pipeline/`, each in the folder of its role (`feeder/`, `processors/<area>/`, `splitters/<area>/`, `collector/`) in a module named after it, and the messages they pass in `shared/messages/`, as `docs/PROJECT_MAP.md` lays out.
3. THE tagging, chunking and embedding handlers SHALL each hold a strategy, kept in `strategy/` beside the handler's module: the strategy's interface, its factory and one module per implementation.
4. THE ingest SHALL use only the public names of yapypl (`from yapypl import ...`).

## Requirement 11: Tests

**User story:** As a developer, I want tests that prove each step without spending money, and tests that prove the writing on the real Weaviate without touching the real index.

#### Acceptance criteria

1. WHEN `uv run pytest` runs, THE tests SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model; the tagging and embedding strategies are replaced by stubs, and `ChunkDatabase` by a stub.
2. THE tests of `uv run pytest` SHALL cover: each check of the frontmatter, passing and failing; the tagging answer, valid and each invalid kind; both chunking strategies with the values of `settings.toml`; the parameters, a key of the other strategy refused among them; each collection state before any model call; the whole pipeline with stubs, down to the chunks the stub database receives and the report; the collection left unchanged when a step fails before the replacement.
3. Tests that call OpenAI SHALL carry the marker `integration`: one tagging call on one document and one embedding call. They run only on Yuri's word (`uv run pytest -m integration`).
4. Tests that need the local Weaviate SHALL carry a marker of their own, `weaviate`, which `uv run pytest` leaves out, and SHALL run on a collection of their own, named as the collection of `settings.toml` with `Test` in front (`TestNovaOpsChunk`), created from the collection definition and deleted at their end; the collection named in `settings.toml` and its chunks are never touched. Before it writes, such a test SHALL run the collection check on its collection and fail with the check's message unless the state is `matching` (stage 1, "For stages 2 to 4"). They call no model; their vectors are fixed numbers.
5. THE `weaviate` tests SHALL cover: a replacement writes the chunks with their properties and vectors; a second replacement leaves only its own chunks; the count; the collection check returns `matching` after a write.
6. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 12: Acceptance

**User story:** As Yuri, I want to see the real index filled once, so that stage 3 starts from a known collection.

#### Acceptance criteria

1. GIVEN `make setup` ended with `ready`, WHEN `uv run ingest` runs on Yuri's word, THEN it SHALL exit with code 0, and its report SHALL list 32 documents: the 15 of `handbook/` with `audience` `all` and the 17 of `manager_playbook/` with `audience` `manager`, each with one to three subjects and at least one chunk.
2. After it, `make doctor` SHALL report `ready`.
3. WHEN `uv run ingest` runs a second time with the same parameters, THEN each document SHALL have the same number of chunks, and the last line's count SHALL equal the sum of the documents' chunks.

## Requirement 13: Documentation

**User story:** As whoever reads the project next, I want the map and the README to match what this stage adds.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL list, in the same change, every place this stage adds, and SHALL remove from "Decided but not yet created" every place this stage creates.
2. The "Development" section of `README.md` SHALL give `uv run ingest`, its parameters, that it calls OpenAI and what one run costs with its conditions, and `uv run pytest -m weaviate`.
