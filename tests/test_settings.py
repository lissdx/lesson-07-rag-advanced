"""Tests of the settings module."""

import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from rag_advanced.settings import (
    Component,
    Root,
    Settings,
    Table,
    apply_parameters,
    build_settings,
    find_settings_file,
    load_secrets,
    load_settings,
)

SECRET = "SETTINGS_TEST_SECRET"


@pytest.fixture
def no_secret(monkeypatch):
    # Set before deleting, so monkeypatch also removes the value load_dotenv sets.
    monkeypatch.setenv(SECRET, "")
    monkeypatch.delenv(SECRET)


def settings_data() -> dict:
    """Explicit, valid values for every key of settings.toml."""
    return {
        "ingest": {
            "defaults": {
                "source": "data",
                "subjects_source": "data/subjects.json",
                "strategy": "fixed_size",
                "tagging_sector": 0.04,
                "tagging_min_subjects": 2,
            },
            "chunking": {
                "fixed_size": {"tokenizer": "word", "chunk_size": 250, "chunk_overlap": 50},
                "sentence_packing": {
                    "tokenizer": "character",
                    "chunk_size": 2048,
                    "chunk_overlap": 0,
                    "min_sentences_per_chunk": 1,
                    "min_characters_per_sentence": 12,
                    "approximate": False,
                    "delim": [". ", "! ", "? ", "\n"],
                    "include_delim": "prev",
                },
            },
        },
        "query": {
            "defaults": {
                "search": "vector",
                "rewriting": False,
                "rewriting_max_queries": 5,
                "planner_max_subjects": "all",
                "planner_sector": 0.04,
                "planner_min_subjects": 2,
                "retrieve_n": 10,
                "top_k": 3,
            },
            "rewriting": {
                "model": "gpt-6-luna",
                "reasoning_effort": "low",
                "instructions": "Return no more search queries than you are told.",
            },
            "reranking": {
                "model": "gpt-6-luna",
                "reasoning_effort": "medium",
                "instructions": "Use only ids from the list you are given.",
            },
            "answering": {
                "model": "gpt-6-luna",
                "reasoning_effort": "medium",
                "instructions": "Answer only from the documents given to you.",
            },
        },
        "evals": {
            "defaults": {"questions": "evals/eval_questions.jsonl", "results": "evals/results", "runs": 3},
            "faithfulness": {
                "model": "gpt-6.1-terra",
                "reasoning_effort": "medium",
                "instructions": "Split the answer into its claims.",
            },
            "context_relevance": {
                "model": "gpt-6.1-terra",
                "reasoning_effort": "medium",
                "instructions": "Give one verdict for every id.",
            },
            "completeness": {
                "model": "gpt-6.1-terra",
                "reasoning_effort": "medium",
                "instructions": "Say whether the answer states each key fact.",
            },
            "refusal": {
                "model": "gpt-6.1-terra",
                "reasoning_effort": "medium",
                "instructions": "Say whether the answer declines.",
            },
        },
        "migrate": {"defaults": {}},
        "doctor": {"defaults": {}},
        "access": {"employee": ["all"], "manager": ["all", "manager"]},
        "embedding": {"model": "text-embedding-3-large"},
        "weaviate": {
            "host": "127.0.0.1",
            "http_port": 8080,
            "grpc_port": 50051,
            "collections": {"chunks": "NovaOpsChunk", "subjects": "NovaOpsSubject"},
        },
    }


def first_table(data: dict) -> dict:
    return next(value for value in data.values() if isinstance(value, dict))


def test_real_settings_file_loads():
    # A key that no model has, or a field that the file lacks, fails here.
    settings = load_settings(Path(__file__).parent)
    assert isinstance(settings, Settings)
    assert settings.base_dir.is_absolute()


def test_explicit_values_build(tmp_path):
    assert build_settings(settings_data(), tmp_path).base_dir == tmp_path


def test_settings_are_frozen(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="frozen"):
        settings.base_dir = Path("elsewhere")


def test_unknown_key_is_refused(tmp_path):
    data = settings_data()
    first_table(data)["unknown_key"] = 1
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        build_settings(data, tmp_path)


