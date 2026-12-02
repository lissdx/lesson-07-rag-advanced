"""The command doctor: says whether the project is ready to run, and what to run when it is not.

    uv run doctor                                 # run by make setup and make doctor
    uv run doctor --weaviate-collection <name>    # checks another collection, such as an experiment's

It checks, in order: the settings, the secrets, Weaviate over REST and over
gRPC, and the chunk collection, by default the production collection that
`collection` of [weaviate] names. A check whose dependency did not pass is
skipped. It changes nothing, calls no model and never prints a secret's value.
"""

import argparse
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from pydantic import ValidationError

from rag_advanced.db.chunk_database import ChunkDatabase, DatabaseUnavailableError
from rag_advanced.db.collection_definition import CollectionState, CollectionStateKind
from rag_advanced.db.collection_hints import differing_collection_note, missing_collection_hint
from rag_advanced.settings import (
    ENV_EXAMPLE_FILE,
    SETTINGS_FILE,
    Weaviate,
    apply_parameters,
    load_secrets,
    load_settings,
)

RUN_WEAVIATE_UP = "Run: make weaviate-up"


class CheckOutcome(StrEnum):
    OK = "ok"
    FAIL = "FAIL"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class CheckResult:
    """One line of the report: the check, its outcome and a detail."""

    name: str
    outcome: CheckOutcome
    detail: str


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="doctor",
        description="Say whether the project is ready to run, and what to run when it is not.",
        argument_default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--weaviate-collection",
        help="the collection to check ([weaviate] collection); without it, the production collection",
    )
    results = run_checks(vars(parser.parse_args()))
    print(format_report(results))
    return 0 if _all_passed(results) else 1


def run_checks(given_parameters: Mapping[str, Any]) -> list[CheckResult]:
    """Run the checks in order; a check whose dependency did not pass is skipped, naming the check that failed."""
    try:
        file_settings = load_settings()
        settings = apply_parameters(file_settings, "doctor", given_parameters)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        return [
            CheckResult(
                "settings",
                CheckOutcome.FAIL,
                f"{error}\nWhen settings.toml was changed, run the settings-from-toml skill.",
            ),
            *_skipped(("secrets", "weaviate-rest", "weaviate-grpc", "collection"), "settings"),
        ]
    return [
        CheckResult("settings", CheckOutcome.OK, str(settings.base_dir / SETTINGS_FILE)),
        _check_secrets(settings.base_dir),
        *_check_weaviate(settings.weaviate, file_settings.weaviate.collection),
    ]


def format_report(results: list[CheckResult]) -> str:
    """One line per check, the lines of a detail indented under its first; then `ready` or `not ready`."""
    lines = []
    for result in results:
        first, *rest = result.detail.splitlines() or [""]
        lines.append(f"{result.name:<14}{result.outcome:<8}{first}".rstrip())
        lines.extend(f"{'':22}{line}" for line in rest)
    lines.append("ready" if _all_passed(results) else "not ready")
    return "\n".join(lines)


def _all_passed(results: list[CheckResult]) -> bool:
    return all(result.outcome is CheckOutcome.OK for result in results)


def _skipped(check_names: tuple[str, ...], failed_check_name: str) -> list[CheckResult]:
    return [CheckResult(name, CheckOutcome.SKIPPED, f"needs {failed_check_name}") for name in check_names]


def _check_secrets(base_dir: Path) -> CheckResult:
    try:
        load_secrets(base_dir)
    except (FileNotFoundError, RuntimeError) as error:
        return CheckResult("secrets", CheckOutcome.FAIL, f"{error}\nCopy .env.example to .env and fill it in.")
    # Only the names of .env.example: the file holds no values, and no value is ever shown.
    names = ", ".join(dotenv_values(base_dir / ENV_EXAMPLE_FILE))
    return CheckResult("secrets", CheckOutcome.OK, names)


def _check_weaviate(weaviate_settings: Weaviate, production_collection_name: str) -> list[CheckResult]:
    """The checks weaviate-rest, weaviate-grpc and collection; one opening of ChunkDatabase serves all three."""
    rest_address = f"{weaviate_settings.host}:{weaviate_settings.http_port}"
    grpc_address = f"{weaviate_settings.host}:{weaviate_settings.grpc_port}"
    try:
        with ChunkDatabase(weaviate_settings) as database:
            opened = [
                CheckResult("weaviate-rest", CheckOutcome.OK, rest_address),
                CheckResult("weaviate-grpc", CheckOutcome.OK, grpc_address),
            ]
            try:
                state = database.check_collection()
            except DatabaseUnavailableError as error:
                return [*opened, CheckResult("collection", CheckOutcome.FAIL, f"{error}\n{RUN_WEAVIATE_UP}")]
            return [*opened, _collection_result(state, production_collection_name)]
    except DatabaseUnavailableError as error:
        if error.protocol == "REST":
            return [
                CheckResult("weaviate-rest", CheckOutcome.FAIL, f"{error}\n{RUN_WEAVIATE_UP}"),
                *_skipped(("weaviate-grpc", "collection"), "weaviate-rest"),
            ]
        return [
            CheckResult("weaviate-rest", CheckOutcome.OK, rest_address),
            CheckResult("weaviate-grpc", CheckOutcome.FAIL, f"{error}\n{RUN_WEAVIATE_UP}"),
            *_skipped(("collection",), "weaviate-grpc"),
        ]


def _collection_result(state: CollectionState, production_collection_name: str) -> CheckResult:
    name = state.collection_name
    match state.kind:
        case CollectionStateKind.MATCHING:
            return CheckResult("collection", CheckOutcome.OK, state.message)
        case CollectionStateKind.MISSING:
            hint = missing_collection_hint(name, production_collection_name)
            return CheckResult("collection", CheckOutcome.FAIL, f"{state.message}\n{hint}")
        case CollectionStateKind.DIFFERING:
            return CheckResult("collection", CheckOutcome.FAIL, f"{state.message}\n{differing_collection_note(name)}")
