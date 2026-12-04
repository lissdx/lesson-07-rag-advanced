"""Settings of the application, read from settings.toml.

settings.toml is the only list of the settings and their values: each of its
tables has a model below, and the tests fail when the two differ. Secrets
come from .env or the environment, never from settings.toml.

An entry point uses this module as

    settings = apply_parameters(load_settings(), "<component>", given)
    load_secrets(settings.base_dir)

and passes each component the parts of `settings` it uses.
"""

import os
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, ClassVar, Literal, Self, get_args, get_origin

from dotenv import dotenv_values, load_dotenv
from pydantic import BaseModel, ConfigDict, NonNegativeFloat, PositiveInt, model_validator

SETTINGS_FILE = "settings.toml"
ENV_FILE = ".env"
ENV_EXAMPLE_FILE = ".env.example"


class Table(BaseModel):
    """A table of settings.toml: immutable, with no unknown keys and no defaults."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class Component(Table):
    """The tables of one component, [<component>.*]; subclasses declare `defaults`.

    `option_groups` maps a key of `defaults` to the group whose option it
    names: {"strategy": "chunking"} for [<component>.chunking.<option>].
    """

    option_groups: ClassVar[Mapping[str, str]] = {}

    @model_validator(mode="after")
    def _defaults_name_existing_options(self) -> Self:
        for key, group in self.option_groups.items():
            option = getattr(self.defaults, key)
            options = type(getattr(self, group)).model_fields
            if option not in options:
                raise ValueError(
                    f"defaults.{key} names {option!r}, which is not an option of "
                    f"{group}: {', '.join(options)}"
                )
        return self


class Root(Table):
    """settings.toml as a whole, with the folder it was read from; Settings adds its tables."""

    base_dir: Path  # the folder of settings.toml, set by the loader

    @model_validator(mode="after")
    def _parameter_names_differ(self) -> Self:
        # apply_parameters puts a name in the first place it matches; a second place would be unreachable.
        shared = [name for name, _ in _shared_parameters(type(self))]
        clashes = {name for name in shared if shared.count(name) > 1}
        for field in type(self).model_fields.values():
            if _is_model(field.annotation) and issubclass(field.annotation, Component):
                seen = set(shared)
                for place in _parameter_places(field.annotation):
                    clashes |= seen & place
                    seen |= place
        if clashes:
            raise ValueError(f"parameter names used in more than one place: {', '.join(sorted(clashes))}")
        return self


# --- The models of settings.toml ------------------------------------------------
# The project's models, above Settings.


class IngestDefaults(Table):
    source: Path
    subjects_source: Path
    strategy: str
    tagging_sector: NonNegativeFloat  # by hand: 0 or more
    tagging_min_subjects: PositiveInt  # by hand: a count of 1 or more


class IngestChunkingFixedSize(Table):
    tokenizer: str
    chunk_size: int
    chunk_overlap: int


class IngestChunkingSentencePacking(Table):
    tokenizer: str
    chunk_size: int
    chunk_overlap: int
    min_sentences_per_chunk: int
    min_characters_per_sentence: int
    approximate: bool
    delim: tuple[str, ...]
    include_delim: str


class IngestChunking(Table):
    fixed_size: IngestChunkingFixedSize
    sentence_packing: IngestChunkingSentencePacking


class Ingest(Component):
    option_groups = {"strategy": "chunking"}

    defaults: IngestDefaults
    chunking: IngestChunking


class QueryDefaults(Table):
    search: Literal["vector", "hybrid"]
    rewriting: bool
    rewriting_max_queries: PositiveInt  # by hand: a count of 1 or more
    planner_max_subjects: Literal["all"] | PositiveInt
    planner_sector: NonNegativeFloat  # by hand: 0 or more
    planner_min_subjects: PositiveInt  # by hand: a count of 1 or more
    retrieve_n: PositiveInt  # by hand: a count of 1 or more
    top_k: PositiveInt  # by hand: a count of 1 or more

    @model_validator(mode="after")
    def _planner_min_subjects_not_above_planner_max_subjects(self) -> Self:
        # by hand: the planner fills up to the minimum, then cuts to the maximum; a minimum above it contradicts it.
        if self.planner_max_subjects != "all" and self.planner_min_subjects > self.planner_max_subjects:
            raise ValueError(
                f"planner_min_subjects ({self.planner_min_subjects}) is above "
                f"planner_max_subjects ({self.planner_max_subjects})"
            )
        return self


class QueryRewriting(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class QueryReranking(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class QueryAnswering(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class Query(Component):
    defaults: QueryDefaults
    rewriting: QueryRewriting
    reranking: QueryReranking
    answering: QueryAnswering


class EvalsDefaults(Table):
    questions: Path
    results: Path
    runs: PositiveInt  # by hand: a count of 1 or more


class EvalsFaithfulness(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class EvalsContextRelevance(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class EvalsCompleteness(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class EvalsRefusal(Table):
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class Evals(Component):
    defaults: EvalsDefaults
    faithfulness: EvalsFaithfulness
    context_relevance: EvalsContextRelevance
    completeness: EvalsCompleteness
    refusal: EvalsRefusal


class MigrateDefaults(Table):
    """[migrate.defaults] holds no key."""


class Migrate(Component):
    defaults: MigrateDefaults


class DoctorDefaults(Table):
    """[doctor.defaults] holds no key."""


class Doctor(Component):
    defaults: DoctorDefaults


class Access(Table):
    employee: tuple[str, ...]
    manager: tuple[str, ...]


class Embedding(Table):
    model: str


class WeaviateCollections(Table):
    chunks: str
    subjects: str


class Weaviate(Table):
    host: str
    http_port: int
    grpc_port: int
    collections: WeaviateCollections


class Settings(Root):
    """settings.toml as a whole."""

    ingest: Ingest
    query: Query
    evals: Evals
    migrate: Migrate
    doctor: Doctor
    access: Access
    embedding: Embedding
    weaviate: Weaviate


# --- Loading: the same in every project -----------------------------------------


def find_settings_file(start: Path | None = None) -> Path:
    """Return the first settings.toml in `start` (default: the current folder) or above it."""
    folder = (start or Path.cwd()).resolve()
    for candidate in (folder, *folder.parents):
        path = candidate / SETTINGS_FILE
        if path.is_file():
            return path
    raise FileNotFoundError(f"{SETTINGS_FILE} was not found in {folder} or any folder above it")


def load_settings(start: Path | None = None) -> Settings:
    """Find settings.toml upward from `start` and build the settings from it."""
    path = find_settings_file(start)
    with path.open("rb") as file:
        data = tomllib.load(file)
    return build_settings(data, path.parent)


def build_settings(data: Mapping[str, Any], base_dir: Path) -> Settings:
    """Build settings from explicit values; relative paths become absolute under `base_dir`."""
    base_dir = Path(base_dir).absolute()
    return Settings.model_validate({**_absolute_paths(Settings, data, base_dir), "base_dir": base_dir})


def apply_parameters(settings: Settings, component: str, parameters: Mapping[str, Any]) -> Settings:
    """Return new settings with run parameters of `component` applied, validated as a whole.

    `parameters` holds only the parameters that were given; with argparse,
    `argument_default=argparse.SUPPRESS` leaves out the others. A parameter is
    a key of [<component>.defaults], a key of the chosen option's table, or a
    key of a shared table named after the table's full path and the key
    (`stores_faiss_root_path` for `root_path` in [stores.faiss]). Any other
    name is refused as an unknown key. A relative path among the parameters is
    relative to the current folder. The result is built anew rather than with
    `model_copy(update=...)`, which would skip validation.
    """
    data = settings.model_dump()
    defaults = data[component]["defaults"]
    defaults.update((name, value) for name, value in parameters.items() if name in defaults)
    # Validated first, so the options named by the defaults exist before their keys are placed.
    staged = _validated(data)
    data = staged.model_dump()
    owner = data[component]
    options = [
        owner[group][owner["defaults"][key]]
        for key, group in type(getattr(staged, component)).option_groups.items()
    ]
    shared = dict(_shared_parameters(Settings))
    for name, value in parameters.items():
        if name in owner["defaults"]:
            continue
        if name in shared:
            *tables, key = shared[name]
            table = data
            for part in tables:
                table = table[part]
            table[key] = value
            continue
        # A name found nowhere goes where pydantic refuses it as an unknown key.
        target = next((option for option in options if name in option), None)
        if target is None:
            target = options[0] if options else owner["defaults"]
        target[name] = value
    return _validated(data)


def load_secrets(base_dir: Path) -> None:
    """Load .env from `base_dir` and check that every secret named in .env.example is set.

    A variable already set in the environment is kept (python-dotenv's
    default). An unset or empty secret stops the start; only its name is
    shown, never a value.
    """
    example = base_dir / ENV_EXAMPLE_FILE
    if not example.is_file():
        raise FileNotFoundError(f"{example} was not found; it lists the names of the required secrets")
    load_dotenv(base_dir / ENV_FILE)
    missing = [name for name in dotenv_values(example) if not os.environ.get(name)]
    if missing:
        raise RuntimeError(
            f"Missing secrets: {', '.join(missing)}. Set them in {base_dir / ENV_FILE} or in the environment."
        )


def _validated(data: Mapping[str, Any]) -> Settings:
    """Validate `data`, taking a relative path in it as relative to the current folder."""
    return Settings.model_validate(_absolute_paths(Settings, data, Path.cwd()))


def _shared_parameters(root: type[BaseModel]) -> list[tuple[str, tuple[str, ...]]]:
    """List each key of a shared table as its parameter name and its path:
    ("stores_faiss_root_path", ("stores", "faiss", "root_path"))."""
    found: list[tuple[str, tuple[str, ...]]] = []

    def add(model: type[BaseModel], path: tuple[str, ...]) -> None:
        for key, field in model.model_fields.items():
            if _is_model(field.annotation):
                add(field.annotation, (*path, key))
            else:
                found.append(("_".join((*path, key)), (*path, key)))

    for name, field in root.model_fields.items():
        if _is_model(field.annotation) and not issubclass(field.annotation, Component):
            add(field.annotation, (name,))
    return found


def _parameter_places(component: type[Component]) -> list[set[str]]:
    """A component's parameter names by place: its defaults, then the keys of each option group."""
    places = [set(component.model_fields["defaults"].annotation.model_fields)]
    for group in component.option_groups.values():
        options = component.model_fields[group].annotation.model_fields.values()
        places.append({key for option in options for key in option.annotation.model_fields})
    return places


def _absolute_paths(model: type[BaseModel], data: Mapping[str, Any], base: Path) -> dict[str, Any]:
    """Return `data` with every relative path of a `Path` field made absolute under `base`."""
    fields = model.model_fields
    return {
        name: _absolute(fields[name].annotation, value, base) if name in fields else value
        for name, value in data.items()
    }


def _absolute(annotation: Any, value: Any, base: Path) -> Any:
    if annotation is Path and isinstance(value, str | Path):
        return base / value  # an absolute value stays as it is
    if _is_model(annotation) and isinstance(value, Mapping):
        return _absolute_paths(annotation, value, base)
    if get_origin(annotation) is tuple and isinstance(value, list | tuple):
        item = next(iter(get_args(annotation)), Any)
        return tuple(_absolute(item, element, base) for element in value)
    return value


def _is_model(annotation: Any) -> bool:
    return isinstance(annotation, type) and issubclass(annotation, BaseModel)
