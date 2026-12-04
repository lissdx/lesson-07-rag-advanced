# Design: Stage 11, Subjects of a chunk

## Overview

This design carries out [`requirements.md`](requirements.md). It changes the chunk ingest in four places:

- the vector tagging searches the subject collection once per chunk, with that chunk's own vector, and keeps the rule of stage 7, `_subjects_of`, unchanged; the document vector goes (D3, D4);
- the tagged document carries each chunk with its own subjects, in a new value `TaggedChunkText`, and the splitter passes each chunk's own subjects on (D2, D5);
- the report of `ingest chunks` gives each document's subjects with the number of its chunks that carry them, and one line of subjects per chunk (D1, D6);
- `tagging_min_subjects` goes from 3 to 2, and the comments, help texts and the printed `tagging` line speak of a chunk (D7, D8).

The order of the six handlers, the checks before any model call, the guard, the fill-only insert, the chunk definition, `migrate`, the doctor, query and the eval keep their behaviour.

```text
uv run ingest chunks --weaviate-collection <name> [--tagging-sector Δ] [--tagging-min-subjects n] [options]
  │  name, settings, guard, secrets, parameters, the four collection checks: as in stage 7
  ▼  pipeline "ingest":
     CorpusFeederHandler                one DocumentMessage per document, after checking all
     ChunkingProcessorHandler           ChunkedDocumentMessage: the chunk texts
     EmbeddingProcessorHandler          EmbeddedDocumentMessage: each chunk text with its vector
     SubjectTaggingProcessorHandler     TaggedDocumentMessage: each chunk as TaggedChunkText
                                          for each chunk, in order:
                                            found = subject_database.search_by_vector(chunk.vector, subject_count)
                                            subjects = _subjects_of(found, tagging_sector, tagging_min_subjects)
     ChunkExplodingSplitterHandler      one EmbeddedChunkMessage per chunk, with the chunk's own subjects
     ChunkInsertionCollectorHandler     finish(): insert_chunks, count_chunks; one DocumentReport per source
  print format_report(result, name)     per document: <subject> <count>, ...; "subjects per chunk: ..."; "wrote ..."
```

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` ("Already decided", the ingest row and the row of the levers; "Structure"; "Stages", items 7, 10 and 11, item 11 with Yuri's uncommitted edit); the requirements and the design of stage 7 (D2, D4, D5, D8, D9, "Testing", "Acceptance"); the requirements, the design and the tasks of stage 10; `settings.toml` and `src/rag_advanced/settings.py` (`IngestDefaults`); `src/rag_advanced/ingest/main.py`; the tagging handler, the splitter, the collector and the messages `embedded_chunk_text.py`, `embedded_document_message.py`, `tagged_document_message.py`, `chunk_message.py`; `src/rag_advanced/db/subject_database.py` (`search_by_vector`); `src/rag_advanced/ingest/ingest_pipeline/feeder/corpus_feeder_handler.py` (its refusal of a corpus without a document); the tests `tests/ingest/test_ingest_main.py`, `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py`, `tests/ingest/ingest_pipeline/splitters/exploding/test_chunk_exploding_splitter_handler.py`, `tests/ingest/ingest_pipeline/collector/test_chunk_insertion_collector_handler.py` and the tagging cases of `tests/test_settings.py`; `README.md`, "Development"; `docs/PROJECT_MAP.md`; `evals/EXPERIMENTS.md`, sections 1, 2, 6, 8 and 9; `evals/experiments/scripts/chunk_only_variants.py`, `chunk_own_subjects.py` and `unreachable_chunks.py`.
- The local Weaviate, read without a model call: the counts of `NovaOpsChunk` (388), `NovaOpsSubject` (9), `NovaOpsChunkCheck` (388) and `NovaOpsChunkVectorSubjects` (388), over GraphQL; and the nearest subjects of each chunk of `handbook/benefits-and-perks.md` in `NovaOpsChunk`, by `chunk_own_subjects.py`.
- No web page and no model call.

## Design decisions

D1 is Yuri's decision of the requirements (`report`), and D11 his decision of the design review. D2 to D10 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's decision `report`, option A. `DocumentReport` keeps the names of each chunk's subjects, in the order of the chunks; `format_report` counts them per document and over the run. The options not taken: B, one line per chunk; C, each subject with its highest similarity. | Requirement 4. The counts show at a glance which documents carry subjects beside their main ones, and the line of subjects per chunk compares with the 2.4 of `evals/EXPERIMENTS.md`, section 9. |
| D2 | A new value `TaggedChunkText(text, vector, subjects)` in `shared/messages/tagged_chunk_text.py`, beside `EmbeddedChunkText`; `TaggedDocumentMessage(metadata, chunks: tuple[TaggedChunkText, ...])` loses its field `subjects`. `ChunkMessage(metadata, subjects, text)` and `EmbeddedChunkMessage(chunk, vector)` keep their fields; `ChunkMessage.subjects` now holds the chunk's own subjects, each with its similarity to the chunk. | Requirement 2.1: the tagging passes on each chunk's text, vector, subjects and similarities. Each step of the document's chunks has its own value, as `EmbeddedChunkText` is the value of the embedding; a `subjects` field on `EmbeddedChunkText` would be empty before the tagging and full after it. |
| D3 | `SubjectTaggingProcessorHandler` keeps its name, module, constructor and its role; `handle` searches the subject collection once per chunk, in the order of the chunks, with `chunk.vector` as the embedding gave it, and keeps `_subjects_of` of each answer. `_normalized` and `_document_vector` go, with the import of `math`. `_subjects_of` stays as it is: the rule of stage 7, Requirement 2.3, and its one owner (stage 7 design D5). | Requirements 1.1 to 1.6. Weaviate's cosine distance does not depend on the length of the vector, so the chunk vector needs no normalization; the vectors of `text-embedding-3-large` are of length 1 already. The planner keeps its own rule (stage 8 design D1, stage 10 design D3). |
| D4 | `SubjectTaggingError` keeps both cases, with new texts: `<source>: no chunk to tag`, unchanged, before any search; `<source>, chunk <n>: the subject collection returned no subject`, `<n>` the place of the chunk from 1. The handler stops at the first chunk whose search returns no subject; an error of the search itself propagates as today. `_failure_text` of `main.py` is unchanged: both print `ingest: <error>` and `The collection was not changed.` | Requirements 1.8 to 1.10. The place of the chunk, counted from 1 in the order of the document's chunks, tells which search failed. |
| D5 | The order of the handlers and `create_ingest_pipeline` are unchanged. `ChunkExplodingSplitterHandler` builds `ChunkMessage(metadata=message.metadata, subjects=chunk.subjects, text=chunk.text)` from each `TaggedChunkText`. | Requirement 2.1 and the brief's "Structure". The tagging no longer needs all chunks of a document at once, but moving the splitter is out of scope (requirements, "Scope"). |
| D6 | `DocumentReport(metadata, chunk_subjects: tuple[tuple[str, ...], ...])`, the names of each chunk's subjects in the order of the chunks, with the property `chunk_count`, `len(chunk_subjects)`. The collector appends the names of each chunk's subjects to the report of its source; `IngestResult` is unchanged. In `main.py`, `format_report` writes the subjects column with the private `_subject_counts(chunk_subjects)`, which counts the names with `collections.Counter` and sorts them by `(-count, name)`; then the line `subjects per chunk: <mean:.2f> on average, <fewest> to <most>` over the `chunk_subjects` of every document; then the line `wrote ...`. | Requirement 4; `src/CLAUDE.md`, rule 7: the report needs the names per chunk, not the similarities. The order and the form of the report are rules of the report, which `main.py` owns, as it owns the padding today. A run always has a chunk: the feeder refuses a corpus without a document (`<source>: no document found`) and the tagging a document without a chunk, so the fewest and the most always exist. |
| D7 | `settings.toml`: `tagging_min_subjects = 2` and the two comments of Requirement 3.1. The `settings-from-toml` skill (Update) changes `tagging_min_subjects` in `settings_data()` of `tests/test_settings.py` from 3 to 2; the model `IngestDefaults` is unchanged: its fields, types and hand-written bounds stay. By hand, the tests that read the default follow it (see "Testing"). | Requirement 3.1; `CLAUDE.md`: a change to `settings.toml` is followed by the skill. |
| D8 | `ingest/main.py`: the help of `--tagging-sector` and `--tagging-min-subjects` and the description of the subcommand `chunks` take the texts of Requirement 3.2; `format_parameters` writes `each chunk by vector from <subject collection>: tagging_sector=<value!r>, tagging_min_subjects=<value!r>`. | Requirements 3.2 and 3.3. |
| D9 | The tests of the tagging handler are rewritten for chunks. The test of the document vector goes with it (Requirement 6.3); the test `..._returns_the_same_subjects_for_the_same_message` is not carried over, by Yuri's reasoning when he removed Requirement 6.3.5: the tagging is deterministic code, so the test cannot fail. In `tests/ingest/test_ingest_main.py`, `StubSubjectDatabase` gains `found_subjects_by_length`, the answer for a vector whose first element is that number (the stub embedding gives a text its length as the first element), `found_subjects` for any other. | Requirement 6. Different answers per chunk are what show that each chunk is tagged by its own vector. |
| D10 | The checks of Requirement 8.6.1 to 8.6.3 are one read-only script in the session's scratch, run with `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run python <script path>`; it reads `NovaOpsChunk` and `NovaOpsSubject` with their vectors through `weaviate-client` and calls no model. The comparison of Requirement 8.7.2 is another, which reads the two results files. Requirement 8.6.4 runs `evals/experiments/scripts/unreachable_chunks.py`. | Stage 7 and stage 10 (D10): the checks of an acceptance are scratch scripts, not code of the project. |
| D11 | Yuri's decision, option A, with his text. The refusal of an empty subject collection, which read `subject collection <name> holds no subjects; ingest chunks takes the subjects of each document from it` (stage 7, Requirement 5.2.10), reads `subject collection <name> holds no subjects; ingest chunks takes from it the subjects nearest to each chunk`, followed by its hint `Run: uv run ingest subjects --weaviate-collection <name>` as today. Requirement 2.4 names this exception; `test_main_fails_on_an_empty_subject_collection_before_any_model_call` expects the new text. The option not taken, B, kept the text of stage 7. | After this stage the old text said something the ingest no longer does. |

## Settings

`[ingest.defaults]` (D7, Requirement 3.1); the other keys and tables are unchanged:

```toml
[ingest.defaults]
source = "data"                           # folder with the corpora (--source of ingest chunks)
subjects_source = "data/subjects.json"    # the subject file (--source of ingest subjects)
strategy = "fixed_size"                   # chunking strategy, a table below (--strategy)
tagging_sector = 0.04                     # a chunk takes the subjects within this similarity of its best one; 0 or more (--tagging-sector)
tagging_min_subjects = 2                  # subjects of a chunk at least; 1 or more (--tagging-min-subjects)
```

`IngestDefaults` keeps `tagging_sector: NonNegativeFloat  # by hand: 0 or more` and `tagging_min_subjects: PositiveInt  # by hand: a count of 1 or more`. `apply_parameters` is unchanged.

