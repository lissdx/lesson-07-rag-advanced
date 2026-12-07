# Tasks: UI stage 6, Real answers

Built from [`requirements.md`](requirements.md), approved on 2026-12-07 after the engineer's changes of the stage document and of `docs/UI_BRIEF.md`, and [`design.md`](design.md), approved on 2026-12-07. One fact of the design was corrected after its approval, before these tasks: `uv run pytest` does not remove the extra `server` (UI stage 5, tasks 2.5 and 5.4); only `uv sync` does.

**Rulings that hold for every task.**

- The decisions, as answered by the engineer: `shared-checks`, not needed (`doctor` checks the project before the server starts; the command `query` and the eval do not change); `live-checks`, none (the browser run shows the server's start); `pipeline-tracer`, neither (the trace is observed for the whole server; overlapping runs may mix their steps, OQ-3; `src/rag_advanced/query/main.py` does not change). Carried over from UI stage 3: `docs-place` A and `browser-check` A.
- The design's settled choices S1 to S8, among them: the subject collection created with its count and no check (S1); `opentelemetry-api` and `opentelemetry-sdk` named in the extra (S2); the runs in a task group owned by the lifespan (S3); the hand-off with `anyio.from_thread.run_sync` and an event loop token (S4); the run that began observing last takes the steps (S5); no failed run and no integration test (S6, S7).
- `docs/ui-stages/ui-stage-6-real-answers.md` and `docs/UI_BRIEF.md`, with the engineer's changes, are committed (`63c4b4e`) and are not touched; their SHA-256 is recorded at the start and compared at the end.
- No comment, document or test names a file, function or module that a later stage changes, and none names the sample run.
- The requirements are read as "How the requirements are read" in the design says.

**How the build works.**

- Files are created and changed with the editor tools (Write, Edit), with the design's texts. Where the design gives a sketch, the task says what must hold; a form that differs from the sketch but not in behaviour is recorded in the task's note.
- Shell commands use literal absolute paths, no `cd`, no shell variables and no globs, one purpose per call. git runs with `-C`, make with `-C`, uv with `--directory`. `<repo>` stands for `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced`, written in full in every command; `<scratch>` stands for the session's scratch folder, written as its literal path. The one command with an environment-variable prefix is task 6.4's, run as a call of its own, for the engineer's approval.
- A file is deleted with `rm` on its literal path, in a call of its own.
- Installs: only `uv lock` and `make backend-setup`, into `.venv/`. No npm install, no `uv sync`, no global install.
- No model call but the browser run of task 10, on the engineer's word. No Docker command, no ingest, no `migrate`. The build neither reads, prints, copies nor changes `.env`; the server loads it through `load_secrets` in task 10 only. No commit or push.
- The server's code is written test first: the test, run and seen to fail for the missing code, then the code, run and seen to pass. Each note records both results.
- A check that fails, and every stop of the design's "Error handling", stops the task: the build reports the command and its output, and goes on only on the engineer's word.
- Each finished subtask is marked `[x]` with a dated note of what was run and seen. A parent task is marked `[x]` as soon as all its subtasks are; before the final report, no box is left unchecked.

## Tasks

- [ ] 1. Record the state before the build
  - [ ] 1.1 Run `uv --directory <repo> run pytest` and record its result line. When it fails, stop: the failure is outside this stage.
    _Requirements: 10.2, 16.4_
  - [ ] 1.2 Record `git -C <repo> rev-parse HEAD`, the base of the change set, and `git -C <repo> status --porcelain`. Expected: untracked, the `STOP` files of `stage-1`, `stage-4`, `stage-6` to `stage-11`, `ui-stage-2-frontend-foundation`, `ui-stage-3-chat-on-a-stand-in` and `ui-stage-4-stage-log-on-a-stand-in`, and `.kiro/specs/store-in-each-chunk-the/`; changed or untracked, this spec's files not yet committed. Any other entry is reported before task 2.
    _Requirements: 16.1, 16.5_
  - [ ] 1.3 Run `shasum -a 256 <repo>/docs/ui-stages/ui-stage-6-real-answers.md <repo>/docs/UI_BRIEF.md` and record both sums.
    _Requirements: 16.6_
  - [ ] 1.4 Run `uv pip list --python <repo>/.venv/bin/python` and record the versions of `fastapi`, `opentelemetry-api`, `opentelemetry-sdk`, `openai`, `weaviate-client` and `yapypl`. When `fastapi` is missing, run `make -C <repo> backend-setup` first and record it.
    _Requirements: 13.1, 13.2_
  - [ ] 1.5 Run `make -C <repo> test-backend` and `make -C <repo> build`; record the test count and the build's exit code and warnings (the chunk-size warning is expected).
    _Requirements: 14.1_

- [ ] 2. The extra (design S2, "`pyproject.toml`", "`uv.lock`")
  - [ ] 2.1 In `pyproject.toml`, write the extra `server` as the design gives it: FastAPI as before, `opentelemetry-api>=1.46.1` and `opentelemetry-sdk>=1.46.1`. Nothing else in the file changes. Run `uv --directory <repo> lock`. Check `git -C <repo> diff -- uv.lock`: the extra of `rag-advanced` names the two packages, and no version of any package changes. Otherwise stop (design, "Error handling").
    _Requirements: 13.1, 13.2_
  - [ ] 2.2 Run `make -C <repo> backend-setup`; it exits with 0. Run the list of 1.4 again: the same versions.
    _Requirements: 13.2, 14.1_

- [ ] 3. The span processor, test first (design, "`run_step_span_processor.py`", F2 to F4, S4, S5)
  - [ ] 3.1 Create `tests/server/query/test_run_step_span_processor.py` with the design's six tests. The processor is added to a `TracerProvider` of the test's own, passed to a pipeline of yapypl's public API, `Pipeline("test", tracer_provider=provider)`, with a feeder, two processors (one that sleeps 50 ms) and a collector written in the test, and a processor that raises for the failure test. The run is observed with a memory object stream and `anyio.lowlevel.current_token()` inside `anyio.run`. The overlap test pins S5: the steps go to the run that began observing last. The install test calls `install_run_step_span_processor()` twice and checks that it returns one processor and that the global tracer provider holds it. Run `uv --directory <repo> run --no-sync pytest <repo>/tests/server/query/test_run_step_span_processor.py`; it fails because the module does not exist. Record the failure.
    _Requirements: 2.1 to 2.3, 2.6, 3.2, 3.4, 3.5_
  - [ ] 3.2 Create `src/rag_advanced/server/query/run_step_span_processor.py` with the design's head comment, the attribute constants, `_ObservedRun`, `RunStepSpanProcessor` (`observing`, `on_end`), `stage_event_of` and `install_run_step_span_processor`. What must hold: only spans with the role `processor` and a status other than `ERROR` become stage events; the duration is `round((end_time - start_time) / 1_000_000)`; `on_end` never raises and logs a failed hand-off; `observing` clears the observed run only when it is still its own; `install_run_step_span_processor` sets the global provider once per process and raises `RuntimeError` when another provider is the global one. Run the tests of 3.1; they pass.
    _Requirements: 2.1 to 2.3, 2.6, 3.2 to 3.5, 15.3_

- [ ] 4. The query resources, test first (design, "`query_resources.py`", S1)
  - [ ] 4.1 Create `tests/server/query/test_query_resources.py` with the design's three tests. `load_secrets`, `ChunkDatabase`, `SubjectDatabase`, `OpenAIClient` and `create_query_strategies` are replaced in the module `rag_advanced.server.query.query_resources` with `monkeypatch` by doubles that record their opening and closing in one log. The tests check the order of opening and the reverse order of closing, that the subject count comes from `count_subjects()` and that no `check_collection` is called, and that what was opened is closed when a later opening raises. Run the file with `uv --directory <repo> run --no-sync pytest`; it fails because the module does not exist. Record the failure.
    _Requirements: 5.1 to 5.3, 6.3_
  - [ ] 4.2 Create `src/rag_advanced/server/query/query_resources.py` with the design's head comment, `QueryResources` and `open_query_resources`, importing the OpenAI client as `from openai import OpenAI as OpenAIClient`. Run the tests of 4.1; they pass.
    _Requirements: 5.1 to 5.3, 6.3, 15.3_

- [ ] 5. The pipeline execution, test first (design, "`pipeline_query_execution.py`", "`tests/server/conftest.py`", S3)
  - [ ] 5.1 Create `tests/server/conftest.py` with the design's doubles: `StubQueryRewritingStrategy`, `StubQueryEmbeddingStrategy`, `StubRetrievalStrategy` (which records the groups of each `chunk_filter`), `StubRerankingStrategy`, `StubAnsweringStrategy`, `FailingRerankingStrategy`, `SleepingAnsweringStrategy`, `BlockingAnsweringStrategy` and `StubSubjectDatabase`, and a fixture `stub_query_resources` that gives `QueryResources` of the stubs, which a test may change. The stubs implement the five strategy interfaces of the query application. No fixture of this subtask is autouse.
    _Requirements: 11.1_
  - [ ] 5.2 Create `tests/server/query/test_pipeline_query_execution.py` with the design's six tests. Each runs `PipelineQueryExecution.run` inside `anyio.run`, with a task group of the test's own, the processor of `install_run_step_span_processor()`, and the settings of `load_settings()`, or `apply_parameters(load_settings(), "query", {"rewriting": True})` for the rewriting test. The expected step names are written in the tests. The failure test expects the start, the stages of the steps before the reranking, then `PipelineRunError`. Run the file; it fails because the module does not exist. Record the failure.
    _Requirements: 1.2 to 1.4, 2.1, 2.2, 2.4, 3.3, 4, 7.1_
  - [ ] 5.3 Create `src/rag_advanced/server/query/pipeline_query_execution.py` with the design's head comment, `PipelineQueryExecution`, `_run_pipeline` and the private `_RunOutcome`. What must hold: the start first; the pipeline built with `create_question_message`, `create_query_pipeline`, `QuestionFeederHandler` and `CitedAnswerCollectorHandler`, called as they are; the pipeline run in the given task group in a cancel scope of its own; no task group or cancel scope of the generator open across a `yield`; `finally` cancels the run's scope; no exception leaves `_run_pipeline`; the answer's text and `citations.sources` unchanged; no note. Run the tests of 5.2; they pass.
    _Requirements: 1, 2.1, 2.2, 3.3, 4, 7.1, 15.3_

- [ ] 6. The application and the router, test first (design, "`main.py`", "`router.py`", "`tests/server/`")
  - [ ] 6.1 Add to `tests/server/conftest.py` the `StubQueryResourcesOpener`, which counts `opened` and `closed`; the autouse fixture `query_resources_opener`, which puts it in place of `rag_advanced.server.main.open_query_resources` with `monkeypatch` and removes `OPENAI_API_KEY` from the environment; and the fixture `client`, `TestClient(app)` in a `with` block, with `app.dependency_overrides` reset after it. Change `tests/server/test_server_main.py` and `tests/server/query/test_query_router.py` as the design lists: their own client fixtures, the sample's wait and the sample's expectations go; `test_server_main_answers_without_an_openai_key` is removed (S8); the new tests are added, the live server fixture kept. Run `make -C <repo> test-backend`; the changed tests fail because `main.py` has no `open_query_resources`. Record the failure.
    _Requirements: 5.1, 5.4, 7, 8.1, 8.2, 9.3, 11.1_
  - [ ] 6.2 Change `src/rag_advanced/server/main.py` (the lifespan and the head comment, as the design gives them), `src/rag_advanced/server/query/router.py` (`query_execution` returns `request.app.state.query_execution`; the import of the sample and the sentence on UI stage 6 go), the docstrings of `src/rag_advanced/server/query/query_execution.py`, and the docstring of `src/rag_advanced/server/query/schemas.py` only, with the design's texts.
    _Requirements: 1.1, 3.2, 5.1, 5.2, 6.3, 8.1, 8.2, 15.3_
  - [ ] 6.3 Delete `<repo>/src/rag_advanced/server/query/sample_query_execution.py`, then `<repo>/tests/server/query/test_sample_query_execution.py`, each with `rm` in a call of its own. Run `make -C <repo> test-backend`; every test passes. When the live test fails on timing, run it once more; a second failure stops the build with the measured times, and the tolerance is not widened. Quote the result line.
    _Requirements: 2 to 5, 7, 9_
  - [ ] 6.4 V4: run `env OPENAI_API_KEY= make -C <repo> test-backend` as a call of its own; it passes. Quote its result line. Then search `<repo>/tests/server` with `grep -rnE 'ChunkDatabase\(|SubjectDatabase\(|OpenAIClient\('`: each hit is a double or a `monkeypatch` of one; no test opens a real resource.
    _Requirements: 11.1, 11.2_

- [ ] 7. The start through `doctor` (design, "`Makefile`", F8, F9)
  - [ ] 7.1 In the `Makefile`, change the head comment's line of `make dev-backend`, add the sentence to the comment above the server's block, and write the recipe of `dev-backend` with the design's text: `uv run --no-sync doctor chunks`, `uv run --no-sync doctor subjects`, then `fastapi dev`, each a recipe line of its own. No other line changes.
    _Requirements: 6.1, 6.2, 6.4, 6.5, 14.2, 14.4_
  - [ ] 7.2 V6: run `make -n -C <repo> dev-backend` and quote its lines: the check of `backend-installed`, `doctor chunks`, `doctor subjects`, then `fastapi dev`. Point to the tests of `doctor` that pin its exit code on `not ready` in `tests/doctor/test_doctor_main.py`.
    _Requirements: 6.1, 6.2_

- [ ] 8. The page's comment and the documents (design, "`query-runtime-provider.tsx`", "`README.md`", "`docs/PROJECT_MAP.md`")
  - [ ] 8.1 In `src/ui/src/runtime/query-runtime-provider.tsx`, remove the sentence of lines 10 and 11 of the head comment, as the design says; no other line changes. Run `make -C <repo> build`; it exits with 0, with the chunk-size warning only.
    _Requirements: 8.3, 14.1_
  - [ ] 8.2 Change `README.md`, "Development", as the design lists: the prerequisites of line 78, the row of `make dev-backend`, and the paragraph of line 110 with the way to run the page with real answers in order, the cost of one question with its conditions, and one chat at a time.
    _Requirements: 15.1_
  - [ ] 8.3 Change `docs/PROJECT_MAP.md` as the design lists: the tree of `server/query/`, and the rows of `Makefile`, `pyproject.toml`, `src/ui/`, `src/rag_advanced/server/` and `tests/`.
    _Requirements: 15.2, 15.4_
  - [ ] 8.4 V-comments: quote the first lines of each new or changed module of the server. Each says what it owns and who reads it; the one of `run_step_span_processor.py` says it serves one run at a time and that overlapping runs may mix their steps (OQ-3). Run `grep -rniE 'sample|stage 6|stage 7'` on `<repo>/src/rag_advanced/server`, `<repo>/src/ui/src`, `<repo>/README.md` and `<repo>/docs/PROJECT_MAP.md`: no hit names the sample run or a file, function or module of a later stage; quote every hit.
    _Requirements: 15.3_

- [ ] 9. The checks without a browser (design, V1, V5, V7 to V10)
  - [ ] 9.1 V7: run `grep -rnE "['\"](query-rewriting|query-embedding|subject-planning|retrieval|reranking|answering|citation)['\"]"` on `<repo>/src/rag_advanced/server` and on `<repo>/src/ui/src`: no hit. Run `grep -rn 'duration_ms=' <repo>/src/rag_advanced/server`: only `stage_event_of`.
    _Requirements: 2.5_
  - [ ] 9.2 V8: run `grep -rnE 'check_collection|check_subject_collection|count_chunks|DatabaseUnavailableError|doctor'` on `<repo>/src/rag_advanced/server`: no check; a hit in a comment that says the server makes no check is quoted. Run `grep -rnE 'SampleQueryExecution|SAMPLE_RUN|Demonstration'` on `<repo>/src` and `<repo>/tests`: no hit.
    _Requirements: 6.3, 9.1, 9.4_
  - [ ] 9.3 V1 and V5: run `uv --directory <repo> run pytest`; its result line equals that of 1.1. Run `make -C <repo> test-backend` and `make -C <repo> build`; record each.
    _Requirements: 10.1, 10.2, 14.1, 16.4_
  - [ ] 9.4 V9: run `git -C <repo> status --porcelain` and `git -C <repo> diff --stat`, and quote `git -C <repo> diff -- src/ui src/rag_advanced/server/query/schemas.py`. The change set is that of Requirement 16.1; the diff of `src/ui/` is the head comment only, that of `schemas.py` its docstring only; nothing changed under `src/rag_advanced/` outside `server/`, under `tests/` outside `server/`, or under `evals/`; no generated file. When a file outside the change set shows, stop and report it.
    _Requirements: 8.1, 8.3, 10.3, 10.4, 14.3, 16.1 to 16.3_
  - [ ] 9.5 V10: run the `shasum` of 1.3 again; both sums equal those of 1.3. The untracked files of 1.2 are unchanged.
    _Requirements: 16.5, 16.6_

- [ ] 10. The browser run (design, V11)
  - [ ] 10.1 Start `make -C <repo> dev-backend` in the background and quote its console up to uvicorn's "Application startup complete": both reports of `doctor`, each ending in `ready`. When `doctor` says `not ready`, stop, quote its report, and run nothing to fix it. Run `lsof -nP -iTCP:9300 -sTCP:LISTEN` (`127.0.0.1:9300` only) and `curl -i http://127.0.0.1:9300/health` (status 200, `{"status":"ok"}`).
    _Requirements: 5.1, 6.1, 11.6, 14.2, 17.2_
  - [ ] 10.2 Start `make -C <repo> dev` in the background; `lsof -nP -iTCP:5173 -sTCP:LISTEN` shows `127.0.0.1:5173`.
    _Requirements: 14.1_
  - [ ] 10.3 Name the cost with the design's text: one question, one time, about USD 0.0007 to 0.0008 as measured in the eval runs of answer prompt 0.2.0, at most about USD 0.0046 at the README's assumptions of 1,000 to 4,000 reasoning tokens per call, at the prices of `settings.toml` checked on 2026-12-01; nothing keeps spending after the run. Ask for the engineer's word, and send the design's checklist, lines 1 to 5, as it is: one question, in one tab. Record the engineer's answer for each line and quote the console of `make dev-backend` for the run.
    _Requirements: 11.4, 11.5, 17.2_
  - [ ] 10.4 When the engineer reports a line as failed, report the line and its cause and change nothing until the engineer decides. The report claims no line that the engineer did not report.
    _Requirements: 17.2_
  - [ ] 10.5 Stop the background `make dev-backend` and `make dev`; `lsof` on ports 9300 and 5173 finds nothing.
    _Requirements: 14.3_

- [ ] 11. The report
  - [ ] 11.1 Write the final report by "Required report" of the Implementation Agent Rules: the outcome; one line per new owner (`QueryResources` and `open_query_resources`, `RunStepSpanProcessor`, `PipelineQueryExecution`) and for the task group of the runs, with its hidden dependency and its benefit (S3); the verification commands and results of tasks 1 to 10; every file written, changed or removed by its full path, with the scratch files listed apart; and the problems outside this stage, without fixing them: the known limits L1 to L8 of the design, the finding on OQ-3 (F7), and the mismatches of `docs/UI_BRIEF.md` with their lines and a proposed wording: section 4.2 (the collection checks opened by the server; "One question, one trace … reach only its own stream"), section 4.3 (`sample_query_execution.py`) and section 9 ("UI stage 6 is next"). Confirm that no box of this file is left unchecked.
    _Requirements: 12.3, 12.4, 15.5, 17.3_
