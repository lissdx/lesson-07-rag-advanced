# Tasks: Stage 1, Setup

The tasks build [`design.md`](design.md) in order; each task starts when the one before it is done. Every task follows `CLAUDE.md` and `src/CLAUDE.md` (names, the Implementation Agent Rules, the required report). In every task:

- No call to OpenAI or any other model.
- `.env` is never read, printed, copied or written by the agent.
- No commit, push or merge until Yuri asks.
- A unit with tests gets its tests first: run them, see them fail for the missing code, then write the code until they pass.

The build runs in a Worktrunk worktree on the branch `stage-1-setup`. Every path below is relative to the worktree's root.

- [ ] 0. Prepare the worktree
  - Precondition: Yuri has committed `requirements.md`, `design.md` and `tasks.md` of this spec on `main`, so the worktree holds them.
  - From the repository, run `wt switch --create stage-1-setup --no-cd` and work in the path it prints.
  - Check that `.kiro/specs/stage-1-setup-of-docshomework_briefmd/design.md` is there and that `git status --short` is clean.
  - _Requirements: none (place of the work)_

- [ ] 1. Build the settings module
  - Run the `settings-from-toml` skill, **Create**, on `settings.toml` as it is. It copies its template to `src/rag_advanced/settings.py` and `tests/test_settings.py`, writes a model for every table and key, and adds `pydantic` and `python-dotenv` with `uv add`.
  - Where the skill asks for a type that `settings.toml` does not settle (for example `planner_max_subjects`, `"all"` or a number), ask Yuri; do not choose.
  - Check that `settings.weaviate` has `host: str`, `http_port: int`, `grpc_port: int` and `collection: str`.
  - Verify: `uv run pytest` passes.
  - _Requirements: 1.1, 1.2, 1.4_

- [ ] 2. Add `weaviate-client`
  - Run `uv add weaviate-client`; `pyproject.toml` gets `weaviate-client>=4.25.1` and `uv.lock` locks 4.25.1 or a later 4.x.
  - Verify: `uv pip show weaviate-client` shows the locked version; `uv run pytest` passes.
  - _Requirements: 2.9_

- [ ] 3. Write the collection definition and its comparison
  - [ ] 3.1 Write `tests/db/test_collection_definition.py` with the cases of design "Testing": `compare_collection` returns `missing` for `None` and `matching` for `CHUNK_COLLECTION_DEFINITION` itself; one changed item at a time (a missing property, an extra property, a changed `data_type`, `tokenization`, `filterable`, `searchable`, `range_filterable`, a missing vector, a changed `distance`) returns `differing` with exactly that one line; several differences come in the definition's order, then the extra names alphabetically; `message` for each kind. Run them and see them fail.
    - _Requirements: 2.7, 3.1, 8.1, 8.2_
  - [ ] 3.2 Write `src/rag_advanced/db/__init__.py` (a docstring only) and `src/rag_advanced/db/collection_definition.py`: `PropertyDefinition`, `VectorDefinition`, `CollectionDefinition`, `CollectionStateKind`, `CollectionState` with `message`, `CHUNK_COLLECTION_DEFINITION` with the six properties and the vector of the design's tables, and `compare_collection`. No import of `weaviate-client`.
    - Verify: `uv run pytest` passes.
    - _Requirements: 2.5, 2.7, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

- [ ] 4. Write `ChunkDatabase`
  - Write `src/rag_advanced/db/chunk_database.py`: `DatabaseUnavailableError` and `ChunkDatabase` with `__init__(weaviate_settings)`, `__enter__`, `__exit__`, `check_collection`, `create_collection` and `delete_collection`, as design "`src/rag_advanced/db/chunk_database.py`" says.
  - This stage has no test of it (Requirement 8.3); task 10 shows it on the real Weaviate.
  - Verify: searching `src/` and `tests/` for `import weaviate` and `from weaviate` finds only `chunk_database.py`; no public method or attribute returns a `weaviate` object; `uv run pytest` passes.
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.8_

- [ ] 5. Write the command `migrate`
  - [ ] 5.1 Write `tests/migrate/test_migrate_main.py` with `StubChunkDatabase` (given a `CollectionState`; records `log`) and `UnavailableChunkDatabase` (given the protocol it fails on): one test per row of the design's `migrate_collection` table (exit code, output, `log`), and `main` for Weaviate not answering and for `settings.toml` missing and broken in `tmp_path` (`monkeypatch.chdir`). Run them and see them fail.
    - _Requirements: 8.1, 8.2, 8.4_
  - [ ] 5.2 Write `src/rag_advanced/migrate/__init__.py` (a docstring only) and `src/rag_advanced/migrate/main.py` with `main` and `migrate_collection`, and add `migrate = "rag_advanced.migrate.main:main"` under `[project.scripts]` in `pyproject.toml`.
    - Verify: `uv run pytest` passes; `uv run migrate --help` shows `--recreate`.
    - _Requirements: 1.2, 1.3, 2.6, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8_