## Components

### The messages, `ingest/ingest_pipeline/shared/messages/` (D2)

```python
@dataclass(frozen=True)
class TaggedChunkText:                              # tagged_chunk_text.py, new; a value, not a message
    """The text of one chunk, the vector of that text, and the subjects nearest to that vector, the most similar
    first, each with its similarity to the chunk."""
    text: str
    vector: tuple[float, ...]
    subjects: tuple[FoundSubject, ...]


@dataclass(frozen=True)
class TaggedDocumentMessage(Message):               # tagged_document_message.py: subjects move into the chunks
    """A document with its metadata and each of its chunks with its vector and its own subjects, in their order."""
    metadata: DocumentMetadata
    chunks: tuple[TaggedChunkText, ...]


@dataclass(frozen=True)
class ChunkMessage(Message):                        # chunk_message.py: fields unchanged, docstring
    """A chunk's text with its document's metadata and its own subjects, each subject with its similarity to the
    chunk."""
    metadata: DocumentMetadata
    subjects: tuple[FoundSubject, ...]
    text: str
```

`DocumentMessage`, `DocumentMetadata`, `ChunkedDocumentMessage`, `EmbeddedChunkText`, `EmbeddedDocumentMessage` and `EmbeddedChunkMessage` are unchanged.

### `processors/tagging/subject_tagging_processor_handler.py` (D3, D4)

