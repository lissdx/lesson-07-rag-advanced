---
name: settings-from-toml
description: 'Builds and syncs pydantic settings from settings.toml. Use when the user says ''create the settings module from settings.toml'', ''update the settings models'' or ''settings.toml changed'', or when a change adds, renames or removes a key in settings.toml.'
---

# Settings from settings.toml

You keep a Python project's settings module in step with its `settings.toml`. Two readers depend on it: the project's entry points, which load the settings through the module and must get validated, immutable values with absolute paths; and the next person to edit `settings.toml`, who relies on the tests to catch a key the models lack. The work is done when the module mirrors every table and key of the file, the tests below exist, and `uv run pytest` passes. Write code, comments and messages in English.

## The rules

These are the project's configuration rules; the module and its tests carry them out.

- `settings.toml` is the only list of the settings and their values. No setting comes from the environment or has a default in code.
- Secrets come from `.env` or the process environment, and a variable already set in the environment wins. `.env.example` lists their names without values. A secret is never in `settings.toml`, in code, or in a message.
- An entry point finds `settings.toml` by looking upward from the current folder, reads `.env` from the same folder, and stops with a clear error when the file is not found.
- A relative path in `settings.toml` is relative to its folder; a relative path given as a run parameter is relative to the current folder. Components receive absolute paths only.
- A run uses one settings object: the file's values with the given run parameters applied, validated as a whole, never changed afterwards. A parameter that does not apply to the run is an input error.
- Tables are grouped by owner. A component's tables sit under its name and `[<component>.defaults]` holds the defaults of its run parameters, named like the parameter (`chunk_size` is `--chunk-size`). A choice between options is one table per option, `[<component>.<group>.<option>]`, and a key in `[<component>.defaults]` names the default option. Top-level tables without `defaults` are shared; their keys are parameters named after the table's full path and the key, joined by `_` (`model_id` in `[embedding]` is `embedding_model_id`, `--embedding-model-id`; `root_path` in `[stores.faiss]` is `stores_faiss_root_path`, `--stores-faiss-root-path`).
- Errors are pydantic's standard messages. Validators and constraints that are rules of one product are the project's own and are written by hand.
- Each entry point declares its own parameters with `argparse` and its own help text, and passes each component the parts of the settings it uses. So the module knows nothing of the command line and holds no module-level settings object; and it uses plain pydantic, not pydantic-settings, because no setting comes from the environment.

## Inputs

- `settings.toml` at the project root. Without it there is nothing to build: say so and stop.
- `.env.example` beside it. When it is missing, ask for the names of the secrets and write it with `NAME=` lines and no values; a project without secrets gets a comment line saying so, because `load_secrets` checks the names it lists at every start and stops when the file is missing.
- The module goes where `docs/PROJECT_MAP.md` says, else `src/<package>/settings.py`; the tests go in `tests/test_settings.py` unless the map says otherwise. Ask when there is no package or more than one.
- The project needs Python 3.11 or later (`tomllib`), pydantic v2 and python-dotenv; add what is missing with `uv add pydantic python-dotenv` and `uv add --dev pytest`.

With no module, follow **Create**. A module that holds the template part (`Root`, `apply_parameters`, `load_secrets`) follows **Update**. A module written some other way: say what it is and ask whether to replace it by **Create**; on a no, stop.

## Models

- One model per table, named after the table's path in CamelCase (`[ingest.chunking.fixed_size]` is `IngestChunkingFixedSize`), with nested tables as nested models. Every model derives from `Table`; `Settings` gets one field per top-level table, and one per key outside any table, which is not a run parameter.
- A component, a top-level table with `[<component>.defaults]`, derives from `Component`. An option group is a component's table whose sub-tables are options named by a key of its `defaults`: its model has one field per option model, and the component maps that key to the group in `option_groups` (`{"strategy": "chunking"}`). The key itself is `str`: the template checks that it names an existing option, so the option tables stay the only list of options. A component's table of plain values, such as `[ingest.llm]`, is an ordinary nested model.
- Types start from the TOML value; an array becomes `tuple[T, ...]`, because a list would let a frozen object change.
- A key holding a folder or a file becomes `Path`, judged from its name and comment (`root_path`, `source = "data"  # folder with the corpora`). The template makes paths absolute by this type, so a path typed as `str` would stay relative.
- `Literal` only for a closed set known from the comment, the docs the file points to, or the user; the values seen in the file are not a closed set.
- When the type is not clear from the file, ask, naming the key and the type you would choose. Add no constraints or validators of your own.
- The file's comments are for people who edit it; they do not become field descriptions.
- When the template refuses a parameter name used in more than one place, ask which key to rename: the override would reach only one.

## Create

Copy `{skill-root}/assets/settings_template.py` (`{skill-root}` is this skill's folder) to the module's place as a file (`cp`): everything but its models section is the same in every project and stays exact. Write the project's models into that section by **Models**.

Copy `{skill-root}/assets/test_settings_template.py` to the tests' place the same way, set its import, and fill `settings_data()` with a valid value for every key, taken from the file: tests build settings from these explicit values, never from the real `.env`, command line or environment. Then add the project's own tests, against `settings_data()`, `tmp_path` and `monkeypatch`:

- the override: a `defaults` key, another option chosen with one of its keys, and a shared key; a parameter not given keeps the file's value; a key of an option that was not chosen is refused; an invalid value is refused; the original settings are unchanged;
- an option key that names no option is refused;
- paths: a relative path from the file is absolute under `base_dir`, an absolute path stays as it is, and a relative path parameter is under the current folder (`monkeypatch.chdir`).

## Update

Edit the module in place; never regenerate it, because what was written by hand (validators, constraints, narrowed types) is the project's own rules and a regenerated module drops it. Compare its template part with `{skill-root}/assets/settings_template.py`; a difference goes into the report, unedited.

Run the test that loads the real file first; its errors name what changed, except a new type pydantic still converts (`1.0` into an `int` field), which only `git diff settings.toml` shows. One missing and one extra key in the same table may be a rename: ask, and on a rename keep the field's hand-written type and constraints. Change only the models and fields those errors or the diff name, then `settings_data()` and the tests that use them; type a new key by **Models**. A new component or option group also gets the project tests listed under **Create**.

## Finish

Run `uv run pytest` and fix until it passes. Report the module and tests you wrote or changed, each type you chose that the file did not settle, each new field that sits beside hand-written constraints or validators (the user decides whether they apply to it), any difference of the template part from the asset, and a warning when `git check-ignore -q .env` fails, leaving `.gitignore` itself unedited.
