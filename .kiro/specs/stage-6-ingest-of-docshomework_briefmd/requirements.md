# Requirements: Stage 6, Ingest fills the subject collection

## Introduction

[`docs/HOMEWORK_BRIEF.md`](../../../docs/HOMEWORK_BRIEF.md), "Stages", item 6: "`ingest` takes the kind as a required subcommand, as `migrate` does: `ingest chunks` is the ingest of stage 2, unchanged; `ingest subjects` fills a subject collection from a file, `data/subjects.json` by default: one message per subject, the embedding of "<name, underscores as spaces>: <description>", as the experiment made it, and a collector that writes the name, the description and the vector of every subject into an empty collection once every subject is embedded; a collection that already holds subjects is refused before any model call, and a refill is `migrate subjects --recreate` first."

Its "Open" section adds, for the stage after this one: "**Refilling a chunk collection.** Today `ingest chunks` replaces the chunks of a collection by deleting them and writing anew, the pattern under which the HNSW index of `NovaOpsChunk` lost 61 chunks (`evals/EXPERIMENTS.md`, section 1). The next stage makes it work as `ingest subjects` does: it fills only an empty collection, and a refill is `migrate chunks --recreate` first."

The brief's "Already decided" adds:

- the subject vocabulary row: the vocabulary lives in [`data/subjects.json`](../../../data/subjects.json), the name and a short description of each subject; a second Weaviate collection holds the subjects, each with the vector of its name and description, so that ingest and query can pick subjects by vector ([`evals/EXPERIMENTS.md`](../../../evals/EXPERIMENTS.md), section 8); "`ingest subjects` fills it from `data/subjects.json`. Until ingest and query pick subjects by vector, `[subjects]` of `settings.toml` keeps the names that the LLM tagger and the LLM planner read";
- the database setup row: `migrate` prepares a collection of either kind and "creates the schema only";
- the production collection row: `--weaviate-collection` is required for `ingest`; a command that names a production collection first asks "This is the production collection <name>. Are you sure? (yes/no)" and goes on only after `yes`; "The subject collection is a production collection too".

Stage 5 gave `migrate` and the doctor the subcommands `chunks` and `subjects` and gave the subject collection its definition. The local Weaviate holds `NovaOpsSubject`, which matches the subject definition: [`evals/experiments/scripts/create_subject_collection.py`](../../../evals/experiments/scripts/create_subject_collection.py) filled it with the nine subjects for the vector planner experiment (`evals/EXPERIMENTS.md`, section 7). Each object's vector is the embedding of the text of line 58, `f"{name.replace('_', ' ')}: {description}"`, made with the model of `[embedding]`, and each object's id is derived from its name (line 62, `generate_uuid5(name)`).

This stage gives `ingest` the same subcommands. `ingest chunks` is the ingest of today under a new command line. `ingest subjects` is a new yapypl pipeline that makes each subject's vector from the same text with the same model, so that a subject collection it fills holds the vectors that were measured. It writes only into an empty subject collection and never deletes or replaces a subject: to fill a collection again, `migrate subjects --recreate` empties it first. `data/subjects.json` holds the nine subjects of `[subjects]`, in the same order, with the descriptions the script embedded.

### Scope

In scope:

- the required subcommands `ingest chunks` and `ingest subjects`;
- the setting that names the subject file, `subjects_source` of `[ingest.defaults]`, with the settings module and its tests through the `settings-from-toml` skill;
- the pipeline of `ingest subjects`: its feeder, chunking, splitter, embedding and collector, with the messages they pass;
- the database operations that insert and count the subjects of a subject collection, in `src/rag_advanced/db/`;
- the command line of `ingest subjects`: the guard, the collection check, its messages, its report and its exit codes;
- the texts of `db/collection_hints.py` that name `ingest`, which gain the subcommand of the kind;
- the tests of all of the above, `weaviate` tests among them;
- `README.md`, "Development", and `docs/PROJECT_MAP.md`, brought up to date.

Out of scope:

