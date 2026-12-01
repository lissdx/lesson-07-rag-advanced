"""Tests of the settings module."""

import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from PACKAGE.settings import (  # PACKAGE: the project's package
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
        # One entry per table of settings.toml.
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