```python
"""SubjectTaggingProcessorHandler, which tags each chunk with the subjects nearest to its own vector.

The method is the one `evals/EXPERIMENTS.md`, section 9, measured with
`evals/experiments/scripts/chunk_only_variants.py` ("chunk min 2"): the subject
collection is searched with each chunk's vector over every subject it holds; the
chunk takes the subjects within the sector `tagging_sector` of its best one, and
the best ones up to `tagging_min_subjects` when the sector holds fewer. A
paragraph on a topic apart from its document's gets the subjects of its own
text. This module is the one owner of that rule (stage 7 design D5). It calls no
model, so the handler holds no strategy.
"""


class SubjectTaggingError(Exception):
    """A document cannot be tagged: it has no chunk, or the search for one of its chunks returned no subject."""


class SubjectTaggingProcessorHandler(ProcessorHandler[EmbeddedDocumentMessage, TaggedDocumentMessage]):
    """Tags each chunk of a document with the subjects nearest to its own vector: the sector of tagging_sector
    around its best subject, at least tagging_min_subjects. Calls no model."""

    def __init__(
        self, ingest_defaults_settings: IngestDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None: ...  # unchanged; description "tags each chunk with the subjects nearest to it"

    def handle(self, message: EmbeddedDocumentMessage) -> TaggedDocumentMessage:
        source = message.metadata.source
        if not message.chunks:
            raise SubjectTaggingError(f"{source}: no chunk to tag")
        chunks = tuple(
            self._tagged(source, place, chunk) for place, chunk in enumerate(message.chunks, start=1)
        )
        return TaggedDocumentMessage(metadata=message.metadata, chunks=chunks)

    def _tagged(self, source: str, place: int, chunk: EmbeddedChunkText) -> TaggedChunkText:
        found_subjects = self._subject_database.search_by_vector(chunk.vector, self._subject_count)
        if not found_subjects:
            raise SubjectTaggingError(f"{source}, chunk {place}: the subject collection returned no subject")
        subjects = _subjects_of(found_subjects, self._tagging_sector, self._tagging_min_subjects)
        return TaggedChunkText(text=chunk.text, vector=chunk.vector, subjects=subjects)


def _subjects_of(...) -> tuple[FoundSubject, ...]: ...  # unchanged
```