- [ ] 6. Write the command `doctor`
  - [ ] 6.1 Write `tests/doctor/test_doctor_main.py`. Each test runs in a `tmp_path` that holds a copy of the repository's `settings.toml` and a `.env.example` naming `OPENAI_API_KEY`, sets or removes the variable with `monkeypatch`, and replaces `ChunkDatabase` with a stub. Cases: every check `ok` gives `ready` and 0; `settings` failing (no `settings.toml`, a broken one); `secrets` failing (unset, empty); `weaviate-rest` failing; `weaviate-grpc` failing; `collection` `missing` and `differing`. Each checks its `FAIL` line, the `skipped` lines that depend on it, `not ready` and 1, and that no secret value appears in the output. Run them and see them fail.
    - _Requirements: 8.1, 8.2, 8.4_
  - [ ] 6.2 Write `src/rag_advanced/doctor/__init__.py` (a docstring only) and `src/rag_advanced/doctor/main.py` with `CheckOutcome`, `CheckResult`, `run_checks`, `format_report` and `main`, and add `doctor = "rag_advanced.doctor.main:main"` under `[project.scripts]`.
    - Verify: `uv run pytest` passes.
    - _Requirements: 1.2, 1.3, 2.6, 2.7, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6_

- [ ] 7. Write `scripts/weaviate-ready.sh`
  - Write the script of design "`scripts/weaviate-ready.sh`" and make it executable (`chmod +x scripts/weaviate-ready.sh`).
  - Verify, with Weaviate stopped (`docker compose -f devenv/docker/compose.yaml down`): the script fails after about 10 seconds, names `http://127.0.0.1:8080/v1/.well-known/ready` and the log command, and exits 1. Then with Weaviate started (`docker compose -f devenv/docker/compose.yaml up -d`): it prints that Weaviate is ready and exits 0.
  - _Requirements: 6.4, 6.10_

- [ ] 8. Write the `Makefile`
  - Write the `Makefile` of design "`Makefile`" (recipe lines start with a tab).
  - Verify: `make -n setup` lists the five steps in order; `make -n weaviate-down` shows `down` without `-v`; no target contains `--recreate`.
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8_

- [ ] 9. Update the documentation
  - `docs/PROJECT_MAP.md`: add `db/collection_definition.py`, `db/chunk_database.py`, `migrate/main.py`, `doctor/main.py`, `tests/db/`, `tests/migrate/` and `tests/doctor/` to the tree; add rows for `src/rag_advanced/migrate/` and `src/rag_advanced/doctor/`; remove `Makefile`, `scripts/`, `settings.py` and `db/` from "Decided but not yet created".
  - `README.md`, "Development": the prerequisites (uv, make, curl, Docker with Compose v2 running), copying `.env.example` to `.env`, `make setup`, `make doctor` and `make weaviate-down`, in place of the two `docker compose` rows.
  - _Requirements: 9.1, 9.2_

- [ ] 10. Check the stage on the real Weaviate
  - Precondition: Yuri has created `.env` in the worktree from `.env.example`. The agent checks only that the file exists (`test -f .env`) and asks Yuri when it does not.
  - Run `uv run pytest` with Weaviate stopped: it passes.
  - Run `make setup`: `migrate` reports `created collection NovaOpsChunk` (or that it matches), and the doctor ends with `ready`, exit 0. When `migrate` reports `differing`, stop and report it to Yuri; never run `migrate --recreate`.
  - Run `make setup` again: `migrate` reports that the collection matches and nothing is done, and the doctor ends with `ready`.
  - Run `make weaviate-down`, then `make doctor`: `weaviate-rest` fails, `weaviate-grpc` and `collection` are `skipped`, `not ready`, exit 1. Run `make weaviate-up` and `make weaviate-ready` to bring Weaviate back.
  - Check that nothing in `src/` imports `openai`.
  - _Requirements: 4.1, 4.2, 5.2, 5.3, 6.9, 7.1, 7.2, 8.1, 8.3_

- [ ] 11. Write the required report
  - The report of `src/CLAUDE.md`: what changed, one line per new module with its responsibility and consumers (`collection_definition.py`, `chunk_database.py`, `migrate/main.py`, `doctor/main.py`, `scripts/weaviate-ready.sh`), the commands run in tasks 1 to 10 with what each showed, the checks not run (the fresh clone of task 12), problems outside the task, and open decisions.
  - _Requirements: all_

- [ ] 12. Check a fresh clone (Yuri)
  - After Yuri commits the branch: clone it into a new folder, copy `.env` there, and run `make setup` from its root; it ends with the doctor's `ready` and exit 0.
  - The agent does not run this task: it needs a commit and a copy of `.env`, which only Yuri makes.
  - _Requirements: 7.1_