def test_missing_key_is_refused(tmp_path):
    data = settings_data()
    table = first_table(data)
    del table[next(iter(table))]
    with pytest.raises(ValidationError, match="Field required"):
        build_settings(data, tmp_path)


def test_settings_file_is_found_upward(tmp_path):
    (tmp_path / "settings.toml").write_text("")
    start = tmp_path / "a" / "b"
    start.mkdir(parents=True)
    assert find_settings_file(start) == (tmp_path / "settings.toml").resolve()


def test_missing_settings_file_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="settings.toml was not found"):
        find_settings_file(tmp_path)


def test_missing_secret_is_an_error(tmp_path, no_secret):
    (tmp_path / ".env.example").write_text(f"{SECRET}=\n")
    with pytest.raises(RuntimeError, match=SECRET):
        load_secrets(tmp_path)


def test_secret_is_read_from_env_file(tmp_path, no_secret):
    (tmp_path / ".env.example").write_text(f"{SECRET}=\n")
    (tmp_path / ".env").write_text(f"{SECRET}=from-file\n")
    load_secrets(tmp_path)
    assert os.environ[SECRET] == "from-file"


def test_environment_wins_over_env_file(tmp_path, monkeypatch):
    monkeypatch.setenv(SECRET, "from-environment")
    (tmp_path / ".env.example").write_text(f"{SECRET}=\n")
    (tmp_path / ".env").write_text(f"{SECRET}=from-file\n")
    load_secrets(tmp_path)
    assert os.environ[SECRET] == "from-environment"


class _Fast(Table):
    size: int


class _Slow(Table):
    size: int


class _Modes(Table):
    fast: _Fast
    slow: _Slow


class _ToolDefaults(Table):
    mode: str
    size: int  # also a key of the options


class _Tool(Component):
    option_groups = {"mode": "modes"}
    defaults: _ToolDefaults
    modes: _Modes


class _Root(Root):
    tool: _Tool


class _PlainDefaults(Table):
    mode: str


class _PlainTool(Component):
    option_groups = {"mode": "modes"}
    defaults: _PlainDefaults
    modes: _Modes


class _PlainRoot(Root):
    tool: _PlainTool


MODES = {"fast": {"size": 2}, "slow": {"size": 3}}


def test_parameter_name_in_two_places_is_refused():
    data = {"base_dir": "/project", "tool": {"defaults": {"mode": "fast", "size": 1}, "modes": MODES}}
    with pytest.raises(ValidationError, match="parameter names used in more than one place: size"):
        _Root.model_validate(data)


def test_same_key_in_options_of_one_group_is_one_parameter():
    # Only the chosen option applies, so `size` in both options does not clash.
    _PlainRoot.model_validate({"base_dir": "/project", "tool": {"defaults": {"mode": "fast"}, "modes": MODES}})


# The project's own tests.


def test_apply_parameters_sets_a_defaults_key(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "query", {"top_k": 5})
    assert applied.query.defaults.top_k == 5


def test_apply_parameters_chooses_another_option_with_its_key(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "ingest", {"strategy": "sentence_packing", "min_sentences_per_chunk": 2})
    assert applied.ingest.defaults.strategy == "sentence_packing"
    assert applied.ingest.chunking.sentence_packing.min_sentences_per_chunk == 2


def test_apply_parameters_sets_a_shared_key(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "ingest", {"weaviate_http_port": 9090})
    assert applied.weaviate.http_port == 9090


def test_apply_parameters_keeps_a_parameter_not_given(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "query", {"top_k": 5})
    assert applied.query.defaults.retrieve_n == 10
    assert applied.weaviate.collections.chunks == "NovaOpsChunk"