- The searches run one after the other, in the order of the chunks, from the yapypl worker thread that calls the handler, as in stage 7.
- A chunk vector of another length than the subject vectors makes Weaviate refuse the search; the error propagates and stops the run as `ingest: <error>`, before any write, as in stage 7.

### `splitters/exploding/chunk_exploding_splitter_handler.py` (D5)

`handle` returns `EmbeddedChunkMessage(chunk=ChunkMessage(metadata=message.metadata, subjects=chunk.subjects, text=chunk.text), vector=chunk.vector)` for each `TaggedChunkText`, in their order. Its docstring: "each with its vector, its document's metadata and its own subjects".

### `collector/chunk_insertion_collector_handler.py` (D6)

```python
@dataclass(frozen=True)
class DocumentReport:
    """What the run wrote for one document: its metadata and the names of each chunk's subjects, in the order of
    the chunks."""
    metadata: DocumentMetadata
    chunk_subjects: tuple[tuple[str, ...], ...]

    @property
    def chunk_count(self) -> int:
        return len(self.chunk_subjects)
```

`handle` builds the `ChunkRecord` as today, with `subjects=tuple(subject.name for subject in chunk.subjects)`, and replaces the report of its source with one whose `chunk_subjects` gains `record.subjects`. `IngestResult`, `finish`, `ChunkInsertionError` and their texts are unchanged.

### `src/rag_advanced/ingest/main.py` (D1, D6, D8)