- picking subjects by vector at ingest or at query time, the new levers of `evals/EXPERIMENTS.md`, section 8, and the end of `[subjects]`; that is the next stage;
- the pipeline of `ingest chunks`: its handlers, messages, settings and behaviour stay; only its command line and the texts that name it change;
- refilling a chunk collection only when it is empty, as `ingest subjects` fills a subject collection (brief, "Open", "Refilling a chunk collection"): `ingest chunks` still replaces the chunks of its collection, and `ChunkDatabase` is not changed;
- the content of `data/subjects.json` and `names` of `[subjects]`;
- `migrate`, the doctor and `make setup`; `doctor subjects` keeps checking the schema only, not whether the collection holds subjects;
- query and the eval, apart from the hint text of Requirement 6 that they print;
- the scripts of `evals/experiments/`, kept as history;
- `docs/HOMEWORK_BRIEF.md`, and the requirements, designs and tasks of stages 1 to 5, which stay as the record of what was built;
- any model call, apart from the paid acceptance step of Requirement 9.4, which runs only on Yuri's word.

## Glossary

- **Kind**: what a collection holds, `chunks` or `subjects`, as in stage 5; it is now also the subcommand of `ingest`.
- **Chunk ingest**: `ingest chunks`, the ingest of stage 2.
- **Subject ingest**: `ingest subjects`, which fills a subject collection from a subject file.
- **Subject file**: a JSON file that holds a subject vocabulary: a list of objects, each with a `name` and a `description`. `data/subjects.json` is the default.
- **Subject text**: the text whose embedding is a subject's vector: the name with every underscore replaced by a space, a colon and a space, and the description. For `pay_and_benefits`: `pay and benefits: compensation, insurance, retirement, perks, allowances`.
- **Subject chunk**: one subject as the chunking makes it: its name, its description and its subject text.
- **Refill**: filling a subject collection that holds subjects again: `uv run migrate subjects --recreate --weaviate-collection <name>`, which deletes the collection and creates it anew, empty, then `uv run ingest subjects --weaviate-collection <name>`.
- **Subject collection**, **subject definition**, **chunk collection**, **production collections**, **guard**, **collection check**: as in the stage 5 requirements.

## Requirement 1: Ingest takes the kind as a subcommand

**User story:** As a developer, I want to name the kind of the collection I fill, as I name it for `migrate` and the doctor, so that `ingest` fills a collection of either kind with what that kind holds.

#### Acceptance criteria

1. `ingest` SHALL take the kind as a required subcommand, `chunks` or `subjects`:

   | Command | Fills | From |
   | --- | --- | --- |
   | `uv run ingest chunks --weaviate-collection <name>` | a chunk collection | the corpora of `--source`, `data/` by default |
   | `uv run ingest subjects --weaviate-collection <name>` | a subject collection | the subject file of `--source`, `data/subjects.json` by default |

2. WHEN `uv run ingest` runs without a subcommand, or with another one, it SHALL print a usage message that names `chunks` and `subjects` and exit with a non-zero code, before it loads the settings, connects to Weaviate or calls a model.
3. Each subcommand SHALL take only its own options. WHEN an option of the other subcommand is given, such as `uv run ingest subjects --strategy fixed_size`, `ingest` SHALL print a usage message and exit with a non-zero code, before it loads the settings.
4. `uv run ingest chunks --help` and `uv run ingest subjects --help` SHALL list the options of their subcommand.

## Requirement 2: Ingest chunks is the ingest of stage 2

**User story:** As a developer, I want the chunk ingest to work as it does today under its new command line, so that nothing I measured changes.

#### Acceptance criteria

1. `uv run ingest chunks` SHALL take the options that `uv run ingest` took before this stage: `--weaviate-collection`, `--source`, `--strategy` and the keys of the chosen strategy's table, with the values of `[ingest.defaults]` and `[ingest.chunking.*]` for the ones left out.
2. `ingest chunks` SHALL run the pipeline of stage 2 with the same handlers, messages and settings, the same checks in the same order, the same calls, and the same messages, report and exit codes; only the command texts of Requirement 6 change.

## Requirement 3: The subject file

**User story:** As a developer, I want the subject ingest to read the vocabulary from a file that I can name, and to refuse a file it cannot read whole, so that a subject collection never holds half a vocabulary.