def test_apply_parameters_refuses_a_key_of_an_option_not_chosen(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        apply_parameters(settings, "ingest", {"min_sentences_per_chunk": 2})


def test_apply_parameters_refuses_an_invalid_value(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError):
        apply_parameters(settings, "query", {"top_k": "many"})


def test_apply_parameters_leaves_the_original_settings_unchanged(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    apply_parameters(settings, "ingest", {"strategy": "sentence_packing", "weaviate_http_port": 9090})
    assert settings.ingest.defaults.strategy == "fixed_size"
    assert settings.weaviate.http_port == 8080


def test_build_settings_refuses_an_option_key_naming_no_option(tmp_path):
    data = settings_data()
    data["ingest"]["defaults"]["strategy"] = "semantic"
    with pytest.raises(ValidationError, match="not an option of chunking"):
        build_settings(data, tmp_path)


def test_build_settings_returns_a_relative_path_absolute_under_base_dir(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    assert settings.ingest.defaults.source == tmp_path / "data"
    assert settings.evals.defaults.questions == tmp_path / "evals" / "eval_questions.jsonl"


def test_build_settings_keeps_an_absolute_path(tmp_path):
    data = settings_data()
    data["evals"]["defaults"]["results"] = "/var/results"
    settings = build_settings(data, tmp_path)
    assert settings.evals.defaults.results == Path("/var/results")


@pytest.mark.parametrize("value", ["all", 1, 9])
def test_build_settings_accepts_planner_max_subjects(tmp_path, value):
    data = settings_data()
    # A minimum of 1, so that a maximum of 1 is accepted for its own sake.
    data["query"]["defaults"].update(planner_max_subjects=value, planner_min_subjects=1)
    assert build_settings(data, tmp_path).query.defaults.planner_max_subjects == value


@pytest.mark.parametrize("value", [0, -1, "some", 1.5])
def test_build_settings_refuses_planner_max_subjects(tmp_path, value):
    data = settings_data()
    data["query"]["defaults"]["planner_max_subjects"] = value
    with pytest.raises(ValidationError, match="planner_max_subjects"):
        build_settings(data, tmp_path)


@pytest.mark.parametrize("value", ["none", "low", "medium", "high", "xhigh", "max"])
def test_build_settings_accepts_reasoning_effort(tmp_path, value):
    data = settings_data()
    data["query"]["rewriting"]["reasoning_effort"] = value
    assert build_settings(data, tmp_path).query.rewriting.reasoning_effort == value


@pytest.mark.parametrize("value", ["minimal", "highest", ""])
def test_build_settings_refuses_reasoning_effort(tmp_path, value):
    data = settings_data()
    data["query"]["rewriting"]["reasoning_effort"] = value
    with pytest.raises(ValidationError, match="reasoning_effort"):
        build_settings(data, tmp_path)


@pytest.mark.parametrize("name", ["rewriting_max_queries", "planner_min_subjects", "retrieve_n", "top_k"])
def test_apply_parameters_refuses_a_query_count_below_one(tmp_path, name):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match=name):
        apply_parameters(settings, "query", {name: 0})


def test_real_settings_file_has_the_access_groups():
    settings = load_settings(Path(__file__).parent)
    assert settings.access.employee == ("all",)
    assert settings.access.manager == ("all", "manager")


def test_apply_parameters_sets_the_shared_embedding_model(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "query", {"embedding_model": "text-embedding-3-small"})
    assert applied.embedding.model == "text-embedding-3-small"


def test_apply_parameters_refuses_runs_below_one(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="runs"):
        apply_parameters(settings, "evals", {"runs": 0})


@pytest.mark.parametrize("component", ["migrate", "doctor", "ingest", "evals"])
def test_apply_parameters_sets_the_chunk_collection_for_a_component(tmp_path, component):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, component, {"weaviate_collections_chunks": "TestOtherChunk"})
    assert applied.weaviate.collections.chunks == "TestOtherChunk"
    assert applied.weaviate.collections.subjects == "NovaOpsSubject"
    assert settings.weaviate.collections.chunks == "NovaOpsChunk"


@pytest.mark.parametrize("component", ["migrate", "doctor"])
def test_apply_parameters_sets_the_subject_collection_for_a_component(tmp_path, component):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, component, {"weaviate_collections_subjects": "TestOtherSubject"})
    assert applied.weaviate.collections.subjects == "TestOtherSubject"
    assert applied.weaviate.collections.chunks == "NovaOpsChunk"
    assert settings.weaviate.collections.subjects == "NovaOpsSubject"