- `format_parameters`: `"tagging": f"each chunk by vector from {subject_collection_name}: tagging_sector={defaults.tagging_sector!r}, tagging_min_subjects={defaults.tagging_min_subjects!r}"`.
- `format_report(result, collection_name)`: the rows of today with `", ".join(f"{name} {count}" for name, count in _subject_counts(report.chunk_subjects))` as the subjects column; after the padded rows, `_subjects_per_chunk_line(result.documents)`; then `wrote {result.chunk_count} chunks of {len(result.documents)} documents to {collection_name}`.
- `_subject_counts(chunk_subjects) -> list[tuple[str, int]]`: every name that one or more chunks carry, with the number of chunks that carry it, sorted by `(-count, name)`.
- `_subjects_per_chunk_line(documents) -> str`: the number of subjects of every chunk of every document; `subjects per chunk: {sum / len:.2f} on average, {min} to {max}`.
- `_add_chunk_arguments`: `--tagging-sector` with the help `a chunk takes the subjects within this similarity of its best one; 0 or more ([ingest.defaults])`; `--tagging-min-subjects` with `subjects of a chunk at least; 1 or more ([ingest.defaults])`. The description of the subcommand `chunks`: `Fill an empty chunk collection with the chunked and embedded documents of the corpora, each chunk tagged by vector with the subjects of the subject collection.`
- The module docstring: "ingest chunks fills only an empty chunk collection: it cuts each document into chunks, embeds each chunk, and takes each chunk's subjects by vector from the subject collection of [weaviate.collections], which ingest subjects fills first; only then does it insert all chunks." The rest is unchanged. The docstring of `format_report`: "One line per document, its columns padded to their longest value, with each subject its chunks carry and the number of chunks that carry it; the line of subjects per chunk; and the line of what was written."
- `_ingest_chunks`: the refusal of an empty subject collection reads `f"subject collection {subject_collection_name} holds no subjects; ingest chunks takes from it the subjects nearest to each chunk\n"`, followed by `empty_collection_hint(CollectionKind.SUBJECTS, subject_collection_name)` as today (D11).
- Everything else is unchanged.

The parameters of Yuri's refill, `uv run ingest chunks --weaviate-collection NovaOpsChunk` from the repository with the settings of `settings.toml`:

```text
source     /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/data
strategy   fixed_size: tokenizer='word', chunk_size=250, chunk_overlap=50
embedding  text-embedding-3-large
tagging    each chunk by vector from NovaOpsSubject: tagging_sector=0.04, tagging_min_subjects=2
```

The form of the report, as the test of `main` prints it (Requirement 6.6). Its two stub documents, `last_updated` 2024-08-05 in the test's frontmatter; the stub chunking cuts at blank lines, and the stub embedding gives each text the vector `(<its length>, 1.0)`. The stub search answers `FOUND_SUBJECTS`, `careers_titles_and_promotions 0.52, severance_and_termination 0.47, managing_people 0.44, pay_and_benefits 0.30`, for every chunk but the one of length 36, `Promotion cycles run twice per year.`, for which it answers `OTHER_FOUND_SUBJECTS`, `pay_and_benefits 0.50, careers_titles_and_promotions 0.49, managing_people 0.47, severance_and_termination 0.30`. With Δ = 0.04 and a minimum of 2, the first answer keeps `careers_titles_and_promotions` alone in its sector (0.52 − 0.04 = 0.48) and is filled up with `severance_and_termination`; the second keeps three (0.50 − 0.04 = 0.46). The severance document's two counts are equal, so they come in the order of their names; the promotion document's two counts of 1 too. Five chunks of 2, 2, 2, 3 and 2 subjects make 11 / 5 = 2.20:

```text
handbook/severance.md          all      2024-08-05  careers_titles_and_promotions 2, severance_and_termination 2                                         2 chunks
manager_playbook/promotion.md  manager  2024-08-05  careers_titles_and_promotions 3, severance_and_termination 2, managing_people 1, pay_and_benefits 1  3 chunks
subjects per chunk: 2.20 on average, 2 to 3
wrote 5 chunks of 2 documents to TestOtherChunk
```

The failure of Requirement 1.9 in the same test setting, when the search answers no subject for the chunk of length 36, on standard error:

```text
ingest: manager_playbook/promotion.md, chunk 2: the subject collection returned no subject
The collection was not changed.
```

### Unchanged

`create_ingest_pipeline`, the feeder, the chunking and the embedding handlers, `ChunkDatabase`, `SubjectDatabase`, `collection_definition.py`, `collection_hints.py`, `collection_guard.py`, `migrate`, the doctor, query, the planner and the eval. The chunk definition keeps `subjects` as `text[]`, so `NovaOpsChunk`, `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects` still match it.

## Cost

One run of `ingest chunks` makes no LLM call (Requirement 5):

| Call | Per full ingest | Price | Cost |
| --- | --- | --- | --- |
| Embedding, `fixed_size`, the default (50 of 250 words repeated) | about 128,000 tokens | USD 0.13 / 1M | about USD 0.017 |
| Embedding, `sentence_packing` | about 102,000 tokens | USD 0.13 / 1M | about USD 0.013 |
| Search of the subject collection, one per chunk | 388 searches at `fixed_size`, no tokens | the local Weaviate | none |

