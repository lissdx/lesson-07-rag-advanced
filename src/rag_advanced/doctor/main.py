"""The command doctor: says whether the project is ready to run, and what to run when it is not.

    uv run doctor chunks                                  # run by make setup and make doctor
    uv run doctor chunks --weaviate-collection <name>     # another chunk collection, such as an experiment's
    uv run doctor subjects                                # the production subject collection
    uv run doctor subjects --weaviate-collection <name>   # a test or experiment subject collection

The subcommand names the kind of the collection it checks, chunks or subjects,
and so the definition the collection is compared with. It checks, in order:
the settings, the secrets, Weaviate over REST and over gRPC, and the
collection, by default the production collection of the kind that its key of
[weaviate.collections] names. A check whose dependency did not pass is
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

from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    collection_name_of,
    collection_parameter_name,
)
from rag_advanced.db.collection_hints import differing_collection_note, missing_collection_hint
from rag_advanced.db.weaviate_database import DatabaseUnavailableError, WeaviateDatabase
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
    arguments = _parse_arguments()
    kind = CollectionKind(arguments.pop("kind"))
    results = run_checks(kind, arguments)
    print(format_report(results))
    return 0 if _all_passed(results) else 1


def run_checks(kind: CollectionKind, given_parameters: Mapping[str, Any]) -> list[CheckResult]:
    """Run the checks in order, the collection against the definition of `kind`; a check whose dependency did not
    pass is skipped, naming the check that failed."""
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
        *_check_weaviate(settings.weaviate, kind, collection_name_of(file_settings.weaviate, kind)),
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


def _parse_arguments() -> dict[str, object]:
    """The subcommand as `kind`, and the given parameters only: argparse leaves out the ones not given."""
    parser = argparse.ArgumentParser(
        prog="doctor",
        description="Say whether the project is ready to run, and what to run when it is not.",
        argument_default=argparse.SUPPRESS,
    )
    subparsers = parser.add_subparsers(dest="kind", required=True)
    for kind in CollectionKind:
        subparser = subparsers.add_parser(
            kind.value,
            help=f"check with a collection of {kind}",
            description=f"Say whether the project is ready to run with its collection of {kind}, "
            "and what to run when it is not.",
            argument_default=argparse.SUPPRESS,
        )
        subparser.add_argument(
            "--weaviate-collection",
            dest=collection_parameter_name(kind),
            metavar="NAME",
            help=f"the collection to check ([weaviate.collections] {kind}); without it, the production collection",
        )
    return vars(parser.parse_args())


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


def _check_weaviate(
    weaviate_settings: Weaviate, kind: CollectionKind, production_collection_name: str
) -> list[CheckResult]:
    """The checks weaviate-rest, weaviate-grpc and collection; one opening of WeaviateDatabase serves all three."""
    rest_address = f"{weaviate_settings.host}:{weaviate_settings.http_port}"
    grpc_address = f"{weaviate_settings.host}:{weaviate_settings.grpc_port}"
    try:
        with WeaviateDatabase(weaviate_settings, kind) as database:
            opened = [
                CheckResult("weaviate-rest", CheckOutcome.OK, rest_address),
                CheckResult("weaviate-grpc", CheckOutcome.OK, grpc_address),
            ]
            try:
                state = database.check_collection()
            except DatabaseUnavailableError as error:
                return [*opened, CheckResult("collection", CheckOutcome.FAIL, f"{error}\n{RUN_WEAVIATE_UP}")]
            return [*opened, _collection_result(state, database.kind, production_collection_name)]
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


def _collection_result(state: CollectionState, kind: CollectionKind, production_collection_name: str) -> CheckResult:
    name = state.collection_name
    match state.kind:
        case CollectionStateKind.MATCHING:
            return CheckResult("collection", CheckOutcome.OK, state.message)
        case CollectionStateKind.MISSING:
            hint = missing_collection_hint(kind, name, production_collection_name)
            return CheckResult("collection", CheckOutcome.FAIL, f"{state.message}\n{hint}")
        case CollectionStateKind.DIFFERING:
            note = differing_collection_note(kind, name)
            return CheckResult("collection", CheckOutcome.FAIL, f"{state.message}\n{note}")