@pytest.mark.parametrize("component", ["migrate", "doctor", "ingest", "evals"])
def test_apply_parameters_refuses_the_old_weaviate_collection(tmp_path, component):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        apply_parameters(settings, component, {"weaviate_collection": "TestOtherChunk"})


def test_real_settings_file_has_the_collections_of_each_kind():
    settings = load_settings(Path(__file__).parent)
    assert settings.weaviate.collections.chunks == "NovaOpsChunk"
    assert settings.weaviate.collections.subjects == "NovaOpsSubject"


@pytest.mark.parametrize("component", ["migrate", "doctor"])
def test_apply_parameters_refuses_another_name_for_an_empty_component(tmp_path, component):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        apply_parameters(settings, component, {"top_k": 5})


def test_real_settings_file_has_the_eval_settings():
    settings = load_settings(Path(__file__).parent)
    assert settings.evals.defaults.runs == 3
    assert settings.evals.completeness.reasoning_effort == "medium"
    assert settings.evals.refusal.model == "gpt-6.1-terra"


def test_apply_parameters_returns_a_relative_path_parameter_under_the_current_folder(tmp_path, monkeypatch):
    settings = build_settings(settings_data(), tmp_path / "project")
    monkeypatch.chdir(tmp_path)
    applied = apply_parameters(settings, "ingest", {"source": "other"})
    assert applied.ingest.defaults.source == tmp_path / "other"


def test_real_settings_file_has_the_subject_file():
    settings = load_settings(Path(__file__).parent)
    assert settings.ingest.defaults.subjects_source == settings.base_dir / "data" / "subjects.json"


def test_apply_parameters_sets_the_subject_file_and_leaves_the_source(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "ingest", {"subjects_source": tmp_path / "other.json"})
    assert applied.ingest.defaults.subjects_source == tmp_path / "other.json"
    assert applied.ingest.defaults.source == tmp_path / "data"


def test_apply_parameters_sets_the_source_and_leaves_the_subject_file(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "ingest", {"source": tmp_path / "other"})
    assert applied.ingest.defaults.source == tmp_path / "other"
    assert applied.ingest.defaults.subjects_source == tmp_path / "data" / "subjects.json"


def test_apply_parameters_returns_a_relative_subject_file_under_the_current_folder(tmp_path, monkeypatch):
    settings = build_settings(settings_data(), tmp_path / "project")
    monkeypatch.chdir(tmp_path)
    applied = apply_parameters(settings, "ingest", {"subjects_source": "other.json"})
    assert applied.ingest.defaults.subjects_source == tmp_path / "other.json"


def test_real_settings_file_has_the_tagging_levers():
    settings = load_settings(Path(__file__).parent)
    assert settings.ingest.defaults.tagging_sector == 0.04
    assert settings.ingest.defaults.tagging_min_subjects == 2


def test_apply_parameters_sets_the_tagging_sector_and_leaves_the_minimum(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "ingest", {"tagging_sector": 0.1})
    assert applied.ingest.defaults.tagging_sector == 0.1
    assert applied.ingest.defaults.tagging_min_subjects == 2


def test_apply_parameters_sets_the_tagging_minimum_and_leaves_the_sector(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "ingest", {"tagging_min_subjects": 3})
    assert applied.ingest.defaults.tagging_min_subjects == 3
    assert applied.ingest.defaults.tagging_sector == 0.04


@pytest.mark.parametrize("value", [0, 0.0, 0.5])
def test_build_settings_accepts_a_tagging_sector_of_zero_or_more(tmp_path, value):
    data = settings_data()
    data["ingest"]["defaults"]["tagging_sector"] = value
    assert build_settings(data, tmp_path).ingest.defaults.tagging_sector == value


@pytest.mark.parametrize(("name", "value"), [("tagging_sector", -0.01), ("tagging_min_subjects", 0), ("tagging_min_subjects", 2.5)])
def test_apply_parameters_refuses_a_tagging_lever_out_of_range(tmp_path, name, value):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match=name):
        apply_parameters(settings, "ingest", {name: value})