Conditions: the corpus of 32 documents and 78,324 words (`wc -w`, frontmatter included); 1.3 tokens per English word, an assumption; one request per chunk; the price of `[embedding]` in `settings.toml`, standard tier, checked on 2026-12-01 ("Cost" of the stage 7 design). Query and the eval cost what they cost before this stage.

The eval run of Requirement 8.7, measured at the tokens of the stage 9 run `evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json` ("Cost" of the stage 10 design):

| Model | Calls | Input tokens | Output tokens (reasoning included) | Cost at the prices of `settings.toml` |
| --- | --- | --- | --- | --- |
| `gpt-6-luna` | 81 | 175,174 | 15,063 (9,476 reasoning) | about USD 0.025 |
| `gpt-6.1-terra` | 111 | 95,534 | 11,597 (3,244 reasoning) | about USD 0.154 |
| `text-embedding-3-large` | 41 | 630 | none | under USD 0.0001 |
| **Run** | | | | **about USD 0.18** |

If the run spends as many tokens as that one, it costs about USD 0.18; at most about USD 2.58 when every judge call and every `"medium"` call of query spends 4,000 reasoning tokens. Prices: `gpt-6-luna` USD 0.10 / 1M input and 0.50 / 1M output and `text-embedding-3-large` USD 0.13 / 1M, checked on 2026-12-01; `gpt-6.1-terra` USD 1.00 / 1M input and 5.00 / 1M output, checked on 2026-12-02; reasoning tokens paid as output. The minimum of the planner is 2, not 1 as in the stage 9 run, so the retrieval keeps the same `retrieve_n` candidates per search query and the prompts of the reranking and the answering keep their size. The checks of Requirement 8.6, the comparison script and `eval-report` call no model.

## Testing

`uv run pytest` runs without Docker, Weaviate, network access or `.env`, and calls no model (Requirement 6.1). Tests first, then the code, task by task. The test doubles follow "Names" in `CLAUDE.md`.

| File | Tests |
| --- | --- |
| `tests/test_settings.py` | By the skill: `settings_data()` with `tagging_min_subjects` 2. By hand (D7): `test_real_settings_file_has_the_tagging_levers` expects 0.04 and 2; `test_apply_parameters_sets_the_tagging_sector_and_leaves_the_minimum` expects the minimum 2; `test_apply_parameters_sets_the_tagging_minimum_and_leaves_the_sector` sets 3, since setting the default 2 would not show the parameter at work. The tests of the ranges pass unchanged (Requirement 6.2). |
| `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` | Rewritten (Requirement 6.3, D9). The helper `tag` takes a document of chunks and a stub search that answers per vector, and the default minimum 2. One search per chunk, in order, each with that chunk's vector as it is and the subject count; two chunks of one document with different answers, each tagged with its own; a document of two chunks where the second's vector changes, which changes only the second's subjects; a sector of four above the minimum, kept whole; a sector of one filled up to 2 by similarity; a collection of one subject with a minimum of 2; Δ = 0 with a minimum of 1; a subject exactly at the edge, with values exact in binary (best 0.75, Δ 0.25, another at 0.5); equal similarities in the order of their names; the text and the vector of each chunk passed on; a document without a chunk raising `SubjectTaggingError` with `^manager_playbook/promotion.md: no chunk to tag$`; an empty answer for the second chunk raising it with `^manager_playbook/promotion.md, chunk 2: the subject collection returned no subject$`, with no search for a third chunk. Gone: the test of the document vector, the test of the same message twice. |
| `tests/ingest/ingest_pipeline/splitters/exploding/test_chunk_exploding_splitter_handler.py` | One `EmbeddedChunkMessage` per `TaggedChunkText`, in order, each with its text, its vector, the document's metadata and its own subjects, two chunks with different subjects among them (Requirement 6.4); a document without chunks gives no message, as today. |
| `tests/ingest/ingest_pipeline/collector/test_chunk_insertion_collector_handler.py` | The two severance chunks carry different subjects; each record with the names of its chunk's own subjects, in their order (Requirement 6.5); the result's `DocumentReport`s with their `chunk_subjects` and `chunk_count`; the tests of the insert, the refusal and the count unchanged. |
| `tests/ingest/test_ingest_main.py` | `StubSubjectDatabase` with `found_subjects_by_length` (D9); `tagging_subject_database()` answers `OTHER_FOUND_SUBJECTS` for length 36. `test_create_ingest_pipeline_run_inserts_every_chunk_with_its_document_subjects_and_counts` becomes `..._with_its_own_subjects_and_counts`: five searches with the vectors `(11, 1)`, `(29, 1)`, `(11, 1)`, `(36, 1)`, `(33, 1)` and the limit 4; the promotion records with `(careers_titles_and_promotions, severance_and_termination)`, `(pay_and_benefits, careers_titles_and_promotions, managing_people)` and `(careers_titles_and_promotions, severance_and_termination)`. `test_main_prints_the_parameters_and_the_report` expects the `tagging` line with `tagging_min_subjects=2` and the report of "Components". `test_main_passes_the_given_levers_to_the_vector_tagging` gives `--tagging-sector 0.1 --tagging-min-subjects 1` and expects them in the `tagging` line, and the severance line with `careers_titles_and_promotions 2, managing_people 2, severance_and_termination 2`, three subjects per chunk where the defaults give two (0.52 − 0.1 = 0.42). New: the failure of Requirement 1.9, with the texts of "Components", the chunk database's log `["count_chunks"]`. `test_main_fails_on_an_empty_subject_collection_before_any_model_call` expects the text of D11. The other tests pass unchanged, the other checks of stage 7, Requirement 5.2, among them (Requirement 6.6). |
| `tests/db/` (markers none and `weaviate`), `tests/query/`, `tests/evals/` | Unchanged, and passing (Requirement 6.7). |

