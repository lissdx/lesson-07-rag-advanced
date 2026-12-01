# Tasks: Stage 2, Ingest

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report). In every task:

- No call to OpenAI or any other model, except in task 15, and there only on Yuri's explicit word.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing code, then write the code until they pass.
- Each new package folder under `src/` gets an `__init__.py` that holds only a docstring, as in stage 1; `tests/` gets none.

The build runs on `main` in this repository, without a worktree. Every path below is relative to the repository root; `ingest_pipeline/` stands for `src/rag_advanced/ingest/ingest_pipeline/`.

- [x] 1. Add the new settings
  - Edit `settings.toml`: add `[ingest.tagging]` with `model = "gpt-6-luna"`, `reasoning_effort = "xhigh"` and `instructions`, and the shared `[embedding]` with `model = "text-embedding-3-large"`, each value with the comment of design "Settings"; the `[ingest.tagging]` table goes after `[ingest.chunking.sentence_packing]`, and `[embedding]` in "Shared" before `[subjects]`. Change the comment at the top of the file to name only the LLM roles of query and the eval as not yet chosen. `[ingest.defaults]` stays as it is (`strategy = "fixed_size"`).
  - Run the `settings-from-toml` skill, **Update**: it adds `IngestTagging` (field `tagging` of `Ingest`) and `Embedding` (field `embedding` of `Settings`), and their values in `settings_data()` of `tests/test_settings.py`. `reasoning_effort` is `Literal["none", "low", "medium", "high", "xhigh", "max"]`, the closed set of its comment.
  - Verify: `uv run pytest` passes, the test that loads the real `settings.toml` among them; `load_settings().embedding.model` is `text-embedding-3-large`.
  - _Requirements: 3.3, 5.2, 6.1, 6.4_

- [x] 2. Add the dependencies and the marker `weaviate`
  - Run `uv add 'chonkie==1.7.0'` and `uv add 'anyio>=4.16.0'`; `pyproject.toml` lists `chonkie==1.7.0` and `anyio>=4.16.0` in `dependencies`.
  - In `[tool.pytest.ini_options]` of `pyproject.toml`: add the marker `"weaviate: needs the local Weaviate of make setup; runs with uv run pytest -m weaviate"` and set `addopts = '-m "not integration and not weaviate"'`.
  - Verify: `uv pip show chonkie` shows 1.7.0; `uv run pytest --markers` lists `integration` and `weaviate`; `uv run pytest` passes.
  - _Requirements: 4.5, 11.4_

- [x] 3. Extend the db module
  - [x] 3.1 Add to `tests/db/test_collection_definition.py`: the fields of `ChunkRecord` without `vector` are the property names of `CHUNK_COLLECTION_DEFINITION`, in the same order; the values of `Audience` are `all` and `manager`. Run them and see them fail.
    - _Requirements: 7.2, 7.3, 11.1_
  - [x] 3.2 Add `Audience` and `ChunkRecord` to `src/rag_advanced/db/collection_definition.py`, as design "`collection_definition.py` (additions)" says. The definition and `compare_collection` do not change.
    - Verify: `uv run pytest` passes.
    - _Requirements: 7.2, 7.3_
  - [x] 3.3 Write `tests/db/test_chunk_database_weaviate.py`, every test marked `weaviate`, with the cases of design "Testing": the guard that fails before any write when the collection name is the one of `settings.toml`; `TestNovaOpsChunk` deleted when a run before left it, created from the definition, and its check `matching` or the test fails with the check's message; three chunks written with fixed vectors of 3072 floats read back with their properties and vectors; a second replacement of two chunks leaves two; `count_chunks`; the check still `matching` after the writes; the collection deleted at the end. Start the local Weaviate (`make weaviate-up`, `make weaviate-ready`), run `uv run pytest -m weaviate` and see the tests fail for the missing operations.
    - _Requirements: 11.4, 11.5_
  - [x] 3.4 Add `ChunksRefusedError`, `replace_chunks` and `count_chunks` to `src/rag_advanced/db/chunk_database.py`, as design "`chunk_database.py` (additions)" and D6 say: delete with `Filter.by_property("source").like("*")` until nothing matches, then one `insert_many` with the vector under the definition's vector name, `last_updated` as a UTC `datetime`; never delete or create the collection.
    - Verify: `uv run pytest -m weaviate` passes; `make doctor` still reports `ready` and the collection `NovaOpsChunk` as `matching`; searching `src/` and `tests/` for `import weaviate` and `from weaviate` finds only `chunk_database.py`; `uv run pytest` passes.
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 8.5_