def test_real_settings_file_has_the_planner_sector():
    settings = load_settings(Path(__file__).parent)
    assert settings.query.defaults.planner_sector == 0.04


def test_real_settings_file_has_no_llm_planner_and_no_subject_list():
    settings = load_settings(Path(__file__).parent)
    assert "planning" not in type(settings.query).model_fields
    assert "subjects" not in type(settings).model_fields


def test_apply_parameters_sets_the_planner_sector_and_leaves_the_other_query_keys(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "query", {"planner_sector": 0.06})
    assert applied.query.defaults.planner_sector == 0.06
    assert applied.query.defaults.planner_max_subjects == "all"
    assert applied.query.defaults.top_k == 3


@pytest.mark.parametrize("value", [0, 0.0, 0.5])
def test_build_settings_accepts_a_planner_sector_of_zero_or_more(tmp_path, value):
    data = settings_data()
    data["query"]["defaults"]["planner_sector"] = value
    assert build_settings(data, tmp_path).query.defaults.planner_sector == value


def test_apply_parameters_refuses_a_negative_planner_sector(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="planner_sector"):
        apply_parameters(settings, "query", {"planner_sector": -0.01})


def test_real_settings_file_has_the_planner_minimum():
    settings = load_settings(Path(__file__).parent)
    assert settings.query.defaults.planner_min_subjects == 2


def test_apply_parameters_sets_the_planner_minimum_and_leaves_the_other_query_keys(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    applied = apply_parameters(settings, "query", {"planner_min_subjects": 1})
    assert applied.query.defaults.planner_min_subjects == 1
    assert (applied.query.defaults.planner_max_subjects, applied.query.defaults.planner_sector) == ("all", 0.04)
    assert applied.query.defaults.top_k == 3


def test_apply_parameters_refuses_a_planner_minimum_that_is_not_a_whole_number(tmp_path):
    settings = build_settings(settings_data(), tmp_path)
    with pytest.raises(ValidationError, match="planner_min_subjects"):
        apply_parameters(settings, "query", {"planner_min_subjects": 1.5})


def test_build_settings_refuses_a_planner_minimum_above_a_numeric_planner_max_subjects(tmp_path):
    data = settings_data()
    data["query"]["defaults"].update(planner_max_subjects=2, planner_min_subjects=3)
    with pytest.raises(ValidationError, match=r"planner_min_subjects \(3\) is above planner_max_subjects \(2\)"):
        build_settings(data, tmp_path)


@pytest.mark.parametrize(
    ("planner_max_subjects", "parameters", "text"),
    [
        ("all", {"planner_max_subjects": 1}, r"planner_min_subjects \(2\) is above planner_max_subjects \(1\)"),
        (3, {"planner_min_subjects": 4}, r"planner_min_subjects \(4\) is above planner_max_subjects \(3\)"),
    ],
    ids=["maximum-given", "minimum-given"],
)
def test_apply_parameters_refuses_a_planner_minimum_above_planner_max_subjects(
    tmp_path, planner_max_subjects, parameters, text
):
    data = settings_data()
    data["query"]["defaults"]["planner_max_subjects"] = planner_max_subjects
    settings = build_settings(data, tmp_path)
    with pytest.raises(ValidationError, match=text):
        apply_parameters(settings, "query", parameters)


def test_build_settings_accepts_a_planner_minimum_equal_to_planner_max_subjects(tmp_path):
    data = settings_data()
    data["query"]["defaults"].update(planner_max_subjects=2, planner_min_subjects=2)
    defaults = build_settings(data, tmp_path).query.defaults
    assert (defaults.planner_min_subjects, defaults.planner_max_subjects) == (2, 2)


def test_build_settings_accepts_a_planner_minimum_above_the_subject_count_for_all(tmp_path):
    data = settings_data()
    data["query"]["defaults"].update(planner_max_subjects="all", planner_min_subjects=12)
    assert build_settings(data, tmp_path).query.defaults.planner_min_subjects == 12