When the suite shows another failing test, the task records it with its cause; a test that fails because of the subjects of a chunk or the default 2 changes as above, any other failure stops the task for a decision.

## Documentation

- `README.md`, "Development" (Requirement 7.1):
  - the row "Fill an empty chunk collection from `data/`": "chunk and embed every document, take each chunk's subjects by vector from the subject collection, then insert all chunks into the empty collection; calls OpenAI (cost below)";
  - the paragraph on `uv run ingest chunks`: "It cuts each document into chunks and embeds every chunk; then the vector tagging searches the subject collection of `[weaviate.collections]` with each chunk's vector and gives the chunk the subjects within `tagging_sector` (0.04 by default) of the cosine similarity of its best subject, at least `tagging_min_subjects` (2 by default), so that a paragraph on a topic apart from its document's carries the subjects of its own text. A chunk collection filled before stage 11 carries the subjects of its documents until its refill.", in place of the sentences on the mean of the document's chunk vectors; the rest of the paragraph and the paragraph on the cost stay;
  - the paragraph of query, after "...which offline cut 3 of 24 answerable questions (section 6).": "A chunk collection filled before stage 11 gives every chunk the subjects of its document, which the subject filter of a question on a paragraph's own topic can miss (section 9)."
- `docs/PROJECT_MAP.md` (Requirement 7.2): the row of `data/subjects.json`: "`ingest chunks` takes the subjects of each chunk from that collection, and query takes the subjects of each search query from it, both by vector"; the row of `src/rag_advanced/ingest/`: "`ingest chunks` fills only an empty chunk collection, with each chunk's subjects taken by vector from the subject collection". The tree lists `shared/messages/` as a folder, so `tagged_chunk_text.py` needs no line of its own.
- Docstrings (Requirement 7.3): the module and the class of the vector tagging and `SubjectTaggingError`, `TaggedDocumentMessage`, `ChunkMessage`, `TaggedChunkText`, `DocumentReport`, the splitter, the `ingest` entry point and `format_report`, as under "Components". After the build, `grep` finds no "document's subjects", "document vector", "mean of" or "subjects of each document" in `src/rag_advanced/ingest/`.

## Known behaviour

- A run searches the subject collection 388 times at the defaults, one after the other, instead of 32; each search is a flat search over 9 subjects in the local Weaviate. The embedding requests stay the slow part of a run.
- The chunks of one document may carry different subjects, so the subject filter may let some chunks of a document through and drop others. With the overlap of `fixed_size`, 50 words, two neighbouring chunks share text and may still differ in subjects.
- `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects` keep the subjects of their documents; query and the eval read them as before, and a results file names the collection it was measured on.
- A results file does not record how its collection's chunks were tagged (requirements, "Introduction"). After the refill, a run on `NovaOpsChunk` with the same run parameters as a run before it would be grouped with it by `eval-report`; no such earlier run exists, since stage 10 made no paid run and the stage 9 run has no `planner_min_subjects`.
- Weaviate stores the vectors as 32-bit floats and computes the cosine distance of the subject search from them; the check of Requirement 8.6.1 computes it in Python's 64-bit floats, so a subject within about 0.000001 of the edge of a sector, or where the filling stops, may differ between the two; each such difference is listed.
- Two ingests of the same text differ slightly in their vectors (`evals/EXPERIMENTS.md`, section 2), so a subject at the edge of a chunk's sector can differ between them.