- [x] 4. Write the messages
  - Write `ingest_pipeline/shared/messages/` with one module per class of design "Messages": `document_metadata.py`, `document_message.py`, `tagged_document_message.py`, `chunked_document_message.py`, `chunk_message.py` and `embedded_chunk_message.py`; each message a frozen dataclass that subclasses `Message` of yapypl (`from yapypl import Message`). Add the `__init__.py` files of `src/rag_advanced/ingest/`, `ingest_pipeline/`, `ingest_pipeline/shared/` and `ingest_pipeline/shared/messages/`.
  - The messages are tested through the handlers that create them (tasks 5 to 10).
  - Verify: `uv run pytest` passes.
  - _Requirements: 10.2, 10.4_

- [x] 5. Write the feeder
  - [x] 5.1 Write `tests/ingest/ingest_pipeline/feeder/test_corpus_feeder_handler.py` with the cases of design "Testing", in `tmp_path` corpora: each row of the feeder's table fails with its line; several problems come in one `DocumentFormatError`; nothing is yielded when any document fails; no document found; the order of sources; the text without frontmatter; files directly under `source` are not read; the real `data/` gives 32 messages, 15 with `audience` `all` and 17 with `manager`. Run them and see them fail.
    - _Requirements: 2.1 to 2.7, 11.2_
  - [x] 5.2 Write `ingest_pipeline/feeder/corpus_feeder_handler.py` with `DocumentFormatError` and `CorpusFeederHandler`, as design "Feeder" says; the frontmatter is parsed by hand (D10).
    - Verify: `uv run pytest` passes.
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_