#### Acceptance criteria

1. `[ingest.defaults]` of `settings.toml` SHALL gain the key `subjects_source`, the subject file, beside `source`, relative to the folder of `settings.toml` (decision `subjects-source-setting`, Yuri's choice). The comment of the table SHALL say which parameter sets each key, now that one key is not named like its parameter:

   ```toml
   # Defaults of ingest command-line parameters. A key is named like its
   # parameter (source -> --source), except subjects_source, which --source of
   # ingest subjects sets.
   [ingest.defaults]
   source = "data"                           # folder with the corpora (--source of ingest chunks)
   subjects_source = "data/subjects.json"    # the subject file (--source of ingest subjects)
   strategy = "fixed_size"                   # chunking strategy, a table below (--strategy)
   ```

   The settings module and its tests SHALL be updated by the `settings-from-toml` skill.
2. `--source <file>` of `ingest subjects` SHALL set `subjects_source` for the run, through the `dest` of the option, as `--weaviate-collection` sets the name of its kind; a relative path is relative to the current folder. Without it, the run SHALL read the file of `settings.toml`. `--source` of `ingest chunks` SHALL still set `source`, and `ingest chunks` has no option that sets `subjects_source`.
3. THE feeder SHALL read and check the whole file before it passes anything on, and then pass one message that holds every subject, in the order of the file.
4. THE feeder SHALL refuse the file on each of these problems, one line per problem, `<file>: <what is wrong>`, items counted from 1:
   1. the file does not exist or cannot be read;
   2. the file is not JSON, with the parser's message;
   3. the JSON is not a list, or the list is empty;
   4. an item is not an object;
   5. an item has no `name` or no `description`, or has another key;
   6. a `name` or a `description` is not a text, or holds nothing but spaces;
   7. a name is the name of an earlier item.
5. WHEN the file has one or more problems, the subject ingest SHALL report all of them together, call no model, leave the collection as it was, print `ingest: ` with the problems and `The collection was not changed.` on standard error, and exit with a non-zero code.
6. THE number of subjects SHALL come from the file: the application writes no number of subjects; a file of one subject or of any larger number is filled as it is.
7. THE subject ingest SHALL NOT compare the names of the file with `names` of `[subjects]` (decision `vocabulary-check`): the file is the vocabulary of the collection it fills, and `[subjects]` stays what the LLM tagger and the LLM planner read until the next stage.

## Requirement 4: The subject ingest pipeline

**User story:** As a developer, I want the subject ingest built as the chunk ingest is, one handler per step, so that each step is tested on its own and the next stage can reuse the same parts.

#### Acceptance criteria

1. THE subject ingest SHALL be a yapypl pipeline of five handlers, in this order:

   | Step | Takes | Passes on |
   | --- | --- | --- |
   | feeder | the subject file | one message with every subject of the file |
   | chunking, a processor | that message | one message with the subject chunk of every subject |
   | splitter | that message | one message per subject chunk, in the order of the file |
   | embedding, a processor | a subject chunk | the subject chunk with its vector |
   | collector | the embedded subject chunks | the result of the run, after the insert of 4.5 |

   Each handler SHALL be in the folder of its role (`feeder/`, `processors/<area>/`, `splitters/<area>/`, `collector/`), in a module of its own named after it, as the handlers of the chunk ingest are; the messages SHALL be in `shared/messages/`.
2. THE chunking SHALL turn each subject into its subject chunk, its name, its description and its subject text, and call no model.
3. THE embedding SHALL give each subject chunk the vector of its subject text, made with the embedding model of `[embedding]`, one request per subject. The model call SHALL be a strategy beside its handler, as in the chunk ingest, so that the ordinary tests replace it with a stub.
4. THE subject text SHALL be exactly the text that `create_subject_collection.py` embedded: for each of the nine subjects of `data/subjects.json`, the same characters as `f"{name.replace('_', ' ')}: {description}"` gives.
5. THE collector SHALL keep every embedded subject and, only once every subject has passed every step, insert the subjects of the run into the collection, which the check of Requirement 5.2.8 found empty: each with its `name`, its `description` and its vector under the vector `subject` of the subject definition. It SHALL NOT delete or replace an object. A run that fails before that point SHALL leave the collection as it was, empty.
6. THE id of each subject's object SHALL be derived from its name, as `generate_uuid5(name)` of `weaviate-client` derives it (decision `subject-ids`), so that a subject has the same id after every refill and the id it has in `NovaOpsSubject`.
7. AFTER the insert, the collector SHALL read back how many subjects the collection holds. WHEN the insert fails, or the collection holds another number than was inserted, the run SHALL fail with the hint of Requirement 6 for an incomplete subject collection, which names the refill: `migrate subjects --recreate` first, then `ingest subjects`.
8. THE collector SHALL insert and count through the database module in `src/rag_advanced/db/`; the Weaviate client SHALL NOT leave that package (brief, the database rows).

## Requirement 5: Ingest subjects on the command line

**User story:** As Yuri, I want the subject ingest to follow the rules of the chunk ingest and to fill only an empty collection, so that it writes only a collection that was named, asks before it changes a production collection, never writes a collection of the wrong kind, and never mixes its subjects with subjects already there.

#### Acceptance criteria

1. `ingest subjects` SHALL take two options: `--weaviate-collection <name>`, required, which names the subject collection to fill, and `--source <file>` (Requirement 3.2).
2. `ingest subjects` SHALL check, in this order, and stop at the first check that fails, with a non-zero exit code:
   1. without `--weaviate-collection`: print `--weaviate-collection is required: name the collection to write`, before it loads the settings;
   2. the settings: print `settings: <error>` when they cannot be loaded or a parameter is refused;
   3. the guard: WHEN the name is one of the production collections of `[weaviate.collections]`, of either kind, ask "This is the production collection <name>. Are you sure? (yes/no)" and go on only after `yes`; any other answer, or no terminal to answer, prints `not confirmed; nothing was changed`, before it connects to Weaviate or calls a model;
   4. the secrets: print `secrets: <error>` and `Copy .env.example to .env and fill it in.`, never a value of a secret;
   5. it prints its parameters: the subject file and the embedding model;
   6. Weaviate: WHEN it does not answer over REST or gRPC, print the error and `Run: make weaviate-up`;
   7. the collection check against the subject definition: WHEN the collection is missing, print its state and the hint of stage 5, Requirement 3.6, for a subject collection; WHEN it differs, print its state with each difference and the note of Requirement 6. Either way it writes nothing and calls no model;
   8. the subjects the collection holds: `ingest subjects` SHALL count them before the pipeline runs. WHEN the collection holds one or more, print `collection <name> already holds <n> subjects; ingest subjects fills only an empty collection` and the hint of Requirement 6 for a subject collection that is not empty, which names the refill; it writes nothing and calls no model.
3. WHEN every subject has been inserted, `ingest subjects` SHALL print one line per subject, in the order of the file, with its name and its description in columns padded to the longest value, then `wrote <n> subjects to <collection>`, `<n>` being the number read back from the collection, and exit with code 0.
4. WHEN a model call fails, `ingest subjects` SHALL print `OpenAI: <error>` and `The collection was not changed.`; WHEN the insert fails or leaves another number of subjects, it SHALL print `ingest: ` with what went wrong and the hint of Requirement 6 for an incomplete subject collection; either way it exits with a non-zero code.
5. `ingest subjects --weaviate-collection NovaOpsChunk` SHALL ask the question of 5.2.3 for `NovaOpsChunk`; after `yes` it finds the collection differing from the subject definition, writes nothing and calls no model. `ingest chunks --weaviate-collection NovaOpsSubject` SHALL behave as stage 5, Requirement 4.5, says.
6. `ingest subjects` SHALL call no LLM: its only model calls are the embedding requests of Requirement 4.3, one per subject. One run on `data/subjects.json` costs under USD 0.0001: 9 requests of at most 20 tokens each, at the price of `[embedding]` in `settings.toml`, USD 0.13 per 1M tokens, checked on 2026-12-01.

## Requirement 6: The hints name the subcommand of ingest

**User story:** As a developer, I want every hint that tells me to run `ingest` to give the full command, with its subcommand, so that I can copy it as it is.

#### Acceptance criteria

1. THE texts that name `ingest` SHALL come from `db/collection_hints.py`, the one owner of the command texts, and SHALL name the subcommand of the collection's kind and the collection:

   | Text | Chunk collection | Subject collection |
   | --- | --- | --- |
   | hint for a collection that holds nothing, printed by query and the eval | `Run: uv run ingest chunks --weaviate-collection <name>` | none: nothing checks yet whether a subject collection holds subjects |
   | hint after a failed or incomplete write | `The collection may be incomplete; run "uv run ingest chunks --weaviate-collection <name>" again.` | `The collection may be incomplete; run "uv run migrate subjects --recreate --weaviate-collection <name>" first, then "uv run ingest subjects --weaviate-collection <name>".` |
   | hint for a collection that already holds objects, printed by `ingest subjects` (Requirement 5.2.8) | none: `ingest chunks` replaces the chunks of its collection | `Run "uv run migrate subjects --recreate --weaviate-collection <name>" first, then "uv run ingest subjects --weaviate-collection <name>".` |
   | end of the note for a differing collection, after `"uv run migrate <kind> --recreate --weaviate-collection <name>", run by hand,` | `deletes the collection with all its chunks and creates it anew; "uv run ingest chunks --weaviate-collection <name>" has to run again after it.` | `deletes the collection with all its subjects and creates it anew, empty; "uv run ingest subjects --weaviate-collection <name>" fills it again.` |

2. THE hints for a missing collection SHALL stay as stage 5, Requirement 3.6, gives them.
3. No text of the application SHALL name `ingest` without a subcommand.

## Requirement 7: Tests

**User story:** As a developer, I want tests that prove both subcommands and every step of the subject ingest without a model, and the subject operations on the real Weaviate without touching the production collections.

#### Acceptance criteria

1. `uv run pytest` SHALL pass without Docker, Weaviate, network access or `.env`, and SHALL call no model.
2. THE tests of the settings SHALL check that the real `settings.toml` loads with `subjects_source` in `[ingest.defaults]`, and that the parameter `subjects_source` sets it and leaves `source`, and `source` the other way round.
3. THE tests of `ingest` SHALL cover:
   1. `ingest` without a subcommand, and with an option of the other subcommand: refused, the settings not loaded and the database never opened;
   2. every case of the existing tests of `ingest`, run as `ingest chunks`, with the same outcomes and only the command texts of Requirement 6 changed;
   3. `ingest subjects`, with stubs in place of the database and the embedding strategy: each check of Requirement 5.2 that fails, a collection that already holds subjects among them, each without a model call or a write; the question for `NovaOpsSubject` and for `NovaOpsChunk` after `yes`, after another answer and without a terminal; a test subject collection filled without the question; the report of Requirement 5.3; a failed model call, a failed write and another number read back.
4. THE tests of the handlers of the subject ingest SHALL cover:
   1. the feeder: each problem of Requirement 3.4, several problems reported together, the real `data/subjects.json` read as its nine subjects in their order, and a file of another number of subjects read as that number;
   2. the chunking: the subject text of each of the nine subjects of `data/subjects.json`, written out in the test as `create_subject_collection.py` made it;
   3. the splitter: one message per subject chunk, in the order of the file;
   4. the embedding: the subject text passed to the strategy and its vector passed on;
   5. the collector: nothing inserted before the input ends; then the name, the description and the vector of each subject inserted, in the order of the file, and nothing deleted or replaced; a failed insert and another number read back reported with the hint of Requirement 6 for an incomplete subject collection.
5. THE tests of `db/collection_hints.py` SHALL check every cell of the table of Requirement 6.1.
6. THE tests of `uv run pytest -m weaviate` SHALL work on a subject collection of their own, `Test` + the name of `subjects` (`TestNovaOpsSubject`), created empty from the subject definition and deleted at the end, with vectors written by the test: an empty collection counts 0; after an insert of three subjects it counts 3, and each subject reads back with its name, its description and the id derived from its name. They call no model and never touch `NovaOpsChunk` or `NovaOpsSubject`.
7. Test names and test doubles SHALL follow "Names" in `CLAUDE.md`.

## Requirement 8: Documentation

**User story:** As whoever reads the project next, I want the README and the map to give `ingest` with its subcommands.

#### Acceptance criteria

1. `README.md`, "Development", SHALL give `uv run ingest chunks` in every place that gives `uv run ingest` today; a row for `uv run ingest subjects --weaviate-collection <name>`, with `--source <file>`; that `uv run ingest` without a subcommand is refused; a paragraph on what `ingest subjects` takes and when it runs, as the one on the chunk ingest, which says that it fills only an empty subject collection and that a refill is `migrate subjects --recreate` first; and the cost of one run of Requirement 5.6, with its conditions.
2. `docs/PROJECT_MAP.md` SHALL list every place this stage adds, give the subcommands in the `src/rag_advanced/ingest/` row, name `subjects_source` of `[ingest.defaults]` in the `settings.toml` row, and say in the `data/subjects.json` row that `ingest subjects` fills the subject collection from it.
3. THE docstring of the `ingest` entry point SHALL give the commands with their subcommands.

## Requirement 9: Acceptance

**User story:** As Yuri, I want to see the subject ingest fill a subject collection with the vectors the experiment measured, without touching the production collections.

#### Acceptance criteria

1. GIVEN `uv run pytest` and `uv run pytest -m weaviate` pass.
2. `uv run ingest`, without a subcommand, SHALL print its usage message and exit with a non-zero code, changing nothing.
3. `uv run ingest subjects --weaviate-collection NovaOpsSubject`, run without a terminal to answer, SHALL print `not confirmed; nothing was changed` and exit with a non-zero code; it calls no model, and `NovaOpsSubject` still holds its 9 subjects.
4. On Yuri's word, since it calls OpenAI and costs under USD 0.0001 with the conditions of Requirement 5.6: `uv run migrate subjects --weaviate-collection NovaOpsSubjectCheck` creates a subject collection of its own; `uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck` then prints the 9 subjects and `wrote 9 subjects to NovaOpsSubjectCheck` and exits with code 0; and `uv run doctor subjects --weaviate-collection NovaOpsSubjectCheck` ends with `ready`.
5. Each subject of `NovaOpsSubjectCheck` SHALL have the id of the subject of the same name in `NovaOpsSubject`, and a vector whose cosine similarity with that subject's vector is at least 0.999, read through Weaviate's REST API without a model call. The bound allows for the small differences between two embedding requests of the same text.
6. `uv run ingest subjects --weaviate-collection NovaOpsSubjectCheck`, run a second time, SHALL print `collection NovaOpsSubjectCheck already holds 9 subjects; ingest subjects fills only an empty collection` and the hint of the refill, and exit with a non-zero code; it calls no model, and the collection still holds its 9 subjects.
7. `make setup` SHALL still end with the `ready` of `doctor chunks`; `NovaOpsChunk` SHALL still hold its 388 chunks and `NovaOpsSubject` its 9 subjects. `NovaOpsSubjectCheck` is kept, as the collections of experiments are. A refill of `NovaOpsSubject` itself, `migrate subjects --recreate` and `ingest subjects` each after his `yes`, is Yuri's own run and not part of the acceptance.

## Non-functional requirements

1. **Cost.** The ordinary and `weaviate` tests call no model. A run of `ingest subjects` makes one embedding request per subject and no other model call (Requirement 5.6); a run of `ingest chunks` costs what a run of `ingest` cost before this stage.
2. **Safety of the production collections.** Neither subcommand writes a collection that was not named, a production collection without `yes`, or a collection that does not match the definition of its kind. `ingest subjects` writes only into an empty subject collection, only after every subject has been embedded, and never deletes or replaces a subject.
3. **Secrets.** `ingest subjects` reads `OPENAI_API_KEY` as the chunk ingest does and never prints its value.
4. **Code rules.** The code follows `CLAUDE.md` and `src/CLAUDE.md`: names by role, one owner per concept, settings first.
