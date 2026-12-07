# Tasks: UI stage 5, Server with sample data

Built from [`requirements.md`](requirements.md), approved on 2026-12-07 and then changed with the engineer's answers and rules, and [`design.md`](design.md), approved on 2026-12-07.

**Rulings that hold for every task.**

- The decisions, as answered by the engineer: `request-check` A (the schema, then `check_query_request` with `[access]`); `failed-run-line` B ("Run N failed"); `backend-install` C (`make backend-setup`); `failure-before-start` A (no run before the server's start); `lab-research` (the lab is not read); `fastapi-extra` A (`fastapi[standard-no-fastapi-cloud-cli]`); `event-name` A (the field `type`); `server-address` A (the `Makefile` and `vite.config.ts`, each naming the other); `failure-check` B (the browser check covers the server stopped before and during a run). Carried over from UI stage 3: `docs-place` A and `browser-check` A.
- The engineer's rules: the page passes on the events as they come, with no analysis of their content or order; a failure is an error message from the server, a lost connection, or a stream that closes without the answer; `uv run pytest` does not import the server's tests.
- UI stage 6: the comments and the documents state the result only: the query pipeline takes the sample run's place behind `QueryExecution`, and the events and the page do not change. They name no file or function that UI stage 6 changes.
- The requirements are read as "How the requirements are read" in the design says.

**How the build works.**

- Files are created and changed with the editor tools (Write, Edit), with the texts of the design, copied as they are. Where the design gives a sketch ("may differ in form, not in behavior"), the task says what must hold.
- Shell commands use literal absolute paths, no `cd`, no shell variables and no globs, one purpose per call. npm runs with `--prefix`, git with `-C`, make with `-C`, uv with `--directory`. `<repo>` stands for `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced`, written in full in every command; `<scratch>` stands for the session's scratch folder, outside the repository, written as its literal path. A command with an environment-variable prefix is not used; the tests set what they need with `monkeypatch`.
- Installs: only `uv lock`, `make backend-setup` (into `.venv/`) and `npm --prefix <repo>/src/ui install eventsource-parser@4.1.3` (into `src/ui/node_modules/`). No `--force`, no `--legacy-peer-deps`, no global install.
- No model call, no Docker or Weaviate command, no `.env`, no commit or push.
- The server's code is written test first: the test, run and seen to fail for the missing code, then the code, run and seen to pass. Each note records both results.
- A check that fails, and every stop of the design's "Error handling", stops the task: the build reports the command and its output, and goes on only on the engineer's word.
- Each finished task is marked `[x]` with a dated note of what was run and seen.

## Tasks

- [ ] 1. Record the state before the build
  - [ ] 1.1 Run `uv --directory <repo> run pytest` and record its result line. When it fails, stop: the failure is outside this stage.
    _Requirements: 13.4_
  - [ ] 1.2 Record `git -C <repo> rev-parse HEAD`, the base of the change set, and `git -C <repo> status --porcelain`. Expected, all untracked: the `STOP` files of `stage-1`, `stage-4`, `stage-6` to `stage-11`, `ui-stage-2-frontend-foundation`, `ui-stage-3-chat-on-a-stand-in` and `ui-stage-4-stage-log-on-a-stand-in`, and `.kiro/specs/store-in-each-chunk-the/`; and this spec's own files. Any other entry is reported before task 2.
    _Requirements: 13.1, 13.5_
  - [ ] 1.3 Run `make -C <repo> build` and record its exit code and warnings; the chunk-size warning is expected.
    _Requirements: 11.3_
  - [ ] 1.4 Record `node --version`, `npm --version`, `du -sh <repo>/.venv`, `du -sh <repo>/src/ui/node_modules`, and `uv --directory <repo> pip list`, the installed packages before the build.
    _Requirements: 11.6, non-functional 1_

- [ ] 2. The extra, the entry point and the commands (design, "`pyproject.toml`", "`Makefile`", F2, F7, F8)
  - [ ] 2.1 In `pyproject.toml`, add `[project.optional-dependencies]` with `server = ["fastapi[standard-no-fastapi-cloud-cli]>=0.165.2"]`, add `[tool.fastapi]` with `entrypoint = "rag_advanced.server.main:app"`, and append ` --ignore=tests/server` to `addopts`, with the design's text. Nothing else in the file changes. Run `uv --directory <repo> lock`. Check in `uv.lock`: `fastapi` 0.165.2 and `uvicorn` 0.55.0 under the extra `server`, and no `fastapi-cloud-cli` or `sentry-sdk`. Other versions, or a failure, stop the build (design, "Error handling" 1).
    _Requirements: 1.2, 10.1, 10.2, 11.5_
  - [ ] 2.2 In the `Makefile`, add the head comment's lines and the server's section with the design's text: `BACKEND_HOST`, `BACKEND_PORT`, `backend-setup`, `backend-installed`, `dev-backend` and `test-backend`. The recipes of `setup`, `ui-setup`, `dev` and `build` do not change.
    _Requirements: 11.3, 11.4, 11.6, 11.7_
  - [ ] 2.3 Check V11, before the install: run `make -C <repo> dev-backend`, then `make -C <repo> test-backend`. Each exits with a code other than 0 and prints "The server's packages are not installed: run make backend-setup."; `uv --directory <repo> pip list` is the list of 1.4.
    _Requirements: 11.6_
  - [ ] 2.4 Run `make -C <repo> backend-setup`; it exits with 0. Run `uv --directory <repo> run --no-sync fastapi dev --help` and quote its lines for `--host` and `--port`. When either is missing, stop (design, "Error handling" 2).
    _Requirements: 10.1, 11.4, 11.6_
  - [ ] 2.5 Run `uv --directory <repo> run pytest`; its result line is that of 1.1. Otherwise stop (design, "Error handling" 3).
    _Requirements: 11.5, 13.4_

- [ ] 3. The contract and the boundary (design, "`server/query/schemas.py`", "`server/query/query_execution.py`")
  - [ ] 3.1 Create `src/rag_advanced/server/__init__.py` with the docstring `"""The HTTP server of the page: FastAPI with GET /health and POST /api/query, installed with the extra server."""`, and `src/rag_advanced/server/query/__init__.py` with `"""The query endpoint of the server: its contract, its transport and its query execution."""`.
    _Requirements: 1.1_
  - [ ] 3.2 Create `src/rag_advanced/server/query/schemas.py`: the design's docstring of the contract, then `QueryRequestBody`, `QueryRefusal`, the five event models, `QueryRunEvent` and `QueryStreamEvent`, with the design's text and the imports they need.
    _Requirements: 3.1, 3.2, 3.5, 4.1, 4.2, 4.5 to 4.7, 12.2_
  - [ ] 3.3 Create `src/rag_advanced/server/query/query_execution.py` with `QueryExecution` and its docstrings, as the design gives them.
    _Requirements: 6.1, 6.4, 12.4_

- [ ] 4. The sample run, test first (design, "`server/query/sample_query_execution.py`", "`tests/server/`")
  - [ ] 4.1 Create `tests/server/query/test_sample_query_execution.py` with the design's four tests. The waits are recorded by replacing `sample_query_execution.sleep` with `monkeypatch`, so no test waits. The tests state the expected note, stage names, durations, answer body and sources, and the first line for a question with Markdown characters and a line break. Run `uv --directory <repo> run --no-sync pytest <repo>/tests/server/query/test_sample_query_execution.py`; it fails because the module does not exist. Record the failure.
    _Requirements: 5.1 to 5.6_
  - [ ] 4.2 Create `src/rag_advanced/server/query/sample_query_execution.py`: the design's docstring, `SampleRun`, `SAMPLE_RUN`, `SampleQueryExecution`, `demonstration_line` and `literal_markdown`, with `from asyncio import sleep`. Run the tests of 4.1; they pass.
    _Requirements: 5.1 to 5.8, 6.2, 12.4_
  - [ ] 4.3 Check V2: the note, the six stages with their durations, the lines of the answer's body and its sources in `SAMPLE_RUN` equal `SAMPLE_RUN` of `git -C <repo> show a977245:src/ui/src/query/query-stand-in.ts`, lines 15 to 35, line for line. Quote both.
    _Requirements: 5.1, 5.3, 5.4_

- [ ] 5. The endpoint and the application, test first (design, "`server/query/router.py`", "`server/main.py`", "`tests/server/`")
  - [ ] 5.1 Create `tests/server/test_server_main.py` and `tests/server/query/test_query_router.py` with the design's tests. Each test removes `OPENAI_API_KEY` with `monkeypatch.delenv(..., raising=False)` and uses `with TestClient(app) as client`, so the lifespan reads the repository's `settings.toml`. The stream is read with `client.stream("POST", "/api/query", json=…)` and `iter_lines()`, and each `data:` line parsed as JSON. The test doubles are `FailingQueryExecution` (raises after its start) and `FailingBeforeStartQueryExecution`, set through `app.dependency_overrides[query_execution]` and reset after each test. The refusal test expects, for an unknown access level and a blank question, the lines of `check_query_request` ("access denied: access level 'guest' is not one of employee, manager"; "invalid request: 'question' must be a text that is not empty"), and the design's schema lines for the others. The live test runs `uvicorn.Server` in a thread on a free port of `127.0.0.1` and stops it at the end. Run `uv --directory <repo> run --no-sync pytest <repo>/tests/server`; the new tests fail because `main.py` and `router.py` do not exist. Record the failure.
    _Requirements: 1.3, 1.5, 2, 3, 4.1 to 4.4, 6.3, 8.4, 8.8_
  - [ ] 5.2 Create `src/rag_advanced/server/query/router.py` (its docstring, `router`, `RUN_FAILED_MESSAGE`, `query_execution`, `checked_query_request`, `_schema_refusal_line`, `stream_query`, and a module logger) and `src/rag_advanced/server/main.py` (its docstring, `lifespan`, `app`, `HealthStatus`, `health`), with the design's text.
    _Requirements: 1.1, 1.3 to 1.6, 2, 3, 4, 6.1, 6.2, 8.4, 8.8, 12.4_
  - [ ] 5.3 Run `make -C <repo> test-backend` (V1). Every test passes; quote the result line and the results of V3, V4 and V5, the live test's measured arrival times among them. When the live test fails on timing, run it once more; a second failure stops the build with the measured times, and the tolerance is not widened (design, "Error handling" 4).
    _Requirements: 3, 4.2, 4.3, 5.2, 6.3, 8.4, 8.8, 11.5_
  - [ ] 5.4 Run `uv --directory <repo> run pytest` and `uv --directory <repo> run pytest --collect-only -q` (V6): the result line of 1.1, and no test of `tests/server/` in the collection.
    _Requirements: 11.5, 13.4_

- [ ] 6. The running server (design, V7 to V11)
  - [ ] 6.1 Start `make -C <repo> dev-backend` in the background and record its first lines, among them the folder it watches for reloads. Run `lsof -nP -iTCP:9300 -sTCP:LISTEN` and `curl -i http://127.0.0.1:9300/health` (V9): `127.0.0.1:9300` only; status 200, `{"status":"ok"}`.
    _Requirements: 1.4, 2, 11.4_
  - [ ] 6.2 Run `curl -s http://127.0.0.1:9300/openapi.json` and `curl -s http://127.0.0.1:9300/docs` (V10): the paths `/health` and `/api/query`, the schemas `QueryRequestBody`, `QueryRefusal`, `StartEvent`, `NoteEvent`, `StageEvent`, `AnswerEvent` and `ErrorEvent`; Swagger UI's page. When a schema is missing, stop (design, "Error handling" 5).
    _Requirements: 1.5_
  - [ ] 6.3 Run `make -C <repo> dev-backend` a second time while the first runs (V11): it exits with an error naming the taken port.
    _Requirements: 11.4_
  - [ ] 6.4 The searches V7 and V8 with `grep -rn` on `<repo>/src/rag_advanced/server`: none of V7's names; in `router.py`, no step name, `sleep` or `SAMPLE_RUN`; the note and the answer's body only in `sample_query_execution.py`.
    _Requirements: 1.3, 1.6, 5.7, 5.8, 6.2, 6.5_

- [ ] 7. The page on the server (design, "`src/ui/…`")
  - [ ] 7.1 Run `npm --prefix <repo>/src/ui install eventsource-parser@4.1.3`. Check: `package.json` gains `"eventsource-parser": "4.1.3"` in `dependencies` and nothing else; `git -C <repo> diff --stat -- src/ui/package-lock.json` changes only for it; `npm --prefix <repo>/src/ui ls --all` exits with 0. Otherwise stop (design, "Error handling" 6).
    _Requirements: 10.3, 10.4, 10.5_
  - [ ] 7.2 In `src/ui/vite.config.ts`, add the `proxy` line and its comment to `server`, with the design's text. Nothing else changes.
    _Requirements: 11.1, 11.2_
  - [ ] 7.3 In `src/ui/src/query/query-contract.ts`, add the report `{ readonly kind: 'failure' }` to `QueryRunReport`, with its comment, and change the head comment as the design says. Nothing else changes.
    _Requirements: 8.3, 8.5_
  - [ ] 7.4 Create `src/ui/src/query/query-server-client.ts` with the design's head comment and `answerQuery`. What must hold: one `fetch` to `/api/query` with `{question, access_level}`; the body read with `getReader`, `TextDecoder` and `createParser`; each event passed on by its `type` with no check of content or order; data that is not JSON and an unknown `type` passed over; the end reported on `answer`, then the answer returned; a failure (an error status, an error event, a lost connection, a stream closed without the answer) reports `failure` only when a start was passed on, then throws `new Error` with the short message of the design's "Settled" item 7; a refusal's `detail` shown as it is; no retry, no timer, no abort signal.
    _Requirements: 7.1, 7.2, 7.7, 8.1 to 8.3, 8.5, 8.6, 8.8, 12.4_
  - [ ] 7.5 In `src/ui/src/runtime/query-runtime-provider.tsx`, change the import of `answerQuery` to `@/query/query-server-client` and the head comment as the design says. `run` and `answerParts` do not change.
    _Requirements: 7.3, 7.4, 12.4_
  - [ ] 7.6 In `src/ui/src/runtime/stage-log-state.ts`, replace `ended: boolean` with `end: StageLogRunEnd | null`, add `StageLogRunEnd`, handle `failure` in `runWithReport`, count 1 line for an end of either kind in `runLineCount`, and update the head comment's last sentence to say the reports come from the server client.
    _Requirements: 8.5, 9.4_
  - [ ] 7.7 In `src/ui/src/components/stage-log.tsx`, replace the end line with the design's two lines. Nothing else changes.
    _Requirements: 8.5, 9.3_
  - [ ] 7.8 Run `make -C <repo> build`; it exits with 0, with the chunk-size warning only. Otherwise stop (design, "Error handling" 6).
    _Requirements: 11.3_

- [ ] 8. The stream through the proxy, then the stand-in removed (design, V12)
  - [ ] 8.1 With `make dev-backend` still running, start `make -C <repo> dev` in the background. Run `lsof -nP -iTCP:5173 -sTCP:LISTEN`: `127.0.0.1:5173`.
    _Requirements: 11.2, 11.3_
  - [ ] 8.2 Write `<scratch>/read_stream_through_proxy.py`, which posts `{"question": "How do promotions work?", "access_level": "employee"}` to `http://127.0.0.1:5173/api/query` with HTTPX, reads the stream, and prints each event's `type` with the seconds since the request. Run `uv --directory <repo> run --no-sync python <scratch>/read_stream_through_proxy.py`: the nine events through the proxy, the stages apart in time as in V5. Then find the server's process with `lsof -nP -iTCP:9300 -sTCP:LISTEN` and run `lsof -nP -a -p <pid> -iTCP` with its literal number: no connection to port 8080 or 50051.
    _Requirements: 1.3, 4.3, 7.1, 11.1_
  - [ ] 8.3 Delete `<repo>/src/ui/src/query/query-stand-in.ts` with `rm`, in a call of its own. Run `make -C <repo> build`; it exits with 0.
    _Requirements: 7.6, 11.3_

- [ ] 9. The searches and the cap (design, V14 to V18, V22)
  - [ ] 9.1 V14 and V15 with `grep -rn` on `<repo>/src/ui/src`: no `query-stand-in`, no step name, no `Demonstration run`, `Severance` or `handbook/`; `setTimeout` only in `hooks/use-copy-to-clipboard.ts`, no `setInterval`; one `fetch(`, in `query/query-server-client.ts`; no `EventSource`, `WebSocket`, `sendBeacon`, `http://` or `https://`; `query-server-client` imported by the runtime module only.
    _Requirements: 5.7, 7.1, 7.3, 7.6, 7.7_
  - [ ] 9.2 V16 and V17: quote `git -C <repo> diff -- src/ui/src/components/stage-log.tsx src/ui/src/runtime/stage-log-state.ts src/ui/src/query/query-contract.ts src/ui/src/runtime/query-runtime-provider.tsx`; it holds only the failure, the import and the comments. Search the modules of this stage for colour literals and colour classes of Tailwind's palette: none.
    _Requirements: 9.2 to 9.4_
  - [ ] 9.3 V22: quote the server client's lines for an error status with a refusal body and for an error event, and read them against Requirements 8.1 to 8.3 and 8.6: a 422 shows its `detail` and reports no failure; an error event after the start reports the failure, then throws its `message`; nothing is retried, and no sample answer is returned.
    _Requirements: 8.1 to 8.3, 8.6_
  - [ ] 9.4 V18: write `<scratch>/check_stage_log_cap.mjs`, which imports `<repo>/src/ui/src/runtime/stage-log-state.ts` by its absolute path and feeds `stageLogReducer` the reports of 90 runs, one by one: each run a start, a note, then six steps and an end, except every third run, which gets two steps and a failure. After every report it checks at most 500 lines and whole runs only. At the end it checks `startCount` 90, the runs 26 to 90 kept, each number once, 22 of them failed, and 497 lines. Run it with `node`; quote its output. When Node cannot run it, or it finds another result, stop and report; no other check takes its place.
    _Requirements: 8.5, 9.1, 9.4_
    Note, at the writing of the tasks: the design's V18 names 60 runs; with every third failed after two steps, 60 runs hold 460 lines and never reach the cap, so the task uses 90 runs (690 lines).

- [ ] 10. The documents (design, "`docs/PROJECT_MAP.md`", "`README.md`")
  - [ ] 10.1 Update `docs/PROJECT_MAP.md`: the tree and the rows the design lists. Every statement about UI stage 6 is the result only.
    _Requirements: 12.1, 12.6_
  - [ ] 10.2 Update `README.md`, "Development": the prerequisites, the three new rows and the changed row of `make dev`, and the paragraph after the table, as the design lists them.
    _Requirements: 12.3_
  - [ ] 10.3 V21: quote the new and changed rows of the map, the lines of `README.md`, the contract's docstring and the head comments of the server's modules, the server client and the runtime module. Search them for a statement about UI stage 6 other than the result: none.
    _Requirements: 12.1 to 12.4, 12.6_

- [ ] 11. The change set and the final checks
  - [ ] 11.1 V19: `git -C <repo> status --porcelain` against 1.2: the change set of Requirement 13.1, with `src/ui/src/query/query-stand-in.ts` deleted, and apart from it the untracked files of 1.2; no generated file. `.gitignore` is unchanged unless a generated file shows; then stop and report it.
    _Requirements: 11.8, 13.1, 13.2, 13.5_
  - [ ] 11.2 Run `uv --directory <repo> run pytest` (the result line of 1.1), `make -C <repo> test-backend`, `make -C <repo> build` and `npm --prefix <repo>/src/ui ls --all`; record each result.
    _Requirements: 10.3, 11.3, 11.5, 13.4_
  - [ ] 11.3 Record `du -sh <repo>/.venv` and `du -sh <repo>/src/ui/node_modules` against 1.4.
    _Requirements: non-functional 1_

- [ ] 12. The engineer's browser check (design, V20)
  - [ ] 12.1 With `make dev-backend` and `make dev` running in the background, send the engineer the design's lines 1 to 8 of V20 as they are, and ask them to open `http://127.0.0.1:5173`. Record the engineer's answer for each line.
    _Requirements: 14.2_
  - [ ] 12.2 Stop the background `make dev-backend`; check with `lsof -nP -iTCP:9300 -sTCP:LISTEN` that nothing listens. Send lines 9 to 12 as they are; for line 10 the engineer runs `make dev-backend` in a terminal of their own. Record each answer.
    _Requirements: 8.1 to 8.6, 14.2_
  - [ ] 12.3 When the engineer reports a line as failed, report the line and its cause and change nothing until the engineer decides (design, "Error handling" 8). The report claims no line that the engineer did not report.
    _Requirements: 14.2_

- [ ] 13. The report
  - [ ] 13.1 Write the final report by "Required report" of the Implementation Agent Rules: the outcome; one line per new owner (`schemas.py`, `QueryExecution`, `SampleQueryExecution`, the router, `main.py`, the server client); the verification commands and results of tasks 1 to 12; every file written, changed or removed by its full path, with the scratch scripts listed apart; and the problems outside this stage, without fixing them: in `docs/UI_BRIEF.md`, section 4.3 (the two modules of the boundary), section 4.4 (`fastapi[standard]`), section 9 ("UI stage 5 is next") and OQ-2 (resolved), each with its line and a proposed wording; the stage document's item "Invalid response data or an invalid event sequence", which the engineer's rule answers; the chunk-size warning of `make build`; the limit of a hung server; and what the console showed in V20.
    _Requirements: 12.5, 14.3_