## Acceptance

The steps of Requirement 8.

1. `uv run pytest` and `uv run pytest -m weaviate` pass.
2. Without a model call: `uv run ingest chunks --weaviate-collection NovaOpsChunk` without a terminal prints `not confirmed; nothing was changed` and exits with 1; `uv run ingest chunks --weaviate-collection NovaOpsChunkCheck` prints the refusal of a collection that holds 388 chunks with the hint of the refill and exits with 1; `uv run ingest chunks --help` shows the help texts of D8.
3. Yuri's own run, each command after his `yes`; about USD 0.017 under the conditions of "Cost": `uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk`, then `uv run ingest chunks --weaviate-collection NovaOpsChunk`, which prints the parameters above, 32 document lines, the line of subjects per chunk and `wrote 388 chunks of 32 documents to NovaOpsChunk`; then `uv run doctor chunks`, which ends with `ready`.
4. After the refill, without a model call (D10):
   1. the scratch script reads every chunk of `NovaOpsChunk` with its `source`, `subjects` and vector, and every subject of `NovaOpsSubject` with its vector; for each chunk, it ranks the subjects by the cosine similarity of the normalized vectors, keeps the sector of 0.04 filled up to 2, as `sector` of `chunk_only_variants.py` does, and compares the result, in its order, with the stored `subjects`; it prints the number of chunks that agree, and each that does not with the similarities of its subjects;
   2. it prints the mean, the fewest and the most subjects per chunk, beside the 2.4 of section 9;
   3. it prints the subjects of each chunk of `handbook/benefits-and-perks.md` with their similarities and the first words of its text; the chunk on the home office allowance, which begins "after that for ergonomic refreshes" in today's `NovaOpsChunk`, is expected to carry `pay_and_benefits` and `devices_security_and_systems`;
   4. `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run python evals/experiments/scripts/unreachable_chunks.py NovaOpsChunk` prints `== NovaOpsChunk: 388 stored, 388 reached by 5 searches, 0 never`;
   5. the GraphQL `Aggregate` of the local Weaviate counts 388 in `NovaOpsChunk`, `NovaOpsChunkCheck` and `NovaOpsChunkVectorSubjects`, and 9 in `NovaOpsSubject`.
5. On Yuri's word; about USD 0.18 at the tokens of the stage 9 run, at most about USD 2.58, under the conditions of "Cost":
   1. `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index`, whose results file names `NovaOpsChunk` with 388 chunks and the planning step `vector: NovaOpsSubject, sector 0.04`, and holds `planner_min_subjects` 2;
   2. the read-only comparison script against `evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json`, printing the checks of Requirement 8.7.2: `handbook/benefits-and-perks.md` among the candidates of `TOPIC_HOME_OFFICE`, or its planned subjects and the subjects of the chunks of `handbook/benefits-and-perks.md`; per answerable question, Recall@k and MRR on the candidates and on the kept chunks and the three judge scores of both runs, with each question that lost an expected file or a score; leaks and failed questions;
   3. `uv run python -m evals.report --compare evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json <new file>`, which lists `- planner_min_subjects: None → 2`; the agent's report says that the comparison measures stages 10 and 11 together;
   4. the count of `NovaOpsChunk` is still 388.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1.1 to 1.7 | D3; `SubjectTaggingProcessorHandler.handle` and `_tagged`; `_subjects_of`, unchanged; the collector's record (D6) |
| 1.8 to 1.10 | D4; `_failure_text`, unchanged |
| 2.1 | D2, D5; the messages; the splitter |
| 2.2 to 2.4 | "Unchanged"; D11 |
| 3.1 | D7; "Settings" |
| 3.2, 3.3 | D8; `main.py` |
| 4 | D1, D6; `format_report` |
| 5 | "Cost" |
| 6 | "Testing", D9 |
| 7 | "Documentation" |
| 8 | "Acceptance", D10 |
| Non-functional 1 to 7 | "Cost", D3, "Known behaviour", "Unchanged" |