- [x] 6. Write the subject tagging
  - [x] 6.1 Write `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` with `StubSubjectTaggingStrategy`: one, two and three names pass and keep the model's order; none, four, a repeated name and a name outside `[subjects]` each raise `SubjectTaggingError` naming the source and the answer. Run them and see them fail.
    - _Requirements: 3.4, 3.5, 11.2_
  - [x] 6.2 Write `ingest_pipeline/processors/tagging/strategy/subject_tagging_strategy.py` (`SubjectTaggingStrategy`) and `ingest_pipeline/processors/tagging/subject_tagging_processor_handler.py` (`SubjectTaggingError`, `SubjectTaggingProcessorHandler`).
    - Verify: `uv run pytest` passes.
    - _Requirements: 3.2, 3.4, 3.5, 10.3_
  - [x] 6.3 Write `tests/ingest/ingest_pipeline/processors/tagging/strategy/test_openai_subject_tagging_strategy.py`: with `StubOpenAIClient`, which records `requests`, the request carries the model, `reasoning={"effort": "xhigh"}`, the instructions, the input of design "Subject tagging" and the nine names as the enum of the schema; a refusal returns `()`; `SubjectTaggingStrategyFactory.create` returns an `OpenAISubjectTaggingStrategy`. Add one test marked `integration`: a real call on `data/manager_playbook/promotion.md` returns one to three names of the vocabulary. Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 3.2, 3.3, 11.1, 11.3_
  - [x] 6.4 Write `ingest_pipeline/processors/tagging/strategy/openai_subject_tagging_strategy.py` (`OpenAISubjectTaggingStrategy`, with `from openai import OpenAI as OpenAIClient`) and `strategy/subject_tagging_strategy_factory.py` (`SubjectTaggingStrategyFactory`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 3.2, 3.3, 6.3, 10.3_

- [x] 7. Write the chunking
  - [x] 7.1 Write the tests of design "Testing" under `tests/ingest/ingest_pipeline/processors/chunking/`: `test_chunking_processor_handler.py` with `StubChunkingStrategy` (metadata, subjects and chunk texts in order; empty and whitespace-only chunks dropped); `strategy/test_chunking_strategy_factory.py` (each strategy name creates its class; every field of `IngestChunking` has a strategy); `strategy/test_fixed_size_chunking_strategy.py` and `strategy/test_sentence_packing_chunking_strategy.py` (real Chonkie with the values of `settings.toml` on `data/manager_playbook/promotion.md`: at least one chunk, none over the limit in words or characters, and for `sentence_packing` every chunk ends at a sentence delimiter or the end of the text). The two strategy test files replace `socket.socket.connect` with a function that raises (`monkeypatch`), so a network call fails the test. Run them and see them fail.
    - _Requirements: 4.1, 4.3, 4.4, 11.2_
  - [x] 7.2 Write `ingest_pipeline/processors/chunking/strategy/` (`chunking_strategy.py`, `fixed_size_chunking_strategy.py`, `sentence_packing_chunking_strategy.py`, `chunking_strategy_factory.py`) and `ingest_pipeline/processors/chunking/chunking_processor_handler.py` (`ChunkingProcessorHandler`), as design "Chunking" says.
    - Verify: `uv run pytest` passes. When Chonkie needs the network for the `word` or `character` tokenizer, or refuses a key of `settings.toml`, stop and report it to Yuri.
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 10.3_

- [x] 8. Write the splitter
  - [x] 8.1 Write `tests/ingest/ingest_pipeline/splitters/exploding/test_chunk_exploding_splitter_handler.py`: one `ChunkMessage` per chunk text, in order, each with the document's metadata and subjects; no chunk text gives an empty list. Run it and see it fail.
    - _Requirements: 4.3, 11.2_
  - [x] 8.2 Write `ingest_pipeline/splitters/exploding/chunk_exploding_splitter_handler.py` (`ChunkExplodingSplitterHandler`, no strategy).
    - Verify: `uv run pytest` passes.
    - _Requirements: 4.3, 10.1_

- [x] 9. Write the embedding
  - [x] 9.1 Write `tests/ingest/ingest_pipeline/processors/embedding/test_embedding_processor_handler.py` with `StubEmbeddingStrategy` (the vector is attached to the chunk) and `strategy/test_openai_embedding_strategy.py` with `StubOpenAIClient` (the model `text-embedding-3-large` and the input `[text]`; `EmbeddingStrategyFactory.create` returns an `OpenAIEmbeddingStrategy`), plus one test marked `integration` (a real call returns 3072 floats). Run the ordinary ones and see them fail; do not run the `integration` test.
    - _Requirements: 5.1, 5.3, 5.4, 11.1, 11.3_
  - [x] 9.2 Write `ingest_pipeline/processors/embedding/strategy/` (`embedding_strategy.py`, `openai_embedding_strategy.py`, `embedding_strategy_factory.py`) and `ingest_pipeline/processors/embedding/embedding_processor_handler.py` (`EmbeddingProcessorHandler`).
    - Verify: `uv run pytest` passes and calls no model.
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 6.3, 10.3_

- [x] 10. Write the collector
  - [x] 10.1 Write `tests/ingest/ingest_pipeline/collector/test_chunk_replacement_collector_handler.py` with `StubChunkDatabase` (records `log` and `records`, counts `records`) and `RefusingChunkDatabase` (raises `ChunksRefusedError`): `finish` passes every record once, in order; the result's documents and counts; a refused write and a count that differs each raise `ChunkReplacementError` with the "may be incomplete" message; `handle` alone writes nothing. Run them and see them fail.
    - _Requirements: 8.1, 8.3, 8.4, 11.2_
  - [x] 10.2 Write `ingest_pipeline/collector/chunk_replacement_collector_handler.py` with `DocumentReport`, `IngestResult`, `ChunkReplacementError` and `ChunkReplacementCollectorHandler`, as design "Collector" says.
    - Verify: `uv run pytest` passes.
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 10.1_

- [x] 11. Write the command `ingest`
  - [x] 11.1 Write `tests/ingest/test_ingest_main.py` with the cases of design "Testing": `create_ingest_pipeline` with stub strategies and `StubChunkDatabase` over a `tmp_path` corpus, run with `anyio.run`, down to the records the stub receives and the result; `main` with `ChunkDatabase`, `OpenAIClient` and the three factories replaced (`monkeypatch`), in a `tmp_path` with a copy of `settings.toml`, a `.env.example` naming `OPENAI_API_KEY` and the variable set or removed with `monkeypatch`: the parameter lines and the report; a given `--chunk-size` reaches the chunking strategy; `--strategy fixed_size --min-sentences-per-chunk 2` refused with the settings module's message; `settings.toml` missing; the secret missing, with no value in the output; the collection `missing` and `differing`; Weaviate not answering; a `FailingSubjectTaggingStrategy` and a broken document each leave `StubChunkDatabase.log` empty and say the collection was not changed; a `RefusingChunkDatabase` gives the "may be incomplete" message; every error returns 1, success 0. Run them and see them fail.
    - _Requirements: 1.2 to 1.8, 2.5, 8.2, 8.3, 9.1 to 9.4, 11.2_
  - [x] 11.2 Write `src/rag_advanced/ingest/main.py` with `main`, `create_ingest_pipeline`, `format_parameters` and `format_report`, as design "`src/rag_advanced/ingest/main.py`" says, and add `ingest = "rag_advanced.ingest.main:main"` under `[project.scripts]` in `pyproject.toml`.
    - Verify: `uv run pytest` passes; `uv run ingest --help` lists `--source`, `--strategy` and the keys of both strategy tables, and calls no model.
    - _Requirements: 1.1 to 1.8, 9.1 to 9.4, 10.1, 10.2, 10.4_

- [x] 12. Update the documentation
  - `docs/PROJECT_MAP.md`: the tree shows under `ingest/ingest_pipeline/` the folders this stage creates (`feeder/`, `processors/tagging/`, `processors/chunking/`, `processors/embedding/`, `splitters/exploding/`, `collector/`, `shared/messages/`, the `strategy/` folders) and `ingest/main.py`, and `tests/ingest/`; "Decided but not yet created" keeps only `query/` and the eval.
  - `README.md`, "Development": rows for `uv run ingest` (fills the collection from `data/`; calls OpenAI; one run costs about USD 0.11 to 0.35, by the reasoning tokens of the tagging, under the conditions of design "Cost of one run"), its parameters, and `uv run pytest -m weaviate`.
  - _Requirements: 13.1, 13.2_

- [x] 13. Check the stage without a model call
  - Done with two gaps, reported in task 14: the run with Weaviate stopped was not done, because `docker` is refused in the agent's sandbox (`~/.docker/config.json`: operation not permitted), so `make weaviate-down` and `make weaviate-up` cannot run there; `openai` is also imported by the two strategy factories, for the type of the client they pass on.
  - Run `uv run pytest` with Weaviate stopped (`make weaviate-down`): it passes. Bring Weaviate back (`make weaviate-up`, `make weaviate-ready`).
  - Run `uv run pytest -m weaviate`: it passes, and `make doctor` then reports `ready`, the collection `NovaOpsChunk` `matching`.
  - Run `uv run ingest --strategy fixed_size --min-sentences-per-chunk 2`: it stops with the settings module's message and exit 1, before any model call.
  - Check that `openai` is imported only by the two OpenAI strategies and `ingest/main.py`, and `weaviate` only by `chunk_database.py`.
  - _Requirements: 1.3, 7.1, 7.3, 11.1, 11.4_

- [x] 14. Write the required report
  - The report of `src/CLAUDE.md`: what changed; one line per new module with its responsibility and consumers (the six handlers, the three strategy families with their factories, the messages, `ChunkRecord`, `replace_chunks` and `count_chunks`, `ingest/main.py`); the commands run in tasks 1 to 13 with what each showed; the checks not run (task 15, which needs Yuri's word); problems outside the task (the hints of a collection state without a single owner, design "Known behaviour"; the brief's "Structure" still naming chunking a splitter); open decisions.
  - _Requirements: all_

- [x] 15. Run the acceptance with OpenAI (on Yuri's word)
  - Passed, as Yuri reported: `uv run pytest -m integration` 2 passed; `uv run ingest` exit 0, 32 documents (15 `all`, 17 `manager`), each with one to three subjects and at least one chunk, `wrote 388 chunks of 32 documents to NovaOpsChunk`; `make doctor` `ready`; the second `uv run ingest`, run by Yuri, 388 chunks with the same count per document. The subjects of 11 documents differ between the two runs, the expected effect of tagging anew. The real reasoning tokens were not read, so "Cost of one run" stays an estimate.
  - The agent runs this task only when Yuri says so, each step at a time; each step spends money under the conditions of design "Cost of one run".
  - `uv run pytest -m integration`: the tagging and embedding tests pass. Cost: under USD 0.02.
  - `uv run ingest`: exit 0; the report lists 32 documents, the 15 of `handbook/` with `all` and the 17 of `manager_playbook/` with `manager`, each with one to three subjects and at least one chunk; the last line's count equals the sum of the documents' chunks. Cost: about USD 0.11 to 0.35, by the reasoning tokens.
  - `make doctor`: `ready`.
  - `uv run ingest` again, on Yuri's word: each document has the same number of chunks as the first run. Cost: the same again.
  - Report the real reasoning tokens if Yuri reads them from OpenAI's usage, so the cost of design "Cost of one run" can be corrected.
  - _Requirements: 11.3, 12.1, 12.2, 12.3_
